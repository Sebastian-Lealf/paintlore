#!/bin/bash
# corre.sh <nombre> <orden...>: con turno de GPU y vigilante de memoria; resume VRAM y memoria al final. Llamar con: bash $FORJA/bob-local/turno.sh bash corre.sh ...
source "$(dirname "${BASH_SOURCE[0]}")/../rutas.sh"
[ -f $FORJA/guardian/ALTO ] && { echo "el guardian pidio parar: $(cat $FORJA/guardian/ALTO)"; exit 1; }
N=$1; shift; cd $FORJA/prueba1; T=$TURNOS/.turno_gpu; until mkdir $T 2>/dev/null; do Q=$(cat $T/pid 2>/dev/null); [ -n "$Q" ] && ! kill -0 "$Q" 2>/dev/null && rm -rf $T; sleep 2; done; echo $$ > $T/pid; trap "rm -rf $T" EXIT INT TERM; rm -f mem_$N.csv
source comun.sh; case $N in red|tax|final) hay_ram 12000 10000;; esac   # esculpir pide unos 10 GB reservados
VIG="bash vigila.sh"; [ "$OS" = Windows_NT ] && VIG="powershell -NoProfile -ExecutionPolicy Bypass -File vigila.ps1"
$VIG "$FORJA/prueba1/mem_$N.csv" & V=$!; trap "kill $V 2>/dev/null; rm -rf $T" EXIT INT TERM
"$@"; R=$?
awk -F, 'NF==4{if(m==""||$2+0<m)m=$2+0; if(r==""||$4+0<r)r=$4+0; if($3+0>v)v=$3+0} /CORTADO/{print} END{print "pico VRAM",v,"MB; minimo reservable",m,"MB; minimo RAM",r,"MB"}' mem_$N.csv
exit $R
