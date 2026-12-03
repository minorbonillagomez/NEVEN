param([switch]$DryRun,[string]$Manifest="$PSScriptRoot\manifest.json",[string]$BackupDir='')
$ErrorActionPreference='Stop'
function Fail($m){ Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root=$m.prodRoot.TrimEnd('\')
if(-not $BackupDir){ $u="$PSScriptRoot\backup-used.txt"; if(Test-Path $u){ $BackupDir=(Get-Content $u -Raw).Trim() } else { $BackupDir=$m.backupDir } }
$bk=$BackupDir
if($DryRun){Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow}
if(-not (Test-Path -LiteralPath $bk)){ if($DryRun){Write-Host "AVISO: el respaldo aun no existe (lo crea el despliegue real): $bk" -ForegroundColor Yellow}else{Fail "No existe el respaldo $bk"} }
if(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ if($DryRun){Write-Host 'AVISO: Excel esta abierto (en real se negaria).' -ForegroundColor Yellow}else{Fail 'Excel esta abierto. Cierrelo.'} }
$items=@()
foreach($f in $m.files){ if($f.action -eq 'copy'){ $items+=[pscustomobject]@{dest=$f.destination;sha=$f.destSha256Current} } }
$items+=[pscustomobject]@{dest=$m.retire.path;sha=$m.retire.sha256Current}
foreach($i in $items){
  if(-not $i.dest.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase) -or $i.dest -ieq "$root\neven-config.json"){ Fail "Destino no permitido: $($i.dest)" }
  $bp=Join-Path $bk $i.dest.Substring($root.Length+1)
  if($null -ne $i.sha -and -not $DryRun){ if(-not (Test-Path -LiteralPath $bp)){ Fail "Falta copia: $bp" }; if((Sha $bp) -ne $i.sha){ Fail "Copia corrupta: $bp" } }
}
foreach($i in $items){
  $bp=Join-Path $bk $i.dest.Substring($root.Length+1)
  if($null -eq $i.sha){
    Write-Host "[delete] $($i.dest) (no existia antes)"
    if(-not $DryRun -and (Test-Path -LiteralPath $i.dest)){ Remove-Item -LiteralPath $i.dest -Force }
  } else {
    Write-Host "[restore] $bp -> $($i.dest)"
    if(-not $DryRun){ [IO.File]::Copy($bp,$i.dest,$true); if((Sha $i.dest) -ne $i.sha){ Fail "Hash tras restaurar distinto: $($i.dest)" } }
  }
}
foreach($p in $m.cleanPycache){ Write-Host "[pycache] $p"; if(-not $DryRun){ Get-ChildItem -Path $p -ErrorAction SilentlyContinue | Remove-Item -Force } }
if($DryRun){Write-Host 'DRY RUN completado.' -ForegroundColor Yellow}else{Write-Host 'Rollback completado y verificado por hash. Reinicie NEVEN Studio.' -ForegroundColor Green}
