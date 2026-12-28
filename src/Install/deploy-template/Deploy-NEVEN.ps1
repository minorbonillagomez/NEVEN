param(
  [switch]$DryRun, [switch]$Aprobado, [switch]$Rollback, [switch]$ConfirmoStudio,
  [string]$Items = 'required',
  [string]$Manifest = "$PSScriptRoot\manifest.json", [string]$BackupDir = '',
  # Raiz de destino. Por defecto la produccion. Cualquier otra raiz (ni C:\NEVEN ni nada dentro) es un destino de PRUEBA.
  [string]$DestRoot = 'C:\NEVEN',
  # Solo destinos de prueba: carpeta de autorizaciones y procesos simulados (EXCEL, ControlR, studio, audiobook). En produccion se rechazan.
  [string]$AuthDir = '', [string]$SimularProcesos = ''
)
# Plantilla de despliegue de NEVEN (src\Install\deploy-template). Cada tarea copia esta carpeta a .agents\tasks\<tarea>\deploy,
# genera manifest.json con New-Manifest.ps1 y revisa la lista de destinos permitidos ($raizOk y $carpetasOk, mas abajo).
# Cada archivo reemplazado se respalda antes en <backupBase>\NEVEN_backup_<fecha>\ (misma ruta relativa).
# Copia con [System.IO.File]::Copy; $true solo para destinos 'replace' registrados en el manifiesto, $false para 'copy'.
# NUNCA toca neven-config.json ni aliases.json ni startup.r (salvo el item startup-r).
# Uso: Deploy-NEVEN.ps1 -DryRun [-Items all]                      (no modifica nada; nunca exige autorizacion)
#      Deploy-NEVEN.ps1 -Aprobado [-Items ...] [-ConfirmoStudio]  (real: exige autorizacion del orquestador, Excel y motores cerrados)
#      Deploy-NEVEN.ps1 -Rollback -DryRun                         (lista lo que restauraria)
#      Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir ...]      (restaura desde el backup; NO exige autorizacion, queda registrado)
# AUTORIZACION: -Aprobado (despliegue real) solo corre si existe <AuthDir>\deploy-<tarea>.ok con el SHA-256 de ESTE manifest.json, sin caducar.
#   Produccion: AuthDir fijo C:\NEVEN_autorizaciones; lo crea solo el orquestador con src\Install\Autorizar-Despliegue.ps1. Se borra tras un despliegue correcto.
#   Los pasos de un workflow NUNCA lo crean ni lo ejecutan. Ver LEEME.md.
# El script NUNCA detiene procesos. Excel abierto o motores Control* vivos bloquean el modo real si hay binarios (.exe/.dll/.xll/startup.r).
$ErrorActionPreference = 'Stop'
$ProdRoot = 'C:\NEVEN'
$ProdAuthDir = 'C:\NEVEN_autorizaciones'
$MaxVidaAutorizacionMin = 60
function Fail($m, [int]$code = 1) { Write-Host "ERROR: $m" -ForegroundColor Red; exit $code }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
function Sha-Bytes([byte[]]$b) { ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($b))) -replace '-', '' }
# Es produccion la raiz C:\NEVEN y todo lo que cuelga de ella (se normaliza . .. y barras finales).
function Test-EsProduccion([string]$ruta) {
  $n = [IO.Path]::GetFullPath($ruta).TrimEnd('\')
  return ($n -ieq $ProdRoot -or $n.StartsWith($ProdRoot + '\', [StringComparison]::OrdinalIgnoreCase))
}
function ConvertTo-UtcDate($v) {
  if ($v -is [DateTime]) { return $v.ToUniversalTime() }
  return [DateTime]::Parse([string]$v, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind).ToUniversalTime()
}
# Devuelve $null si la autorizacion es valida; si no, el motivo del rechazo.
function Test-Autorizacion([string]$archivo, [string]$task, [string]$hashManifest) {
  if (-not (Test-Path -LiteralPath $archivo)) { return "No existe la autorizacion $archivo." }
  try { $a = Get-Content -LiteralPath $archivo -Raw -Encoding UTF8 | ConvertFrom-Json } catch { return "La autorizacion $archivo no es JSON valido." }
  if (-not $a.manifestSha256 -or -not $a.task -or -not $a.createdUtc -or -not $a.expiresUtc) { return "La autorizacion $archivo esta incompleta (faltan campos)." }
  if (([string]$a.manifestSha256) -ine $hashManifest) { return "La autorizacion es para otro manifest.json (hash autorizado $($a.manifestSha256), hash de este paquete $hashManifest). Si regenero el manifiesto, hay que autorizar de nuevo." }
  if (([string]$a.task) -cne $task) { return "La autorizacion es de la tarea '$($a.task)', no de '$task'." }
  try { $creada = ConvertTo-UtcDate $a.createdUtc; $caduca = ConvertTo-UtcDate $a.expiresUtc } catch { return 'Fechas ilegibles en la autorizacion.' }
  $ahora = (Get-Date).ToUniversalTime()
  if ($caduca -le $ahora) { return "La autorizacion caduco el $($caduca.ToString('s'))Z (ahora $($ahora.ToString('s'))Z). Pida al orquestador que autorice de nuevo." }
  if ($creada -gt $ahora.AddMinutes(2)) { return 'La autorizacion tiene fecha de creacion futura.' }
  if (($caduca - $creada).TotalMinutes -gt $MaxVidaAutorizacionMin) { return "La autorizacion dura mas de $MaxVidaAutorizacionMin minutos; no es una autorizacion valida." }
  return $null
}
function Write-RegistroDeploy([string]$linea) {
  try {
    [IO.Directory]::CreateDirectory($script:AuthDirEfectivo) | Out-Null
    $txt = '{0} | {1}\{2} | {3}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $env:USERDOMAIN, $env:USERNAME, $linea
    [IO.File]::AppendAllText((Join-Path $script:AuthDirEfectivo 'deploy-log.txt'), $txt + "`r`n", (New-Object System.Text.UTF8Encoding($false)))
  } catch { Write-Host "AVISO: no se pudo escribir el registro de despliegues: $($_.Exception.Message)" -ForegroundColor Yellow }
}
if (-not $DryRun -and -not $Aprobado) { Fail 'Indique -DryRun (no modifica nada) o -Aprobado (real, solo con la aprobacion del autor).' }
if (-not (Test-Path -LiteralPath $Manifest)) { Fail "No existe el manifiesto $Manifest (generarlo con New-Manifest.ps1)." }
# El manifiesto se lee UNA vez: el hash que se autoriza es el de los bytes que se parsean.
$mBytes = [IO.File]::ReadAllBytes($Manifest)
$mHash = Sha-Bytes $mBytes
$mTexto = (New-Object System.Text.UTF8Encoding($false)).GetString($mBytes).TrimStart([char]0xFEFF)
$m = $mTexto | ConvertFrom-Json
$root = [IO.Path]::GetFullPath($DestRoot).TrimEnd('\')
$esProd = Test-EsProduccion $root
# En produccion la carpeta de autorizaciones es fija: ni -AuthDir ni procesos simulados valen.
if ($esProd) {
  if ($AuthDir -or $SimularProcesos) { Fail '-AuthDir y -SimularProcesos solo existen para pruebas con -DestRoot distinto de C:\NEVEN.' 3 }
  $script:AuthDirEfectivo = $ProdAuthDir
} else {
  $script:AuthDirEfectivo = $(if ($AuthDir) { $AuthDir } else { Join-Path (Split-Path $root -Parent) 'NEVEN_autorizaciones_prueba' })
}
$task = [string]$m.task
$lastFile = "$PSScriptRoot\last-backup.txt"
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
# Raiz de destino: los destinos del manifiesto se reubican de prodRoot a $root (igual en produccion)
$prodManifest = ([string]$m.prodRoot).TrimEnd('\')
if ($root -ine $prodManifest) {
  foreach ($f in @($m.files)) {
    if (-not $f.destination.StartsWith($prodManifest + '\', [StringComparison]::OrdinalIgnoreCase)) { Fail "Destino fuera de prodRoot ($prodManifest): $($f.destination)" }
    $f.destination = $root + $f.destination.Substring($prodManifest.Length)
  }
}
$backupBase = $(if ($esProd) { [string]$m.backupBase } else { (Split-Path $root -Parent) + '\' })
# 0. Autorizacion (solo despliegue real; el rollback real se registra pero no la exige: nunca se bloquea una emergencia)
if (-not $DryRun -and -not $Rollback) {
  if ($task -notmatch '^[A-Za-z0-9._-]+$') {
    Write-RegistroDeploy "RECHAZADO | tarea='$task' | manifest $mHash | el manifiesto no declara un nombre de tarea valido (campo task)"
    Fail "El manifiesto no declara un nombre de tarea valido (campo task). Regenerar con New-Manifest.ps1 -Task <nombre>." 3
  }
  $ok = Join-Path $script:AuthDirEfectivo "deploy-$task.ok"
  $motivo = Test-Autorizacion $ok $task $mHash
  if ($motivo) {
    Write-RegistroDeploy "RECHAZADO | tarea=$task | manifest $mHash | $motivo"
    Fail "DESPLIEGUE NO AUTORIZADO. $motivo`nSolo el orquestador autoriza: Autorizar-Despliegue.ps1 -Task $task -Manifest <ruta>. Los pasos de un workflow no autorizan ni despliegan." 3
  }
  Write-Host "Autorizacion valida: $ok (manifest $mHash)" -ForegroundColor Green
}
if (-not $DryRun -and $Rollback) { Write-RegistroDeploy "ROLLBACK-REAL inicio | tarea=$task | destino=$root | manifest $mHash | sin autorizacion por diseno" }
# Seleccion de items
$elegidos = @($m.requiredItems)
if ($Items -eq 'all') { $elegidos = @($m.items | Where-Object { @($m.itemsFueraDeAll) -notcontains $_ }) }
elseif ($Items -ne 'required') {
  foreach ($i in ($Items -split ',')) {
    $i = $i.Trim(); if (-not $i) { continue }
    if (@($m.items) -notcontains $i) { Fail "Item desconocido '$i'. Disponibles: $(@($m.items) -join ', ')." }
    if ($elegidos -notcontains $i) { $elegidos += $i }
  }
}
$todos = @($m.files)
$sel = @($todos | Where-Object { $elegidos -contains $_.item })
Write-Host ('Items elegidos: ' + ($elegidos -join ', ') + "  ($($sel.Count) de $($todos.Count) archivos)")
# 1. Excel y motores: bloqueantes en modo real si se tocan binarios o startup.r
$bloquea = @($sel | Where-Object { $_.destination -imatch '\.(exe|dll|xll)$' -or $_.destination -imatch '\\startup\.r(\.sha256)?$' -or $_.destination -imatch '\\manifest\.xml$' -or $_.destination -imatch '\\functions\\' -or @('audiobook', 'studio', 'ontologia') -contains $_.item })
$excel = @(); $motores = @(); $studio = @(); $audio = @()
if ($esProd) {
  foreach ($p in @(Get-Process -Name 'EXCEL' -ErrorAction SilentlyContinue)) { $excel += $p.Id }
  foreach ($pn in 'ControlR', 'ControlJulia', 'ControlPython') {
    foreach ($p in @(Get-Process -Name $pn -ErrorAction SilentlyContinue)) { $motores += "$pn (PID $($p.Id))" }
  }
  try {
    foreach ($p in @(Get-CimInstance Win32_Process -Filter "Name like 'python%'" -ErrorAction Stop)) {
      if ($p.CommandLine -match 'neven_http_server|start_studio') { $studio += "servidor de Studio, python (PID $($p.ProcessId))" }
      if ($p.CommandLine -match 'neven_audiobook_server') { $audio += "servidor de audiolibros, python (PID $($p.ProcessId))" }
    }
  } catch { Write-Host "AVISO: no se pudo inspeccionar los servidores de Studio y audiolibros: $($_.Exception.Message)" -ForegroundColor Yellow }
  try { foreach ($c in @(Get-NetTCPConnection -LocalPort 5557 -State Listen -ErrorAction Stop)) { $audio += "puerto 5557 en escucha (PID $($c.OwningProcess))" } } catch { }
} else {
  # Destino de prueba: no se mira la maquina real (un Excel abierto no interfiere con una copia temporal); se simulan por nombre.
  foreach ($s in ($SimularProcesos -split ',')) {
    switch ($s.Trim().ToLowerInvariant()) {
      'excel' { $excel += 0 }
      'controlr' { $motores += 'ControlR (PID 0)' }
      'controljulia' { $motores += 'ControlJulia (PID 0)' }
      'controlpython' { $motores += 'ControlPython (PID 0)' }
      'studio' { $studio += 'servidor de Studio, python (PID 0)' }
      'audiobook' { $audio += 'servidor de audiolibros, python (PID 0)' }
    }
  }
}
if ($excel.Count -gt 0) {
  $msg = 'EXCEL.EXE esta en ejecucion (PID ' + ($excel -join ', ') + '). Cierrelo.'
  if ($DryRun -or $bloquea.Count -eq 0) { Write-Host "AVISO: $msg (en real se negaria si hay binarios o startup.r)." -ForegroundColor Yellow } else { Fail $msg }
}
if ($motores.Count -gt 0) {
  $msg = 'Motores vivos: ' + ($motores -join '; ') + '. No se pueden reemplazar los .exe en uso. Este script NO los detiene.'
  if ($DryRun -or $bloquea.Count -eq 0) { Write-Host "AVISO: $msg" -ForegroundColor Yellow } else { Fail $msg }
}
if ($studio.Count -gt 0) {
  $msg = 'Studio vivo: ' + ($studio -join '; ') + '. Este script NO lo detiene. Los .py y el html nuevos solo se cargan al reiniciar Studio (lo hace el orquestador con autorizacion del autor).'
  if ($DryRun -or $ConfirmoStudio) { Write-Host "AVISO: $msg" -ForegroundColor Yellow }
  else { Fail ($msg + ' Para copiar igualmente, pase -ConfirmoStudio.') }
}
# 2. Servidor de audiolibros (aviso, no bloqueo): un servidor ya cargado no ve los .py nuevos hasta reiniciarse
if ($audio.Count -gt 0) {
  Write-Host ('AVISO: ' + ($audio -join '; ') + '. El servidor de audiolibros ya cargado no ve los .py nuevos hasta reiniciarse (lo hace el orquestador con autorizacion del autor). Este script NO lo detiene.') -ForegroundColor Yellow
}
# 3. Guardas de destino (ambos modos, sobre TODO el manifiesto). REVISAR por tarea: solo lo que el paquete debe tocar.
$raizOk = @('Set-InstallPermissions.ps1') | ForEach-Object { "$root\$_" }
$carpetasOk = @("$root\startup\", "$root\taskpane\", "$root\skills\", "$root\docs\", "$root\Audiobook\", "$root\scripts\ontology\")
foreach ($f in $todos) {
  if ($f.destination.IndexOf('\\', 3) -ge 0 -or $f.destination.Contains('/')) { Fail "Destino no normalizado: $($f.destination)" }
  if ($f.destination -match '\\\.\.(\\|$)') { Fail "Destino con '..': $($f.destination)" }
  if ($f.destination -imatch '(neven-config\.json|aliases\.json)$') { Fail "Archivo no desplegable: $($f.destination)" }
  $ok = $false
  foreach ($c in $raizOk) { if ($f.destination -ieq $c) { $ok = $true } }
  foreach ($c in $carpetasOk) { if ($f.destination.StartsWith($c, [StringComparison]::OrdinalIgnoreCase)) { $ok = $true } }
  if (-not $ok) { Fail "Destino fuera de lo permitido: $($f.destination)" }
  if ($f.destination -imatch '\\startup\\startup\.r' -and $f.item -ne 'startup-r') { Fail "startup.r solo puede ir en el item startup-r: $($f.destination)" }
  if ($f.action -ne 'replace' -and $f.action -ne 'copy') { Fail "Accion desconocida '$($f.action)': $($f.destination)" }
  if (($f.action -eq 'replace') -ne ($null -ne $f.destSha256Current)) { Fail "Accion y hash previo incoherentes en el manifiesto: $($f.destination). Regenerar con New-Manifest.ps1." }
}
$cambiosProd = @()
if ($Rollback) {
  # ---------- ROLLBACK ----------
  # Por archivo: si produccion ya tiene el hash previo (o el archivo nuevo no existe) no hay nada que deshacer;
  # si tiene el hash desplegado se restaura (replace) o se borra (copy); cualquier otro hash se niega sin tocar nada.
  $bk = $BackupDir
  if (-not $bk -and (Test-Path -LiteralPath $lastFile)) { $bk = (Get-Content -LiteralPath $lastFile -Raw).Trim() }
  if (-not $bk -or -not (Test-Path -LiteralPath $bk)) {
    if ($DryRun) { Write-Host "AVISO: no hay backup todavia (se crea en el despliegue real): $bk" -ForegroundColor Yellow; $bk = $null } else { Fail "No existe el backup '$bk'. Indique -BackupDir." }
  }
  if ($bk) {
    if (-not (Test-Path -LiteralPath "$bk\manifest.json")) { Fail "El backup no tiene manifest.json: $bk" }
    if ((Sha "$bk\manifest.json") -ne $mHash) { Fail "El manifest.json del backup no coincide con el manifiesto indicado: $bk" }
  }
  if ($DryRun -and -not $bk) {
    foreach ($f in $todos) { if ($f.action -eq 'replace') { Write-Host "[restore] <backup>\$($f.relative) -> $($f.destination)" } else { Write-Host "[delete] $($f.destination)" } }
    Write-Host "[pycache] se limpia $root\startup\__pycache__"
    Write-Host 'DRY RUN completado: sin errores (nada desplegado todavia; en real se negaria sin backup).' -ForegroundColor Yellow
    exit 0
  }
  foreach ($f in $todos) {
    if (-not (Test-Path -LiteralPath $f.destination)) {
      if ($f.action -eq 'copy') { Write-Host "[ausente] $($f.destination)"; continue }
      Fail "Falta un archivo que se habia reemplazado: $($f.destination)"
    }
    $h = Sha $f.destination
    if ($f.action -eq 'replace' -and $h -eq $f.destSha256Current) { Write-Host "[sin cambios] $($f.destination)"; continue }
    if ($h -ne $f.sourceSha256) { Fail "El archivo cambio despues del despliegue; no se toca: $($f.destination)" }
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
  if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow }
  else {
    Write-RegistroDeploy "ROLLBACK-REAL fin OK | tarea=$task | destino=$root | archivos restaurados o borrados: $($cambiosProd.Count)"
    Write-Host 'Rollback verificado. Reinicie Studio y Excel.' -ForegroundColor Green
  }
  exit 0
}
# ---------- DESPLIEGUE ----------
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$bk = Join-Path $backupBase "NEVEN_backup_$stamp"
if (Test-Path -LiteralPath $bk) { Fail "La carpeta de backup ya existe: $bk" }
# 5. Precondiciones sobre los archivos elegidos
foreach ($f in $sel) {
  if (-not (Test-Path -LiteralPath $f.source)) { Fail "Falta el origen $($f.source)" }
  if ((Sha $f.source) -ne $f.sourceSha256) { Fail "Hash de origen distinto al manifiesto: $($f.source)" }
  if ($f.action -eq 'replace') {
    if (-not (Test-Path -LiteralPath $f.destination)) { Fail "El destino a reemplazar ya no existe: $($f.destination)" }
    if ((Sha $f.destination) -ne $f.destSha256Current) { Fail "Produccion cambio desde que se genero el manifiesto (hash distinto): $($f.destination). Regenerar con New-Manifest.ps1." }
  } elseif (Test-Path -LiteralPath $f.destination) { Fail "El destino ya existe y el manifiesto lo marca como nuevo: $($f.destination). Regenerar con New-Manifest.ps1." }
  if ($f.destination -imatch '\.(py|js|html|txt|md|json|R|jl|yaml)$') {
    $b = [IO.File]::ReadAllBytes($f.source)
    if ($f.destination -imatch '\.(py|R|jl)$' -and $b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { Fail "El origen tiene BOM: $($f.source)" }
    try { [void]((New-Object System.Text.UTF8Encoding($false, $true)).GetString($b)) } catch { Fail "El origen no es UTF-8 valido: $($f.source)" }
  }
}
foreach ($c in 'startup', 'taskpane') { if (-not (Test-Path -LiteralPath "$root\$c")) { Fail "No existe $root\$c" } }
# 6. Backup de cada archivo reemplazado + manifiesto
foreach ($f in $sel) { if ($f.action -eq 'replace') { Write-Host "[backup] $($f.destination) -> $bk\$($f.relative)" } }
if (-not $DryRun) {
  [IO.Directory]::CreateDirectory($bk) | Out-Null
  [IO.File]::Copy($Manifest, "$bk\manifest.json", $false)
  if ((Sha "$bk\manifest.json") -ne $mHash) { Fail "El manifest.json cambio mientras se desplegaba (hash distinto al autorizado). No se ha copiado nada a produccion." }
  [IO.File]::WriteAllText("$bk\manifest.sha256", ($mHash + "  manifest.json`r`n"), (New-Object System.Text.UTF8Encoding($false)))
  foreach ($f in $sel) {
    if ($f.action -ne 'replace') { continue }
    $bf = Join-Path $bk $f.relative
    [IO.Directory]::CreateDirectory((Split-Path $bf -Parent)) | Out-Null
    [IO.File]::Copy($f.destination, $bf, $false)
    if ((Sha $bf) -ne $f.destSha256Current) { Fail "Backup infiel: $bf. No se ha copiado nada a produccion." }
  }
  [IO.File]::WriteAllText($lastFile, $bk, (New-Object System.Text.UTF8Encoding($false)))
  Write-Host "Backup verificado en $bk" -ForegroundColor Green
} else { Write-Host "[backup] carpeta que se crearia: $bk" }
# 7. Copia byte a byte; cada destino se verifica por hash
foreach ($f in $todos) {
  if ($elegidos -notcontains $f.item) { Write-Host "[omitido:$($f.item)] $($f.destination)"; continue }
  Write-Host "[$($f.action):$($f.item)] $($f.source) -> $($f.destination)"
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
  # Autorizacion de un solo uso: se consume tras un despliegue verificado (si algo fallo antes, queda hasta que caduque)
  $okFile = Join-Path $script:AuthDirEfectivo "deploy-$task.ok"
  try { Remove-Item -LiteralPath $okFile -Force -ErrorAction Stop } catch { Write-Host "AVISO: no se pudo borrar la autorizacion $okFile : $($_.Exception.Message)" -ForegroundColor Yellow }
  Write-RegistroDeploy "DESPLEGADO | tarea=$task | destino=$root | manifest $mHash | archivos: $($sel.Count) | backup $bk"
  Write-Host 'Despliegue verificado por hash. La autorizacion se consumio (un solo uso). FALTA: abrir Excel (carga manifest.xml y las funciones nuevas; si el complemento NEVEN Studio no aparece, ejecutar Repair-NEVENTaskPane.ps1 -DryRun y revisar) y, si se desplego studio, reiniciar Studio y recargar el TaskPane (Ctrl+F5). Para deshacer: Deploy-NEVEN.ps1 -Rollback -Aprobado.' -ForegroundColor Green
  if ($studio.Count -gt 0) { Write-Host 'Studio sigue vivo con el codigo anterior en memoria.' -ForegroundColor Yellow }
}
