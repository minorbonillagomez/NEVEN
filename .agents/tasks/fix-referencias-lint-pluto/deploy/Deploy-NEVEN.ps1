param([switch]$DryRun, [switch]$Aprobado, [switch]$Rollback, [string]$Manifest = "$PSScriptRoot\manifest.json")
# Despliegue fix-referencias-lint-pluto: NEVEN64.xll (mensaje de Pluto ausente en el boton de la cinta), functions\R4XCL-0-UT-Ayuda.R (R.Referencias),
# functions\R4XCL-0-NevenX.R y functions\aliases.json (alias UT_Referencias) y las copias vendor del SKILL neven-crear-funcion (lint CF-10).
# Studio: reiniciar tras desplegar (el servidor lee aliases.json al arrancar).
# NO se ha ejecutado en real contra C:\NEVEN.
# Uso: Deploy-NEVEN.ps1 -DryRun                 (no modifica nada)
#      Deploy-NEVEN.ps1 -Aprobado               (real, con Excel cerrado)
#      Deploy-NEVEN.ps1 -Rollback -DryRun       (lista lo que restauraria)
#      Deploy-NEVEN.ps1 -Rollback -Aprobado     (restaura desde el backup del manifiesto)
# Nunca detiene procesos. EXCEL.EXE vivo: se niega (real) o avisa (-DryRun). Studio vivo: solo avisa; si el XLL esta en uso, se niega antes de hacer backup o copiar.
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
function InUse($p) {
  if (-not (Test-Path -LiteralPath $p)) { return $false }
  try { $s = [IO.File]::Open($p, 'Open', 'ReadWrite', 'None'); $s.Close(); return $false } catch { return $true }
}
function PeInfo($p) {
  $b = [IO.File]::ReadAllBytes($p)
  $pe = [BitConverter]::ToInt32($b, 0x3C)
  if ([BitConverter]::ToUInt32($b, $pe) -ne 0x00004550) { throw "No es PE: $p" }
  $nsec = [BitConverter]::ToUInt16($b, $pe + 6); $optSize = [BitConverter]::ToUInt16($b, $pe + 20)
  $opt = $pe + 24
  if ([BitConverter]::ToUInt16($b, $opt) -ne 0x20B) { throw "No es PE32+: $p" }
  $dllc = [BitConverter]::ToUInt16($b, $pe + 94)
  $expRva = [BitConverter]::ToUInt32($b, $opt + 112)
  $names = -1
  if ($expRva -ne 0) {
    $sec = $opt + $optSize
    for ($i = 0; $i -lt $nsec; $i++) {
      $s = $sec + 40 * $i; $va = [BitConverter]::ToUInt32($b, $s + 12); $vs = [BitConverter]::ToUInt32($b, $s + 8); $raw = [BitConverter]::ToUInt32($b, $s + 20)
      if ($expRva -ge $va -and $expRva -lt $va + [Math]::Max($vs, [BitConverter]::ToUInt32($b, $s + 16))) { $names = [BitConverter]::ToUInt32($b, $raw + ($expRva - $va) + 24); break }
    }
  }
  [pscustomobject]@{ DllCharacteristics = $dllc; Exports = $names }
}if (-not $DryRun -and -not $Aprobado) { Fail 'Indique -DryRun (no modifica nada) o -Aprobado (real, solo con la aprobacion del autor).' }
if (-not (Test-Path -LiteralPath $Manifest)) { Fail "No existe el manifiesto $Manifest (generarlo con New-Manifest.ps1)." }
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root = $m.prodRoot.TrimEnd('\'); $bk = $m.backupDir
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
# 1. Excel bloquea; Studio solo se avisa
$excel = @(Get-Process -Name 'EXCEL' -ErrorAction SilentlyContinue)
if ($env:NEVEN_DEPLOY_SIMULAR_EXCEL -eq '1') { $excel = @([pscustomobject]@{ Id = 'simulado' }) }
if ($excel.Count -gt 0) {
  $msg = 'EXCEL.EXE esta en ejecucion (PID ' + (($excel | ForEach-Object { $_.Id }) -join ', ') + '). Cierrelo.'
  if ($DryRun) { Write-Host "AVISO: $msg (en real se negaria)." -ForegroundColor Yellow } else { Fail $msg }
}
$studio = @()
foreach ($pn in 'ControlR', 'ControlJulia', 'ControlPython') {
  foreach ($p in @(Get-Process -Name $pn -ErrorAction SilentlyContinue)) { $studio += "$pn (PID $($p.Id))" }
}
try {
  foreach ($p in @(Get-CimInstance Win32_Process -Filter "Name like 'python%'" -ErrorAction Stop)) {
    if ($p.CommandLine -match 'neven_http_server|start_studio') { $studio += "Studio, python (PID $($p.ProcessId))" }
  }
} catch { Write-Host "AVISO: no se pudo inspeccionar Studio: $($_.Exception.Message)" -ForegroundColor Yellow }
if ($studio.Count -gt 0) {
  Write-Host ('AVISO: Studio o motores vivos: ' + ($studio -join '; ') + '. Este script no los detiene. Reinicie Studio despues del despliegue real para que lea aliases.json; si un archivo a reemplazar esta en uso, el despliegue se niega.') -ForegroundColor Yellow
}
# Guardas de destino (todos los modos)
$dups = @($m.files | Group-Object { $_.destination.ToLowerInvariant() } | Where-Object Count -gt 1)
if ($dups.Count -gt 0) { Fail "Destinos duplicados en el manifiesto: $($dups.Name -join ', ')" }
foreach ($f in $m.files) {
  if (-not $f.destination.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) { Fail "Destino fuera de $root : $($f.destination)" }
  if ($f.destination -match '\\\.\.(\\|$)') { Fail "Destino con '..': $($f.destination)" }
  if ($f.destination -ieq "$root\neven-config.json") { Fail 'neven-config.json no se despliega.' }
  $okD = ($f.destination -ieq "$root\NEVEN64.xll") -or ($f.destination -ieq "$root\functions\R4XCL-0-UT-Ayuda.R") -or ($f.destination -ieq "$root\functions\R4XCL-0-NevenX.R") -or ($f.destination -ieq "$root\functions\aliases.json") -or $f.destination.StartsWith($root + '\skills\neven-crear-funcion\scripts\vendor\', [StringComparison]::OrdinalIgnoreCase)
  if (-not $okD) { Fail "Destino no permitido (solo NEVEN64.xll, functions\R4XCL-0-UT-Ayuda.R, functions\R4XCL-0-NevenX.R, functions\aliases.json y skills\neven-crear-funcion\scripts\vendor\): $($f.destination)" }
}
$pycaches = @("$root\skills\neven-crear-funcion\scripts\__pycache__", "$root\skills\neven-crear-funcion\scripts\vendor\__pycache__")
if ($Rollback) {
  if (-not (Test-Path -LiteralPath $bk)) { if ($DryRun) { Write-Host "AVISO: el backup aun no existe (se crea en el despliegue real): $bk" -ForegroundColor Yellow } else { Fail "No existe el backup $bk" } }
  foreach ($f in $m.files) {
    $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
    if ($null -ne $f.destSha256Current -and -not $DryRun) {
      if (-not (Test-Path -LiteralPath $bp)) { Fail "Falta la copia: $bp" }
      if ((Sha $bp) -ne $f.destSha256Current) { Fail "Copia corrupta: $bp" }
    }
    if (-not $DryRun -and (InUse $f.destination)) { Fail "Archivo en uso, no se puede restaurar: $($f.destination). Cierre Excel/Studio y repita." }
  }
  foreach ($f in $m.files) {
    $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
    if ($null -eq $f.destSha256Current) {
      Write-Host "[delete] $($f.destination) (no existia antes)"
      if (-not $DryRun -and (Test-Path -LiteralPath $f.destination)) { Remove-Item -LiteralPath $f.destination -Force }
    } else {
      Write-Host "[restore] $bp -> $($f.destination)  hash $($f.destSha256Current.Substring(0,12))"
      if (-not $DryRun) {
        [IO.File]::Copy($bp, $f.destination, $true)
        if ((Sha $f.destination) -ne $f.destSha256Current) { Fail "Hash tras restaurar distinto: $($f.destination)" }
      }
    }
  }
  foreach ($pc in $pycaches) { Write-Host "[limpiar] $pc"; if (-not $DryRun -and (Test-Path -LiteralPath $pc)) { Remove-Item -LiteralPath $pc -Recurse -Force } }
  if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow } else { Write-Host 'Rollback verificado por hash. Reinicie Excel.' -ForegroundColor Green }
  exit 0
}
# 2. Backup unico
if (Test-Path -LiteralPath $bk) { if ($DryRun) { Write-Host "AVISO: el backup ya existe (en real se negaria): $bk" -ForegroundColor Yellow } else { Fail "La carpeta de backup ya existe: $bk" } }
# 3. Precondiciones: hashes de origen y destino iguales al manifiesto; destinos no bloqueados
foreach ($f in $m.files) {
  if (-not (Test-Path -LiteralPath $f.source)) { Fail "Falta el origen $($f.source)" }
  if ((Sha $f.source) -ne $f.sourceSha256) { Fail "Hash de origen distinto al manifiesto: $($f.source)" }
  if ($f.name -ieq 'NEVEN64.xll') {
    $pi = PeInfo $f.source
    if ($pi.DllCharacteristics -ne 0x4160) { Fail ('XLL: DllCharacteristics en PE+94 = 0x{0:X4}, se esperaba 0x4160.' -f $pi.DllCharacteristics) }
    if ($pi.Exports -ne [int]$m.expectedExports) { Fail "XLL: $($pi.Exports) exports, se esperaban $($m.expectedExports)." }
    Write-Host ('[pe] {0}: DllCharacteristics 0x{1:X4}, {2} exports: OK' -f $f.name, $pi.DllCharacteristics, $pi.Exports)
  }  $ex = Test-Path -LiteralPath $f.destination
  if ($ex -and $null -eq $f.destSha256Current) { Fail "El destino existe pero el manifiesto dice que no: $($f.destination)" }
  if (-not $ex -and $null -ne $f.destSha256Current) { Fail "El destino no existe pero el manifiesto dice que si: $($f.destination)" }
  if ($ex -and (Sha $f.destination) -ne $f.destSha256Current) { Fail "El destino cambio desde el manifiesto (otro despliegue? regenerar con New-Manifest.ps1): $($f.destination)" }
  if (InUse $f.destination) {
    $msg = "Archivo en uso: $($f.destination) (Excel o Studio lo tiene abierto)."
    if ($DryRun) { Write-Host "AVISO: $msg (en real se negaria)." -ForegroundColor Yellow } else { Fail "$msg No se ha copiado nada." }
  }
}
# 4. Backup verificado por hash
foreach ($f in $m.files) {
  $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
  if ($null -eq $f.destSha256Current) { Write-Host "[backup] (nuevo, sin copia) $rel"; continue }
  Write-Host "[backup] $($f.destination) -> $bp"
  if ($DryRun) { continue }
  [IO.Directory]::CreateDirectory((Split-Path $bp -Parent)) | Out-Null
  [IO.File]::Copy($f.destination, $bp, $false)
  if ((Sha $bp) -ne $f.destSha256Current) { Fail "Backup infiel: $bp. No se ha copiado nada a produccion." }
}
if (-not $DryRun) { Write-Host "Backup verificado en $bk" -ForegroundColor Green }
# 5. Copia byte a byte con [System.IO.File]::Copy
foreach ($f in $m.files) {
  Write-Host "[copy] $($f.source) -> $($f.destination)  hash previo $(if ($f.destSha256Current) { $f.destSha256Current.Substring(0, 12) } else { '(nuevo)' })  hash nuevo $($f.sourceSha256.Substring(0, 12))"
  if ($DryRun) { continue }
  try { [IO.File]::Copy($f.source, $f.destination, $true) } catch { Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute -Rollback -Aprobado." }
  if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute -Rollback -Aprobado." }
}
# 6. Limpiar __pycache__
foreach ($pc in $pycaches) { Write-Host "[limpiar] $pc"; if (-not $DryRun -and (Test-Path -LiteralPath $pc)) { Remove-Item -LiteralPath $pc -Recurse -Force } }
if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow }
else { Write-Host 'Despliegue verificado por hash. Abra Excel y haga las pruebas manuales (informe.md, seccion 6). Para deshacer: Deploy-NEVEN.ps1 -Rollback -Aprobado.' -ForegroundColor Green }
