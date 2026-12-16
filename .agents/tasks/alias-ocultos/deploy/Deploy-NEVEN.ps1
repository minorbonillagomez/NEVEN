param([switch]$DryRun, [switch]$Aprobado, [switch]$Rollback, [string]$Manifest = "$PSScriptRoot\manifest.json")
# Despliegue de alias-ocultos: alias viejos registrados con macro type 0 (fuera del Asistente de funciones), NEVEN64.xll nuevo, functions.jl, J4XCL-ML-Aprendizaje.jl, R4XCL-0-UT-Ayuda.R y el vendor del SKILL.
# NO se ha ejecutado en real.
# Uso: Deploy-NEVEN.ps1 -DryRun                 (no modifica nada)
#      Deploy-NEVEN.ps1 -Aprobado               (despliegue real, con Excel y los motores de Studio cerrados)
#      Deploy-NEVEN.ps1 -Rollback -DryRun       (lista lo que restauraria)
#      Deploy-NEVEN.ps1 -Rollback -Aprobado     (restaura desde el backup del manifiesto y borra los archivos que no existian)
# El script NUNCA detiene procesos: si Excel o un motor de Studio esta vivo, lo nombra y se niega (real) o avisa (-DryRun).
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
if (-not $DryRun -and -not $Aprobado) { Fail 'Indique -DryRun (no modifica nada) o -Aprobado (real, solo con la aprobacion del autor).' }
if (-not (Test-Path -LiteralPath $Manifest)) { Fail "No existe el manifiesto $Manifest (generarlo con New-Manifest.ps1)." }
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root = $m.prodRoot.TrimEnd('\'); $bk = $m.backupDir
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
# 1. Excel (bloqueante) y motores de Studio (se nombran; el orquestador debe pedir autorizacion para pararlos)
$excel = @(Get-Process -Name 'EXCEL' -ErrorAction SilentlyContinue)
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
    if ($p.CommandLine -match 'neven_http_server') { $studio += "servidor HTTP de Studio, python (PID $($p.ProcessId))" }
  }
} catch { Write-Host "AVISO: no se pudo inspeccionar el servidor HTTP de Studio: $($_.Exception.Message)" -ForegroundColor Yellow }
if ($studio.Count -gt 0) {
  $msg = 'Motores de Studio vivos: ' + ($studio -join '; ') + '. Este script no los detiene: el orquestador debe pedir autorizacion al autor para pararlos.'
  if ($DryRun) { Write-Host "AVISO: $msg (en real se negaria)." -ForegroundColor Yellow } else { Fail $msg }
}
# Guardas de destino (ambos modos)
foreach ($f in $m.files) {
  if (-not $f.destination.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) { Fail "Destino fuera de $root : $($f.destination)" }
  if ($f.destination -ieq "$root\neven-config.json") { Fail 'neven-config.json no se despliega.' }
  $okD = ($f.destination -ieq "$root\NEVEN64.xll") -or ($f.destination.StartsWith($root + '\functions\', [StringComparison]::OrdinalIgnoreCase) -and $f.destination.IndexOf('\', $root.Length + 11) -lt 0) -or $f.destination.StartsWith($root + '\skills\neven-crear-funcion\scripts\vendor\', [StringComparison]::OrdinalIgnoreCase)
  if (-not $okD) { Fail "Destino no permitido (solo NEVEN64.xll, functions\ y skills\neven-crear-funcion\scripts\vendor\): $($f.destination)" }
  if ($f.destination -match '\\\.\.(\\|$)') { Fail "Destino con '..': $($f.destination)" }
}
$pycaches = @("$root\functions\__pycache__", "$root\startup\__pycache__", "$root\TaskPane\__pycache__", "$root\skills\neven-crear-funcion\scripts\vendor\__pycache__", "$root\skills\neven-crear-funcion\scripts\__pycache__")
if ($Rollback) {
  # ---------- ROLLBACK ----------
  if (-not (Test-Path -LiteralPath $bk)) { if ($DryRun) { Write-Host "AVISO: el backup aun no existe (se crea en el despliegue real): $bk" -ForegroundColor Yellow } else { Fail "No existe el backup $bk" } }
  foreach ($f in $m.files) {
    $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
    if ($null -ne $f.destSha256Current -and -not $DryRun) {
      if (-not (Test-Path -LiteralPath $bp)) { Fail "Falta la copia: $bp" }
      if ((Sha $bp) -ne $f.destSha256Current) { Fail "Copia corrupta: $bp" }
    }
  }
  foreach ($f in $m.files) {
    $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
    if ($null -eq $f.destSha256Current) {
      Write-Host "[delete] $($f.destination) (no existia antes)"
      if (-not $DryRun) { if (Test-Path -LiteralPath $f.destination) { Remove-Item -LiteralPath $f.destination -Force }; if (Test-Path -LiteralPath $f.destination) { Fail "No se pudo borrar $($f.destination)" } }
    } else {
      Write-Host "[restore] $bp -> $($f.destination)"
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
# ---------- DESPLIEGUE ----------
# 2. Backup unico: la carpeta no puede existir
if (Test-Path -LiteralPath $bk) { if ($DryRun) { Write-Host "AVISO: el backup ya existe (en real se negaria): $bk" -ForegroundColor Yellow } else { Fail "La carpeta de backup ya existe: $bk" } }
# 3. Precondiciones: hashes de origen y de destino iguales a los del manifiesto
foreach ($f in $m.files) {
  if (-not (Test-Path -LiteralPath $f.source)) { Fail "Falta el origen $($f.source)" }
  if ((Sha $f.source) -ne $f.sourceSha256) { Fail "Hash de origen distinto al manifiesto: $($f.source)" }
  $ex = Test-Path -LiteralPath $f.destination
  if ($ex -and $null -eq $f.destSha256Current) { Fail "El destino existe pero el manifiesto dice que no: $($f.destination)" }
  if (-not $ex -and $null -ne $f.destSha256Current) { Fail "El destino no existe pero el manifiesto dice que si: $($f.destination)" }
  if ($ex -and (Sha $f.destination) -ne $f.destSha256Current) { Fail "El destino cambio desde el manifiesto (regenerar con New-Manifest.ps1): $($f.destination)" }
  if ($f.mode -eq 'R' -or $f.mode -eq 'J') {
    $b = [IO.File]::ReadAllBytes($f.source)
    if ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { Fail "El origen tiene BOM: $($f.source)" }
    $rt = $utf8NoBom.GetBytes([IO.File]::ReadAllText($f.source, $utf8NoBom))
    $sha = [Security.Cryptography.SHA256]::Create()
    if ([BitConverter]::ToString($sha.ComputeHash($rt)) -ne [BitConverter]::ToString($sha.ComputeHash($b))) { Fail "ReadAllText/WriteAllText no es identico byte a byte (use modo COPY): $($f.source)" }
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
# 5. Copia: .R y .jl por ReadAllText/WriteAllText UTF-8 sin BOM; el resto (json, py, xll, ficheros no idempotentes) con File.Copy
foreach ($f in $m.files) {
  Write-Host "[copy:$($f.mode)] $($f.source) -> $($f.destination)  hash previo $(if ($f.destSha256Current) { $f.destSha256Current.Substring(0, 12) } else { '(nuevo)' })  hash nuevo $($f.sourceSha256.Substring(0, 12))"
  if ($DryRun) { continue }
  try {
    if ($f.mode -eq 'R' -or $f.mode -eq 'J') {
      $c = [IO.File]::ReadAllText($f.source, $utf8NoBom)
      [IO.File]::WriteAllText($f.destination, $c, $utf8NoBom)
    } else {
      [IO.File]::Copy($f.source, $f.destination, $true)
    }
  } catch { Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute -Rollback -Aprobado." }
  if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute -Rollback -Aprobado." }
}
# 6. Limpiar __pycache__
foreach ($pc in $pycaches) { Write-Host "[limpiar] $pc"; if (-not $DryRun -and (Test-Path -LiteralPath $pc)) { Remove-Item -LiteralPath $pc -Recurse -Force } }
if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow }
else { Write-Host 'Despliegue verificado por hash. Abra Excel y haga la prueba manual 5.3 del informe (alias R.MR_Lineal fuera del Asistente, J.Clasificacion calcula). Para deshacer: Deploy-NEVEN.ps1 -Rollback -Aprobado.' -ForegroundColor Green }
