**FEM版と比較動画の手順は [FEM.md](FEM.md) を参照してください。** 以下は旧版です。

# HipPy Motion 試作版

成人3Dアバターの骨盤に追従する臀部の揺れを計算します。Python 3.9以降の標準ライブラリで動作します。

展開したフォルダで `python demo.py` を実行すると、歩行を模した1秒間の動き（60 fps、左右各19点）を gait.csv に保存します。同名のファイルは上書きします。テストは `python -m unittest -v` で実行できます。

## 組み込み

```python
from hippy_motion import HipModel, drive_from_poses

models = [HipModel(side, adult=True, softness=1.2, damping=0.9)
          for side in ("L", "R")]
for drive in drive_from_poses(positions, rotations, fps=60, loop=True):
    left, right = [m.step(1/60, drive) for m in models]
    # left["H00"] は左側中央の変位 (dx, dy, dz)、単位は m
```

positions は左右の股関節の中点のワールド座標列（m、Y上）、rotations は各フレームの3×3回転行列です。列は順に身体の左、上、前を表すワールド単位ベクトルです。最低3フレーム必要です。加速度を求めるため、ノイズの多い入力は事前に平滑化してください。loop=True はその場で繰り返す動き用です。別の動作の開始時は reset() で状態を消去できます。

step の入力は骨盤座標系の「重力 − 並進加速度」（m/s²）、角速度（rad/s）、角加速度（rad/s²）を並べた9要素です。直立静止時は (0,-9.80665,0,0,0,0,0,0,0) です。

各側の rest は中央 H00、内周 H01〜H06、外周 H07〜H18 の基準座標です。円周上の点は身体の外側から上方へ順に並びます。positions(delta) で基準座標に変位を加算できます。メッシュへ適用する際は近傍点の変位を重み付けし、骨盤座標系で各フレームの変形前の頂点に加えてください。対象外の頂点にはマスクを使います。リグやメッシュへの自動適用は含みません。

## 調整と制約

- softness は 0.5〜2。大きいほどばねが柔らかくなります。
- damping は 0.25〜2。大きいほど振動が早く収まります。
- scale は 0.5〜2。基準座標と変位上限（標準45 mm）を一様に拡大縮小します。いずれも初期値は1です。

各点の各軸を独立した減衰振動系として扱い、骨盤の並進、傾き、角加速度、遠心力を反映します。係数と形状は演出用の仮設定で、実測や有限要素法による検証はしていません。筋収縮、脚や椅子との接触、衣服の圧迫、体積保存は扱いません。

姿勢変換処理 hippy_motion/drive.py は [NatuPy](https://github.com/mino-minomushi/NatuPy) の drive.py を骨盤用に改変しました。ライセンスは LICENSE-NatuPy を参照してください。

## 比較動画の再生成（任意）

preview.py はライブラリ本体とは別の描画用スクリプトです。Linuxで Python に numpy scipy scikit-image moderngl Pillow を追加し、EGL、FFmpeg（libx264）、Noto Sans CJK Bold を用意して `OPENBLAS_NUM_THREADS=1 python preview.py` で親フォルダに HipPy.mp4 を生成します（同名ファイルは上書き）。実行環境に合わせてフォントのパスを変更してください。

歩行、ランニング、ジャンプは合成した骨盤軌道を使用し、脚の動きは簡略化しています。画面左は追加変形なし、右は標準設定で左右各19点の変位を距離で重み付けしてメッシュに適用したものです。グラフはメッシュに補間する前の左側 H00 の上下変位を mm 単位で示します。ウェアの模様とマーカーは変形を見るための目印です。

## 縦型の解説動画

`python study.py` で親フォルダの HipPy-Study.mp4 を生成・上書きします。NumPy、SciPy、Pillow、Noto Sans CJK、FFmpeg（libx264）を使用します。走行は毎分180歩を想定した合成動作で、120 Hzで計算した結果を半速で表示します。左の骨格と右の拡大図には同じ骨盤運動を使い、拡大図では観察角度を変えています。黄色は左右中央に近い表示頂点です。格子は補間後の表面を示すもので、FEMの要素ではありません。
