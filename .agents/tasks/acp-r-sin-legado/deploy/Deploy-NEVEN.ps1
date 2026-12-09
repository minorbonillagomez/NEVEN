<#
 Deploy-NEVEN.ps1 - tarea acp-r-sin-legado. Reemplaza C:\NEVEN\functions\R4XCL-AD-ACP.R (R.ACP sin la forma antigua).
 Requiere Excel CERRADO. Tras desplegar: reiniciar Studio si estaba abierto y abrir Excel.
 Uso:
   .\Deploy-NEVEN.ps1 -DryRun
   .\Deploy-NEVEN.ps1 -Aprobado
   .\Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir C:\NEVEN_backup_...]
 Backup en C:\NEVEN_backup_<fecha> con SHA256SUMS.txt. El destino actual debe coincidir con el fuente previo del repo (manifest.sha256_dest_before);
 si difiere el despliegue se detiene (use -Forzar solo tras revisar la diferencia).
#>
param([switch]$Aprobado,[switch]$DryRun,[switch]$Rollback,[switch]$Forzar,[string]$BackupDir)
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$mf=Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json
$manifest=@($mf.files)
function Get-Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function Test-RSource($p){
  $b=[System.IO.File]::ReadAllBytes($p)
  if($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF){ throw "BOM UTF-8 en $p (INV-NX-01)" }
  $t=[System.Text.Encoding]::UTF8.GetString($b)
  if(($t.ToCharArray() | Where-Object { $_ -eq '{' }).Count -ne ($t.ToCharArray() | Where-Object { $_ -eq '}' }).Count){ throw "Llaves desbalanceadas en $p (INV-NX-02)" }
}
if(-not $DryRun){
  if(-not $Aprobado){ throw 'Falta -Aprobado. Use -DryRun para simular.' }
  if(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ throw 'EXCEL.EXE esta en ejecucion. Cierre Excel y reintente.' }
} elseif(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ Write-Warning 'EXCEL.EXE esta abierto: el despliegue real se negaria.' }
if($Rollback){
  if(-not $BackupDir){ $BackupDir=(Get-ChildItem 'C:\' -Directory -Filter 'NEVEN_backup_*' | Where-Object { Test-Path (Join-Path $_.FullName 'R4XCL-AD-ACP.R') } | Sort-Object Name | Select-Object -Last 1).FullName }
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
  Test-RSource $src
}
foreach($m in $manifest){
  $cur= if(Test-Path $m.dest){ Get-Sha $m.dest } else { '(no existe)' }
  $estado= if($cur -eq $m.sha256_source){'ya igual'} elseif($cur -eq $m.sha256_dest_before){'cambiaria'} else {'DESTINO DISTINTO del fuente previo del repo'}
  if($DryRun){ Write-Host ("[dry-run] {0}: {1} -> {2}" -f $m.name,$estado,$m.dest) }
  elseif($estado -like 'DESTINO*' -and -not $Forzar){ throw "$($m.dest) difiere del fuente previo del repo (sha $cur). Revise o use -Forzar." }
}
if($DryRun){ Write-Host '[dry-run] backup en C:\NEVEN_backup_<yyyyMMdd-HHmmss>. No se escribio nada.'; return }
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
$bk="C:\NEVEN_backup_$stamp"; $i=1
while(Test-Path $bk){ $bk="C:\NEVEN_backup_${stamp}_$i"; $i++ }
New-Item -ItemType Directory -Path $bk | Out-Null
foreach($m in $manifest){ if(Test-Path $m.dest){ [System.IO.File]::Copy($m.dest,(Join-Path $bk $m.name),$false) } }
$lines=foreach($m in $manifest){ if(Test-Path $m.dest){ "{0}  {1}" -f (Get-Sha (Join-Path $bk $m.name)),$m.name } }
[System.IO.File]::WriteAllLines((Join-Path $bk 'SHA256SUMS.txt'),[string[]]$lines)
Write-Host "Backup: $bk"
foreach($m in $manifest){ [System.IO.File]::Copy((Join-Path $here ('files\'+$m.name)),$m.dest,$true); Write-Host "copiado $($m.name)" }
$fallos=@(); foreach($m in $manifest){ if((Get-Sha $m.dest) -ne $m.sha256_source){ $fallos+=$m.name } }
if($fallos){ throw "Postcheck fallo: $($fallos -join ', '). Rollback: .\Deploy-NEVEN.ps1 -Rollback -Aprobado -BackupDir $bk" }
Write-Host 'Postcheck OK (hash destino = origen).'
Write-Host "Rollback: .\Deploy-NEVEN.ps1 -Rollback -Aprobado -BackupDir $bk"