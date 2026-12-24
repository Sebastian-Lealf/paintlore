#!/bin/bash
# turno.sh <orden…>: corre la orden cuando nadie mas tiene el turno. Si quien lo tenia murio, el turno queda libre.
source "$(dirname "$0")/../rutas.sh"; L=$TURNOS/.turno_godot
until mkdir $L 2>/dev/null; do P=$(cat $L/pid 2>/dev/null); [ -n "$P" ] && ! kill -0 "$P" 2>/dev/null && rm -rf $L; sleep .3; done
echo $$ > $L/pid; trap 'rm -rf $L' EXIT; "$@"
