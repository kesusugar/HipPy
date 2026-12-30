set -eu
cd "$(dirname "$0")/../.."
mkdir -p web/public/pulse
python web/pulse/export.py
cd web
gzip -c public/pulse/model.bin > public/pulse/data.bin
cp pulse/*.wav pulse/index.html public/pulse/
node_modules/.bin/esbuild pulse/main.js --bundle --minify --outfile=public/pulse/main.js
