#!/usr/bin/env bash
# Gets a Mac ready for this project: Git, uv, Claude Code, the Blender connection, the render module, the project.
# Blender itself must be installed in Applications. Safe to run again: it skips what is already there.
set -euo pipefail
MCP="mcp-for-blender==2.7.1"
ENV="${BLENDER_ENV:-$HOME/.blender-env}"
PROJECT="${PROJECT:-$HOME/3d-model}"
REPO="https://github.com/deevanihomes2009/3d-model.git"
say() { printf '\n== %s\n' "$*"; }

find_blender() {
  local b
  for b in "${BLENDER:-}" /Applications/Blender*.app/Contents/MacOS/Blender "$HOME"/Applications/Blender*.app/Contents/MacOS/Blender; do
    if [ -n "$b" ] && [ -x "$b" ]; then echo "$b"; return; fi
  done
  return 1
}

working_files() {  # from Downloads, as the zip or already unpacked by Safari
  local z
  [ -d "$PROJECT/private/textures" ] && { echo "already in place"; return; }
  for z in "$HOME/Downloads/3d-model working files"*; do
    if [ -d "$z/textures" ]; then mkdir -p "$PROJECT/private"; cp -R "$z/." "$PROJECT/private/"; echo "copied from Downloads"; return; fi
    case "$z" in *.zip) if [ -f "$z" ]; then mkdir -p "$PROJECT/private"; unzip -oq "$z" -d "$PROJECT/private"; echo "unpacked from Downloads"; return; fi ;; esac
  done
  echo "Not found in Downloads. Download \"3d-model working files.zip\" from the project's Google Drive folder, then run this again."
}

main() {
  if [ "$(uname -s)" != Darwin ] || [ "$(uname -m)" != arm64 ]; then echo "This needs a Mac with an Apple chip (M1 or newer)."; exit 1; fi
  if [ "$(sw_vers -productVersion | cut -d. -f1)" -lt 13 ]; then echo "This needs macOS 13 or later. Update macOS first."; exit 1; fi
  export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"

  say "1 of 7  Blender"
  BL="$(find_blender)" || { echo "Blender is not in Applications. Install it from blender.org, then run this again."; exit 1; }
  echo "$BL"

  say "2 of 7  Git"
  if ! xcode-select -p >/dev/null 2>&1; then
    echo "A window opens: press Install and wait. This carries on by itself."
    xcode-select --install >/dev/null 2>&1 || true
    until xcode-select -p >/dev/null 2>&1; do sleep 5; done
  fi
  git --version

  say "3 of 7  uv"
  command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
  uv --version

  say "4 of 7  Claude Code"
  command -v claude >/dev/null || curl -fsSL https://claude.ai/install.sh | bash
  claude --version </dev/null

  say "5 of 7  Blender connection"
  local addons
  addons="$("$BL" --background --python-expr 'import bpy; print("ADDONS=" + bpy.utils.user_resource("SCRIPTS", path="addons", create=True))' </dev/null 2>/dev/null | sed -n 's/^ADDONS=//p')"
  uvx "$MCP" install-addon --addons-dir "$addons" </dev/null
  case "$("$BL" --background --python-expr 'import bpy; bpy.ops.preferences.addon_enable(module="blender_mcp"); bpy.ops.wm.save_userpref(); print("ADDON ON" if "blender_mcp" in bpy.context.preferences.addons else "ADDON OFF")' </dev/null 2>/dev/null)" in
    *"ADDON ON"*) echo "switched on" ;;
    *) echo "Switch it on in Blender: Edit, Preferences, Add-ons, MCP for Blender." ;;
  esac

  say "6 of 7  Project and render module (about 250 MB)"
  if [ -d "$PROJECT/.git" ]; then echo "project already in $PROJECT"; else git clone -q "$REPO" "$PROJECT"; echo "project in $PROJECT"; fi
  [ -x "$ENV/bin/python" ] || uv venv -q --python 3.13 "$ENV"
  uv pip install -q --python "$ENV/bin/python" "bpy==5.3.1" numpy scipy pillow pillow-heif
  "$ENV/bin/python" -c 'import bpy; print("Blender", bpy.app.version_string, "render module ready")' </dev/null

  say "7 of 7  Working files"
  working_files

  say "Done"
  echo "Open Blender and leave it open. Then open a NEW Terminal window and run:"
  echo "  cd \"$PROJECT\" && \"$(command -v claude)\" --teleport"
}
main
