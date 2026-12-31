set -eu
cd "$(dirname "$0")/../.."
mkdir -p web/public/rhythm
python web/rhythm/hands.py
cd web
cp public/pulse/data.bin pulse/*.wav public/rhythm/
node rhythm/package.mjs public/rhythm
