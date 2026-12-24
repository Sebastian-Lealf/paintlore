# rutas.sh: donde esta cada cosa en este PC. Lo leen todas las ordenes. No se edita: lo propio va en rutas.local.sh, que no se sube.
[ "$OS" = Windows_NT ] || { PATH=$(cd "$(dirname "${BASH_SOURCE[0]}")/linux/bin" && pwd):$PATH; chmod +x "${PATH%%:*}"/* 2>/dev/null; }   # en Linux, `cygpath` y `py` son dos guiones cortos
export FORJA=$(cygpath -m "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)")
[ -f "$FORJA/rutas.local.sh" ] && . "$FORJA/rutas.local.sh"
if [ "$OS" = Windows_NT ]; then
  export BLENDER=${BLENDER:-$(ls -d "/c/Program Files/Blender Foundation"/Blender*/blender.exe "$FORJA"/programs/blender/*/*/blender.exe 2>/dev/null | sort -V | tail -n 1)}
  export COMFY=${COMFY:-$(ls -d "$FORJA"/programs/comfy/*/ComfyUI_windows_portable 2>/dev/null | tail -n 1)}; export COMFY=${COMFY:-$FORJA/comfy}   # la carpeta de ComfyUI portable: dentro van ComfyUI y python_embeded
  export CPY=${CPY:-$COMFY/python_embeded/python.exe}               # el Python de ComfyUI
  [ -f "$FORJA/python/bin/py" ] && PATH=$(cygpath -u "$FORJA")/python/bin:$PATH   # el .exe trae su Python: ahi `py` es ese
else
  export BLENDER=${BLENDER:-$(ls -d "$FORJA"/programs/blender/*/*/blender 2>/dev/null | sort -V | tail -n 1)}; export BLENDER=${BLENDER:-$(command -v blender)}
  export COMFY=${COMFY:-$(ls -d "$FORJA"/programs/comfy/*/ComfyUI 2>/dev/null | tail -n 1 | sed 's,/ComfyUI$,,')}; export COMFY=${COMFY:-$FORJA/comfy}   # dentro van ComfyUI y .venv
  export CPY=${CPY:-$COMFY/.venv/bin/python}
  [ -r /usr/share/ollama/.ollama/models ] && OLLAMA_MODELS=${OLLAMA_MODELS:-/usr/share/ollama/.ollama/models}   # Ollama instalado como servicio los guarda ahi
fi
export ESCALA=${ESCALA:-$FORJA/modelos/upscale/RealESRGAN_x4plus.pth}
export OLLAMA_MODELS=${OLLAMA_MODELS:-$HOME/.ollama/models}
export TURNOS=${TURNOS:-$FORJA/turnos}; mkdir -p "$TURNOS"           # un trabajo de tarjeta a la vez, tambien entre programas que usen esta misma carpeta
for d in "$FORJA"/programs/ffmpeg/*/*/bin "$FORJA"/programs/ollama/* "$FORJA"/programs/ollama/*/bin; do [ -d "$d" ] && PATH=$PATH:$(cygpath -u "$d"); done; export PATH
