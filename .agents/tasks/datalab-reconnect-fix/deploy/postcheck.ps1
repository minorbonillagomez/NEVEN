# postcheck.ps1: solo verifica. No arranca ni para nada.
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$m=Get-Content "$here\manifest.json" -Raw | ConvertFrom-Json
$fail=0
foreach($f in $m.files){
  $h=if(Test-Path -LiteralPath $f.destination){(Get-FileHash -LiteralPath $f.destination -Algorithm SHA256).Hash.ToLower()}else{'<ausente>'}
  if($h -eq $f.sha256_source){ "OK   sha256 $($f.destination)" } else { "FAIL sha256 $($f.destination) ($h)"; $fail++ }
}
$pipes=[System.IO.Directory]::GetFiles('\\.\pipe\')
foreach($p in $m.pipes){
  if($pipes -contains $p){ "OK   pipe $p" } else { "FAIL pipe $p no existe"; $fail++ }
}
$l=Get-NetTCPConnection -LocalPort $m.port -State Listen -ErrorAction SilentlyContinue
if($l){ "OK   puerto $($m.port) escuchando" } else { "FAIL puerto $($m.port) sin escucha"; $fail++ }
if($fail){ "RESULTADO: $fail fallo(s)"; exit 1 } else { "RESULTADO: OK" }
