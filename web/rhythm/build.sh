set -eu
cd "$(dirname "$0")/../.."
mkdir -p web/public/rhythm
python web/rhythm/hands.py
cd web
cp public/pulse/data.bin pulse/*.wav rhythm/index.html public/rhythm/
node_modules/.bin/esbuild rhythm/main.js --bundle --minify --outfile=public/rhythm/main.js
