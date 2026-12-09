<#
 Deploy-NEVEN.ps1 - tarea jp-acp-07-12. Reemplaza C:\NEVEN\NEVEN64.xll por deploy\files\NEVEN64.xll
 (ConnectLanguages reintenta la conexion de un motor cuyo proceso hijo murio al arrancar, antes de registrar funciones).
 Requiere Excel CERRADO. El destino y los hashes salen de manifest.json (name, dest, sha256_source, sha256_dest_before).
 Uso:
   .\Deploy-NEVEN.ps1 -DryRun                 # no escribe nada
   .\Deploy-NEVEN.ps1 -Aprobado               # despliega
   .\Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir C:\NEVEN_backup_...]
 Backup en C:\NEVEN_backup_<fecha> con SHA256SUMS.txt (fuera de git). Copias con [System.IO.File]::Copy.
 Archivos .R/.jl/.json del manifest: se exige UTF-8 sin BOM (los .R ademas ASCII). Un XLL no puede perder GUARD_CF
 (A-06) si el que esta en C:\NEVEN ya lo tiene.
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
function Test-TextFile($p){
  $ext=[System.IO.Path]::GetExtension($p).ToLower()
  if($ext -notin '.r','.jl','.json'){ return }
  $b=[System.IO.File]::ReadAllBytes($p)
  if($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF){ throw "BOM UTF-8 en $p" }
  if($ext -eq '.r' -and ($b | Where-Object { $_ -gt 127 } | Select-Object -First 1)){ throw "$p no es ASCII (INV-NX-01)" }
}
if(-not $DryRun){
  if(-not $Aprobado){ throw 'Falta -Aprobado. Use -DryRun para simular.' }
}
$excel=Get-Process -Name EXCEL -ErrorAction SilentlyContinue
if($excel){
  if($DryRun){ Write-Warning 'EXCEL.EXE esta abierto: el despliegue real se negaria.' }
  else { throw 'EXCEL.EXE esta en ejecucion. Cierre Excel y reintente.' }
}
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
  if($DryRun){ Write-Host '[dry-run] No se escribio nada.'; return }
  Write-Host "Rollback completo desde $BackupDir. Abra Excel."
  return
}
foreach($m in $manifest){
  $src=Join-Path $here ('files\'+$m.name)
  if(-not (Test-Path $src)){ throw "Falta origen $src" }
  if((Get-Sha $src) -ne $m.sha256_source){ throw "Hash de origen no coincide: $($m.name)" }
  Test-TextFile $src
  if($m.name -like '*.xll'){
    [void](Get-DllChar $src)
    if((Test-Path $m.dest) -and ((Get-DllChar $m.dest) -band 0x4000) -and -not ((Get-DllChar $src) -band 0x4000)){
      throw ("El origen perderia GUARD_CF (DllCharacteristics=0x{0:X4})" -f (Get-DllChar $src))
    }
  }
}
if($DryRun){
  foreach($m in $manifest){
    $cur= if(Test-Path $m.dest){ Get-Sha $m.dest } else { '(no existe)' }
    $estado= if($cur -eq $m.sha256_source){'ya igual'} elseif($cur -eq $m.sha256_dest_before){'cambiaria'} else {'DESTINO CAMBIO desde el manifest'}
    Write-Host ("[dry-run] {0,-14} {1}  actual={2}  nuevo={3}" -f $m.name,$estado,$cur,$m.sha256_source)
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
foreach($m in $manifest){ if((Get-Sha $m.dest) -ne $m.sha256_source){ $fallos+=$m.name } }
if($fallos){ throw "Postcheck fallo: $($fallos -join ', '). Rollback: .\Deploy-NEVEN.ps1 -Rollback -Aprobado -BackupDir $bk" }
Write-Host 'Postcheck OK (hash destino = origen).'
Write-Host "Abra Excel y compruebe que J.ACP calcula y que el log tiene 'Registered function N: J.'. Rollback: .\Deploy-NEVEN.ps1 -Rollback -Aprobado -BackupDir $bk"
