<#
.SYNOPSIS
    OBSOLETO como ruta de empaquetado: copia desde la PRODUCCION (C:\NEVEN) al directorio Dist.

.DESCRIPTION
    ADVERTENCIA: este script toma los binarios, la configuracion y los scripts de C:\NEVEN, que
    pueden diferir del repositorio (hay ficheros editados a mano en produccion). Un instalador
    armado asi no es reproducible desde el repo. Para empaquetar use Build-Setup.ps1, que
    copia los binarios de la compilacion (-BuildDir), los verifica con SHA-256 y escribe
    install-manifest.json. Ningun script del repo llama a Sync-Dist.ps1.

    Copia todos los archivos necesarios para el instalador desde la instalacion de
    desarrollo en C:\NEVEN al directorio Dist\. Excluye la imagen opcional de Julia (neven_julia.dll, no se distribuye) y
    archivos de log/temporales.

.PARAMETER SourceDir
    Directorio de produccion. Default: C:\NEVEN

.PARAMETER DistDir
    Directorio de distribucion. Default: .\Dist

.PARAMETER ChartOntologySource
Carpeta del repo con los modulos de la Galeria de graficos (chart_handlers.py y otros 3). Default: ..\scripts\ontology\ontology
.PARAMETER SkillsSource
    Carpeta del repo con los SKILLS que se distribuyen al usuario. Default: ..\skills
.PARAMETER AudiobookSource
    Carpeta del repo con el servidor de audiolibros (Audiobook). Default: ..\Audiobook. Se copia a Dist\Audiobook
    sin .bat, main_server.py, start_server.py, cache ni pruebas. Si no existe solo se avisa.
.PARAMETER ChartCatalogSource
    Carpeta del repo con el catalogo de graficos de anyplot vendorizado. Default: ..\external\anyplot. Se copia a
    Dist\external\anyplot con Sync-ChartCatalog.ps1 (implementaciones, specification.md y el aviso MIT).
.PARAMETER Force
    Sobrescribe archivos existentes sin preguntar.

.EXAMPLE
    .\Sync-Dist.ps1
    .\Sync-Dist.ps1 -Force
#>
param(
    [string]$SourceDir = 'C:\NEVEN',
    [string]$DistDir = (Join-Path $PSScriptRoot 'Dist'),
    [string]$SkillsSource = (Join-Path $PSScriptRoot '..\skills'),
    [string]$AudiobookSource = (Join-Path $PSScriptRoot '..\Audiobook'),
    [string]$ChartOntologySource = (Join-Path $PSScriptRoot '..\scripts\ontology\ontology'),
    [string]$ChartCatalogSource = (Join-Path $PSScriptRoot '..\external\anyplot'),
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
Write-Warning 'Sync-Dist.ps1 copia desde la PRODUCCION (C:\NEVEN), no desde el repositorio ni desde la compilacion. Para empaquetar use Build-Setup.ps1.'

# ============================================================
#  Configuracion de componentes
# ============================================================

# Archivos individuales a copiar
$Files = @(
    'NEVEN64.xll',
    'NEVENRibbon.dll',
    'ControlR.exe',
    'ControlJulia.exe',
    'ControlPython.exe',
    'neven-config.json',
    'neven-languages.json',
    'packages-manifest.json',
    'NEVEN Studio.vbs',
    'NEVEN_studio.ico'
)

# Directorios a copiar (completos)
$Directories = @(
    'functions',
    'startup',
    'TaskPane',
    'examples',
    'docs',
    'ontology',
    'prompts',
    'libreria'
    # 'data' excluido - contiene archivos temporales y DBs de desarrollo
    # 'notebooks' excluido - vacio, usuarios crean los propios
)

# Patrones a excluir
$ExcludePatterns = @(
    '*.log',
    '*.tmp',
    '*.bak',
    '*.bak_*',
    '__pycache__',
    '.pytest_cache',
    '.hypothesis',
    'neven_julia.dll',
    'neven_julia.version',
    'webview2-data',
    'crashes',
    'temp',
    'workspace',
    'certs',
    '*.pid'
)

# SKILLS para el agente de IA del usuario (formato Agent Skills): vienen del repo, no de C:\NEVEN,
# y se instalan en <home>\skills\<nombre>. Solo estos nombres se distribuyen.
$Skills = @(
    'neven-crear-funcion',
    'citation-verification',
    'econometria',
    'excel-consultant',
    'statistical-analysis',
    'unslop-academic'
)
# Lo que nunca viaja en un SKILL: cache de Python, artefactos de prueba y basura de editor.
$SkillExcludePatterns = $ExcludePatterns + @('*.pyc', '*.pyo', 'tests', 'test_*', 'conftest.py', '*.orig', '.DS_Store', 'Thumbs.db')
# ============================================================
#  Funciones
# ============================================================

function Write-Status {
    param([string]$Message, [string]$Type = 'INFO')
    switch ($Type) {
        'OK'    { $symbol = '[OK]'; $color = 'Green' }
        'WARN'  { $symbol = '[!]'; $color = 'Yellow' }
        'ERROR' { $symbol = '[X]'; $color = 'Red' }
        default { $symbol = '-->'; $color = 'Cyan' }
    }
    Write-Host "  $symbol $Message" -ForegroundColor $color
}

function Copy-FileIfNewer {
    param([string]$Source, [string]$Dest)
    
    if (-not (Test-Path $Source)) {
        Write-Status "$([System.IO.Path]::GetFileName($Source)) - NO EXISTE en origen" 'WARN'
        return $false
    }
    
    $srcInfo = Get-Item $Source
    $needsCopy = $true
    
    if ((Test-Path $Dest) -and -not $Force) {
        $dstInfo = Get-Item $Dest
        if ($srcInfo.LastWriteTime -le $dstInfo.LastWriteTime) {
            $needsCopy = $false
        }
    }
    
    if ($needsCopy) {
        [System.IO.File]::Copy($Source, $Dest, $true)
        $sizeMB = [math]::Round($srcInfo.Length / 1MB, 2)
        Write-Status "$([System.IO.Path]::GetFileName($Source)) ($sizeMB MB)" 'OK'
        return $true
    } else {
        Write-Status "$([System.IO.Path]::GetFileName($Source)) (sin cambios)" 'INFO'
        return $false
    }
}

function Copy-DirectoryFiltered {
    param([string]$Source, [string]$Dest, [string[]]$Exclude)
    
    if (-not (Test-Path $Source)) {
        Write-Status "$([System.IO.Path]::GetFileName($Source))/ - NO EXISTE en origen" 'WARN'
        return
    }
    
    # Limpiar destino si existe
    if (Test-Path $Dest) {
        Remove-Item $Dest -Recurse -Force
    }
    
    # Crear directorio destino
    New-Item -ItemType Directory -Path $Dest -Force | Out-Null
    
    # Copiar archivos excluyendo patrones
    $files = Get-ChildItem $Source -Recurse -File | Where-Object {
        $relativePath = $_.FullName.Substring($Source.Length + 1)
        $excluded = $false
        foreach ($pattern in $Exclude) {
            if ($relativePath -like $pattern -or $_.Name -like $pattern -or $_.Directory.Name -like $pattern) {
                $excluded = $true
                break
            }
        }
        -not $excluded
    }
    
    foreach ($file in $files) {
        $relativePath = $file.FullName.Substring($Source.Length + 1)
        $destFile = Join-Path $Dest $relativePath
        $destDir = [System.IO.Path]::GetDirectoryName($destFile)
        
        if (-not (Test-Path $destDir)) {
            New-Item -ItemType Directory -Path $destDir -Force | Out-Null
        }
        
        [System.IO.File]::Copy($file.FullName, $destFile, $true)
    }
    
    $count = (Get-ChildItem $Dest -Recurse -File -ErrorAction SilentlyContinue).Count
    $size = [math]::Round((Get-ChildItem $Dest -Recurse -File -ErrorAction SilentlyContinue | 
             Measure-Object -Property Length -Sum).Sum / 1MB, 2)
    Write-Status "$([System.IO.Path]::GetFileName($Source))/ ($count archivos, $size MB)" 'OK'
}

# ============================================================
#  Main
# ============================================================

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "         NEVEN - Sincronizacion a Dist                      " -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Origen:  $SourceDir"
Write-Host "  Destino: $DistDir"
Write-Host ""

# Verificar origen
if (-not (Test-Path $SourceDir)) {
    Write-Host "  ERROR: Directorio origen no existe: $SourceDir" -ForegroundColor Red
    exit 1
}

# Crear Dist si no existe
if (-not (Test-Path $DistDir)) {
    New-Item -ItemType Directory -Path $DistDir -Force | Out-Null
    Write-Status "Creado directorio Dist" 'OK'
}

# Copiar archivos individuales
Write-Host ""
Write-Host "  === ARCHIVOS ===" -ForegroundColor Yellow
foreach ($file in $Files) {
    $src = Join-Path $SourceDir $file
    $dst = Join-Path $DistDir $file
    Copy-FileIfNewer -Source $src -Dest $dst | Out-Null
}

# Copiar directorios
Write-Host ""
Write-Host "  === DIRECTORIOS ===" -ForegroundColor Yellow
foreach ($dir in $Directories) {
    $src = Join-Path $SourceDir $dir
    $dst = Join-Path $DistDir $dir
    Copy-DirectoryFiltered -Source $src -Dest $dst -Exclude $ExcludePatterns
}

# Manifiesto unico de NEVEN Studio: viene del repo (TaskPane\manifest.xml), no de C:\NEVEN
# (alli puede haberse editado a mano). C:\NEVEN\TaskPane puede traer una copia vieja: se descarta.
Write-Host ""
Write-Host "  === MANIFIESTO ===" -ForegroundColor Yellow
$repoManifest = Join-Path $PSScriptRoot '..\TaskPane\manifest.xml'
Copy-FileIfNewer -Source $repoManifest -Dest (Join-Path $DistDir 'manifest.xml') | Out-Null
foreach ($stale in @('TaskPane\manifest.xml')) {
    $stalePath = Join-Path $DistDir $stale
    if (Test-Path $stalePath) { Remove-Item $stalePath -Force; Write-Status "Descartada copia vieja: $stale" 'INFO' }
}

# SKILLS (carpeta skills\ del repo -> Dist\skills\<nombre>)
Write-Host ""
Write-Host "  === SKILLS ===" -ForegroundColor Yellow
# Copy-DirectoryFiltered usa Substring sobre la longitud de la ruta: con '..\' en el default fallaria.
$SkillsSource = [System.IO.Path]::GetFullPath($SkillsSource)
foreach ($skill in $Skills) {
    $src = Join-Path $SkillsSource $skill
    if (-not (Test-Path (Join-Path $src 'SKILL.md'))) {
        Write-Status "skills\$skill - NO EXISTE en el repo (falta SKILL.md)" 'ERROR'
        exit 1
    }
    Copy-DirectoryFiltered -Source $src -Dest (Join-Path $DistDir "skills\$skill") -Exclude $SkillExcludePatterns
}
# ONTOLOGIA DE GRAFICOS (repo scripts\ontology\ontology -> Dist\scripts\ontology): solo los 4 modulos de /api/charts
Write-Host ""
Write-Host "  === ONTOLOGIA DE GRAFICOS ===" -ForegroundColor Yellow
$ChartOntologyFiles = @('chart_handlers.py', 'chart_ontology.py', 'convert_anyplot.py', '__init__.py')
if (Test-Path $ChartOntologySource) {
    $chartDst = Join-Path $DistDir 'scripts\ontology'
    if (Test-Path $chartDst) { Remove-Item $chartDst -Recurse -Force }
    New-Item -ItemType Directory -Path $chartDst -Force | Out-Null
    foreach ($f in $ChartOntologyFiles) {
        $chartSrc = Join-Path $ChartOntologySource $f
        if (-not (Test-Path $chartSrc)) {
            Write-Status "scripts\ontology\$f - NO EXISTE en el repo" 'ERROR'
            exit 1
        }
        [System.IO.File]::Copy($chartSrc, (Join-Path $chartDst $f), $true)
    }
    Write-Status "scripts\ontology ($($ChartOntologyFiles.Count) archivos)" 'OK'
} else {
    Write-Status "scripts\ontology - NO EXISTE en el repo: $ChartOntologySource" 'WARN'
}
# CATALOGO DE GRAFICOS (repo external\anyplot -> Dist\external\anyplot): implementaciones, specification.md y
# el aviso MIT. Viene del repositorio, no de C:\NEVEN. Sync-ChartCatalog.ps1 es la fuente unica de lo que viaja.
Write-Host ""
Write-Host "  === CATALOGO DE GRAFICOS (anyplot) ===" -ForegroundColor Yellow
if (Test-Path (Join-Path $ChartCatalogSource 'plots')) {
    & (Join-Path $PSScriptRoot 'Sync-ChartCatalog.ps1') -Source ([System.IO.Path]::GetFullPath($ChartCatalogSource)) -Dest $DistDir
    if ($LASTEXITCODE) { exit 1 }
    Write-Status "external\anyplot" 'OK'
} else {
    Write-Status "external\anyplot - NO EXISTE en el repo: $ChartCatalogSource" 'WARN'
}
# AUDIOBOOK (carpeta Audiobook del repo -> Dist\Audiobook): servidor que Studio arranca
Write-Host ""
Write-Host "  === AUDIOBOOK ===" -ForegroundColor Yellow
if (Test-Path (Join-Path $AudiobookSource 'neven_audiobook_server.py')) {
    $AudiobookExcludePatterns = $ExcludePatterns + @('*.pyc', '*.pyo', '*.bat', 'tests', 'test_*', 'conftest.py', 'main_server.py', 'start_server.py')
    Copy-DirectoryFiltered -Source ([System.IO.Path]::GetFullPath($AudiobookSource)) -Dest (Join-Path $DistDir 'Audiobook') -Exclude $AudiobookExcludePatterns
} else {
    Write-Status "Audiobook - NO EXISTE en el repo (falta neven_audiobook_server.py): $AudiobookSource" 'WARN'
}
# Resumen
Write-Host ""
Write-Host "  === RESUMEN ===" -ForegroundColor Yellow
$totalFiles = (Get-ChildItem $DistDir -Recurse -File).Count
$totalSize = [math]::Round((Get-ChildItem $DistDir -Recurse -File | 
             Measure-Object -Property Length -Sum).Sum / 1MB, 2)
Write-Host ""
Write-Status "Total: $totalFiles archivos, $totalSize MB" 'OK'
Write-Host ""
Write-Host "  Dist listo para empaquetado." -ForegroundColor Green
Write-Host ""
