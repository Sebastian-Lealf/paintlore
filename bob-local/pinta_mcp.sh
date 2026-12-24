#!/bin/bash
# Lo que llama el MCP (FORJA_PAINTER): pinta.sh con los turnos de este PC
source "$(dirname "${BASH_SOURCE[0]}")/../rutas.sh"
P="bash ${TURNO:-$FORJA/bob-local/turno.sh} bash $FORJA/prueba1/corre.sh pinta bash $FORJA/bob-local/pinta.sh"; Q=$3
exec $P "$1" "$2" "$Q"
