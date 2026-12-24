# Corta la cadena si a Windows le quedan menos de 2 GB por asignar (solo procesos de esta prueba). Anota VRAM y memoria cada 2 s.
param($salida)
while ($true) {
  $o = Get-CimInstance Win32_OperatingSystem; $c = [int]($o.FreeVirtualMemory/1024); $v = (& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
  Add-Content $salida "$(Get-Date -Format HH:mm:ss),$c,$v,$([int]($o.FreePhysicalMemory/1024))"   # la ultima es la RAM fisica: puede acabarse aunque sobre memoria reservable
  if ($c -lt 2000 -and $c -ge 900) {   # primero se le pide que pare solo: matarlo a mitad de un calculo deja un error 153 en el controlador de video
    $listo = $false
    try { Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8188/interrupt -Body '{}' -ContentType application/json -TimeoutSec 2 | Out-Null; Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8188/free -Body '{"unload_models":true,"free_memory":true}' -ContentType application/json -TimeoutSec 2 | Out-Null } catch {}
    for ($i = 0; $i -lt 8; $i++) { Start-Sleep -Milliseconds 500; $c = [int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1024); if ($c -ge 2600) { $listo = $true; break }; if ($c -lt 900) { break } }
    if ($listo) { Add-Content $salida 'PARADO por memoria, sin forzar'; Start-Sleep 2; continue }
  }
  if ($c -lt 2000) { Add-Content $salida 'CORTADO por memoria'; Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='py.exe'" | Where-Object { $_.CommandLine -like '*ia_comfy.py ia.json*' -or $_.CommandLine -like '*trellis.py*' -or $_.CommandLine -like '*rapida.py*' -or $_.CommandLine -like '*real.py*' -or $_.CommandLine -like '*vace.py*' -or $_.CommandLine -like '*cuadro.py*' -or $_.CommandLine -like '*materiales.py*' -or ($_.CommandLine -like '*main.py*--port 8188*' -and $_.Name -eq 'python.exe') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force } }   # sigue vigilando: la tanda puede encender otro servidor
  Start-Sleep 2
}
