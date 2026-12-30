# HipPy Rhythm 30

[ブラウザで遊ぶ](https://hippy-rhythm-30.kesdemon.chatgpt.site/) · [FEM解析の手順と精度](FEM.md) · [リズムゲームの判定](web/rhythm/README.md) · [初期の軽量モデル](MOTION.md)

成人アバターの臀部から太ももにかけて、軟部組織が変形する様子を色で示す30秒のリズムゲームです。足で自動動作を開始し、目標に合わせてペースを上げます。ピンクの輪と白い輪が重なる瞬間に、左右の手を同じ側の輪へスワイプしてください。片手・両手のどちらでも遊べます。

## ローカルで遊ぶ

Python 3 があれば、リポジトリのルートで次のコマンドを実行し、[ローカル版](http://localhost:3000/) を開けます。WebGL 2、Web Audio、DecompressionStream に対応したブラウザが必要です。

```sh
python -m http.server 3000 --directory docs
```

静的配信用のファイルは docs にまとまっています。ゲームの実行に解析ソフトや外部APIは不要です。

## 開発と検証

ゲームのコードは web/rhythm、自由操作版は web/pulse、Python の軽量モデルは hippy_motion にあります。画面と判定だけを変更した場合は、次の手順で更新できます。

```sh
cd web
npm ci
node rhythm/ranks.test.mjs
cp rhythm/index.html ../docs/
node_modules/.bin/esbuild rhythm/main.js --bundle --minify --outfile=../docs/main.js
```

## 解析からの再構築

Linux、Python 3.12、g++、Node.js、gzip、EGL を使用します。以下はリポジトリのルートから実行します。

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
g++ -O3 -shared -fPIC solid.cpp -o engine.so
g++ -O3 -DMIRROR_X -shared -fPIC solid.cpp -o half.so
python -m unittest
python thigh.py 1
python bilateral.py
cd web
npm ci
sh pulse/build.sh
sh rhythm/build.sh
cp public/rhythm/* ../docs/
```

## モデルの限界と出典

色は骨盤に対する変位の大きさを表します。左右同時の圧迫と片側の接触を事前に計算し、ブラウザでは応答を重ねて表示します。形状と物性は仮定値です。医療・安全性評価には使えません。音は合成した効果音です。

姿勢変換処理は [NatuPy](https://github.com/mino-minomushi/NatuPy) を改変しました。[MIT ライセンス](LICENSE-NatuPy) と [Three.js・Lucide 等の配布表記](docs/NOTICE.txt) を同梱しています。
