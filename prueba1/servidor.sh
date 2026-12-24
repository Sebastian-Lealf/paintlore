#!/bin/bash
# servidor.sh: el ComfyUI de rutas.sh (sin cambiarle nada) + los modelos comprimidos propios, sin tope de VRAM
source "$(dirname "${BASH_SOURCE[0]}")/../rutas.sh"; mkdir -p "$FORJA/prueba1/trellis"   # en una copia recien instalada no existe, y sin registro no arranca
W=; [ "$OS" = Windows_NT ] && W=--windows-standalone-build
cd "$COMFY" && exec "$CPY" -s ComfyUI/main.py $W --disable-auto-launch --port 8188 --listen 127.0.0.1 --disable-pinned-memory --disable-all-custom-nodes --whitelist-custom-nodes ComfyUI-GGUF forja --disable-assets --extra-model-paths-config $FORJA/rutas.yaml $EXTRA > $FORJA/prueba1/trellis/comfy.log 2>&1
