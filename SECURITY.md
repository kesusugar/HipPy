# セキュリティと配信

公開ゲームは Cloudflare Pages が main の docs を静的に配信します。秘密鍵、APIキー、環境変数を docs に置かないでください。ゲームにサーバー認証やプレイヤー情報の送信は不要です。報告時には個人情報・認証情報を公開せず、GitHub で利用可能な場合は Security の Report a vulnerability を使ってください。

## 更新時の確認

1. web で `npm ci --ignore-scripts` と `npm audit` を実行し、依存関係の差分を確認します。
2. `node rhythm/ranks.test.mjs` と `node rhythm/package.mjs` を実行し、docs の HTML・CSS・JS を一緒に更新します。HTML に付く SHA-384 は配信時のファイル不一致を検出します。HTML ごと書き換えられた場合は防げません。
3. docs/_headers は Cloudflare Pages の設定です。通常のローカルサーバーは自動で適用しません。公開後に HTTPS の応答ヘッダー、操作と音声、ランク表示を確認します。
4. Dependabot の提案は内容を確認してから取り込みます。npm の変更時はゲームも再ビルドします。自動マージは前提にしていません。

## ローカル解析

解析には信頼できる入力のみ使用してください。動画用の Pillow は requirements-video.txt に分離しました。scikit-image の間接依存としてもインストールされる場合があります。[GHSA-rr9w-vmjp-9cg9](https://osv.dev/vulnerability/GHSA-rr9w-vmjp-9cg9) の対象機能 ImageMath を本プロジェクトでは使用していません。修正版の公開後に更新してください。ブラウザへの配信物には Python は含まれません。
