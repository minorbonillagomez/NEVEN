param(
  [switch]$DryRun, [switch]$Aprobado, [switch]$Rollback, [switch]$ConfirmoStudio,
  [string]$Items = '',
  [string]$Manifest = "$PSScriptRoot\manifest.json", [string]$BackupDir = '',
  # Raiz de destino. Por defecto la produccion. Otra raiz solo vale como destino de PRUEBA si cumple TODO: unidad local (ni UNC ni \\?\),
  # dentro de %TEMP%, sin junctions y con el archivo .neven-test-root en la raiz. Si no, se rechaza (codigo 3).
  [string]$DestRoot = 'C:\NEVEN',
  # Solo destinos de prueba: carpeta de autorizaciones y procesos simulados (EXCEL, ControlR, studio, audiobook). En produccion se rechazan.
  [string]$AuthDir = '', [string]$SimularProcesos = ''
)
# Plantilla de despliegue de NEVEN (src\Install\deploy-template). Cada tarea copia esta carpeta a .agents\tasks\<tarea>\deploy,
# genera manifest.json con New-Manifest.ps1 y revisa la lista de destinos permitidos ($raizOk y $carpetasOk, mas abajo).
# Cada archivo reemplazado se respalda antes en <backupBase>\NEVEN_backup_<fecha>\ (misma ruta relativa).
# Copia con [System.IO.File]::Copy; $true solo para destinos 'replace' registrados en el manifiesto, $false para 'copy'.
# NUNCA toca neven-config.json ni aliases.json ni startup.r (salvo el item startup-r).
# Items: sin -Items se eligen TODOS los items del manifiesto (obligatorios y no obligatorios; salvo itemsFueraDeAll, que solo se piden por nombre). -Items a,b elige esos mas los obligatorios; -Items all = igual que el default; -Items required = solo los obligatorios.
#      El rollback ignora -Items: siempre cubre todos los archivos del manifiesto.
# Uso: Deploy-NEVEN.ps1 -DryRun [-Items ...]                      (no modifica nada; nunca exige autorizacion)
#      Deploy-NEVEN.ps1 -Aprobado [-Items ...] [-ConfirmoStudio]  (real: exige autorizacion del orquestador, Excel y motores cerrados)
#      Deploy-NEVEN.ps1 -Rollback -DryRun                         (lista lo que restauraria)
#      Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir ...]      (restaura SOLO un backup creado por este script (deploy-log.txt); no exige autorizacion, queda registrado)
# AUTORIZACION: -Aprobado (despliegue real) solo corre si existe <AuthDir>\deploy-<tarea>.ok con el SHA-256 de ESTE manifest.json, sin caducar.
#   Produccion: AuthDir fijo C:\NEVEN_autorizaciones; lo crea solo el orquestador con src\Install\Autorizar-Despliegue.ps1. Se consume (renombra, atomico) justo antes de escribir y se borra tras un despliegue correcto.
#   Los pasos de un workflow NUNCA lo crean ni lo ejecutan. Ver LEEME.md.
# El script NUNCA detiene procesos. Excel abierto o motores Control* vivos bloquean el modo real si hay binarios (.exe/.dll/.xll/startup.r).
$ErrorActionPreference = 'Stop'
$ProdRoot = 'C:\NEVEN'
$ProdAuthDir = 'C:\NEVEN_autorizaciones'
$MaxVidaAutorizacionMin = 60
$ProdBackupBase = 'C:\'
$TestSentinel = '.neven-test-root'
function Fail($m, [int]$code = 1) { Write-Host "ERROR: $m" -ForegroundColor Red; exit $code }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
function Sha-Bytes([byte[]]$b) { ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($b))) -replace '-', '' }
# Es produccion la raiz C:\NEVEN y todo lo que cuelga de ella (se normaliza . .. y barras finales).
function Test-EsProduccion([string]$ruta) {
  $n = [IO.Path]::GetFullPath($ruta).TrimEnd('\')
  return ($n -ieq $ProdRoot -or $n.StartsWith($ProdRoot + '\', [StringComparison]::OrdinalIgnoreCase))
}
# Una raiz distinta de C:\NEVEN solo es de prueba por evidencia POSITIVA; si falta algo se rechaza (nunca se infiere "prueba" por no coincidir con C:\NEVEN).
# Devuelve $null si es una raiz de prueba valida; si no, el motivo.
function Test-RaizDePrueba([string]$ruta) {
  if ($ruta -notmatch '^[A-Za-z]:\\[^\\?*<>|"]') { return 'no es una ruta local de unidad (UNC, \\?\ y \\.\ no valen)' }
  $n = [IO.Path]::GetFullPath($ruta).TrimEnd('\')
  $bases = @()
  foreach ($c in @($env:TEMP, $env:TMP, [IO.Path]::GetTempPath())) {
    if ($c -and $c -match '^[A-Za-z]:\\') { $b = [IO.Path]::GetFullPath($c).TrimEnd('\'); if ($b.Length -gt 3 -and ($bases -notcontains $b)) { $bases += $b } }
  }
  $base = $bases | Where-Object { $n.StartsWith($_ + '\', [StringComparison]::OrdinalIgnoreCase) } | Select-Object -First 1
  if (-not $base) { return 'no esta dentro de la carpeta temporal del usuario (%TEMP%)' }
  if (($ProdRoot + '\').StartsWith($base + '\', [StringComparison]::OrdinalIgnoreCase)) { return 'la carpeta temporal indicada contiene la produccion' }
  if (-not (Test-Path -LiteralPath $n -PathType Container)) { return 'la carpeta no existe' }
  $d = $n
  while ($d -and $d.Length -gt $base.Length) {
    if (([IO.File]::GetAttributes($d) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { return "contiene un junction o enlace simbolico: $d" }
    $d = Split-Path $d -Parent
  }
  if (-not (Test-Path -LiteralPath (Join-Path $n $TestSentinel) -PathType Leaf)) { return "falta el archivo marcador $TestSentinel en la raiz" }
  return $null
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
# Un rollback real solo restaura un backup que ESTE script creo: dentro de backupBase, NEVEN_backup_*, y con una linea DESPLEGADO
# (DESPLEGANDO al crear el backup, DESPLEGADO al terminar) en deploy-log.txt del mismo destino y del mismo manifest. Devuelve $null si es valido; si no, el motivo.
function Test-BackupPropio([string]$bk) {
  $full = [IO.Path]::GetFullPath($bk).TrimEnd('\')
  $padre = (Split-Path $full -Parent).TrimEnd('\')
  if ($padre -ine $backupBase.TrimEnd('\')) { return "el backup no esta directamente en $backupBase" }
  if ((Split-Path $full -Leaf) -notlike 'NEVEN_backup_*') { return 'el nombre del backup no es NEVEN_backup_*' }
  $log = Join-Path $script:AuthDirEfectivo 'deploy-log.txt'
  if (-not (Test-Path -LiteralPath $log)) { return "no hay registro de despliegues ($log): ese backup no lo creo este script" }
  foreach ($l in [IO.File]::ReadAllLines($log)) {
    if ($l -match '\| DESPLEGA(?:DO|NDO) \| tarea=(\S+) \| destino=(.+?) \| manifest ([0-9A-Fa-f]{64}) \| archivos: \d+ \| backup (.+)$') {
      if ($Matches[2] -ieq $root -and $Matches[3] -ieq $mHash -and ([IO.Path]::GetFullPath($Matches[4].Trim()).TrimEnd('\')) -ieq $full) { return $null }
    }
  }
  return 'ningun despliegue registrado de este manifiesto y destino creo ese backup (deploy-log.txt)'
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
  $motivoRaiz = Test-RaizDePrueba $root
  if ($motivoRaiz) { Fail "-DestRoot '$DestRoot' no es produccion ni una raiz de prueba valida: $motivoRaiz." 3 }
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
$backupBase = $(if ($esProd) { $ProdBackupBase } else { (Split-Path $root -Parent) + '\' })
# 0. Autorizacion (solo despliegue real; el rollback real se registra pero no la exige: nunca se bloquea una emergencia)
if (-not $DryRun -and -not $Rollback) {
  if ($task -notmatch '^[A-Za-z0-9._-]+\z') {
    Write-RegistroDeploy "RECHAZADO | tarea='$task' | manifest $mHash | el manifiesto no declara un nombre de tarea valido (campo task)"
    Fail "El manifiesto no declara un nombre de tarea valido (campo task). Regenerar con New-Manifest.ps1 -Task <nombre>." 3
  }
  $ok = Join-Path $script:AuthDirEfectivo "deploy-$task.ok"
  $motivo = Test-Autorizacion $ok $task $mHash
  if ($motivo) {
    Write-RegistroDeploy "RECHAZADO | tarea=$task | manifest $mHash | $motivo"
    Fail "DESPLIEGUE NO AUTORIZADO. $motivo`nSolo el orquestador autoriza: Autorizar-Despliegue.ps1 -Task $task -Manifest <ruta>. Los pasos de un workflow no autorizan ni despliegan." 3
  }
  $script:okPath = $ok
  Write-Host "Autorizacion valida: $ok (manifest $mHash)" -ForegroundColor Green
}
if (-not $DryRun -and $Rollback) { Write-RegistroDeploy "ROLLBACK-REAL inicio | tarea=$task | destino=$root | manifest $mHash | sin autorizacion por diseno" }
# Seleccion de items
$elegidos = @($m.requiredItems)
$itemsModo = $Items
if (-not $Items.Trim()) { $itemsModo = '(por defecto: todos)' }
if (-not $Items.Trim() -or $Items -eq 'all') { $elegidos = @($m.items | Where-Object { @($m.itemsFueraDeAll) -notcontains $_ }) }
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
# Un despliegue real que no elige ningun archivo no hace nada: se rechaza ANTES de consumir la autorizacion y de crear el backup.
if (-not $DryRun -and -not $Rollback -and $sel.Count -eq 0) {
  Write-RegistroDeploy "RECHAZADO | tarea=$task | manifest $mHash | 0 de $($todos.Count) archivos elegidos (-Items '$itemsModo'); items del manifiesto: $(@($m.items) -join ', ')"
  Fail "No se eligio ningun archivo (0 de $($todos.Count)) con -Items '$itemsModo'. No se consumio la autorizacion ni se creo backup. Indique -Items con alguno de: $(@($m.items) -join ', ')." 2
}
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
# En una raiz de prueba ningun directorio entre la raiz y el destino puede ser junction o enlace simbolico (si no, la escritura saldria de la raiz).
if (-not $esProd) {
  foreach ($f in $todos) {
    $d = Split-Path $f.destination -Parent
    while ($d -and $d.Length -gt $root.Length) {
      if ((Test-Path -LiteralPath $d) -and (([IO.File]::GetAttributes($d) -band [IO.FileAttributes]::ReparsePoint) -ne 0)) { Fail "Raiz de prueba con junction o enlace simbolico en el camino del destino: $d" 3 }
      $d = Split-Path $d -Parent
    }
  }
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
    if (-not $DryRun) {
      $motivoBk = Test-BackupPropio $bk
      if ($motivoBk) {
        Write-RegistroDeploy "RECHAZADO | rollback | tarea=$task | destino=$root | manifest $mHash | backup $bk | $motivoBk"
        Fail "ROLLBACK RECHAZADO: $motivoBk. Solo se restaura un backup creado por este script (use el que indica last-backup.txt o la linea DESPLEGADO de deploy-log.txt)." 3
      }
    }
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
  # Un solo uso, atomico: la autorizacion se renombra justo antes de escribir nada. Si otra ejecucion ya la tomo, esta se detiene sin copiar.
  # El nombre destino es DETERMINISTA (hash del contenido de la autorizacion): dos ejecuciones compiten por el mismo nombre y Move falla para la segunda.
  # Con un nombre aleatorio por ejecucion, en NTFS ambas renombraban con exito (la segunda movia el archivo ya renombrado; 16 de 40 pruebas) y la exclusion solo dependia del backup.
  try {
    $script:okUsado = "$($script:okPath).usado-$(Sha $script:okPath)"
    [IO.File]::Move($script:okPath, $script:okUsado)
  } catch {
    Write-RegistroDeploy "RECHAZADO | tarea=$task | manifest $mHash | la autorizacion ya la consumio otra ejecucion"
    Fail "La autorizacion ya fue consumida por otra ejecucion ($($_.Exception.Message)). No se ha copiado nada." 3
  }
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
  # Rastro del backup desde que existe: si el despliegue falla a medias, el rollback real sigue siendo posible (Test-BackupPropio acepta DESPLEGANDO).
  Write-RegistroDeploy "DESPLEGANDO | tarea=$task | destino=$root | manifest $mHash | archivos: $($sel.Count) | backup $bk"
  Write-Host "Backup verificado en $bk" -ForegroundColor Green
} else { Write-Host "[backup] carpeta que se crearia: $bk" }
# 7. Copia byte a byte; cada destino se verifica por hash
foreach ($f in $todos) {
  if ($elegidos -notcontains $f.item) { Write-Host "[omitido:$($f.item)] $($f.destination)"; continue }
  Write-Host "[$($f.action):$($f.item)] $($f.source) -> $($f.destination)"
  if ($DryRun) { continue }
  # El origen se lee UNA vez: se comprueba el hash de esos bytes y se escriben esos mismos bytes (a un temporal y luego Replace/Move),
  # de modo que un origen modificado tras la precomprobacion se detecta ANTES de escribir ese destino.
  $tmpDest = $f.destination + '.neven-tmp'
  try {
    $bytes = [IO.File]::ReadAllBytes($f.source)
    if ((Sha-Bytes $bytes) -ne $f.sourceSha256) { Fail "El origen cambio durante el despliegue (hash distinto al manifiesto): $($f.source). Este destino no se escribio. Si ya se copiaron otros, ejecute -Rollback -Aprobado." }
    [IO.Directory]::CreateDirectory((Split-Path $f.destination -Parent)) | Out-Null
    [IO.File]::WriteAllBytes($tmpDest, $bytes)
    if ($f.action -eq 'replace') { [IO.File]::Replace($tmpDest, $f.destination, [NullString]::Value) } else { [IO.File]::Move($tmpDest, $f.destination) }
  } catch {
    if (Test-Path -LiteralPath $tmpDest) { Remove-Item -LiteralPath $tmpDest -Force -ErrorAction SilentlyContinue }
    Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute -Rollback -Aprobado."
  }
  if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute -Rollback -Aprobado." }
}
# 8. __pycache__ de Studio (solo ese directorio)
Write-Host "[pycache] se limpia $root\startup\__pycache__"
if (-not $DryRun -and (Test-Path -LiteralPath "$root\startup\__pycache__")) { Remove-Item -LiteralPath "$root\startup\__pycache__" -Recurse -Force }
if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow }
else {
  # La autorizacion ya se consumio (renombrada) antes de escribir; aqui se elimina el resto. Si el despliegue fallo a medias, se pide autorizar de nuevo.
  for ($i = 1; $i -le 5 -and (Test-Path -LiteralPath $script:okUsado); $i++) {
    try { Remove-Item -LiteralPath $script:okUsado -Force -ErrorAction Stop } catch { if ($i -eq 5) { Write-Host "AVISO: no se pudo borrar $($script:okUsado) (no vale como autorizacion): $($_.Exception.Message)" -ForegroundColor Yellow } else { Start-Sleep -Milliseconds 300 } }
  }
  Write-RegistroDeploy "DESPLEGADO | tarea=$task | destino=$root | manifest $mHash | archivos: $($sel.Count) | backup $bk"
  $omitidos = @($todos | Where-Object { $elegidos -notcontains $_.item })
  Write-Host "Archivos copiados: $($sel.Count) de $($todos.Count) del manifiesto. Omitidos: $($omitidos.Count)" -ForegroundColor Green
  foreach ($o in $omitidos) { Write-Host "  omitido [$($o.item)] $($o.destination)" -ForegroundColor Yellow }
  Write-Host 'Despliegue verificado por hash. La autorizacion se consumio (un solo uso). FALTA: abrir Excel (carga manifest.xml y las funciones nuevas; si el complemento NEVEN Studio no aparece, ejecutar Repair-NEVENTaskPane.ps1 -DryRun y revisar) y, si se desplego studio, reiniciar Studio y recargar el TaskPane (Ctrl+F5). Para deshacer: Deploy-NEVEN.ps1 -Rollback -Aprobado.' -ForegroundColor Green
  if ($studio.Count -gt 0) { Write-Host 'Studio sigue vivo con el codigo anterior en memoria.' -ForegroundColor Yellow }
}
