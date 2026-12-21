param(
  [switch]$DryRun, [switch]$Aprobado, [switch]$Rollback, [switch]$ConfirmoStudio,
  [string]$Manifest = "$PSScriptRoot\manifest.json", [string]$BackupDir = ''
)
# Despliegue de fix-wizard-paso5: paso 5.5 del creador de funciones (creador_funciones.py, creador-funciones.js, taskpane.html, prompt).
# Este paquete SI reemplaza archivos existentes de C:\NEVEN, solo en 3 carpetas: startup\, taskpane\ y prompts\. Cada archivo reemplazado se respalda antes en C:\NEVEN_backup_<fecha>\.
# Copia con [System.IO.File]::Copy; $true solo para destinos 'replace' ya registrados en el manifiesto, $false para 'copy'.
# No toca neven-config.json, aliases.json, startup.r, binarios, sidecars ni functions\.
# NO se ha ejecutado en real.
# Uso: Deploy-NEVEN.ps1 -DryRun                              (no modifica nada)
#      Deploy-NEVEN.ps1 -Aprobado [-ConfirmoStudio]          (real, con Excel cerrado; Studio vivo exige -ConfirmoStudio)
#      Deploy-NEVEN.ps1 -Rollback -DryRun                    (lista lo que restauraria)
#      Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir ...] (restaura desde el backup; por defecto el ultimo)
# El script NUNCA detiene procesos. Si Excel esta abierto, se niega. Si Studio esta vivo, lo nombra y, en modo real, se niega
# salvo -ConfirmoStudio (el orquestador confirma que tiene autorizacion del autor para reiniciar Studio despues de copiar).
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
if (-not $DryRun -and -not $Aprobado) { Fail 'Indique -DryRun (no modifica nada) o -Aprobado (real, solo con la aprobacion del autor).' }
if (-not (Test-Path -LiteralPath $Manifest)) { Fail "No existe el manifiesto $Manifest (generarlo con New-Manifest.ps1)." }
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root = $m.prodRoot.TrimEnd('\')
$lastFile = "$PSScriptRoot\last-backup.txt"
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
# 1. Excel (bloqueante)
$excel = @(Get-Process -Name 'EXCEL' -ErrorAction SilentlyContinue)
if ($excel.Count -gt 0) {
  $msg = 'EXCEL.EXE esta en ejecucion (PID ' + (($excel | ForEach-Object { $_.Id }) -join ', ') + '). Cierrelo.'
  if ($DryRun) { Write-Host "AVISO: $msg (en real se negaria)." -ForegroundColor Yellow } else { Fail $msg }
}
# 2. Studio vivo: se nombra, NO se detiene
$studio = @()
foreach ($pn in 'ControlR', 'ControlJulia', 'ControlPython') {
  foreach ($p in @(Get-Process -Name $pn -ErrorAction SilentlyContinue)) { $studio += "$pn (PID $($p.Id))" }
}
try {
  foreach ($p in @(Get-CimInstance Win32_Process -Filter "Name like 'python%'" -ErrorAction Stop)) {
    if ($p.CommandLine -match 'neven_http_server|start_studio') { $studio += "servidor de Studio, python (PID $($p.ProcessId))" }
  }
} catch { Write-Host "AVISO: no se pudo inspeccionar el servidor de Studio: $($_.Exception.Message)" -ForegroundColor Yellow }
if ($studio.Count -gt 0) {
  $msg = 'Studio/motores vivos: ' + ($studio -join '; ') + '. Este script NO los detiene. Los .py nuevos solo se cargan al reiniciar Studio (lo hace el orquestador con autorizacion del autor).'
  if ($DryRun -or $ConfirmoStudio) { Write-Host "AVISO: $msg" -ForegroundColor Yellow }
  else { Fail ($msg + ' Para copiar igualmente, pase -ConfirmoStudio.') }
}
# 3. Guardas de destino (ambos modos)
$carpetasOk = @("$root\startup\", "$root\taskpane\", "$root\prompts\")
foreach ($f in $m.files) {
  if ($f.destination.IndexOf('\\', 3) -ge 0 -or $f.destination.Contains('/')) { Fail "Destino no normalizado: $($f.destination)" }
  if ($f.destination -match '\\\.\.(\\|$)') { Fail "Destino con '..': $($f.destination)" }
  $ok = $false; foreach ($c in $carpetasOk) { if ($f.destination.StartsWith($c, [StringComparison]::OrdinalIgnoreCase)) { $ok = $true } }
  if (-not $ok) { Fail "Destino fuera de las carpetas permitidas ($($carpetasOk -join ', ')): $($f.destination)" }
  if ($f.action -ne 'replace' -and $f.action -ne 'copy') { Fail "Accion desconocida '$($f.action)': $($f.destination)" }
  if (($f.action -eq 'replace') -ne ($null -ne $f.destSha256Current)) { Fail "Accion y hash previo incoherentes en el manifiesto: $($f.destination). Regenerar con New-Manifest.ps1." }
  if ($f.destination -match '(?i)(neven-config\.json|aliases\.json|startup\.r|\.dll|\.exe|\.xll)$') { Fail "Archivo no desplegable: $($f.destination)" }
}
$cambiosProd = @()
if ($Rollback) {
  # ---------- ROLLBACK ----------
  # Restaura cada archivo reemplazado desde el backup si su hash actual es el desplegado; borra los nuevos si siguen identicos.
  # Si algo cambio despues del despliegue, se niega sin tocar nada.
  $bk = $BackupDir
  if (-not $bk -and (Test-Path -LiteralPath $lastFile)) { $bk = (Get-Content -LiteralPath $lastFile -Raw).Trim() }
  if (-not $bk -or -not (Test-Path -LiteralPath $bk)) {
    if ($DryRun) { Write-Host "AVISO: no hay backup todavia (se crea en el despliegue real): $bk" -ForegroundColor Yellow; $bk = $null } else { Fail "No existe el backup '$bk'. Indique -BackupDir." }
  }
  if ($bk) {
    if (-not (Test-Path -LiteralPath "$bk\manifest.json")) { Fail "El backup no tiene manifest.json: $bk" }
    if ((Sha "$bk\manifest.json") -ne (Sha $Manifest)) { Fail "El manifest.json del backup no coincide con el manifiesto indicado: $bk" }
  }
  if ($DryRun -and -not $bk) {
    # Aun no se ha desplegado: se muestra lo que haria el rollback despues de un despliegue
    foreach ($f in $m.files) { if ($f.action -eq 'replace') { Write-Host "[restore] <backup>\$($f.relative) -> $($f.destination)" } else { Write-Host "[delete] $($f.destination)" } }
    Write-Host "[pycache] se limpia $root\startup\__pycache__"
    Write-Host 'DRY RUN completado: sin errores (nada desplegado todavia; en real se negaria sin backup).' -ForegroundColor Yellow
    exit 0
  }
  foreach ($f in $m.files) {
    if (-not (Test-Path -LiteralPath $f.destination)) {
      if ($f.action -eq 'copy') { Write-Host "[ausente] $($f.destination)"; continue }
      Fail "Falta un archivo que se habia reemplazado: $($f.destination)"
    }
    if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "El archivo cambio despues del despliegue; no se toca: $($f.destination)" }
    $cambiosProd += $f
  }
  foreach ($f in $cambiosProd) {
    if ($f.action -eq 'replace') {
      $bf = if ($bk) { Join-Path $bk $f.relative } else { '<backup>\' + $f.relative }
      Write-Host "[restore] $bf -> $($f.destination)"
      if (-not $DryRun) {
        if (-not (Test-Path -LiteralPath $bf)) { Fail "Falta en el backup: $bf" }
        if ((Sha $bf) -ne $f.destSha256Current) { Fail "El backup de $($f.destination) no coincide con el hash previo del manifiesto." }
        [IO.File]::Copy($bf, $f.destination, $true)
        if ((Sha $f.destination) -ne $f.destSha256Current) { Fail "Hash tras restaurar distinto: $($f.destination)" }
      }
    } else {
      Write-Host "[delete] $($f.destination)"
      if (-not $DryRun) { Remove-Item -LiteralPath $f.destination -Force; if (Test-Path -LiteralPath $f.destination) { Fail "No se pudo borrar $($f.destination)" } }
    }
  }
  Write-Host "[pycache] se limpia $root\startup\__pycache__"
  if (-not $DryRun -and (Test-Path -LiteralPath "$root\startup\__pycache__")) { Remove-Item -LiteralPath "$root\startup\__pycache__" -Recurse -Force }
  if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow } else { Write-Host 'Rollback verificado. Reinicie Studio y Excel.' -ForegroundColor Green }
  exit 0
}
# ---------- DESPLIEGUE ----------
# 4. Backup unico: C:\NEVEN_backup_<fecha>; la carpeta no puede existir
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$bk = Join-Path $m.backupBase "NEVEN_backup_$stamp"
if (Test-Path -LiteralPath $bk) { Fail "La carpeta de backup ya existe: $bk" }
# 5. Precondiciones: origen con el hash del manifiesto; destino 'replace' con el hash previo; destino 'copy' inexistente
foreach ($f in $m.files) {
  if (-not (Test-Path -LiteralPath $f.source)) { Fail "Falta el origen $($f.source)" }
  if ((Sha $f.source) -ne $f.sourceSha256) { Fail "Hash de origen distinto al manifiesto: $($f.source)" }
  if ($f.action -eq 'replace') {
    if (-not (Test-Path -LiteralPath $f.destination)) { Fail "El destino a reemplazar ya no existe: $($f.destination)" }
    if ((Sha $f.destination) -ne $f.destSha256Current) { Fail "Produccion cambio desde que se genero el manifiesto (hash distinto): $($f.destination). Regenerar con New-Manifest.ps1." }
    if ($f.prodEqualsBase -eq $false) { Write-Host "AVISO: produccion difiere de master en $($f.destination); se reemplaza por la version del worktree (queda en el backup)." -ForegroundColor Yellow }
  } elseif (Test-Path -LiteralPath $f.destination) { Fail "El destino ya existe y el manifiesto lo marca como nuevo: $($f.destination). Regenerar con New-Manifest.ps1." }
  if ($f.destination -imatch '\.(py|js|html|txt|md|json|R|jl)$') {
    $b = [IO.File]::ReadAllBytes($f.source)
    if ($f.destination -imatch '\.(py|R|jl)$' -and $b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { Fail "El origen tiene BOM: $($f.source)" }
    try { [void]((New-Object System.Text.UTF8Encoding($false, $true)).GetString($b)) } catch { Fail "El origen no es UTF-8 valido: $($f.source)" }
  }
}
foreach ($c in 'startup', 'taskpane', 'prompts') { if (-not (Test-Path -LiteralPath "$root\$c")) { Fail "No existe $root\$c" } }
# 6. Backup de cada archivo reemplazado + manifiesto
foreach ($f in $m.files) { if ($f.action -eq 'replace') { Write-Host "[backup] $($f.destination) -> $bk\$($f.relative)" } }
if (-not $DryRun) {
  [IO.Directory]::CreateDirectory($bk) | Out-Null
  [IO.File]::Copy($Manifest, "$bk\manifest.json", $false)
  [IO.File]::WriteAllText("$bk\manifest.sha256", ((Sha "$bk\manifest.json") + "  manifest.json`r`n"), (New-Object System.Text.UTF8Encoding($false)))
  foreach ($f in $m.files) {
    if ($f.action -ne 'replace') { continue }
    $bf = Join-Path $bk $f.relative
    [IO.Directory]::CreateDirectory((Split-Path $bf -Parent)) | Out-Null
    [IO.File]::Copy($f.destination, $bf, $false)
    if ((Sha $bf) -ne $f.destSha256Current) { Fail "Backup infiel: $bf. No se ha copiado nada a produccion." }
  }
  [IO.File]::WriteAllText($lastFile, $bk, (New-Object System.Text.UTF8Encoding($false)))
  Write-Host "Backup verificado en $bk" -ForegroundColor Green
} else { Write-Host "[backup] carpeta que se crearia: $bk" }
# 7. Copia byte a byte: el codigo antes que el resto no importa aqui; se verifica cada destino por hash
foreach ($f in $m.files) {
  Write-Host "[$($f.action)] $($f.source) -> $($f.destination)"
  if ($DryRun) { continue }
  try {
    [IO.Directory]::CreateDirectory((Split-Path $f.destination -Parent)) | Out-Null
    [IO.File]::Copy($f.source, $f.destination, ($f.action -eq 'replace'))
  } catch { Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute -Rollback -Aprobado." }
  if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute -Rollback -Aprobado." }
}
# 8. __pycache__ de Studio (solo ese directorio)
Write-Host "[pycache] se limpia $root\startup\__pycache__"
if (-not $DryRun -and (Test-Path -LiteralPath "$root\startup\__pycache__")) { Remove-Item -LiteralPath "$root\startup\__pycache__" -Recurse -Force }
if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow }
else {
  Write-Host 'Despliegue verificado por hash. FALTA: reiniciar Studio (lo hace el orquestador con autorizacion del autor) y recargar el TaskPane (Ctrl+F5). Para deshacer: Deploy-NEVEN.ps1 -Rollback -Aprobado.' -ForegroundColor Green
  if ($studio.Count -gt 0) { Write-Host 'Studio sigue vivo con el codigo anterior en memoria: hasta reiniciarlo, los endpoints nuevos no existen.' -ForegroundColor Yellow }
}
