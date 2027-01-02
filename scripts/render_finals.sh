#!/usr/bin/env bash
# Renders the approved pictures again with their exact settings, into work/.
#   scripts/render_finals.sh                 lists the pictures
#   scripts/render_finals.sh kitchen-full    one or more by name
#   SIZE=800 SAMPLES=16 scripts/render_finals.sh kitchen-full     a quick small test
# Needs the Blender module (scripts/setup-mac.sh, or ~/.blender-env) and the working files in private/,
# which are not in git: textures, stones, living (pictures for the living room).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${BLENDER_ENV:-$HOME/.blender-env}/bin/python"
P="$ROOT/private"; W="$ROOT/work"
NAMES="corner corner-no-tree corner-day front entrance terrace photo1 photo2 photo3 photo4 photo5
living-view1 living-view2 living-tv living-pooja1 living-pooja2
kids-wardrobe1 kids-wardrobe2 kids-view1 kids-view2 kids-study kids-view1-arch
kitchen-full kitchen-close"
[ $# -gt 0 ] || { echo "$NAMES"; exit 0; }
mkdir -p "$W/maps"
export PYTHONPATH="$ROOT/models/site_rooms:$ROOT/models/villa_plan" PYTHONDONTWRITEBYTECODE=1 VILLA_TEXTURES="$P/textures" TMPDIR="$W/maps"

need() { [ -e "$1" ] || { echo "Missing $1: unpack the working files into $P first." >&2; exit 1; }; }
room() {  # script, width, samples, flags
  local script="$1" w="${SIZE:-$2}" n="${SAMPLES:-$3}"; shift 3
  "$PY" "$ROOT/models/site_rooms/$script.py" "$W/$NAME.png" "$w" "$n" "$@" </dev/null >"$W/$NAME.log" 2>&1
}
outside() {  # width, flags
  local w="${SIZE:-$1}"; shift
  need "$P/textures"
  "$PY" "$ROOT/models/villa_elevation/designs.py" 6 "$W/raw_$NAME.png" "$w" "${SAMPLES:-80}" --solid "$@" </dev/null >"$W/$NAME.log" 2>&1
  "$PY" "$ROOT/scripts/glow.py" "$W/raw_$NAME.png" "$W/$NAME.png"
}
living() { need "$P/living"; room living_room 1920 64 --brown --beige --art "$P/living/figures_final.png" --cranes "$P/living/cranes_maroon.png" "$@"; }
kids() { room childrens_room 2240 80 "$@"; }
kitchen() { need "$P/stones"; room kitchen "$1" 110 --option 1 --view "$2" --shades "$P/stones" --dado calacatta_borghini; }

for NAME in "$@"; do
  echo "$NAME ..."
  case "$NAME" in
    corner) outside 2400 --view right ;;
    corner-no-tree) outside 2400 --view right --no-tree ;;
    corner-day) outside 2400 --view right --day ;;
    front) outside 2400 --view front --no-tree ;;
    entrance) outside 2400 --view gate ;;
    terrace) outside 2400 --view terrace --no-tree ;;
    photo[1-5]) outside 2240 --view "site${NAME#photo}" ;;
    living-view1) living --corner 4 ;;
    living-view2) living --corner 5 ;;
    living-tv) living --tv ;;
    living-pooja1) living --corner 7 --option 1 ;;
    living-pooja2) living --corner 7 --option 2 ;;
    kids-wardrobe1) kids --view 5 --doors 1 ;;
    kids-wardrobe2) kids --view 5 --doors 2 ;;
    kids-view1) kids --view 1 --doors 1 ;;
    kids-view2) kids --view 2 --doors 1 ;;
    kids-study) kids --view 4 --doors 1 ;;
    kids-view1-arch) kids --view 1 --doors 2 ;;
    kitchen-full) kitchen 2200 1 ;;
    kitchen-close) kitchen 2100 2 ;;
    *) echo "No picture called $NAME. Choose from:" >&2; echo "$NAMES" >&2; exit 2 ;;
  esac || { tail -15 "$W/$NAME.log"; exit 1; }
  echo "  work/$NAME.png"
done
