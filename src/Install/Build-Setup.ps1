<#
.SYNOPSIS
    Sincroniza archivos del repositorio a Dist/ y genera NEVEN-v3.0.0-Setup.zip.

.DESCRIPTION
    Este script es la fuente de verdad para construir el ZIP del instalador.
    Debe ejecutarse cada vez que se modifiquen archivos en:
      - NEVEN/TaskPane/        (servidor HTTP, RAG engine, taskpane HTML/JS)
      - NEVEN/docs/            (documentacion, RAG_GUIDE.md, neven-docs.html)
      - NEVEN/docs/Docusaurus/ (capitulos .md fuente)
      - NEVEN/libreria/        (funciones R, Julia, Python)
      - NEVEN/startup/         (scripts de inicio)
      - NEVEN/external/anyplot/ (catalogo de graficos de la Galeria, con su aviso MIT)

    La carpeta Dist/ esta en .gitignore. Este script la mantiene sincronizada
    con los archivos trackeados en git antes de empacar el ZIP.

    Los binarios (NEVEN64.xll, ControlR/Julia/Python.exe y NEVENRibbon.dll) NO se toman de
    C:\NEVEN: se copian de la compilacion del repo (-BuildDir) y Test-DistBinaries comprueba
    que el SHA-256 de cada uno en Dist/ coincide con el de la salida de compilacion. Si no
    coincide, el script termina con codigo 1 y no genera el ZIP.
    Al final escribe Dist\install-manifest.json (ruta relativa + SHA-256 de cada fichero), que
    Test-CleanInstall.ps1 usa para auditar una instalacion.
.PARAMETER BuildDir
    Directorio de compilacion de CMake (por defecto src\Build). Debe contener Dist\ y las
    carpetas Core\Release, ControlR\Release, ControlJulia\Release, ControlPython\Release
    y Ribbon\Release.
.PARAMETER DistDir
    Directorio Dist a poblar. Por defecto Install\Dist. La hoja de la ruta tiene que llamarse Dist:
    su contenido se borra sin preguntar y el ZIP mete la carpeta con su propio nombre.
.PARAMETER VerifyOnly
    Solo ejecuta Test-DistBinaries sobre el Dist existente y termina (codigo 0 o 1).
.PARAMETER SkipZip
    Pobla Dist, verifica los binarios y escribe el manifiesto, pero no genera el ZIP.
.PARAMETER NoClean
    No vaciar el contenido de -DistDir antes de sincronizar. Solo para depurar: el empaquetado normal parte
    de una carpeta limpia para que nada que ya no se empaquete sobreviva de una ejecucion anterior.
.PARAMETER ContentOnly
    Sincroniza solo el contenido del repo a -DistDir: no copia binarios, no los verifica, no escribe
    install-manifest.json ni genera el ZIP. Imprime el conteo de ficheros por carpeta de primer nivel de Dist
    y termina con codigo 0. Sirve para listar lo que viajaria sin compilar.
.EXAMPLE
    .\Build-Setup.ps1
.EXAMPLE
    .\Build-Setup.ps1 -BuildDir F:\build -SkipZip
.NOTES
    NEVEN-SIM esta congelado (decision del autor, 24-12): el instalador no lo ofrece ni lo incluye. El codigo
    de src\NEVEN-SIM se conserva y se compila solo con -DBUILD_NEVEN_SIM=ON, fuera del instalador.
    IMPORTANTE: Usar [System.IO.File]::Copy() en vez de Copy-Item para
    preservar la codificacion UTF-8 sin BOM en archivos R y Python.
#>

param(
    [string]$ZipName  = 'NEVEN-v3.0.0-Setup.zip',
    [switch]$SkipSync = $false,
    [string]$BuildDir = (Join-Path (Split-Path $PSScriptRoot -Parent) 'Build'),
    [string]$DistDir = (Join-Path $PSScriptRoot 'Dist'),
    [switch]$VerifyOnly = $false,
    [switch]$SkipZip = $false,
    [switch]$ContentOnly = $false,
    [switch]$NoClean = $false
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptDir  = $PSScriptRoot
$distDir    = [System.IO.Path]::GetFullPath($DistDir)
$BuildDir   = [System.IO.Path]::GetFullPath($BuildDir)
$repoRoot   = Split-Path $scriptDir -Parent  # NEVEN/
$zipPath    = Join-Path $scriptDir $ZipName

# ────────────────────────────────────────────────────────────────────────────
#  Helpers
# ────────────────────────────────────────────────────────────────────────────

function Sync-File {
    param([string]$Src, [string]$Dst)
    if (-not (Test-Path $Src)) {
        Write-Host "  WARN: not found: $Src" -ForegroundColor Yellow
        return
    }
    $dstDir = Split-Path $Dst -Parent
    if (-not (Test-Path $dstDir)) {
        New-Item -ItemType Directory -Path $dstDir -Force | Out-Null
    }
    [System.IO.File]::Copy($Src, $Dst, $true)
    $rel = $Src.Replace($repoRoot + '\', '')
    Write-Host "  synced: $rel" -ForegroundColor Gray
}

# Exclusiones comunes de Sync-Dir, con el mismo patron que $skillExcludeDirs/$skillExcludeFiles de Sync-Skill:
# cache de Python, artefactos de prueba, repositorios anidados y basura de editor. Sin ellas, el Sync-Dir
# recursivo de TaskPane metia los 18 ficheros de TaskPane\tests en Dist\startup\tests y los .pyc de
# __pycache__ en Dist\startup, Dist\functions y Dist\libreria.
$syncExcludeDirs  = @('__pycache__', '.pytest_cache', 'tests', '.git')
$syncExcludeFiles = @('*.pyc', '*.pyo', '~$*', '*.zip', '.Rhistory')

function Sync-Dir {
    param(
        [string]$Src,
        [string]$Dst,
        [string]$Filter = '*',
        [string[]]$ExcludeDirs = @(),
        [string[]]$ExcludeFiles = @()
    )
    if (-not (Test-Path $Src)) {
        Write-Host "  WARN: dir not found: $Src" -ForegroundColor Yellow
        return
    }
    if (-not (Test-Path $Dst)) {
        New-Item -ItemType Directory -Path $Dst -Force | Out-Null
    }
    $skipDirs  = @($syncExcludeDirs)  + $ExcludeDirs
    $skipFiles = @($syncExcludeFiles) + $ExcludeFiles
    $count = 0
    Get-ChildItem $Src -Filter $Filter -Recurse -File | ForEach-Object {
        $rel   = $_.FullName.Substring($Src.Length).TrimStart('\')
        $parts = $rel.Split('\')
        $skip  = $false
        if ($parts.Length -gt 1) {
            foreach ($d in $parts[0..($parts.Length - 2)]) {
                if ($skipDirs -contains $d) { $skip = $true }
            }
        }
        foreach ($p in $skipFiles) {
            if ($_.Name -like $p) { $skip = $true }
        }
        if (-not $skip) {
            $dstFile = Join-Path $Dst $rel
            $dstFileDir = Split-Path $dstFile -Parent
            if (-not (Test-Path $dstFileDir)) {
                New-Item -ItemType Directory -Path $dstFileDir -Force | Out-Null
            }
            [System.IO.File]::Copy($_.FullName, $dstFile, $true)
            $count++
        }
    }
    Write-Host "  synced dir: $(Split-Path $Src -Leaf)/ ($count files)" -ForegroundColor Gray
}

# Vacia el CONTENIDO de Dist\ (no la carpeta) antes de sincronizar. src\.gitignore ignora Dist/ y el script
# no la limpiaba nunca, de modo que un fichero retirado del empaquetado sobrevivia en el Dist del autor y
# seguia viajando en el ZIP. Guardas: la hoja de la ruta ha de llamarse Dist, la ruta ha de tener al menos
# dos segmentos bajo la raiz de unidad y no puede coincidir con $repoRoot ni con su padre, para que un
# -DistDir equivocado no vacie un directorio que no es un Dist.
function Clear-DistContent {
    if (-not (Test-Path $distDir)) { return }
    $full = $distDir.TrimEnd('\')
    $root = [System.IO.Path]::GetPathRoot($full).TrimEnd('\')
    $segs = @($full.Substring($root.Length).Trim('\').Split('\') | Where-Object { $_ -ne '' })
    if ($segs.Count -lt 2) {
        throw "Dist no se limpia: '$full' tiene menos de dos segmentos bajo la raiz de unidad."
    }
    # El contenido se borra con Remove-Item -Recurse -Force y sin preguntar, asi que el destino tiene que
    # declararse como lo que es. Sin esta guarda, un -DistDir mal escrito ('C:\Program Files\NEVEN') pasaba
    # las otras dos comprobaciones y se vaciaba. Ademas el ZIP mete la carpeta con su propio nombre y
    # Install-NEVEN.cmd la busca como Dist, de modo que cualquier otro nombre ya producia un ZIP inservible.
    if ((Split-Path $full -Leaf) -ine 'Dist') {
        throw "Dist no se limpia: la hoja de '$full' no se llama Dist. Pase un -DistDir que termine en \Dist."
    }
    $repoFull   = [System.IO.Path]::GetFullPath($repoRoot).TrimEnd('\')
    $parentFull = [System.IO.Path]::GetFullPath((Split-Path $repoFull -Parent)).TrimEnd('\')
    foreach ($forbidden in @($repoFull, $parentFull)) {
        if ($full -eq $forbidden) {
            throw "Dist no se limpia: '$full' coincide con '$forbidden'."
        }
    }
    $items = @(Get-ChildItem -LiteralPath $full -Force)
    foreach ($i in $items) {
        Remove-Item -LiteralPath $i.FullName -Recurse -Force
    }
    Write-Host "  Dist/ vaciada antes de sincronizar ($($items.Count) elementos retirados)" -ForegroundColor Gray
}

# SKILLS que se entregan al usuario para su propio agente de IA (Agent Skills): se copian completos a
# Dist\skills\<nombre>, sin cache de Python ni artefactos de prueba. El destino se vacia antes para que un
# archivo retirado del SKILL no siga viajando en el instalador.
$distSkills        = @('neven-crear-funcion','citation-verification','econometria','excel-consultant','statistical-analysis','unslop-academic')
$skillExcludeDirs  = @('__pycache__', '.pytest_cache', 'tests')
$skillExcludeFiles = @('*.pyc', '*.pyo', 'test_*', 'conftest.py', '*.orig', '*.bak', '*.log', '*.tmp')
function Sync-Skill {
    param([string]$Name)
    $src = Join-Path $repoRoot "skills\$Name"
    $dst = Join-Path $distDir "skills\$Name"
    if (-not (Test-Path (Join-Path $src 'SKILL.md'))) {
        throw "SKILL no encontrado en el repo (falta SKILL.md): $src"
    }
    if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
    New-Item -ItemType Directory -Path $dst -Force | Out-Null
    $count = 0
    Get-ChildItem $src -Recurse -File | ForEach-Object {
        $rel   = $_.FullName.Substring($src.Length).TrimStart('\')
        $parts = $rel.Split('\')
        $skip  = $false
        if ($parts.Length -gt 1) {
            foreach ($d in $parts[0..($parts.Length - 2)]) {
                if ($skillExcludeDirs -contains $d) { $skip = $true }
            }
        }
        foreach ($p in $skillExcludeFiles) { if ($_.Name -like $p) { $skip = $true } }
        if (-not $skip) {
            $dstFile = Join-Path $dst $rel
            $dstFileDir = Split-Path $dstFile -Parent
            if (-not (Test-Path $dstFileDir)) { New-Item -ItemType Directory -Path $dstFileDir -Force | Out-Null }
            [System.IO.File]::Copy($_.FullName, $dstFile, $true)
            $count++
        }
    }
    Write-Host "  synced skill: skills/$Name/ ($count files)" -ForegroundColor Gray
}
# ONTOLOGIA DE GRAFICOS: Studio importa chart_handlers desde <home>\scripts\ontology (carpeta plana, ver
# neven_http_server.py). Solo viajan los 4 modulos que /api/charts necesita; el resto de scripts\ontology
# (add_book.py, process_wiley_*.py, convert_charts_to_jsonl.py...) son herramientas de desarrollo.
# Los YAML de docs\ontologia\graficos viajan con el Sync-Dir recursivo de docs\ontologia.
$chartOntologyFiles = @('chart_handlers.py', 'chart_ontology.py', 'convert_anyplot.py', '__init__.py')
function Sync-ChartOntology {
    $src = Join-Path $repoRoot 'scripts\ontology\ontology'
    $dst = Join-Path $distDir 'scripts\ontology'
    foreach ($f in $chartOntologyFiles) {
        if (-not (Test-Path (Join-Path $src $f))) {
            throw "Ontologia de graficos: falta $f en el repo: $src"
        }
    }
    if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
    New-Item -ItemType Directory -Path $dst -Force | Out-Null
    foreach ($f in $chartOntologyFiles) {
        [System.IO.File]::Copy((Join-Path $src $f), (Join-Path $dst $f), $true)
    }
    Write-Host "  synced chart ontology: scripts/ontology/ ($($chartOntologyFiles.Count) files)" -ForegroundColor Gray
}
# AUDIOBOOK: servidor de audiolibros que Studio arranca (<home>\Audiobook). Se copia sin los .bat (scripts de
# desarrollo con rutas personales), sin el servidor anterior (main_server.py, start_server.py), sin cache ni pruebas.
$audiobookExcludeDirs  = @('__pycache__', '.pytest_cache', 'tests')
$audiobookExcludeFiles = @('*.bat', '*.pyc', '*.pyo', 'test_*', 'conftest.py', 'main_server.py', 'start_server.py', '*.orig', '*.bak', '*.log', '*.tmp')
function Sync-Audiobook {
    $src = Join-Path $repoRoot 'Audiobook'
    $dst = Join-Path $distDir 'Audiobook'
    if (-not (Test-Path (Join-Path $src 'neven_audiobook_server.py'))) {
        throw "Audiobook no encontrado en el repo (falta neven_audiobook_server.py): $src"
    }
    if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
    New-Item -ItemType Directory -Path $dst -Force | Out-Null
    $count = 0
    Get-ChildItem $src -Recurse -File | ForEach-Object {
        $rel   = $_.FullName.Substring($src.Length).TrimStart('\')
        $parts = $rel.Split('\')
        $skip  = $false
        if ($parts.Length -gt 1) {
            foreach ($d in $parts[0..($parts.Length - 2)]) {
                if ($audiobookExcludeDirs -contains $d) { $skip = $true }
            }
        }
        foreach ($p in $audiobookExcludeFiles) { if ($_.Name -like $p) { $skip = $true } }
        if (-not $skip) {
            $dstFile = Join-Path $dst $rel
            $dstFileDir = Split-Path $dstFile -Parent
            if (-not (Test-Path $dstFileDir)) { New-Item -ItemType Directory -Path $dstFileDir -Force | Out-Null }
            [System.IO.File]::Copy($_.FullName, $dstFile, $true)
            $count++
        }
    }
    Write-Host "  synced Audiobook: $count files" -ForegroundColor Gray
}
# Binarios que vienen de la compilacion del repo. Copy: de donde se copia a Dist\ (las copias de
# <BuildDir>\Dist las deja el CMake de Addin). Verify: la salida de compilacion contra la que se
# compara el SHA-256 de lo que quedo en Dist\.
function Get-BinarySpecs {
    $specs = @(
        @{ Name = 'NEVEN64.xll';       Copy = 'Dist\NEVEN64.xll';               Verify = 'Core\Release\NEVEN64.dll' },
        @{ Name = 'ControlR.exe';      Copy = 'Dist\ControlR.exe';              Verify = 'ControlR\Release\ControlR.exe' },
        @{ Name = 'ControlJulia.exe';  Copy = 'Dist\ControlJulia.exe';          Verify = 'ControlJulia\Release\ControlJulia.exe' },
        @{ Name = 'ControlPython.exe'; Copy = 'Dist\ControlPython.exe';         Verify = 'ControlPython\Release\ControlPython.exe' },
        @{ Name = 'NEVENRibbon.dll';   Copy = 'Ribbon\Release\NEVENRibbon.dll'; Verify = 'Ribbon\Release\NEVENRibbon.dll' }
    )
    return $specs
}
function Sync-Binaries {
    Write-Host "  binarios desde la compilacion: $BuildDir" -ForegroundColor Gray
    foreach ($s in (Get-BinarySpecs)) {
        $src = Join-Path $BuildDir $s.Copy
        if (-not (Test-Path $src)) {
            throw "Falta el binario compilado '$($s.Name)': $src. Compile el repo (cmake --build <BuildDir> --config Release)."
        }
        [System.IO.File]::Copy($src, (Join-Path $distDir $s.Name), $true)
        Write-Host "  binary: $($s.Name)" -ForegroundColor Gray
    }
    # NEVEN-SIM esta congelado (decision del autor, 24-12): no viaja en el instalador. Un Dist anterior puede traerlo.
    foreach ($n in @('NEVEN-SIM.xll', 'neven-sim-config.json')) {
        $p = Join-Path $distDir $n
        if (Test-Path $p) { Remove-Item $p -Force; Write-Host "  removed (NEVEN-SIM congelado): Dist\$n" -ForegroundColor Gray }
    }
}
# Aviso de binarios rancios: compara la fecha de cada binario copiado desde la compilacion con la del fichero
# mas reciente de las fuentes de C++. Es un aviso, no un fallo: el empaquetado no debe bloquearse por el
# estado de la compilacion, pero quien empaqueta tiene que enterarse de que esta metiendo un binario viejo.
function Write-StaleBinaryWarnings {
    $newest = $null
    foreach ($d in @('Core', 'Common', 'ControlR', 'ControlJulia', 'ControlPython', 'Ribbon')) {
        $p = Join-Path $repoRoot $d
        if (-not (Test-Path $p)) { continue }
        foreach ($f in @(Get-ChildItem $p -Recurse -File -ErrorAction SilentlyContinue)) {
            if ($null -eq $newest -or $f.LastWriteTimeUtc -gt $newest) { $newest = $f.LastWriteTimeUtc }
        }
    }
    if ($null -eq $newest) { return }
    foreach ($s in (Get-BinarySpecs)) {
        $bin = Join-Path $BuildDir $s.Copy
        if (-not (Test-Path $bin)) { continue }
        $t = (Get-Item $bin).LastWriteTimeUtc
        if ($t -lt $newest) {
            Write-Host ("  WARN: {0} es anterior a su fuente (binario {1} UTC, fuente mas reciente {2} UTC)" -f `
                $s.Name, $t.ToString('yyyy-MM-dd HH:mm'), $newest.ToString('yyyy-MM-dd HH:mm')) -ForegroundColor Yellow
        }
    }
}
function Get-FileSha256 {
    param([string]$Path)
    return (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash
}
# Devuelve el numero de binarios de Dist\ que no coinciden con la salida de compilacion.
function Test-DistBinaries {
    Write-Host "`nVerificando binarios de Dist/ contra la compilacion ($BuildDir)..." -ForegroundColor Cyan
    $failures = 0
    foreach ($s in (Get-BinarySpecs)) {
        $dst = Join-Path $distDir $s.Name
        $ref = Join-Path $BuildDir $s.Verify
        if (-not (Test-Path $ref)) { Write-Host "  FAIL $($s.Name): no existe la salida de compilacion $ref" -ForegroundColor Red; $failures++; continue }
        if (-not (Test-Path $dst)) { Write-Host "  FAIL $($s.Name): no esta en Dist\" -ForegroundColor Red; $failures++; continue }
        $hd = Get-FileSha256 $dst
        $hr = Get-FileSha256 $ref
        if ($hd -ne $hr) {
            Write-Host "  FAIL $($s.Name): Dist $hd <> compilacion $hr" -ForegroundColor Red
            $failures++
        } else {
            Write-Host "  OK   $($s.Name) $hd" -ForegroundColor Gray
        }
    }
    return $failures
}
# Dist\install-manifest.json: ruta relativa (con \ y el nombre de carpeta tal como lo instala el .nsi)
# y SHA-256 de cada fichero que el instalador copia a la carpeta de instalacion.
# 'mutable': el instalador lo modifica despues de copiarlo (neven-config.json recibe la deteccion de motores).
function Write-InstallManifest {
    $skipNames = @('install-manifest.json', 'header.bmp', 'wizard.bmp')
    $dirCase   = @{ 'taskpane' = 'TaskPane' }
    $entries = @()
    Get-ChildItem $distDir -Recurse -File | Sort-Object FullName | ForEach-Object {
        $rel = $_.FullName.Substring($distDir.Length).TrimStart('\')
        if ($skipNames -contains $rel) { return }
        $parts = $rel.Split('\')
        if ($parts.Length -gt 1 -and $dirCase.ContainsKey($parts[0].ToLowerInvariant())) { $parts[0] = $dirCase[$parts[0].ToLowerInvariant()] }
        $entry = [ordered]@{ path = ($parts -join '\'); sha256 = (Get-FileSha256 $_.FullName); size = $_.Length }
        if ($rel -eq 'neven-config.json') { $entry['mutable'] = $true }
        $entries += $entry
    }
    $manifest = [ordered]@{
        product = 'NEVEN'
        version = '3.0.0'
        generated = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
        files = $entries
    }
    $json = $manifest | ConvertTo-Json -Depth 5
    [System.IO.File]::WriteAllText((Join-Path $distDir 'install-manifest.json'), $json, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host "  install-manifest.json: $($entries.Count) ficheros" -ForegroundColor Gray
}

if ($VerifyOnly) {
    $bad = Test-DistBinaries
    if ($bad -gt 0) { Write-Host "`nFALLO: $bad binario(s) de Dist/ no coinciden con la compilacion." -ForegroundColor Red; exit 1 }
    Write-Host "`nOK: los binarios de Dist/ coinciden con la compilacion." -ForegroundColor Green
    exit 0
}
if (-not (Test-Path $distDir)) { New-Item -ItemType Directory -Path $distDir -Force | Out-Null }
# ────────────────────────────────────────────────────────────────────────────
#  1. Sincronizar archivos del repo a Dist/
# ────────────────────────────────────────────────────────────────────────────

if (-not $SkipSync) {
    Write-Host "`nSincronizando archivos del repo a Dist/..." -ForegroundColor Cyan
    if ($NoClean) {
        Write-Host "  [NoClean] Dist/ no se vacia; puede conservar ficheros de un empaquetado anterior." -ForegroundColor Yellow
    } else {
        Clear-DistContent
    }

    # -- startup (utilidades de TaskPane; el servidor HTTP se toma de startup\, B-08) --
    Sync-Dir (Join-Path $repoRoot 'TaskPane')  (Join-Path $distDir 'startup') '*.py'
    Sync-Dir (Join-Path $repoRoot 'TaskPane')  (Join-Path $distDir 'startup') '*.txt'
    # -- modulos que importa el servidor de Studio (src\ControlPython\startup -> <home>\startup). Sin ellos
    #    neven_http_server.py aborta al importar datalab_handler en una instalacion limpia. Las pruebas del
    #    repo (test_*.py) no viajan. --
    Sync-Dir (Join-Path $repoRoot 'ControlPython\startup') (Join-Path $distDir 'startup') '*' -ExcludeFiles @('test_*')
    # -- utilidades de src\startup que el servidor y startup.r cargan por ruta bajo <home>\startup --
    foreach ($n in @('skill_loader.py', 'sandbox_guard.py', 'creador_funciones.py', 'r_object_to_slots.R')) {
        Sync-File (Join-Path $repoRoot "startup\$n") (Join-Path $distDir "startup\$n")
    }
    # Copia unica del servidor HTTP y del motor RAG: se escriben despues de los Sync-Dir para que ganen
    # siempre, porque TaskPane\ y ControlPython\startup\ traen su propia copia de rag_engine.py.
    Sync-File (Join-Path $repoRoot 'startup\neven_http_server.py') (Join-Path $distDir 'startup\neven_http_server.py')
    Sync-File (Join-Path $repoRoot 'startup\rag_engine.py')        (Join-Path $distDir 'startup\rag_engine.py')

    # -- scripts de inicio de los motores (startup.r va con su .sha256, INV-SR-*) --
    foreach ($n in @('startup.r', 'startup.r.sha256', 'startup.py', 'startup.jl', 'startup.jl.sha256')) {
        Sync-File (Join-Path $repoRoot "startup\$n") (Join-Path $distDir "startup\$n")
    }
    # -- startup\ tambien lleva dos ficheros que viven en libreria\ (una sola copia en el repo): startup.r los carga con source() y los notebooks de Pluto los incluyen --
    Sync-File (Join-Path $repoRoot 'libreria\R\R4XCL-NEVEN-pluto-read.R') (Join-Path $distDir 'startup\R4XCL-NEVEN-pluto-read.R')
    Sync-File (Join-Path $repoRoot 'libreria\JULIA\NEVEN-export-data.jl')  (Join-Path $distDir 'startup\NEVEN-export-data.jl')
    # -- ficheros versionados del instalador: icono, lanzador, imagenes del asistente --
    foreach ($n in @('NEVEN Studio.vbs', 'NEVEN_studio.ico', 'header.bmp', 'wizard.bmp')) {
        Sync-File (Join-Path $repoRoot "Install\assets\$n") (Join-Path $distDir $n)
    }
    # -- configuracion: plantilla -> neven-config.json, idiomas y paquetes del repo --
    Sync-File (Join-Path $repoRoot 'Install\neven-config.template.json') (Join-Path $distDir 'neven-config.json')
    Sync-File (Join-Path $repoRoot 'Install\neven-languages.json')       (Join-Path $distDir 'neven-languages.json')
    Sync-File (Join-Path $repoRoot 'Install\packages-manifest.json')     (Join-Path $distDir 'packages-manifest.json')
    # -- ontologias y prompts del instalador --
    Sync-Dir  (Join-Path $repoRoot 'Install\ontology')                   (Join-Path $distDir 'ontology')
    Sync-Dir  (Join-Path $repoRoot 'Install\prompts')                    (Join-Path $distDir 'prompts')
    # -- ejemplos (Dist\examples; el instalador los copia a <home>\examples) --
    Sync-Dir  (Join-Path $repoRoot 'libreria\EJEMPLOS')                (Join-Path $distDir 'examples')
    # -- binarios de la compilacion (nunca de C:\NEVEN); -ContentOnly no los toca --
    if (-not $ContentOnly) {
        Sync-Binaries
        Write-StaleBinaryWarnings
    }
    # -- taskpane (HTML, JS, CSS). Las cuatro paginas de TaskPane\ viajan, no solo taskpane.html:
    #    laboratorio-econometria.html, ontology-graph.html y neven-studio-launcher.html se abren desde Studio. --
    Sync-Dir  (Join-Path $repoRoot 'TaskPane')                      (Join-Path $distDir 'taskpane') '*.html'
    Sync-Dir  (Join-Path $repoRoot 'TaskPane')                      (Join-Path $distDir 'taskpane') '*.js'
    Sync-Dir  (Join-Path $repoRoot 'TaskPane')                      (Join-Path $distDir 'taskpane') '*.css'
    # -- start_studio.py tambien bajo taskpane\: Install\assets\NEVEN Studio.vbs resuelve
    #    C:\NEVEN\taskpane\start_studio.py y aborta con un MsgBox si no esta ahi. --
    Sync-File (Join-Path $repoRoot 'TaskPane\start_studio.py')      (Join-Path $distDir 'taskpane\start_studio.py')
    # -- editor de presentaciones vendorizado (<home>\taskpane\presentaciones): taskpane.html pide
    #    /presentaciones/index.html y el servidor lo resuelve con staticDir = <home>\taskpane. Una carpeta
    #    .git anidada no viaja ($syncExcludeDirs). --
    Sync-Dir  (Join-Path $repoRoot 'CreadorPresentaciones')         (Join-Path $distDir 'taskpane\presentaciones')
    # Iconos del boton del Ribbon (manifest.xml los pide en https://localhost:5555/assets/icon-*.png)
    Sync-Dir  (Join-Path $repoRoot 'TaskPane\assets')               (Join-Path $distDir 'taskpane\assets') '*.png'

    # -- manifiesto unico de NEVEN Studio: TaskPane\manifest.xml (repo) -> Dist\manifest.xml --
    Sync-File (Join-Path $repoRoot 'TaskPane\manifest.xml')         (Join-Path $distDir 'manifest.xml')
    # Un Dist viejo puede traer copias del manifiesto dentro de taskpane\: no se empaquetan.
    foreach ($stale in @('taskpane\manifest.xml')) {
        $stalePath = Join-Path $distDir $stale
        if (Test-Path $stalePath) { Remove-Item $stalePath -Force; Write-Host "  removed stale: Dist\$stale" -ForegroundColor Gray }
    }

    # -- docs (documentacion trackeada en git) --
    Sync-File (Join-Path $repoRoot 'docs\RAG_GUIDE.md')             (Join-Path $distDir 'docs\RAG_GUIDE.md')
    Sync-File (Join-Path $repoRoot 'docs\neven-docs.html')          (Join-Path $distDir 'docs\neven-docs.html')
    # Aviso de terceros: nombra anyplot, su autor, su licencia MIT y la version del catalogo que viaja.
    Sync-File (Join-Path $repoRoot 'docs\TERCEROS.md')              (Join-Path $distDir 'docs\TERCEROS.md')

    # -- Docusaurus markdown sources (para regenerar HTML si se desea) --
    Sync-Dir  (Join-Path $repoRoot 'docs\Docusaurus')               (Join-Path $distDir 'docs\Docusaurus') '*.md'

    # -- ontologias (docs/ontologia/). CRITERIO: viaja lo que el codigo de NEVEN resuelve por ruta bajo
    #    <home>, es decir graficos\*.yaml (chart_ontology), econometrics\, excel-functions\ y ontology\
    #    (la lista de candidatos de rag_engine.py). neven-core queda fuera: es la ontologia de desarrollo
    #    del repositorio, describe la arquitectura del codigo y no la lee NEVEN en ejecucion; ademas lleva
    #    14 rutas F:/ANTIGRAVITY en sus cuatro .yaml (medido con Select-String), que no pueden viajar al
    #    usuario. rag_engine.py recorre candidatos, de modo que un directorio ausente no es un error. --
    Sync-Dir  (Join-Path $repoRoot 'docs\ontologia')                (Join-Path $distDir 'docs\ontologia') '*' -ExcludeDirs @('neven-core')

    # -- sidecars JSON de las funciones --
    Sync-Dir  (Join-Path $repoRoot 'Install\functions')             (Join-Path $distDir 'functions')
    # -- sidecar de NEVEN.Grafico: vive en src\functions y pertenece a functions\, junto al resto de sidecars --
    Sync-Dir  (Join-Path $repoRoot 'functions')                     (Join-Path $distDir 'functions') '*.json'
    # -- codigo de las funciones TAMBIEN en functions\: es la carpeta que recorre el XLL, de modo que sin
    #    esto una instalacion limpia no registra ninguna funcion. libreria\ sigue siendo la fuente en el
    #    repositorio y viaja igual (debajo), organizada por lenguaje. --
    Sync-Dir  (Join-Path $repoRoot 'libreria\R')                    (Join-Path $distDir 'functions') '*.R'
    Sync-Dir  (Join-Path $repoRoot 'libreria\JULIA')                (Join-Path $distDir 'functions') '*.jl'
    Sync-Dir  (Join-Path $repoRoot 'libreria\Python')               (Join-Path $distDir 'functions') '*.py'

    # -- libreria R, Julia, Python (solo scripts, no ejemplos) --
    Sync-Dir  (Join-Path $repoRoot 'libreria\R')                    (Join-Path $distDir 'libreria\R')
    Sync-Dir  (Join-Path $repoRoot 'libreria\JULIA')                (Join-Path $distDir 'libreria\JULIA')
    Sync-Dir  (Join-Path $repoRoot 'libreria\Python')               (Join-Path $distDir 'libreria\Python')
    # -- PDFs de referencia de paquetes R (R.Referencias) --
    Sync-Dir  (Join-Path $repoRoot 'libreria\DOCUMENTACION\R')      (Join-Path $distDir 'libreria\DOCUMENTACION\R')

    # -- SKILLS para el agente de IA del usuario (<home>\skills\<nombre>) --
    foreach ($skill in $distSkills) { Sync-Skill $skill }
    # -- modulos de la Galeria de graficos (<home>\scripts\ontology) --
    Sync-ChartOntology
    # -- catalogo de graficos de anyplot (<home>\external\anyplot): implementaciones, specification.md y el
    #    aviso MIT. Sin el, /api/charts/{id}/code no puede devolver codigo en una instalacion limpia. --
    & (Join-Path $scriptDir 'Sync-ChartCatalog.ps1') -Dest $distDir
    # -- servidor de audiolibros (<home>\Audiobook) --
    Sync-Audiobook
    Write-Host "Sincronizacion completada." -ForegroundColor Green
} else {
    Write-Host "`n[SkipSync] Usando Dist/ tal como esta." -ForegroundColor Yellow
}

# ────────────────────────────────────────────────────────────────────────────
#  1b. Puerta de contenido: el paquete lleva todas las piezas obligatorias
# ────────────────────────────────────────────────────────────────────────────

Write-Host "`nComprobando las piezas obligatorias del paquete..." -ForegroundColor Cyan
& (Join-Path $scriptDir 'Test-PackagePayload.ps1') -DistDir $distDir
$payloadCode = $LASTEXITCODE
if ($payloadCode -ne 0) {
    Write-Host "`nFALLO: al paquete le faltan piezas obligatorias (Test-PackagePayload.ps1 devolvio $payloadCode)." -ForegroundColor Red
    exit $payloadCode
}

# ────────────────────────────────────────────────────────────────────────────
#  2. Verificar binarios, escribir el manifiesto y generar ZIP
# ────────────────────────────────────────────────────────────────────────────

if ($ContentOnly) {
    Write-Host "`nContenido de Dist/ ($distDir), ficheros por carpeta:" -ForegroundColor Cyan
    foreach ($d in (Get-ChildItem $distDir -Directory | Sort-Object Name)) {
        $n = @(Get-ChildItem $d.FullName -Recurse -File).Count
        Write-Host ("  {0,-14} {1,5}" -f $d.Name, $n)
    }
    $rootFiles = @(Get-ChildItem $distDir -File).Count
    Write-Host ("  {0,-14} {1,5}" -f '(raiz)', $rootFiles)
    Write-Host "`n[ContentOnly] Sin binarios, sin manifiesto, sin ZIP." -ForegroundColor Yellow
    exit 0
}

$badBinaries = Test-DistBinaries
if ($badBinaries -gt 0) {
    Write-Host "`nFALLO: $badBinaries binario(s) de Dist/ no coinciden con la compilacion. No se genera el ZIP." -ForegroundColor Red
    exit 1
}
Write-Host "`nEscribiendo install-manifest.json..." -ForegroundColor Cyan
Write-InstallManifest
if ($SkipZip) {
    Write-Host "`n[SkipZip] Dist/ listo, sin ZIP." -ForegroundColor Yellow
    exit 0
}
Write-Host "`nGenerando $ZipName..." -ForegroundColor Cyan

if (Test-Path $zipPath) {
    Remove-Item $zipPath -Force
}

# El ZIP reproduce la disposicion que espera Install-NEVEN.cmd, que llama al instalador con
# -DistDir "%~dp0Dist": la carpeta Dist\ entera mas los scripts de instalacion en la raiz. Antes se
# comprimia solo el contenido de Dist\, de modo que el ZIP no llevaba instalador ninguno.
$zipItems = @($distDir)
foreach ($n in @('Install-NEVEN.ps1', 'Install-NEVEN.cmd', 'Uninstall-NEVEN.ps1', 'Uninstall-NEVEN.cmd',
                 'Set-InstallPermissions.ps1', 'Repair-NEVENTaskPane.ps1', 'Test-CleanInstall.ps1',
                 'LEEME-CleanInstall.md')) {
    $p = Join-Path $scriptDir $n
    if (Test-Path $p) {
        $zipItems += $p
    } else {
        Write-Host "  WARN: no esta junto a Build-Setup.ps1 y no entra en el ZIP: $n" -ForegroundColor Yellow
    }
}
Compress-Archive -Path $zipItems -DestinationPath $zipPath -CompressionLevel Optimal

$zip    = Get-Item $zipPath
$sizeMB = [math]::Round($zip.Length / 1MB, 2)

# Contar archivos en el ZIP
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive   = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
$fileCount = $archive.Entries.Count
$archive.Dispose()

Write-Host ""
Write-Host "ZIP generado exitosamente:" -ForegroundColor Green
Write-Host "  Archivo : $($zip.Name)"           -ForegroundColor White
Write-Host "  Tamano  : $sizeMB MB"              -ForegroundColor White
Write-Host "  Archivos: $fileCount"              -ForegroundColor White
Write-Host "  Fecha   : $($zip.LastWriteTime)"   -ForegroundColor White
Write-Host ""
Write-Host "Proximo paso: hacer commit del ZIP y push." -ForegroundColor DarkGray
