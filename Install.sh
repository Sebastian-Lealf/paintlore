#!/bin/bash
# Leaves Paintlore ready on Linux: its own copy of three small Python libraries, and then the pieces that you choose. bash Install.sh
cd "$(dirname "$(readlink -f "$0")")" || exit 1
M=; for p in git curl ffmpeg; do command -v $p >/dev/null || M="$M $p"; done
python3 -c 'import venv, ensurepip' 2>/dev/null || M="$M python3-venv"
[ -z "$M" ] || { echo "Missing:$M"; echo "Run this and try again:  sudo apt update && sudo apt install$M"; exit 1; }
[ -x .venv/bin/python ] || python3 -m venv .venv || exit 1
P=.venv/bin/python; $P -m pip install -q --disable-pip-version-check numpy pillow xatlas || exit 1
$P -X utf8 paintlore.py install
echo
read -rp 'Install the piece "paint" now, everything it needs to paint? (y/n) ' A
case $A in [yY]*) $P -X utf8 paintlore.py install paint --yes;; esac
echo
read -rp 'Let your AI work inside Blender too? It connects MCP for Blender to the AI apps you choose and copies 28 modelling guides. (y/n) ' B
case $B in [yY]*) $P -X utf8 app/forja3d/blender_ai.py install;; esac
echo
echo "Now connect it to your AI:"
echo
$P -X utf8 paintlore.py connect
