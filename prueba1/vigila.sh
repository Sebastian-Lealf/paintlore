#!/bin/bash
# vigila.sh <salida.csv>: lo mismo que vigila.ps1, en Linux. Corta la cadena si quedan menos de 2 GB por asignar (solo procesos de esta prueba). Anota VRAM y memoria cada 2 s.
source "$(dirname "${BASH_SOURCE[0]}")/../rutas.sh"
source $FORJA/prueba1/comun.sh; S=$1; pide() { curl -s -m 2 -H 'Content-Type: application/json' -d "$2" http://127.0.0.1:8188/$1 >/dev/null; }
while :; do
  c=$(libre); echo "$(date +%T),$c,$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | head -n 1),$(fisica)" >> "$S"
  if [ $c -lt 2000 ] && [ $c -ge 900 ]; then   # primero se le pide que pare solo
    pide interrupt '{}'; pide free '{"unload_models":true,"free_memory":true}'
    for i in 1 2 3 4 5 6 7 8; do sleep .5; c=$(libre); { [ $c -ge 2600 ] || [ $c -lt 900 ]; } && break; done
    [ $c -ge 2600 ] && { echo 'PARADO por memoria, sin forzar' >> "$S"; sleep 2; continue; }
  fi
  [ $c -lt 2000 ] && { echo 'CORTADO por memoria' >> "$S"; for p in $(pgrep -f 'python[0-9.]* .*(ia_comfy\.py ia\.json|(trellis|rapida|real|vace|cuadro|materiales)\.py|main\.py.*--port 8188 .*rutas\.yaml)'); do case $(readlink /proc/$p/cwd)/ in "$FORJA"/*|"$COMFY"/*) kill -9 $p;; esac; done; }   # sigue vigilando: la tanda puede encender otro servidor
  sleep 2
done
