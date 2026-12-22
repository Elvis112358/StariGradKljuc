#!/usr/bin/env bash
# Ponovna izgradnja prikaza 1530: teren i teksture (Python), model (Blender), kompresija (glTF Transform).
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python}" BLENDER="${BLENDER:-blender}" OUT="${OUT:-$(mktemp -d)}"
"$PY" tools/build_1530_terrain.py
"$BLENDER" --background --factory-startup --python-exit-code 3 --python tools/build_1530_model.py -- "$OUT/raw.glb" "$OUT/kljuc1530.blend" | grep -E "TRIANGLES|Error" || true
npx --yes @gltf-transform/cli@4 meshopt "$OUT/raw.glb" public/data/kljuc1530.glb --level medium --quantize-texcoord 16
ls -l public/data/kljuc1530.glb
