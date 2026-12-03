# postcheck.ps1: solo lee y verifica. No arranca, para ni conecta a ningun proceso o pipe.
# Ejecutar despues de reiniciar Studio. Los pipes se comprueban listando \\.\pipe\ (sin abrirlos:
# abrir y cerrar la instancia primaria de ControlR lo terminaria).
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$m=Get-Content "$here\manifest.json" -Raw | ConvertFrom-Json
$fail=0
foreach($f in $m.files){
  $h=if(Test-Path -LiteralPath $f.destination){(Get-FileHash -LiteralPath $f.destination -Algorithm SHA256).Hash.ToLower()}else{'<ausente>'}
  if($h -eq $f.sha256_source){ "OK   sha256 $($f.destination)" } else { "FAIL sha256 $($f.destination) ($h)"; $fail++ }
}
$ss='C:\NEVEN\taskpane\start_studio.py'
if(Select-String -LiteralPath $ss -Pattern 'class EngineSupervisor' -Quiet){ "OK   EngineSupervisor presente en $ss" } else { "FAIL EngineSupervisor ausente en $ss"; $fail++ }
$pipes=[System.IO.Directory]::GetFiles('\\.\pipe\')
foreach($p in $m.pipes){
  if($pipes -contains $p){ "OK   pipe $p" } else { "FAIL pipe $p no existe (Studio sin reiniciar o motor aun arrancando)"; $fail++ }
}
$l=Get-NetTCPConnection -LocalPort $m.port -State Listen -ErrorAction SilentlyContinue
if($l){
  $addrs=($l | Select-Object -ExpandProperty LocalAddress -Unique) -join ','
  if($addrs -eq '127.0.0.1'){ "OK   puerto $($m.port) escuchando solo en 127.0.0.1" } else { "FAIL puerto $($m.port) escucha en $addrs"; $fail++ }
} else { "FAIL puerto $($m.port) sin escucha"; $fail++ }
try {
  $r=Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$($m.port)/health" -TimeoutSec 5
  if($r.StatusCode -eq 200){ "OK   /health 200" } else { "FAIL /health $($r.StatusCode)"; $fail++ }
} catch { "FAIL /health: $($_.Exception.Message)"; $fail++ }
if($fail){ "RESULTADO: $fail fallo(s)"; exit 1 } else { "RESULTADO: OK" }
