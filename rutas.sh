# rutas.sh: donde esta cada cosa en este PC. Lo leen todas las ordenes. No se edita: lo propio va en rutas.local.sh, que no se sube.
export FORJA=$(cygpath -m "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)")
[ -f "$FORJA/rutas.local.sh" ] && . "$FORJA/rutas.local.sh"
export BLENDER=${BLENDER:-$(ls -d "/c/Program Files/Blender Foundation"/Blender*/blender.exe "$FORJA"/programs/blender/*/*/blender.exe 2>/dev/null | sort -V | tail -n 1)}
export COMFY=${COMFY:-$(ls -d "$FORJA"/programs/comfy/*/ComfyUI_windows_portable 2>/dev/null | tail -n 1)}; export COMFY=${COMFY:-$FORJA/comfy}                                  # la carpeta de ComfyUI portable: dentro van ComfyUI y python_embeded
export ESCALA=${ESCALA:-$FORJA/modelos/upscale/RealESRGAN_x4plus.pth}
export OLLAMA_MODELS=${OLLAMA_MODELS:-$HOME/.ollama/models}
export TURNOS=${TURNOS:-$FORJA/turnos}; mkdir -p "$TURNOS"           # un trabajo de tarjeta a la vez, tambien entre programas que usen esta misma carpeta
[ -f "$FORJA/python/bin/py" ] && PATH=$(cygpath -u "$FORJA")/python/bin:$PATH   # el .exe trae su Python: ahi `py` es ese
for d in "$FORJA"/programs/ffmpeg/*/*/bin "$FORJA"/programs/ollama/*; do [ -d "$d" ] && PATH=$PATH:$(cygpath -u "$d"); done; export PATH
