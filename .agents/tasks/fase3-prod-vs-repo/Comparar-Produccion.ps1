<#
.SYNOPSIS
    Fase 3: compara la instalacion C:\NEVEN (produccion) con el repositorio ("produccion = repositorio").
.DESCRIPTION
    SOLO LECTURA sobre el repo y sobre C:\NEVEN. No ejecuta Excel, Studio ni Control*.
    Escribe en -OutDir (por defecto .\salidas):
      comparacion.csv        un registro por fichero de produccion (y por fichero del repo que falta en produccion)
      binarios.csv           los 6 binarios: hash, tamano, fecha y builds con el mismo hash
      excluidos.csv          carpetas/ficheros excluidos (datos de ejecucion o de usuario) con su recuento
      resumen.txt            conteos por clase y por carpeta
      config-esquema.txt     claves de neven-config.json frente a la plantilla (sin valores)
      startup-r.txt/.diff    startup.r del repo frente a produccion
      versiones.csv          menciones de 'v3.2' / '2.0' en docs y metadatos del instalador
      r-version.txt          version de R medida y menciones de 4.4.1
      skills-neven-crear-funcion.csv  produccion frente a src\skills
    Clases: a identico; b solo fin de linea; c esperado (configuracion por maquina);
            d retraso de despliegue (prod = version anterior del repo); e contenido solo de produccion
            (editado a mano o no versionado); f en repo, instalado por regla, ausente en produccion;
            g en produccion sin regla de instalador (huerfano).
    Reglas de instalador: Build-Setup.ps1, Sync-Dist.ps1, NEVEN-Setup.nsi, Install-NEVEN.ps1 (ver informe.md).
.PARAMETER RepoRoot
    Raiz del repo (por defecto, tres niveles por encima de este script).
.PARAMETER ProdRoot
    Instalacion de produccion (por defecto C:\NEVEN).
.PARAMETER OutDir
    Carpeta de resultados.
.PARAMETER RDir
    Instalacion de R medida (por defecto C:\Program Files\R\R-4.6.1).
#>
param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path,
    [string]$ProdRoot = 'C:\NEVEN',
    [string]$OutDir = (Join-Path $PSScriptRoot 'salidas'),
    [string]$RDir = 'C:\Program Files\R\R-4.6.1'
)
$ErrorActionPreference = 'Continue'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$inv = [Globalization.CultureInfo]::InvariantCulture
Set-Location $RepoRoot
[Console]::OutputEncoding = $utf8   # git emite UTF-8 (rutas y mensajes con tildes)
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ProdRoot = $ProdRoot.TrimEnd('\')

function Write-Out([string]$name, [string]$text) { [System.IO.File]::WriteAllText((Join-Path $OutDir $name), $text, $utf8) }
function Write-Csv([string]$name, $rows) {
    $arr = @($rows)
    if ($arr.Count -eq 0) { Write-Out $name ''; return }
    Write-Out $name ((($arr | ConvertTo-Csv -NoTypeInformation) -join "`r`n") + "`r`n")
}
function Invoke-G { $o = & git -c core.quotepath=off @args 2>$null; return $o }

# ---------------------------------------------------------------- hashing
$sha256 = [System.Security.Cryptography.SHA256]::Create()
$sha1 = [System.Security.Cryptography.SHA1]::Create()
function Hex([byte[]]$b) { return ([BitConverter]::ToString($b)).Replace('-', '') }
function Sha256Of([byte[]]$b) { return Hex ($sha256.ComputeHash($b)) }
function IsText([byte[]]$b) {
    $n = [Math]::Min($b.Length, 8000)
    for ($i = 0; $i -lt $n; $i++) { if ($b[$i] -eq 0) { return $false } }
    return $true
}
function NormLF([byte[]]$b) {
    $ms = New-Object System.IO.MemoryStream($b.Length)
    for ($i = 0; $i -lt $b.Length; $i++) {
        if ($b[$i] -eq 13 -and ($i + 1) -lt $b.Length -and $b[$i + 1] -eq 10) { continue }
        $ms.WriteByte($b[$i])
    }
    return ,$ms.ToArray()
}
function GitBlob([byte[]]$b) {
    $hdr = [Text.Encoding]::ASCII.GetBytes('blob ' + $b.Length + [char]0)
    $all = New-Object byte[] ($hdr.Length + $b.Length)
    [Array]::Copy($hdr, 0, $all, 0, $hdr.Length); [Array]::Copy($b, 0, $all, $hdr.Length, $b.Length)
    return (Hex ($sha1.ComputeHash($all))).ToLower()
}
function HasBom([byte[]]$b) { return ($b.Length -ge 3 -and $b[0] -eq 239 -and $b[1] -eq 187 -and $b[2] -eq 191) }
function Short([datetime]$d) { return $d.ToString('yyyy-MM-dd HH:mm', $inv) }

# ---------------------------------------------------------------- repo
$head = (Invoke-G rev-parse HEAD | Select-Object -First 1).Trim()
$headShort = (Invoke-G rev-parse --short HEAD | Select-Object -First 1).Trim()
$branch = (Invoke-G branch --show-current | Select-Object -First 1)
$fecha = Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
$tracked = @(Invoke-G ls-files | Where-Object { $_ })
$trackedSet = @{}; foreach ($t in $tracked) { $trackedSet[$t] = $true }
$dirty = @{}
foreach ($l in (Invoke-G status --porcelain -- src docs)) { if ($l.Length -gt 3) { $dirty[$l.Substring(3).Trim('"')] = $true } }
function RepoFull([string]$p) { return (Join-Path $RepoRoot ($p.Replace('/', '\'))) }

# historia de blobs (todas las ramas) y commits de master
$masterSet = @{}; foreach ($c in (Invoke-G rev-list master)) { $masterSet[$c.Trim()] = $true }
$hist = @{}          # blob sha1 -> lista de @{C;D;P}
$lastCommit = @{}    # ruta -> fecha del ultimo commit (todas las ramas)
$cur = $null; $curD = $null
foreach ($l in (Invoke-G log --all --no-renames --raw --no-abbrev --format='C%x09%H%x09%cI' -- src docs)) {
    if ($l.StartsWith('C' + "`t")) { $p = $l.Split("`t"); $cur = $p[1]; $curD = [DateTimeOffset]::Parse($p[2], $inv).LocalDateTime; continue }
    if ($l.StartsWith(':')) {
        $tab = $l.IndexOf("`t"); if ($tab -lt 0) { continue }
        $f = $l.Substring(0, $tab).Split(' '); $path = $l.Substring($tab + 1)
        $new = $f[3]
        if ($new -match '^0+$') { continue }
        if (-not $hist.ContainsKey($new)) { $hist[$new] = New-Object System.Collections.ArrayList }
        [void]$hist[$new].Add(@{ C = $cur; D = $curD; P = $path })
        if (-not $lastCommit.ContainsKey($path) -or $lastCommit[$path] -lt $curD) { $lastCommit[$path] = $curD }
    }
}

# manifiestos de despliegue conocidos: ruta relativa (minusculas, '/') -> sha256 -> tarea
$man = @{}
foreach ($mf in (Get-ChildItem (Join-Path $RepoRoot '.agents\tasks') -Recurse -Filter 'manifest*.json' -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match '\\deploy\\' })) {
    try { $j = Get-Content -LiteralPath $mf.FullName -Raw | ConvertFrom-Json } catch { continue }
    $task = $mf.Directory.Parent.Name
    foreach ($e in @($j.files)) {
        if (-not $e) { continue }
        $rel = $null; foreach ($pn in 'relative', 'destRelative', 'rel') { if ($e.PSObject.Properties.Name -contains $pn) { $rel = $e.$pn; break } }
        if (-not $rel -and ($e.PSObject.Properties.Name -contains 'destination') -and $e.destination) { $rel = ([string]$e.destination) -replace '^[Cc]:\\NEVEN\\', '' }
        if (-not $rel) { continue }
        $k = ([string]$rel).Replace('\', '/').ToLower()
        if (-not $man.ContainsKey($k)) { $man[$k] = @{} }
        foreach ($hn in 'sourceSha256', 'sha256', 'newSha256') {
            if (($e.PSObject.Properties.Name -contains $hn) -and $e.$hn) { $man[$k][([string]$e.$hn).ToUpper()] = $task }
        }
    }
}

# ---------------------------------------------------------------- reglas de instalador (repo -> produccion)
# Fuerza: fuerte = regla explicita en Build-Setup.ps1 / NEVEN-Setup.nsi / Install-NEVEN.ps1;
#         debil  = solo la cubre la copia de carpeta completa de Sync-Dist.ps1 (C:\NEVEN -> Dist) o es inferida por contenido;
#         noinst = existe fuente en el repo pero ningun instalador la copia.
function New-D([string]$dest, [string]$rule, [string]$str) { return @{ Dest = $dest; Rule = $rule; Str = $str } }
function Get-Dests([string]$p) {
    $r = New-Object System.Collections.ArrayList
    if ($p -notmatch '^(src|docs)/') { return $r }
    if ($p -match '^src/TaskPane/(tests|deprecated)/') { return $r }
    if ($p -eq 'src/TaskPane/manifest.xml') { [void]$r.Add((New-D 'manifest.xml' 'Build-Setup: TaskPane\manifest.xml -> Dist\manifest.xml (NSI)' 'fuerte')); return $r }
    if ($p -match '^src/TaskPane/(.+)$') {
        $rel = $Matches[1]; $ext = [IO.Path]::GetExtension($rel).ToLower()
        if ($ext -eq '.py' -or $ext -eq '.txt') {
            [void]$r.Add((New-D ('startup/' + $rel) 'Build-Setup: TaskPane\*.py,*.txt -> startup' 'fuerte'))
            [void]$r.Add((New-D ('taskpane/' + $rel) 'Sync-Dist: carpeta taskpane completa' 'debil'))
        } elseif ($ext -eq '.html' -or $ext -eq '.js' -or $ext -eq '.css') {
            [void]$r.Add((New-D ('taskpane/' + $rel) 'Build-Setup: TaskPane html/js/css -> taskpane' 'fuerte'))
        } else {
            [void]$r.Add((New-D ('taskpane/' + $rel) 'Sync-Dist: carpeta taskpane completa' 'debil'))
        }
        return $r
    }
    if ($p -eq 'src/startup/neven_http_server.py') { [void]$r.Add((New-D 'startup/neven_http_server.py' 'Build-Setup: startup\neven_http_server.py' 'fuerte')); return $r }
    if ($p -match '^src/startup/(.+)$') { [void]$r.Add((New-D ('startup/' + $Matches[1]) 'Sync-Dist/Install-NEVEN: carpeta startup' 'debil')); return $r }
    if ($p -match '^src/ControlPython/startup/(?!test_)(.+)$') { [void]$r.Add((New-D ('startup/' + $Matches[1]) 'Sync-Dist/Install-NEVEN: carpeta startup (origen ControlPython\startup)' 'debil')); return $r }
    if ($p -eq 'src/scripts/ontology/ontology/chart_ontology.py') { [void]$r.Add((New-D 'startup/chart_ontology.py' 'Sync-Dist: carpeta startup (origen scripts\ontology)' 'debil')); return $r }
    if ($p -match '^src/CreadorPresentaciones/(.+)$') { [void]$r.Add((New-D ('taskpane/presentaciones/' + $Matches[1]) 'Install-NEVEN: taskpane\presentaciones (Dist)' 'debil')); return $r }
    if ($p -match '^src/docs/(RAG_GUIDE\.md|neven-docs\.html)$') {
        [void]$r.Add((New-D ('docs/' + $Matches[1]) 'Build-Setup: docs\RAG_GUIDE.md, neven-docs.html' 'fuerte'))
        if ($Matches[1] -eq 'neven-docs.html') { [void]$r.Add((New-D 'neven-docs.html' 'copia en la raiz (sin regla explicita)' 'debil')) }
        return $r
    }
    if ($p -match '^src/docs/Docusaurus/(.+\.md)$') { [void]$r.Add((New-D ('docs/Docusaurus/' + $Matches[1]) 'Build-Setup: docs\Docusaurus\*.md' 'fuerte')); return $r }
    if ($p -match '^src/docs/ontologia/(.+)$') { [void]$r.Add((New-D ('docs/ontologia/' + $Matches[1]) 'Build-Setup: docs\ontologia' 'fuerte')); return $r }
    if ($p -match '^src/docs/agent-context/(.+)$') { [void]$r.Add((New-D ('docs/agent-context/' + $Matches[1]) 'Sync-Dist: carpeta docs completa' 'debil')); return $r }
    if ($p -match '^docs/ontologia/(.+)$') {
        $rel = $Matches[1]
        [void]$r.Add((New-D ('docs/ontologia/' + $rel) 'Sync-Dist: carpeta docs (raiz del repo docs\ontologia)' 'debil'))
        if ($rel -match '^(algebra_lineal|excel|neven)/') { [void]$r.Add((New-D ('ontology/' + $rel) 'Sync-Dist: carpeta ontology (origen docs\ontologia)' 'debil')) }
        return $r
    }
    if ($p -eq 'docs/COMO_AGREGAR_LIBROS.md') { [void]$r.Add((New-D 'docs/COMO_AGREGAR_LIBROS.md' 'Sync-Dist: carpeta docs completa' 'debil')); return $r }
    if ($p -match '^src/Install/ontology/(.+)$') { [void]$r.Add((New-D ('ontology/' + $Matches[1]) 'Sync-Dist: carpeta ontology' 'debil')); return $r }
    if ($p -match '^src/ontology/(.+)$') { [void]$r.Add((New-D ('ontology/' + $Matches[1]) 'Sync-Dist: carpeta ontology' 'debil')); return $r }
    if ($p -match '^src/Install/data/(.+)$') { [void]$r.Add((New-D ('data/' + $Matches[1]) 'Install-NEVEN: data (sin .duckdb/.wal)' 'debil')); return $r }
    if ($p -match '^src/Install/functions/(.+)$') { [void]$r.Add((New-D ('functions/' + $Matches[1]) 'Build-Setup: Install\functions -> functions' 'fuerte')); return $r }
    if ($p -match '^src/libreria/(R|JULIA|PYTHON)/(.+)$') {
        $d = $Matches[1]; $rel = $Matches[2]; $ext = [IO.Path]::GetExtension($rel).ToLower()
        if ($rel -notmatch '/' -and (($d -eq 'R' -and $ext -eq '.r') -or ($d -eq 'JULIA' -and $ext -eq '.jl') -or ($d -eq 'PYTHON' -and $ext -eq '.py'))) {
            [void]$r.Add((New-D ('functions/' + $rel) 'Install-NEVEN: libreria\R|JULIA|PYTHON -> functions' 'fuerte'))
        }
        [void]$r.Add((New-D ('libreria/' + $d + '/' + $rel) 'Build-Setup/NSI: libreria\R|JULIA|Python -> libreria' 'fuerte'))
        return $r
    }
    if ($p -match '^src/libreria/DOCUMENTACION/R/(.+)$') { [void]$r.Add((New-D ('libreria/DOCUMENTACION/R/' + $Matches[1]) 'Build-Setup/Install-NEVEN: PDF de referencias R' 'fuerte')); return $r }
    if ($p -match '^src/libreria/EJEMPLOS/(.+)$') { [void]$r.Add((New-D ('examples/' + $Matches[1]) 'Sync-Dist/Install-NEVEN: carpeta examples' 'debil')); return $r }
    if ($p -match '^src/Install/prompts/(.+)$') {
        $rel = $Matches[1]; $s = 'debil'; if ($rel -match '\.txt$') { $s = 'fuerte' }
        [void]$r.Add((New-D ('prompts/' + $rel) 'Install-NEVEN: prompts\*.txt; NSI: prompts' $s)); return $r
    }
    if ($p -match '^src/Install/(neven-languages\.json|packages-manifest\.json)$') { [void]$r.Add((New-D $Matches[1] 'NSI/Install-NEVEN: fichero de la raiz' 'fuerte')); return $r }
    if ($p -eq 'src/Install/neven-config.template.json') { [void]$r.Add((New-D 'neven-config.json' 'NSI/Install-NEVEN: neven-config.json (plantilla en el repo)' 'fuerte')); return $r }
    if ($p -match '^src/Install/(Install-NEVEN\.ps1|Set-InstallPermissions\.ps1|Repair-NEVENTaskPane\.ps1)$') { [void]$r.Add((New-D $Matches[1] 'NSI: script del instalador en la raiz' 'fuerte')); return $r }
    if ($p -match '^src/Install/(Uninstall-NEVEN\.(ps1|cmd))$') { [void]$r.Add((New-D $Matches[1] 'desinstalador (sin File explicito en NSI)' 'debil')); return $r }
    if ($p -match '^src/skills/neven-crear-funcion/(.+)$') {
        # f359197: SKILL para el agente del usuario; Build-Setup, Sync-Dist, NSI e Install-NEVEN lo copian sin cache ni pruebas
        $rel = $Matches[1]; $parts = $rel.Split('/'); $nm = $parts[$parts.Count - 1]; $skip = $false
        if ($parts.Count -gt 1) { foreach ($d in $parts[0..($parts.Count - 2)]) { if (@('__pycache__', '.pytest_cache', 'tests') -contains $d) { $skip = $true } } }
        if ($nm -match '\.(pyc|pyo|orig|bak|log|tmp)$' -or $nm -like 'test_*' -or $nm -eq 'conftest.py') { $skip = $true }
        if (-not $skip) { [void]$r.Add((New-D ('skills/neven-crear-funcion/' + $rel) 'Build-Setup/Sync-Dist/NSI/Install-NEVEN: SKILL neven-crear-funcion -> skills' 'fuerte')); return $r }
    }
    if ($p -match '^src/(skills|AgentService|Audiobook|scripts|tools|functions)/(.+)$') { [void]$r.Add((New-D ($Matches[1] + '/' + $Matches[2]) 'ningun instalador copia esta carpeta' 'noinst')); return $r }
    if ($p -match '^src/libreria/([^/]+)$') { [void]$r.Add((New-D ('functions/' + $Matches[1]) 'ningun instalador copia este fichero suelto' 'noinst')); return $r }
    return $r
}
$dest = @{}      # clave minuscula -> lista de @{Repo;Rule;Str}
$repoDests = @{} # ruta repo -> lista de dests
foreach ($p in $tracked) {
    $ds = Get-Dests $p
    if ($ds.Count -eq 0) { continue }
    if (-not [IO.File]::Exists((RepoFull $p))) { continue }
    $repoDests[$p] = $ds
    foreach ($d in $ds) {
        $k = $d.Dest.ToLower()
        if (-not $dest.ContainsKey($k)) { $dest[$k] = New-Object System.Collections.ArrayList }
        [void]$dest[$k].Add(@{ Repo = $p; Rule = $d.Rule; Str = $d.Str })
    }
}
# indice de contenido actual del repo (sha1 blob LF) para localizar copias bajo otra ruta
$curBlob = @{}
foreach ($p in $tracked) {
    if ($p -notmatch '^(src|docs)/') { continue }
    $fp = RepoFull $p; if (-not [IO.File]::Exists($fp)) { continue }
    $fi = New-Object IO.FileInfo $fp; if ($fi.Length -gt 60MB) { continue }
    $b = [IO.File]::ReadAllBytes($fp); if (IsText $b) { $b = NormLF $b }
    $k = GitBlob $b
    if (-not $curBlob.ContainsKey($k)) { $curBlob[$k] = $p }
}

$byName = @{}
foreach ($p in $tracked) { if ($p -match '^(src|docs)/') { $k = [IO.Path]::GetFileName($p).ToLower(); if (-not $byName.ContainsKey($k)) { $byName[$k] = New-Object System.Collections.ArrayList }; [void]$byName[$k].Add($p) } }

# ---------------------------------------------------------------- exclusiones (datos de ejecucion / usuario / copias de seguridad)
$ExclDirs = @(
    @{ Rx = '(^|/)__pycache__$'; Why = 'cache de Python' },
    @{ Rx = '(^|/)(\.hypothesis|\.pytest_cache)$'; Why = 'cache de pruebas' },
    @{ Rx = '(^|/)\.git$'; Why = 'repositorio git anidado (presentaciones)' },
    @{ Rx = '(^|/)backups$'; Why = 'copias de seguridad (carpetas backups)' },
    @{ Rx = '^tools/marker-venv$'; Why = 'entorno virtual marker (tools\marker-venv)' },
    @{ Rx = '^logs$'; Why = 'logs' }, @{ Rx = '^crashes$'; Why = 'crashes' }, @{ Rx = '^certs$'; Why = 'certificados' },
    @{ Rx = '^temp$'; Why = 'temp' }, @{ Rx = '^workspace$'; Why = 'workspace (HTML generados)' },
    @{ Rx = '^uploads$'; Why = 'datos de usuario (uploads)' }, @{ Rx = '^output$'; Why = 'datos de usuario (output)' },
    @{ Rx = '^projects$'; Why = 'datos de usuario (projects)' }, @{ Rx = '^user-charts$'; Why = 'datos de usuario (user-charts)' },
    @{ Rx = '^models$'; Why = 'modelos descargados' }, @{ Rx = '^backup$'; Why = 'copias de seguridad de despliegues' },
    @{ Rx = '^webview2-data$'; Why = 'cache WebView2' }, @{ Rx = '^external$'; Why = 'clon externo (anyplot, gitlink)' },
    @{ Rx = '^bridge$'; Why = 'estado del visor en ejecucion' }, @{ Rx = '^graphics$'; Why = 'graficos generados' },
    @{ Rx = '^notebooks$'; Why = 'notebooks de usuario' }
)
$ExclFiles = @(
    @{ Rx = '\.(log|pid|pyc|tmp)$'; Why = 'log/pid/temporal' },
    @{ Rx = '\.bak(\.|$|_|\d)'; Why = 'copia de seguridad (.bak)' },
    @{ Rx = '^~\$'; Why = 'fichero de bloqueo de Office (~$)' },
    @{ Rx = '\.(backup|full_backup)(\.|$)'; Why = 'copia de seguridad' },
    @{ Rx = '_backup\.|_old\.|\.old$'; Why = 'copia de seguridad (_backup/_OLD)' },
    @{ Rx = '^(packages-status-cache\.json|neven_julia\.version)$'; Why = 'cache/estado por maquina' },
    @{ Rx = '\.(duckdb|wal)$'; Why = 'base de datos de ejecucion' },
    @{ Rx = '^data/(sim_results_.*|index_log\.txt)$'; Why = 'resultados de usuario (data)' }
)
function ExclDirWhy([string]$relDir) { foreach ($e in $ExclDirs) { if ($relDir -match $e.Rx) { return $e.Why } }; return $null }
function ExclFileWhy([string]$rel) {
    $n = $rel.Substring($rel.LastIndexOf('/') + 1)
    foreach ($e in $ExclFiles) { if ($rel -match $e.Rx -or $n -match $e.Rx) { return $e.Why } }
    return $null
}
function UserFnWhy([string]$rel) {
    if ($rel -match '^functions/(usr_|UC_|probar_)') { return 'funcion de usuario (usr_*/UC_*/probar_*), sin regla de instalador' }
    return $null
}

# ---------------------------------------------------------------- recorrido de produccion con poda
$prodFiles = New-Object System.Collections.ArrayList
$excluidos = @{}   # motivo -> @{N;Bytes;Ej}
function AddExcl([string]$why, [string]$ex, [long]$bytes, [int]$n) {
    if (-not $excluidos.ContainsKey($why)) { $excluidos[$why] = @{ N = 0; Bytes = 0L; Ej = New-Object System.Collections.ArrayList } }
    $excluidos[$why].N += $n; $excluidos[$why].Bytes += $bytes
    if ($excluidos[$why].Ej.Count -lt 6) { [void]$excluidos[$why].Ej.Add($ex) }
}
function CountDir([string]$full) {
    $n = 0; $by = 0L
    try {
        foreach ($f in [IO.Directory]::EnumerateFiles($full, '*', [IO.SearchOption]::AllDirectories)) {
            $n++; try { $by += (New-Object IO.FileInfo $f).Length } catch { }
        }
    } catch { }
    return @($n, $by)
}
$stack = New-Object System.Collections.Stack
$stack.Push('')
while ($stack.Count -gt 0) {
    $rd = [string]$stack.Pop()
    $full = if ($rd) { $ProdRoot + '\' + $rd.Replace('/', '\') } else { $ProdRoot }
    try { $dirs = @([IO.Directory]::EnumerateDirectories($full)) } catch { $dirs = @() }
    foreach ($d in $dirs) {
        $name = Split-Path $d -Leaf
        $rel = if ($rd) { $rd + '/' + $name } else { $name }
        $why = ExclDirWhy $rel.ToLower()
        if ($why) { $c = CountDir $d; AddExcl $why ($rel + '/') $c[1] $c[0]; continue }
        $stack.Push($rel)
    }
    try { $files = @([IO.Directory]::EnumerateFiles($full)) } catch { $files = @() }
    foreach ($f in $files) {
        $name = Split-Path $f -Leaf
        $rel = if ($rd) { $rd + '/' + $name } else { $name }
        $fi = New-Object IO.FileInfo $f
        $why = ExclFileWhy $rel.ToLower()
        if ($why) { AddExcl $why $rel $fi.Length 1; continue }
        [void]$prodFiles.Add(@{ Rel = $rel; Full = $f; Info = $fi })
    }
}
$prodKeys = @{}; foreach ($pf in $prodFiles) { $prodKeys[$pf.Rel.ToLower()] = $true }

# ---------------------------------------------------------------- clasificacion
$Bins = @('NEVEN64.xll', 'NEVENRibbon.dll', 'ControlR.exe', 'ControlJulia.exe', 'ControlPython.exe', 'NEVEN-SIM.xll')
$SinFuente = @('NEVEN Studio.vbs', 'NEVEN_studio.ico')   # NSI/Sync-Dist los instalan desde Dist (no versionado)
$rows = New-Object System.Collections.ArrayList
$binRows = New-Object System.Collections.ArrayList
$noAnalizado = 0
function Folder([string]$rel) { $i = $rel.IndexOf('/'); if ($i -lt 0) { return '(raiz)' }; return $rel.Substring(0, $i) }
function MasterOf($hits) { foreach ($h in $hits) { if ($masterSet.ContainsKey($h.C)) { return $true } }; return $false }

foreach ($pf in $prodFiles) {
    $rel = $pf.Rel; $key = $rel.ToLower(); $fi = $pf.Info
    if ($Bins -contains $rel) { continue }   # binarios van a binarios.csv
    $row = [ordered]@{
        RutaProd = $rel; Carpeta = (Folder $rel); Clase = ''; Detalle = ''; Regla = ''; Fuerza = ''; FuenteRepo = '';
        BytesProd = $fi.Length; BytesRepo = ''; SHA256Prod = ''; SHA256Repo = ''; SHA256ProdLF = ''; SHA256RepoLF = '';
        MtimeProd = (Short $fi.LastWriteTime); MtimeRepo = ''; UltimoCommitRepo = ''; RepoConCambiosSinCommit = '';
        BomProd = ''; BomRepo = ''; Coincide = ''; Manifest = ''; Riesgo = ''
    }
    try { $pb = [IO.File]::ReadAllBytes($pf.Full) } catch { $row.Clase = 'ilegible'; $row.Detalle = $_.Exception.Message; [void]$rows.Add([pscustomobject]$row); continue }
    $ptext = IsText $pb
    $pbl = if ($ptext) { NormLF $pb } else { $pb }
    $row.SHA256Prod = Sha256Of $pb; $row.SHA256ProdLF = Sha256Of $pbl; $row.BomProd = HasBom $pb
    $blobLF = GitBlob $pbl; $blobRaw = GitBlob $pb
    $hits = @(); if ($hist.ContainsKey($blobLF)) { $hits += @($hist[$blobLF]) }; if ($blobRaw -ne $blobLF -and $hist.ContainsKey($blobRaw)) { $hits += @($hist[$blobRaw]) }
    $mk = $null; if ($man.ContainsKey($key) -and $man[$key].ContainsKey($row.SHA256Prod.ToUpper())) { $mk = $man[$key][$row.SHA256Prod.ToUpper()] }
    if ($mk) { $row.Manifest = $mk }
    if ($hits.Count -gt 0) {
        $h0 = @($hits | Sort-Object { $_.D } -Descending)[0]
        $row.Coincide = ('{0} {1} {2}{3}' -f $h0.C.Substring(0, 7), (Short $h0.D), $h0.P, $(if (MasterOf $hits) { ' [master]' } else { ' [solo otras ramas]' }))
    }

    # candidatos por regla
    $cands = @(); if ($dest.ContainsKey($key)) { $cands = @($dest[$key]) }
    $inst = @($cands | Where-Object { $_.Str -ne 'noinst' })
    $noinst = @($cands | Where-Object { $_.Str -eq 'noinst' })
    $pool = if ($inst.Count -gt 0) { $inst } else { $noinst }

    if ($SinFuente -contains $rel) {
        $row.Clase = 'e'; $row.Regla = 'NSI/Sync-Dist: se instala desde Dist (no versionado)'; $row.Fuerza = 'fuerte'
        $row.Detalle = 'sin fuente versionada: Dist\ esta en .gitignore y se rellena desde C:\NEVEN'; $row.Riesgo = 'medio'
        [void]$rows.Add([pscustomobject]$row); continue
    }
    if ($pool.Count -eq 0) {
        $uw = UserFnWhy $rel
        if ($uw) { AddExcl $uw $rel $fi.Length 1; continue }
        $row.Clase = 'g'; $row.Regla = 'ninguna'
        $under = if ($curBlob.ContainsKey($blobLF)) { $curBlob[$blobLF] } else { $null }
        if ($under) { $row.Detalle = 'contenido identico (LF) a ' + $under + ' del repo, pero ninguna regla lo instala aqui'; $row.FuenteRepo = $under; $row.Riesgo = 'bajo' }
        elseif ($hits.Count -gt 0) { $row.Detalle = 'el contenido existio en el repo (historial) pero ya no esta en HEAD'; $row.Riesgo = 'medio' }
        elseif ($rel -match '^docs/ontologia/(checkpoints|page_index)/') { $row.Detalle = 'artefacto del indexador de libros (RAG) generado en la maquina; Sync-Dist copia docs completo'; $row.Riesgo = 'medio' }
        else {
            $row.Detalle = 'sin equivalente en el repo ni en su historial'; $row.Riesgo = 'alto'
            $bn = [IO.Path]::GetFileName($rel).ToLower()
            if ($byName.ContainsKey($bn)) { $row.Detalle += '; mismo nombre en el repo con otro contenido: ' + (($byName[$bn] | Select-Object -First 3) -join ' | ') }
            if ($rel -match '^(startup|functions|taskpane|prompts|docs|ontology|examples|libreria)/') { $row.Detalle += ' (dentro de una carpeta que instalan las reglas)' } else { $row.Riesgo = 'medio' }
        }
        [void]$rows.Add([pscustomobject]$row); continue
    }
    # elegir fuente: la que coincide en bytes, luego normalizada, luego la de regla fuerte
    $best = $null; $bestScore = -1; $bestInfo = $null
    foreach ($c in $pool) {
        $fp = RepoFull $c.Repo; $rb = [IO.File]::ReadAllBytes($fp); $rt = IsText $rb; $rbl = if ($rt) { NormLF $rb } else { $rb }
        $s = 0; if ((Sha256Of $rb) -eq $row.SHA256Prod) { $s = 4 } elseif ((Sha256Of $rbl) -eq $row.SHA256ProdLF) { $s = 3 } elseif ($c.Str -eq 'fuerte') { $s = 2 } else { $s = 1 }
        if ($s -gt $bestScore) { $bestScore = $s; $best = $c; $bestInfo = @{ B = $rb; BL = $rbl; Path = $fp } }
    }
    $row.FuenteRepo = $best.Repo; $row.Regla = $best.Rule; $row.Fuerza = $best.Str
    $rfi = New-Object IO.FileInfo $bestInfo.Path
    $row.BytesRepo = $rfi.Length; $row.MtimeRepo = Short $rfi.LastWriteTime
    $row.SHA256Repo = Sha256Of $bestInfo.B; $row.SHA256RepoLF = Sha256Of $bestInfo.BL; $row.BomRepo = HasBom $bestInfo.B
    if ($lastCommit.ContainsKey($best.Repo)) { $row.UltimoCommitRepo = Short $lastCommit[$best.Repo] }
    $row.RepoConCambiosSinCommit = $dirty.ContainsKey($best.Repo)
    if ($cands.Count -gt 1) { $row.Detalle = 'fuentes alternativas: ' + (($cands | ForEach-Object { $_.Repo } | Select-Object -Unique) -join '; ') }

    if ($rel -eq 'neven-config.json') {
        $row.Clase = 'c'; $row.Riesgo = 'bajo'
        $row.Detalle = 'configuracion por maquina; plantilla en el repo (esquema en config-esquema.txt)'
    } elseif ($row.SHA256Prod -eq $row.SHA256Repo) {
        $row.Clase = 'a'; $row.Riesgo = 'ninguno'
        if ($best.Str -eq 'noinst') { $row.Clase = 'g'; $row.Detalle = 'ningun instalador lo copia; contenido identico a ' + $best.Repo; $row.Riesgo = 'bajo' }
    } elseif ($row.SHA256ProdLF -eq $row.SHA256RepoLF) {
        $row.Clase = 'b'; $row.Riesgo = 'ninguno'; $row.Detalle = 'solo fin de linea'
        if ($best.Str -eq 'noinst') { $row.Clase = 'g'; $row.Detalle = 'ningun instalador lo copia; difiere solo en fin de linea de ' + $best.Repo; $row.Riesgo = 'bajo' }
    } else {
        if ($best.Str -eq 'noinst') {
            $row.Clase = 'g'; $row.Riesgo = 'medio'
            $row.Detalle = 'ningun instalador lo copia; contenido distinto de ' + $best.Repo + $(if ($hits.Count -gt 0) { ' (coincide con version anterior del repo)' } else { ' (sin version equivalente en el historial)' })
        } else {
            $isMaster = ($hits.Count -gt 0) -and (MasterOf $hits)
            if ($hits.Count -gt 0 -and $isMaster) {
                $row.Clase = 'd'; $row.Riesgo = 'medio'
                $row.Detalle = 'prod = version anterior del repo (' + $row.Coincide + '); HEAD es posterior'
            } elseif ($hits.Count -gt 0) {
                $row.Clase = 'e'; $row.Riesgo = 'medio'
                $br = (Invoke-G branch -a --contains $hits[0].C --format='%(refname:short)' | Select-Object -First 3) -join ', '
                $row.Detalle = 'contenido solo en ramas no integradas a master (' + $br + '); master no lo tiene'
            } elseif ($mk) {
                $row.Clase = 'e'; $row.Riesgo = 'medio'
                $row.Detalle = 'desplegado por la tarea ' + $mk + ' (manifest) sin commit equivalente en el repo'
            } else {
                $row.Clase = 'e'; $row.Riesgo = 'alto'
                $row.Detalle = 'contenido sin historial en el repo ni manifest: editado en produccion o copiado desde fuera'
                $ref = $rfi.LastWriteTime; $refTxt = 'fecha del fichero'; if ($lastCommit.ContainsKey($best.Repo)) { $ref = $lastCommit[$best.Repo]; $refTxt = 'ultimo commit' }
                if ($ref -gt $fi.LastWriteTime) { $row.Detalle += '; ' + $refTxt + ' del repo (' + (Short $ref) + ') posterior a la fecha de prod (' + (Short $fi.LastWriteTime) + ')' } else { $row.Detalle += '; fecha de prod (' + (Short $fi.LastWriteTime) + ') posterior al ' + $refTxt + ' del repo (' + (Short $ref) + ')' }
            }
        }
    }
    [void]$rows.Add([pscustomobject]$row)
}

# clase f: ficheros del repo con regla de instalador cuyo destino no existe en produccion
$fRows = New-Object System.Collections.ArrayList
foreach ($p in ($repoDests.Keys | Sort-Object)) {
    $ds = @($repoDests[$p] | Where-Object { $_.Str -ne 'noinst' })
    if ($ds.Count -eq 0) { continue }
    $any = $false
    foreach ($d in $ds) { if ($prodKeys.ContainsKey($d.Dest.ToLower()) -or $Bins -contains $d.Dest) { $any = $true } }
    if ($any) { continue }
    if ([IO.Path]::GetFileName($p) -match '^~\$') { continue }
    $d0 = $ds | Sort-Object { if ($_.Str -eq 'fuerte') { 0 } else { 1 } } | Select-Object -First 1
    if ((ExclFileWhy $d0.Dest.ToLower()) -or (ExclDirWhy (Split-Path $d0.Dest.ToLower() -Parent).Replace('\', '/'))) { continue }
    $str = $d0.Str; $cat = ($ds | ForEach-Object { $_.Dest } | Select-Object -First 2) -join ' | '
    $rowf = [ordered]@{
        RutaProd = $d0.Dest; Carpeta = (Folder $d0.Dest); Clase = 'f'; Detalle = 'en repo, instalado por regla, ausente en produccion'; Regla = $d0.Rule; Fuerza = $str; FuenteRepo = $p;
        BytesProd = ''; BytesRepo = (New-Object IO.FileInfo (RepoFull $p)).Length; SHA256Prod = ''; SHA256Repo = ''; SHA256ProdLF = ''; SHA256RepoLF = '';
        MtimeProd = ''; MtimeRepo = ''; UltimoCommitRepo = $(if ($lastCommit.ContainsKey($p)) { Short $lastCommit[$p] } else { '' }); RepoConCambiosSinCommit = $dirty.ContainsKey($p);
        BomProd = ''; BomRepo = ''; Coincide = ''; Manifest = ''; Riesgo = $(if ($str -eq 'fuerte') { 'medio' } else { 'bajo' })
    }
    [void]$fRows.Add([pscustomobject]$rowf)
}
$all = @($rows) + @($fRows)
Write-Csv 'comparacion.csv' $all

# ---------------------------------------------------------------- binarios
$buildNames = @{}
foreach ($n in $Bins) { $buildNames[$n] = New-Object System.Collections.ArrayList }
$roots = @($RepoRoot)
$par = Split-Path $RepoRoot -Parent
foreach ($d in (Get-ChildItem $par -Directory -Filter 'NEVEN_wt*' -ErrorAction SilentlyContinue)) { $roots += $d.FullName }
foreach ($root in $roots) {
    foreach ($n in $Bins) {
        foreach ($f in (Get-ChildItem -Path $root -Recurse -File -Filter $n -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch '\\\.git\\' })) {
            [void]$buildNames[$n].Add($f)
        }
    }
}
$cppDate = @{}; $cppHash = @{}
$srcSets = @{
    'NEVEN64.xll'       = @('src/Core', 'src/Common', 'src/PB', 'src/CMakeLists.txt')
    'NEVENRibbon.dll'   = @('src/Ribbon', 'src/Common', 'src/CMakeLists.txt')
    'ControlR.exe'      = @('src/ControlR', 'src/Common', 'src/PB', 'src/CMakeLists.txt')
    'ControlJulia.exe'  = @('src/ControlJulia', 'src/Common', 'src/PB', 'src/CMakeLists.txt')
    'ControlPython.exe' = @('src/ControlPython', ':(exclude)src/ControlPython/startup', 'src/Common', 'src/PB', 'src/CMakeLists.txt')
    'NEVEN-SIM.xll'     = @('src/NEVEN-SIM', ':(exclude)src/NEVEN-SIM/tests', 'src/Common', 'src/CMakeLists.txt')
}
foreach ($n in $Bins) {
    $o = Invoke-G log -1 '--format=%h|%cI' '--' @($srcSets[$n]) | Select-Object -First 1
    if ($o) { $pp = $o.Split('|'); $cppHash[$n] = $pp[0]; $cppDate[$n] = [DateTimeOffset]::Parse($pp[1], $inv).LocalDateTime } else { $cppHash[$n] = ''; $cppDate[$n] = $null }
}
foreach ($n in $Bins) {
    $full = Join-Path $ProdRoot $n
    if (-not [IO.File]::Exists($full)) { [void]$binRows.Add([pscustomobject][ordered]@{ Binario = $n; EnProd = $false }); continue }
    $fi = New-Object IO.FileInfo $full
    $h = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash
    $ver = try { [Diagnostics.FileVersionInfo]::GetVersionInfo($full).FileVersion } catch { '' }
    $same = New-Object System.Collections.ArrayList; $othersN = 0
    foreach ($f in $buildNames[$n]) {
        $hh = try { (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash } catch { '' }
        if ($hh -eq $h) { [void]$same.Add($f.FullName + ' (' + (Short $f.LastWriteTime) + ')') } else { $othersN++ }
    }
    $mfh = New-Object System.Collections.ArrayList
    if ($man.ContainsKey($n.ToLower()) -and $man[$n.ToLower()].ContainsKey($h.ToUpper())) { [void]$mfh.Add($man[$n.ToLower()][$h.ToUpper()]) }
    $cd = $cppDate[$n]
    $rel2 = ''
    if ($cd) { $rel2 = if ($fi.LastWriteTime -lt $cd) { 'binario anterior al ultimo commit de su fuente C++ (' + $cppHash[$n] + ' ' + (Short $cd) + ')' } else { 'binario posterior al ultimo commit de su fuente C++ (' + $cppHash[$n] + ' ' + (Short $cd) + ')' } }
    [void]$binRows.Add([pscustomobject][ordered]@{
        Binario = $n; EnProd = $true; Bytes = $fi.Length; SHA256 = $h; Modificado = (Short $fi.LastWriteTime); FileVersion = $ver
        BuildConMismoHash = $(if ($same.Count) { '' + $same.Count + ' copia(s); p.ej. ' + ($same[0]) } else { 'ninguno' }); TareaDeBuild = $(if ($same.Count -and $same[0] -match '\\.agents\\tasks\\([^\\]+)\\') { $Matches[1] } else { '' }); OtrosBuildsEncontrados = $othersN
        ManifestDespliegue = ($mfh -join ','); FechaVsFuente = $rel2
    })
}
Write-Csv 'binarios.csv' $binRows

# ---------------------------------------------------------------- excluidos
$ex = foreach ($k in ($excluidos.Keys | Sort-Object)) { [pscustomobject][ordered]@{ Motivo = $k; Ficheros = $excluidos[$k].N; Bytes = $excluidos[$k].Bytes; Ejemplos = ($excluidos[$k].Ej -join ' | ') } }
Write-Csv 'excluidos.csv' $ex

# ---------------------------------------------------------------- config: esquema frente a plantilla (sin valores)
function Flat($o, [string]$pre, $acc) {
    if ($null -eq $o) { [void]$acc.Add($pre); return }
    if ($o -is [System.Management.Automation.PSCustomObject]) {
        foreach ($pr in $o.PSObject.Properties) { Flat $pr.Value ($(if ($pre) { $pre + '.' + $pr.Name } else { $pr.Name })) $acc }
    } elseif ($o -is [System.Collections.IEnumerable] -and $o -isnot [string]) { [void]$acc.Add($pre + '[]') }
    else { [void]$acc.Add($pre) }
}
$cfg = New-Object System.Text.StringBuilder
function KeysOf([string]$path) {
    $acc = New-Object System.Collections.ArrayList
    try { Flat (Get-Content -LiteralPath $path -Raw | ConvertFrom-Json) '' $acc } catch { return $null }
    return @($acc)
}
$tpl = KeysOf (RepoFull 'src/Install/neven-config.template.json')
$prd = KeysOf (Join-Path $ProdRoot 'neven-config.json')
[void]$cfg.AppendLine('neven-config.json: claves de produccion frente a src/Install/neven-config.template.json (solo nombres de clave, sin valores)')
if ($tpl -and $prd) {
    $onlyTpl = @($tpl | Where-Object { $prd -notcontains $_ }); $onlyPrd = @($prd | Where-Object { $tpl -notcontains $_ })
    [void]$cfg.AppendLine(('claves plantilla: {0}; claves produccion: {1}; comunes: {2}' -f $tpl.Count, $prd.Count, ($tpl.Count - $onlyTpl.Count)))
    [void]$cfg.AppendLine('--- solo en la plantilla (faltan en produccion):'); foreach ($k in $onlyTpl) { [void]$cfg.AppendLine('  ' + $k) }
    [void]$cfg.AppendLine('--- solo en produccion (no estan en la plantilla):'); foreach ($k in $onlyPrd) { [void]$cfg.AppendLine('  ' + $k) }
} else { [void]$cfg.AppendLine('no se pudo analizar alguno de los JSON') }
$sim = KeysOf (Join-Path $ProdRoot 'neven-sim-config.json')
[void]$cfg.AppendLine(''); [void]$cfg.AppendLine('neven-sim-config.json (produccion; no hay plantilla en el repo): claves')
foreach ($k in @($sim)) { [void]$cfg.AppendLine('  ' + $k) }
Write-Out 'config-esquema.txt' $cfg.ToString()

# ---------------------------------------------------------------- startup.r
$sr = New-Object System.Text.StringBuilder
$repoSr = @($tracked | Where-Object { $_ -match '(^|/)startup\.r$' })
[void]$sr.AppendLine('startup.r: repositorio frente a produccion (sin decidir cual prevalece)')
[void]$sr.AppendLine('copias de startup.r versionadas en el repo: ' + ($repoSr -join ', '))
$prodSr = Join-Path $ProdRoot 'startup\startup.r'
$cmpSr = $null; foreach ($c in $repoSr) { if ($c -eq 'src/startup/startup.r') { $cmpSr = $c } }
if (-not $cmpSr -and $repoSr.Count) { $cmpSr = $repoSr[0] }
if ($cmpSr -and [IO.File]::Exists($prodSr)) {
    $rp = RepoFull $cmpSr
    $pfi = New-Object IO.FileInfo $prodSr; $rfi = New-Object IO.FileInfo $rp
    $pb = [IO.File]::ReadAllBytes($prodSr); $rb = [IO.File]::ReadAllBytes($rp)
    [void]$sr.AppendLine(('repo : {0}  {1} bytes  mtime {2}  ultimo commit {3}  SHA256 {4}  BOM {5}' -f $cmpSr, $rfi.Length, (Short $rfi.LastWriteTime), $(if ($lastCommit.ContainsKey($cmpSr)) { Short $lastCommit[$cmpSr] } else { '?' }), (Sha256Of $rb), (HasBom $rb)))
    [void]$sr.AppendLine(('prod : startup\startup.r  {0} bytes  mtime {1}  SHA256 {2}  BOM {3}' -f $pfi.Length, (Short $pfi.LastWriteTime), (Sha256Of $pb), (HasBom $pb)))
    $bl = GitBlob (NormLF $pb); $bh = if ($hist.ContainsKey($bl)) { $hist[$bl] } else { $null }
    if ($bh) { $h0 = @($bh | Sort-Object { $_.D } -Descending)[0]; [void]$sr.AppendLine(('el contenido de produccion coincide con la version del commit {0} ({1}) de {2}{3}' -f $h0.C.Substring(0, 7), (Short $h0.D), $h0.P, $(if (MasterOf $bh) { ' [master]' } else { ' [solo otras ramas]' }))) }
    else { [void]$sr.AppendLine('el contenido de produccion NO coincide con ninguna version del historial (todas las ramas)') }
    $br = GitBlob (NormLF $rb)
    [void]$sr.AppendLine('prod con fin de linea: ' + $(if ($pb -contains 13) { 'CRLF/CR' } else { 'LF' }) + '; repo: ' + $(if ($rb -contains 13) { 'CRLF/CR' } else { 'LF' }))
    $tmp = Join-Path $env:TEMP ('neven_cmp_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force (Join-Path $tmp 'repo'), (Join-Path $tmp 'prod') | Out-Null
    [IO.File]::WriteAllBytes((Join-Path $tmp 'repo\startup.r'), $rb)
    [IO.File]::WriteAllBytes((Join-Path $tmp 'prod\startup.r'), $pb)
    Push-Location $tmp
    $stat = & git -c core.quotepath=off diff --no-index --ignore-space-at-eol --shortstat -- repo/startup.r prod/startup.r 2>$null
    $num = & git -c core.quotepath=off diff --no-index --ignore-space-at-eol --numstat -- repo/startup.r prod/startup.r 2>$null
    $full = & git -c core.quotepath=off diff --no-index --ignore-space-at-eol -U3 -- repo/startup.r prod/startup.r 2>$null
    Pop-Location
    $hunks = @($full | Where-Object { $_ -match '^@@ ' })
    [void]$sr.AppendLine('diff (ignorando fin de linea; "-" = solo repo, "+" = solo produccion): ' + ($stat -join ' ').Trim())
    [void]$sr.AppendLine('numstat (+prod / -repo): ' + (($num -join ' ') -replace '\s+repo/startup.r.*$', ''))
    [void]$sr.AppendLine('bloques de diferencia: ' + $hunks.Count)
    foreach ($h in ($hunks | Select-Object -First 40)) { [void]$sr.AppendLine('  ' + $h) }
    Write-Out 'startup-r.diff' ('# diff -U3 sin fin de linea: a/repo = ' + $cmpSr + ' ; b/prod = C:\NEVEN\startup\startup.r' + "`n" + ($full -join "`n") + "`n")
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue} else { [void]$sr.AppendLine('no se pudo comparar (falta alguna de las dos copias)') }
foreach ($x in 'startup.r.backup', 'startup.r.full_backup') {
    $fp = Join-Path $ProdRoot ('startup\' + $x)
    if ([IO.File]::Exists($fp)) { $i = New-Object IO.FileInfo $fp; [void]$sr.AppendLine(('copia en prod: startup\{0}  {1} bytes  mtime {2}  SHA256 {3}' -f $x, $i.Length, (Short $i.LastWriteTime), (Get-FileHash -LiteralPath $fp -Algorithm SHA256).Hash)) }
}
Write-Out 'startup-r.txt' $sr.ToString()

# ---------------------------------------------------------------- versiones 'v3.2' / '2.0'
$verRx = '(?i)(NEVEN[ _-]?v?(2\.0|3\.2)\b)|(\bv(2\.0|3\.2)(\.\d+)?\b)|((version|versi.n|VIProductVersion|ProductVersion|PRODUCT_VERSION|FileVersion|APP_VERSION)[^\r\n]{0,25}\b(2\.0|3\.2)(\.\d+)*\b)|(\b(2\.0|3\.2)\.\d+\.\d+\b)|(-v(2\.0|3\.2)-)'
$verExclRx = '^(\.agents|\.kiro|android|\.worktrees)/|/ontologia/|/graficos/|\.(pdf|png|ico|bmp|xll|dll|exe|zip|duckdb|jsonl|svg|pb\.cc|pb\.h)$|^src/(Include|OfficeTypes)/|/vendor/|/node_modules/|\.min\.js$|^src/(Releases|Build)/'
$verRows = New-Object System.Collections.ArrayList
function ScanVersions([string]$path, [string]$full, [string]$ambito) {
    try { $lines = [IO.File]::ReadAllLines($full) } catch { return }
    for ($i = 0; $i -lt $lines.Length; $i++) {
        $ln = $lines[$i]; if ($ln.Length -gt 4000) { continue }
        $m = [regex]::Match($ln, $verRx)
        if ($m.Success) {
            $tok = if ($m.Value -match '3\.2') { '3.2' } else { '2.0' }
            $t = $ln.Trim(); if ($t.Length -gt 200) { $t = $t.Substring(0, 200) }
            [void]$verRows.Add([pscustomobject][ordered]@{ Ambito = $ambito; Version = $tok; Fichero = $path; Linea = $i + 1; Coincidencia = $m.Value.Trim(); Texto = $t })
        }
    }
}
foreach ($p in $tracked) {
    if ($p -match $verExclRx) { continue }
    $fp = RepoFull $p; if (-not [IO.File]::Exists($fp)) { continue }
    $fi = New-Object IO.FileInfo $fp; if ($fi.Length -gt 3MB) { continue }
    if ($p -notmatch '\.(md|txt|nsi|ps1|cmd|json|xml|html|htm|rc|cmake|cc|h|cpp|py|js|yaml|yml|tex|iss|vbs|r|jl|rtf)$|CMakeLists\.txt$') { continue }
    $amb = 'repo:' + $(if ($p -match '^src/Install/') { 'instalador' } elseif ($p -match '^(src/)?docs/|\.md$|\.html$|\.tex$|\.rtf$') { 'docs' } elseif ($p -match '^src/(Core|Common|Ribbon|Control|PB|Addin|NEVEN-SIM|CMake)') { 'fuente-C++' } else { 'otros' })
    ScanVersions $p $fp $amb
}
foreach ($pr in 'manifest.xml', 'neven-docs.html', 'Uninstall-NEVEN.ps1', 'neven-languages.json', 'packages-manifest.json') {
    $fp = Join-Path $ProdRoot $pr; if ([IO.File]::Exists($fp)) { ScanVersions ('PROD:' + $pr) $fp 'prod' }
}
foreach ($dd in 'docs', 'startup', 'prompts') {
    $dp = Join-Path $ProdRoot $dd
    foreach ($f in (Get-ChildItem $dp -Recurse -File -Include *.md, *.txt, *.py, *.html, *.R -ErrorAction SilentlyContinue | Where-Object { $_.Length -lt 3MB -and $_.FullName -notmatch '\\(ontologia|__pycache__)\\' -and $_.Name -notmatch '\.bak|backup' })) {
        ScanVersions ('PROD:' + $f.FullName.Substring($ProdRoot.Length + 1).Replace('\', '/')) $f.FullName 'prod'
    }
}
Write-Csv 'versiones.csv' $verRows

# ---------------------------------------------------------------- R: version medida y menciones de 4.4.1
$rv = New-Object System.Text.StringBuilder
[void]$rv.AppendLine('R medido (sin ejecutar R):')
$desc = Join-Path $RDir 'library\base\DESCRIPTION'
if ([IO.File]::Exists($desc)) { [void]$rv.AppendLine('  ' + $RDir + ': library\base\DESCRIPTION -> ' + ((Get-Content $desc | Where-Object { $_ -match '^(Version|Built):' }) -join ' / ')) }
foreach ($rd in (Get-ChildItem (Split-Path $RDir -Parent) -Directory -ErrorAction SilentlyContinue)) {
    $dll = Join-Path $rd.FullName 'bin\x64\R.dll'
    $vv = if ([IO.File]::Exists($dll)) { [Diagnostics.FileVersionInfo]::GetVersionInfo($dll).FileVersion } else { '(sin R.dll)' }
    [void]$rv.AppendLine(('  carpeta instalada: {0}  R.dll FileVersion {1}' -f $rd.FullName, $vv))
}
$cfgp = Join-Path $ProdRoot 'neven-config.json'
if ([IO.File]::Exists($cfgp)) {
    foreach ($l in (Get-Content -LiteralPath $cfgp)) { if ($l -match '(?i)r_home|rhome|r_version|r_path|"r"') { [void]$rv.AppendLine('  neven-config.json: ' + $l.Trim()) } }
}
$rvRows = New-Object System.Collections.ArrayList
function ScanR([string]$path, [string]$full, [string]$ambito) {
    try { $lines = [IO.File]::ReadAllLines($full) } catch { return }
    for ($i = 0; $i -lt $lines.Length; $i++) {
        if ($lines[$i].Length -gt 4000) { continue }
        if ($lines[$i] -match '4\.4\.1') {
            $t = $lines[$i].Trim(); if ($t.Length -gt 200) { $t = $t.Substring(0, 200) }
            [void]$rvRows.Add([pscustomobject][ordered]@{ Ambito = $ambito; Fichero = $path; Linea = $i + 1; Texto = $t })
        }
    }
}
foreach ($p in $tracked) {
    if ($p -match '/ontologia/|/graficos/|\.(pdf|png|ico|bmp|xll|dll|exe|zip|duckdb|jsonl|svg)$|^android/|\.worktrees/|/vendor/') { continue }
    $fp = RepoFull $p; if (-not [IO.File]::Exists($fp)) { continue }
    $fi = New-Object IO.FileInfo $fp; if ($fi.Length -gt 3MB) { continue }
    if ($p -notmatch '\.(md|txt|nsi|ps1|cmd|json|xml|html|htm|rc|cmake|cc|h|cpp|py|js|yaml|yml|tex|r|jl|rtf|toml|cfg|ini)$|CMakeLists\.txt$|\.gitignore$') { continue }
    $amb = if ($p -match '^(\.agents)/') { 'repo:.agents (historial de tareas)' } elseif ($p -match '^\.kiro/') { 'repo:.kiro' } elseif ($p -match '\.(md|html|tex|rtf)$') { 'repo:docs' } else { 'repo:codigo/instalador' }
    ScanR $p $fp $amb
}
foreach ($dd in 'docs', 'startup', 'prompts', 'taskpane', 'functions') {
    $dp = Join-Path $ProdRoot $dd
    foreach ($f in (Get-ChildItem $dp -Recurse -File -Include *.md, *.txt, *.py, *.html, *.R, *.json, *.js -ErrorAction SilentlyContinue | Where-Object { $_.Length -lt 3MB -and $_.FullName -notmatch '\\(ontologia|__pycache__|\.hypothesis|\.pytest_cache|tests)\\' -and $_.Name -notmatch '\.bak|backup' })) {
        ScanR ('PROD:' + $f.FullName.Substring($ProdRoot.Length + 1).Replace('\', '/')) $f.FullName 'prod'
    }
}
[void]$rv.AppendLine('')
[void]$rv.AppendLine('menciones de 4.4.1 por ambito:')
foreach ($g in ($rvRows | Group-Object Ambito | Sort-Object Name)) { [void]$rv.AppendLine(('  {0}: {1} lineas en {2} ficheros' -f $g.Name, $g.Count, ($g.Group | Select-Object -ExpandProperty Fichero -Unique).Count)) }
[void]$rv.AppendLine('')
[void]$rv.AppendLine('detalle (fichero:linea  texto), sin repo:.agents:')
foreach ($r in ($rvRows | Where-Object { $_.Ambito -notlike 'repo:.agents*' })) { [void]$rv.AppendLine(('{0}:{1}  {2}' -f $r.Fichero, $r.Linea, $r.Texto)) }
Write-Out 'r-version.txt' $rv.ToString()
Write-Csv 'r-menciones-441.csv' $rvRows

# ---------------------------------------------------------------- skills\neven-crear-funcion
$sk = New-Object System.Collections.ArrayList
$seen = @{}
foreach ($r in $rows) {
    if ($r.RutaProd -notmatch '^skills/neven-crear-funcion/') { continue }
    $seen[$r.RutaProd.ToLower()] = $true
    $st = switch ($r.Clase) { 'a' { 'identico' } 'g' { if ($r.SHA256Prod -eq $r.SHA256Repo) { 'identico' } elseif ($r.SHA256ProdLF -eq $r.SHA256RepoLF -and $r.SHA256Repo) { 'solo fin de linea' } elseif ($r.FuenteRepo) { 'distinto' } else { 'solo en produccion' } } default { $r.Clase } }
    [void]$sk.Add([pscustomobject][ordered]@{ Ruta = $r.RutaProd; Estado = $st; BytesProd = $r.BytesProd; BytesRepo = $r.BytesRepo; Detalle = $r.Detalle })
}
foreach ($p in $tracked) {
    if ($p -match '^src/skills/neven-crear-funcion/(.+)$') {
        $rel = 'skills/neven-crear-funcion/' + $Matches[1]
        if (-not $seen.ContainsKey($rel.ToLower())) { [void]$sk.Add([pscustomobject][ordered]@{ Ruta = $rel; Estado = 'solo en repo'; BytesProd = ''; BytesRepo = (New-Object IO.FileInfo (RepoFull $p)).Length; Detalle = 'en src\skills, no existe en produccion (excluido si es dato de usuario)' }) }
    }
}
Write-Csv 'skills-neven-crear-funcion.csv' $sk

# ---------------------------------------------------------------- metadatos de version (instalador, manifiestos, recursos .rc, binarios)
$mv = New-Object System.Text.StringBuilder
[void]$mv.AppendLine('Metadatos de version (fichero:linea  texto)')
$mvFiles = @('src/Install/NEVEN-Setup.nsi', 'src/TaskPane/manifest.xml', 'src/AgentService/manifest.xml', 'src/CMakeLists.txt', 'src/Core/RJ2XCL.rc', 'src/Ribbon/RJ2XCLRibbon.rc', 'src/NEVEN-SIM/NEVEN-SIM.rc', 'src/Install/Build-Setup.ps1', 'src/Install/Build-Installers.ps1')
foreach ($f in $mvFiles) {
    $fp = RepoFull $f; if (-not [IO.File]::Exists($fp)) { continue }
    $ls = [IO.File]::ReadAllLines($fp)
    for ($i = 0; $i -lt $ls.Length; $i++) {
        if ($ls[$i] -match '(?i)(!define VERSION|VIProductVersion|"FileVersion"|"ProductVersion"|FILEVERSION|PRODUCTVERSION|<Version>|project\(NEVEN|-version |ZipName\s*=)') { [void]$mv.AppendLine(('{0}:{1}  {2}' -f $f, ($i + 1), $ls[$i].Trim())) }
    }
}
foreach ($f in 'manifest.xml') {
    $fp = Join-Path $ProdRoot $f
    foreach ($l in [IO.File]::ReadAllLines($fp)) { if ($l -match '<Version>') { [void]$mv.AppendLine(('PROD:{0}  {1}' -f $f, $l.Trim())) } }
}
[void]$mv.AppendLine('')
[void]$mv.AppendLine('FileVersion de los binarios de produccion:')
foreach ($b in $binRows) { [void]$mv.AppendLine(('  {0}: {1}' -f $b.Binario, $b.FileVersion)) }
$zip = Get-ChildItem (RepoFull 'src/Install') -Filter '*.zip' -ErrorAction SilentlyContinue
foreach ($z in $zip) { [void]$mv.AppendLine(('ZIP local no versionado: src/Install/{0} ({1} bytes, {2})' -f $z.Name, $z.Length, (Short $z.LastWriteTime))) }
Write-Out 'metadatos-version.txt' $mv.ToString()
# ---------------------------------------------------------------- resumen
$sb = New-Object System.Text.StringBuilder
function W([string]$s) { [void]$sb.AppendLine($s) }
W ('Comparar-Produccion.ps1 | repo {0} ({1}, HEAD {2}) | produccion {3} | {4}' -f $RepoRoot, $branch, $headShort, $ProdRoot, $fecha)
W ('ficheros de produccion analizados: {0}; binarios aparte: {1}; ficheros del repo con regla y ausentes en prod (clase f): {2}' -f $prodFiles.Count, $binRows.Count, $fRows.Count)
W ''
W 'Conteo por clase:'
foreach ($g in ($all | Group-Object Clase | Sort-Object Name)) { W ('  {0}: {1}' -f $g.Name, $g.Count) }
W ''
W 'Clase f por fuerza de la regla:'
foreach ($g in ($fRows | Group-Object Fuerza)) { W ('  {0}: {1}' -f $g.Name, $g.Count) }
W ''
W 'Clase por carpeta (primer nivel de produccion):'
$cls = 'a', 'b', 'c', 'd', 'e', 'f', 'g'
W ('{0,-14} {1}' -f 'carpeta', (($cls | ForEach-Object { '{0,6}' -f $_ }) -join ''))
foreach ($g in ($all | Group-Object Carpeta | Sort-Object Name)) {
    $cnt = @{}; foreach ($x in $g.Group) { $cnt[$x.Clase] = 1 + [int]$cnt[$x.Clase] }
    W ('{0,-14} {1}' -f $g.Name, (($cls | ForEach-Object { '{0,6}' -f [int]$cnt[$_] }) -join ''))
}
W ''
W 'Riesgo por clase:'
foreach ($g in ($all | Group-Object Clase, Riesgo | Sort-Object Name)) { W ('  {0}: {1}' -f $g.Name, $g.Count) }
W ''
W 'Ejemplos por clase (hasta 6):'
foreach ($c in $cls) {
    W ('[' + $c + ']')
    foreach ($x in ($all | Where-Object { $_.Clase -eq $c } | Select-Object -First 6)) { W ('  {0}  <- {1}  | {2}' -f $x.RutaProd, $x.FuenteRepo, $x.Detalle) }
}
W ''
W 'Excluidos (datos de ejecucion, usuario, copias):'
foreach ($e in $ex) { W ('  {0}: {1} ficheros, {2} bytes' -f $e.Motivo, $e.Ficheros, $e.Bytes) }
W ''
W 'Binarios:'
foreach ($b in $binRows) { W ('  {0}  {1} bytes  {2}  sha256 {3}  build igual: {4}  | {5}' -f $b.Binario, $b.Bytes, $b.Modificado, $(if ($b.SHA256) { $b.SHA256.Substring(0, 12) } else { '' }), $b.BuildConMismoHash, $b.FechaVsFuente) }
W ''
W ('Versiones: {0} lineas con v3.2/2.0 (ver versiones.csv)' -f $verRows.Count)
W ('Menciones de 4.4.1: {0} lineas (ver r-version.txt, r-menciones-441.csv)' -f $rvRows.Count)
$lock = @($tracked | Where-Object { [IO.Path]::GetFileName($_) -match '^~\$' })
W ('Ficheros de bloqueo de Office (~$) versionados en el repo: {0}' -f $lock.Count)
foreach ($x in $lock) { W ('  ' + $x) }
W ('Ficheros de produccion en rutas de libreria\R|JULIA|Python que existen en el repo pero no en prod (clase f, Fuerza fuerte, carpeta libreria): {0}' -f @($fRows | Where-Object { $_.Carpeta -eq 'libreria' }).Count)
Write-Out 'resumen.txt' $sb.ToString()
Write-Host ('Listo: ' + $OutDir)
