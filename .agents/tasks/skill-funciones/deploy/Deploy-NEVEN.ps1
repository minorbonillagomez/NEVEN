param([switch]$DryRun, [switch]$Aprobado, [switch]$Rollback, [string]$Manifest = "$PSScriptRoot\manifest.json")
# Despliegue de skill-funciones: el SKILL neven-crear-funcion y las dos funciones del piloto (J.TrayectoriaEDO y R.RegresionBoxCoxMV).
# Solo archivos NUEVOS: (1) C:\NEVEN\functions (usr_* y UC_*.json de las dos funciones) y (2) C:\NEVEN\skills\neven-crear-funcion\.
# Nunca sobrescribe: si un destino ya existe, se niega. Copia con [System.IO.File]::Copy(origen, destino, $false).
# No toca startup.r, neven-config.json, aliases.json, binarios ni ningun archivo existente.
# NO se ha ejecutado en real.
# Uso: Deploy-NEVEN.ps1 -DryRun                 (no modifica nada)
#      Deploy-NEVEN.ps1 -Aprobado               (despliegue real, con Excel y los motores de Studio cerrados)
#      Deploy-NEVEN.ps1 -Rollback -DryRun       (lista lo que quitaria)
#      Deploy-NEVEN.ps1 -Rollback -Aprobado     (quita solo lo desplegado, si sigue identico al manifiesto)
# El script NUNCA detiene procesos: si Excel o un motor de Studio esta vivo, lo nombra y se niega (real) o avisa (-DryRun).
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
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
# Guardas de destino (ambos modos): solo functions\ y skills\neven-crear-funcion\, solo copia, nunca un destino existente segun el manifiesto
foreach ($f in $m.files) {
  $okF = $f.destination.StartsWith($root + '\functions\', [StringComparison]::OrdinalIgnoreCase) -and $f.destination.IndexOf('\', $root.Length + 11) -lt 0
  $okS = $f.destination.StartsWith($root + '\skills\neven-crear-funcion\', [StringComparison]::OrdinalIgnoreCase)
  if (-not ($okF -or $okS)) { Fail "Destino fuera de $root\functions y $root\skills\neven-crear-funcion : $($f.destination)" }
  if ($f.destination -match '\\\.\.(\\|$)') { Fail "Destino con '..': $($f.destination)" }
  if ($f.action -ne 'copy') { Fail "Accion desconocida '$($f.action)': $($f.destination)" }
  if ($null -ne $f.destSha256Current) { Fail "El manifiesto marca un destino existente (este paquete no sobrescribe): $($f.destination). Regenerar con New-Manifest.ps1." }
}
$skillDir = "$root\skills\neven-crear-funcion"
if ($Rollback) {
  # ---------- ROLLBACK ----------
  # Quita solo los archivos del manifiesto cuyo hash sigue siendo el desplegado; si alguno cambio, se niega (no borra trabajo del usuario).
  if (-not (Test-Path -LiteralPath $bk)) { if ($DryRun) { Write-Host "AVISO: el backup aun no existe (se crea en el despliegue real): $bk" -ForegroundColor Yellow } else { Fail "No existe el backup $bk" } }
  elseif (-not (Test-Path -LiteralPath "$bk\manifest.json")) { Fail "El backup no tiene manifest.json: $bk" }
  elseif ((Sha "$bk\manifest.json") -ne (Sha $Manifest)) { Fail "El manifest.json del backup no coincide con el manifiesto indicado: $bk" }
  foreach ($f in $m.files) {
    if (-not (Test-Path -LiteralPath $f.destination)) { Write-Host "[ausente] $($f.destination)"; continue }
    if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "El archivo cambio despues del despliegue; no se borra: $($f.destination)" }
    Write-Host "[delete] $($f.destination)"
    if (-not $DryRun) { Remove-Item -LiteralPath $f.destination -Force; if (Test-Path -LiteralPath $f.destination) { Fail "No se pudo borrar $($f.destination)" } }
  }
  # Carpetas del SKILL que quedan vacias (solo si no hay nada mas dentro)
  if (-not $DryRun -and (Test-Path -LiteralPath $skillDir)) {
    Get-ChildItem -LiteralPath $skillDir -Recurse -Directory | Sort-Object { $_.FullName.Length } -Descending | ForEach-Object {
      if (@(Get-ChildItem -LiteralPath $_.FullName -Force).Count -eq 0) { Remove-Item -LiteralPath $_.FullName -Force } }
    if (@(Get-ChildItem -LiteralPath $skillDir -Force).Count -eq 0) { Remove-Item -LiteralPath $skillDir -Force }
  } else { Write-Host "[limpiar] carpetas vacias de $skillDir" }
  if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow } else { Write-Host 'Rollback verificado. Reinicie Excel.' -ForegroundColor Green }
  exit 0
}
# ---------- DESPLIEGUE ----------
# 2. Backup unico: la carpeta no puede existir
if (Test-Path -LiteralPath $bk) { if ($DryRun) { Write-Host "AVISO: el backup ya existe (en real se negaria): $bk" -ForegroundColor Yellow } else { Fail "La carpeta de backup ya existe: $bk" } }
# 3. Precondiciones: origen con el hash del manifiesto, destino inexistente; .r/.jl/.py en UTF-8 valido y sin BOM
foreach ($f in $m.files) {
  if (-not (Test-Path -LiteralPath $f.source)) { Fail "Falta el origen $($f.source)" }
  if ((Sha $f.source) -ne $f.sourceSha256) { Fail "Hash de origen distinto al manifiesto: $($f.source)" }
  if (Test-Path -LiteralPath $f.destination) { Fail "El destino ya existe; este paquete no sobrescribe: $($f.destination)" }
  if ($f.destination.StartsWith($root + '\functions\', [StringComparison]::OrdinalIgnoreCase) -and $f.destination -imatch '\.(r|jl|py)$') {   # INV-NX-01: sin BOM solo para el codigo de functions\
    $b = [IO.File]::ReadAllBytes($f.source)
    if ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { Fail "El origen tiene BOM: $($f.source)" }
    try { [void]((New-Object System.Text.UTF8Encoding($false, $true)).GetString($b)) } catch { Fail "El origen no es UTF-8 valido: $($f.source)" }
  }
}
if (-not (Test-Path -LiteralPath "$root\functions")) { Fail "No existe $root\functions" }
# 4. Backup: no hay archivos existentes que respaldar (todo es nuevo). Se guarda el manifiesto con su sha256 y la lista previa de functions\ y skills\
Write-Host "[backup] manifiesto y lista previa de functions\ y skills\ -> $bk"
if (-not $DryRun) {
  [IO.Directory]::CreateDirectory($bk) | Out-Null
  [IO.File]::Copy($Manifest, "$bk\manifest.json", $false)
  $mh = Sha "$bk\manifest.json"
  [IO.File]::WriteAllText("$bk\manifest.sha256", "$mh  manifest.json`r`n", (New-Object System.Text.UTF8Encoding($false)))
  $prev = @(Get-ChildItem -LiteralPath "$root\functions" -File | ForEach-Object { '{0}  {1}' -f (Sha $_.FullName), $_.Name })
  [IO.File]::WriteAllLines("$bk\functions_antes.txt", $prev, (New-Object System.Text.UTF8Encoding($false)))
  if ((Sha "$bk\manifest.json") -ne (Sha $Manifest)) { Fail "Backup infiel: $bk\manifest.json. No se ha copiado nada a produccion." }
  Write-Host "Backup verificado en $bk" -ForegroundColor Green
}
# 5. Copia byte a byte con [System.IO.File]::Copy (sin sobrescribir) y verificacion por hash
foreach ($f in $m.files) {
  Write-Host "[copy] $($f.source) -> $($f.destination)"
  if ($DryRun) { continue }
  try {
    [IO.Directory]::CreateDirectory((Split-Path $f.destination -Parent)) | Out-Null
    [IO.File]::Copy($f.source, $f.destination, $false)
  } catch { Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute -Rollback -Aprobado." }
  if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute -Rollback -Aprobado." }
}
if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow }
else { Write-Host 'Despliegue verificado por hash. Abra Excel y compruebe con el boton fx: =J.TrayectoriaEDO(,,,,,0) y =R.RegresionBoxCoxMV(,,,,,0). Para deshacer: Deploy-NEVEN.ps1 -Rollback -Aprobado.' -ForegroundColor Green }