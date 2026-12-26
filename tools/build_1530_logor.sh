#!/usr/bin/env bash
# Logor za računar (public/data/logor1530.glb): ljudi, konji, šatori i oprema. Traje oko minutu.
#   bash tools/build_1530_logor.sh PH MPFB
# PH ima tex/<ime>/ i model/<ime>/ s Poly Havena, a MPFB raspakovane slike i modele iz „MakeHuman system assets“ (oboje CC0; popis je u docs/REKONSTRUKCIJA-1530.md).
# Blender mora imati uključeno proširenje MPFB 2.
set -euo pipefail
PH="$(cd "$1" && pwd)" MPFB="$(cd "$2" && pwd)"
cd "$(dirname "$0")/.."
PY="${PYTHON:-python}" BLENDER="${BLENDER:-blender}" OUT="${OUT:-$(mktemp -d)}"
command -v cygpath >/dev/null && { PH="$(cygpath -m "$PH")"; MPFB="$(cygpath -m "$MPFB")"; OUT="$(cygpath -m "$OUT")"; }
"$PY" tools/blender/tkanine.py "$PH/tex" "$MPFB" "$OUT/slike"
"$BLENDER" -b --factory-startup --python-exit-code 3 -P tools/blender/konj.py -- "$PH/model" "$OUT/konj.blend" >/dev/null
"$BLENDER" -b --python-exit-code 3 -P tools/blender/logor.py -- "$PH/model" "$MPFB" "$OUT/slike" "$OUT/konj.blend" "$OUT/logor.glb" | grep -E "GOTOVO|Error" 
npx --yes @gltf-transform/cli@4 webp "$OUT/logor.glb" "$OUT/logor-webp.glb" --quality 82
npx --yes @gltf-transform/cli@4 meshopt "$OUT/logor-webp.glb" public/data/logor1530.glb --level medium --quantize-position 16 --quantize-texcoord 16
ls -l public/data/logor1530.glb
