# espera <MB>: hasta que haya memoria y ningún Blender ni CS2
source "$(dirname "${BASH_SOURCE[0]}")/../rutas.sh"
cd $FORJA/prueba1
if [ "$OS" = Windows_NT ]; then
libre() { powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1024)" | tr -d '\r'; }
fisica() { powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)" | tr -d '\r'; }
ocupado() { tasklist | grep -qiE '^(blender|cs2)\.exe'; }
else
libre() { awk '/^(MemAvailable|SwapFree):/{n+=$2} END{print int(n/1024)}' /proc/meminfo; }
fisica() { awk '/^MemAvailable:/{print int($2/1024)}' /proc/meminfo; }
ocupado() { pgrep -x 'blender|cs2' >/dev/null; }
fi
espera() { local F=$((SECONDS+1800)); until [ "$(libre)" -gt $1 ] && ! ocupado; do [ $SECONDS -gt $F ] && { echo "sin espacio en 30 min"; exit 1; }; sleep 4; done; echo "$(date +%T) libre $(libre) MB"; }
# hay_ram <MB reservables> <MB de RAM>: espera hasta 5 min a que haya memoria y luego arranca igual
hay_ram() { local F=$((SECONDS+300)) L R A; while L=$(libre); R=$(fisica); { [ "$L" -lt $1 ] || [ "$R" -lt $2 ]; } && [ $SECONDS -lt $F ]; do [ -z "$A" ] && { echo "esperando memoria: $L MB reservables y $R de RAM; hacen falta $1 y $2"; A=1; }; sleep 5; done; echo "empieza con $L MB reservables y $R de RAM"; }
