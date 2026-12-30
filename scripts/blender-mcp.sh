#!/usr/bin/env bash
# Starts the Blender MCP server (https://github.com/ahujasid/mcp-for-blender).
#
# On your own computer it connects to the Blender you have open, which needs the
# addon: uvx mcp-for-blender install-addon
# In a Claude Code cloud session it also installs Blender if it is missing and
# runs it on a virtual display, in the background so the server starts at once.
#
# stdout belongs to the MCP protocol: everything else goes to the log.
set -euo pipefail

PACKAGE="mcp-for-blender==2.7.1"
PORT="${BLENDER_PORT:-9876}"
LOG="${TMPDIR:-/tmp}/blender-mcp.log"

listening() { (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; }

start_cloud_blender() {
  # Only one launcher at a time; the lock is released once Blender is up.
  exec 9>"$LOG.lock"
  flock 9
  if listening; then return; fi

  if ! dpkg -s blender xvfb python3-requests >/dev/null 2>&1; then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      blender xvfb xauth python3-requests python3-numpy libegl1 libgl1-mesa-dri libglx-mesa0
  fi

  local version addons
  version="$(blender --version | sed -n 's/^Blender \([0-9]*\.[0-9]*\).*/\1/p' | head -1)"
  addons="$HOME/.config/blender/$version/scripts/addons"
  mkdir -p "$addons"
  uvx "$PACKAGE" install-addon --addons-dir "$addons"

  # Ubuntu's Blender is built without the denoiser that Cycles turns on by
  # default, so every render would fail: turn it off in the startup scene.
  setsid xvfb-run -a -s "-screen 0 1920x1080x24" \
    blender --addons blender_mcp,cycles --python-expr \
    'import bpy; bpy.context.scene.cycles.use_denoising = False' 9>&- &

  for _ in $(seq 60); do
    if listening; then echo "Blender is ready on port $PORT"; return; fi
    sleep 1
  done
  echo "Blender did not open port $PORT"
}

if [ "${CLAUDE_CODE_REMOTE:-}" = "true" ] && ! listening; then
  start_cloud_blender >>"$LOG" 2>&1 </dev/null &
fi

exec uvx "$PACKAGE"
