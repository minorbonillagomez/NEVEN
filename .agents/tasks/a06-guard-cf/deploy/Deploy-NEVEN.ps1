<#
 Deploy-NEVEN.ps1 - tarea A-06 (/guard:cf). Reemplaza C:\NEVEN\NEVEN64.xll por deploy\files\NEVEN64.xll
 (DllCharacteristics 0x4160, con Control Flow Guard). Requiere Excel CERRADO.
 Uso:
   .\Deploy-NEVEN.ps1 -DryRun                 # no escribe nada
   .\Deploy-NEVEN.ps1 -Aprobado               # despliega
   .\Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir C:\NEVEN_backup_...]
 Backup en C:\NEVEN_backup_<fecha> (fuera de git). No se copian otras rutas: el repo no versiona ningun XLL.
#>
param([switch]$Aprobado,[switch]$DryRun,[switch]$Rollback,[string]$BackupDir)
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$manifest=@(Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json)
function Get-Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function Get-DllChar($p){
  $fs=[System.IO.File]::OpenRead($p)
  try{
    $h=New-Object byte[] 4096; [void]$fs.Read($h,0,4096)
    $pe=[BitConverter]::ToInt32($h,0x3C)
    if($h[0] -ne 0x4D -or $h[1] -ne 0x5A -or $h[$pe] -ne 0x50 -or $h[$pe+1] -ne 0x45){ throw "No es un PE valido: $p" }
    return [BitConverter]::ToUInt16($h,$pe+24+70)
  } finally { $fs.Dispose() }
}
if(-not $DryRun){
  if(-not $Aprobado){ throw 'Falta -Aprobado. Use -DryRun para simular.' }
  if(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ throw 'EXCEL.EXE esta en ejecucion. Cierre Excel y reintente.' }
} elseif(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ Write-Warning 'EXCEL.EXE esta abierto: el despliegue real se negaria.' }
if($Rollback){
  if(-not $BackupDir){ $BackupDir=(Get-ChildItem 'C:\' -Directory -Filter 'NEVEN_backup_*' | Where-Object { Test-Path (Join-Path $_.FullName 'NEVEN64.xll') } | Sort-Object Name | Select-Object -Last 1).FullName }
  if(-not $BackupDir -or -not (Test-Path $BackupDir)){ throw 'No hay backup para restaurar.' }
  foreach($m in $manifest){
    $b=Join-Path $BackupDir $m.name
    if($DryRun){ Write-Host "[dry-run] restauraria $b -> $($m.dest)"; continue }
    if(-not (Test-Path $b)){ throw "Falta en backup: $b" }
    [System.IO.File]::Copy($b,$m.dest,$true)
    if((Get-Sha $m.dest) -ne (Get-Sha $b)){ throw "Rollback: hash distinto en $($m.dest)" }
    Write-Host "restaurado $($m.name)"
  }
  Write-Host "Rollback completo desde $BackupDir. Abra Excel."
  return
}
foreach($m in $manifest){
  $src=Join-Path $here ('files\'+$m.name)
  if(-not (Test-Path $src)){ throw "Falta origen $src" }
  if((Get-Sha $src) -ne $m.sha256_source){ throw "Hash de origen no coincide: $($m.name)" }
  $dc=Get-DllChar $src
  if(($dc -band 0x4000) -eq 0){ throw ("El origen no tiene GUARD_CF (DllCharacteristics=0x{0:X4})" -f $dc) }
}
if($DryRun){
  foreach($m in $manifest){
    $cur= if(Test-Path $m.dest){ Get-Sha $m.dest } else { '(no existe)' }
    $estado= if($cur -eq $m.sha256_source){'ya igual'} elseif($cur -eq $m.sha256_dest_before){'cambiaria'} else {'DESTINO CAMBIO desde el manifest'}
    $dcd= if(Test-Path $m.dest){ '0x{0:X4}' -f (Get-DllChar $m.dest) } else { '-' }
    Write-Host ("[dry-run] {0,-14} {1}  (DllCharacteristics destino {2} -> {3})" -f $m.name,$estado,$dcd,$m.dllcharacteristics_source)
  }
  Write-Host '[dry-run] backup en C:\NEVEN_backup_<yyyyMMdd-HHmmss>. No se escribio nada.'
  return
}
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
$bk="C:\NEVEN_backup_$stamp"; $i=1
while(Test-Path $bk){ $bk="C:\NEVEN_backup_${stamp}_$i"; $i++ }
New-Item -ItemType Directory -Path $bk | Out-Null
foreach($m in $manifest){ if(Test-Path $m.dest){ [System.IO.File]::Copy($m.dest,(Join-Path $bk $m.name),$false) } }
$lines=foreach($m in $manifest){ if(Test-Path $m.dest){ "{0}  {1}" -f (Get-Sha (Join-Path $bk $m.name)),$m.name } }
Set-Content -LiteralPath (Join-Path $bk 'SHA256SUMS.txt') -Value $lines
Write-Host "Backup: $bk"
foreach($m in $manifest){ [System.IO.File]::Copy((Join-Path $here ('files\'+$m.name)),$m.dest,$true); Write-Host "copiado $($m.name)" }
$fallos=@()
foreach($m in $manifest){
  if((Get-Sha $m.dest) -ne $m.sha256_source){ $fallos+=$m.name }
  elseif(((Get-DllChar $m.dest) -band 0x4000) -eq 0){ $fallos+="$($m.name) (sin GUARD_CF)" }
}
if($fallos){ throw "Postcheck fallo: $($fallos -join ', '). Rollback: .\Deploy-NEVEN.ps1 -Rollback -Aprobado -BackupDir $bk" }
Write-Host 'Postcheck OK (hash destino = origen, GUARD_CF presente).'
Write-Host "Abra Excel y compruebe que el complemento carga. Rollback: .\Deploy-NEVEN.ps1 -Rollback -Aprobado -BackupDir $bk"

