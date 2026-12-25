#!/usr/bin/env bash
# Ponovna izgradnja prikaza 1530: teren i teksture (Python), model i svjetlo (Blender), kompresija (glTF Transform).
# Prave se dva paketa: puni za računar i `-lako` za telefon. Traje oko pet minuta, najviše zbog svjetla.
# Teksture s Poly Havena: tools/build_1530_textures.py i build_1530_wood.py (treba folder s izvornim slikama).
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python}" BLENDER="${BLENDER:-blender}" OUT="${OUT:-$(mktemp -d)}"
"$PY" tools/build_1530_terrain.py
mkdir -p public/tex/lako
for t in malter crijep; do cp "public/tex/$t.webp" "public/tex/${t}_n.webp" public/tex/lako/; done
cp public/tex/zemlja.webp public/tex/lako/
for end in "" "-lako"; do
  "$BLENDER" --background --factory-startup --python-exit-code 3 --python tools/build_1530_model.py -- "$OUT/raw$end.glb" "$OUT/kljuc1530$end.blend" ${end:+-$end} | grep -E "TRIANGLES|Error" || true
  npx --yes @gltf-transform/cli@4 meshopt "$OUT/raw$end.glb" "public/data/kljuc1530$end.glb" --level high --quantize-normal 8 --quantize-texcoord 16
done
ls -l public/data/kljuc1530*.glb
