param([switch]$DryRun,[string]$Manifest="$PSScriptRoot\manifest.json")
$ErrorActionPreference='Stop'
function Fail($m){ Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root=$m.prodRoot.TrimEnd('\'); $bk=$m.backupDir
if($DryRun){Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow}
if(-not (Test-Path -LiteralPath $bk)){ if($DryRun){Write-Host "AVISO: backup aun no existe: $bk" -ForegroundColor Yellow}else{Fail "No existe el backup $bk"} }
if(-not $DryRun){
  if(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ Fail 'Excel esta abierto. Cierrelo.' }
  if(Get-NetTCPConnection -LocalPort 5555 -State Listen -ErrorAction SilentlyContinue){ Fail 'Servidor NEVEN Studio activo (puerto 5555).' }
}
foreach($f in $m.files){   # comprobar antes de tocar nada
  $rel=$f.destination.Substring($root.Length+1); $bp=Join-Path $bk $rel
  if($null -ne $f.destSha256Current -and -not $DryRun){
    if(-not (Test-Path -LiteralPath $bp)){ Fail "Falta copia: $bp" }
    if((Sha $bp) -ne $f.destSha256Current){ Fail "Copia corrupta: $bp" }
  }
}
foreach($f in $m.files){
  $rel=$f.destination.Substring($root.Length+1); $bp=Join-Path $bk $rel
  if($null -eq $f.destSha256Current){
    Write-Host "[delete] $($f.destination) (no existia antes)"
    if(-not $DryRun){ if(Test-Path -LiteralPath $f.destination){ Remove-Item -LiteralPath $f.destination -Force }; if(Test-Path -LiteralPath $f.destination){ Fail "No se pudo borrar $($f.destination)" } }
  } else {
    Write-Host "[restore] $bp -> $($f.destination)"
    if(-not $DryRun){
      [IO.File]::Copy($bp,$f.destination,$true)
      if((Sha $f.destination) -ne $f.destSha256Current){ Fail "Hash tras restaurar distinto: $($f.destination)" }
    }
  }
}
foreach($p in $m.cleanPycache){ Write-Host "[pycache] $p"; if(-not $DryRun -and (Test-Path -LiteralPath $p)){ Remove-Item -LiteralPath $p -Recurse -Force } }
if($DryRun){Write-Host 'DRY RUN completado.' -ForegroundColor Yellow}else{Write-Host 'Rollback completado y verificado por hash.' -ForegroundColor Green}