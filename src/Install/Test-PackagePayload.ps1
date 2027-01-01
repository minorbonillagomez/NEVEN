<#
.SYNOPSIS
    Puerta de contenido del paquete de NEVEN: comprueba que Dist\ lleva todas las piezas obligatorias.

.DESCRIPTION
    Build-Setup.ps1 llama a este script al terminar de sincronizar, y propaga su codigo de salida. La lista
    es declarativa a proposito: cada pieza que aparece aqui es algo que NEVEN resuelve por ruta en ejecucion
    y sin lo cual una instalacion limpia no funciona. Si una pieza falta, el empaquetado falla en el equipo
    de quien empaqueta y no en el del usuario.

    Tres comprobaciones:
      1. Ficheros obligatorios, por ruta literal relativa a Dist\.
      2. Recuentos minimos por patron (el codigo de las funciones, el catalogo de graficos, los SKILLS).
      3. Ausencias exigidas: artefactos de prueba, cache de Python y la ontologia de desarrollo.

    No comprueba los binarios compilados (NEVEN64.xll, Control*.exe, NEVENRibbon.dll): de eso se ocupa
    Test-DistBinaries dentro de Build-Setup.ps1, que compara su SHA-256 con la salida de compilacion. Asi
    esta puerta vale igual con -ContentOnly, que no copia binarios.

.PARAMETER DistDir
    Carpeta del paquete a comprobar (la que Build-Setup.ps1 pobla).

.EXAMPLE
    powershell -NoProfile -File Test-PackagePayload.ps1 -DistDir C:\temp\g20\Dist
#>
param(
    [Parameter(Mandatory = $true)][string]$DistDir
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$dist = [System.IO.Path]::GetFullPath($DistDir)

if (-not (Test-Path $dist)) {
    Write-Host "FALTA: el paquete no existe: $dist" -ForegroundColor Red
    exit 1
}

# Los 13 modulos de src\ControlPython\startup que importa el servidor de Studio.
$studioModules = @(
    'datalab_handler.py', 'sheet_analyzer.py', 'package_manager_service.py', 'config_manager.py',
    'ontology_manager.py', 'catalog_loader.py', 'excel_translations.py', 'buklo_manager.py',
    'ontology_engine.py', 'ontology_enricher.py', 'rag_engine.py',
    'functions_catalog.json', 'kg_function_map.json'
)

$requiredFiles = @(
    # El XLL recorre functions\: sin el dispatcher no se registra ninguna funcion.
    'functions\R4XCL-0-NevenX.R',
    'functions\NEVEN_Chart.json',
    # NEVEN Studio.vbs resuelve <home>\taskpane\start_studio.py y aborta si no esta.
    'taskpane\start_studio.py',
    'taskpane\taskpane.html',
    'taskpane\presentaciones\index.html',
    'taskpane\laboratorio-econometria.html',
    # startup\: el servidor de Studio, sus modulos y los scripts de inicio de los motores.
    'startup\neven_http_server.py',
    'startup\startup.r',
    'startup\r_object_to_slots.R',
    # Los otros tres modulos que el empaquetado anade a startup\: el cargador de SKILLS, el
    # guardia del sandbox y el creador de funciones, que el servidor importa por nombre.
    'startup\skill_loader.py',
    'startup\sandbox_guard.py',
    'startup\creador_funciones.py',
    # Visor de la documentacion: es el destino de la pagina final del .exe y del acceso directo
    # "Documentacion", de modo que si deja de viajar el usuario recibe dos enlaces rotos.
    'docs\neven-docs.html',
    # Ontologia de ejecucion. ontology\ es el candidato que resuelven rag_engine.py y
    # ontology_engine.py bajo <home>, y docs\ontologia\econometrics es el grafo que consulta el
    # RAG: el catalogo de graficos (que se mide por recuento) no es la unica pieza que viaja.
    'ontology\econometria\graph.jsonl',
    'ontology\econometria\schema.yaml',
    'ontology\algebra_lineal\graph.jsonl',
    'ontology\algebra_lineal\schema.yaml',
    'docs\ontologia\econometrics\graph.jsonl',
    'docs\ontologia\econometrics\schema.yaml',
    # prompts\: el asistente de Studio los lee por nombre (prompts.active_system = "default").
    'prompts\default.txt',
    'prompts\system.txt',
    'prompts\prompts_config.json',
    # El aviso MIT tiene que acompanar al catalogo de graficos vendorizado.
    'external\anyplot\LICENSE',
    # Raiz del paquete: manifiesto de Office, configuracion y lanzador de Studio.
    'manifest.xml',
    'neven-config.json',
    'NEVEN Studio.vbs',
    # Modulos de la Galeria que importa el servidor (/api/charts).
    'scripts\ontology\chart_handlers.py'
)
foreach ($m in $studioModules) {
    $requiredFiles += "startup\$m"
}

# Recuentos minimos por patron. Hoy el repositorio da 78 .R, 17 .jl y 23 .py de libreria\ mas 46 .json de
# sidecars, y 362 .yaml de graficos: los minimos quedan por debajo para que retirar una funcion no rompa el
# empaquetado, pero muy por encima de cero, que es lo que entregaba el paquete antes de G20.
$requiredCounts = @(
    @{ Dir = 'functions';                Ext = '.R';    Min = 70 },
    @{ Dir = 'functions';                Ext = '.jl';   Min = 15 },
    @{ Dir = 'functions';                Ext = '.py';   Min = 20 },
    @{ Dir = 'functions';                Ext = '.json'; Min = 45 },
    @{ Dir = 'docs\ontologia\graficos';  Ext = '.yaml'; Min = 361 }
)

# Los 6 SKILLS que entrega NEVEN (los demas que haya bajo skills\ son del usuario y no viajan).
$requiredSkills = @('neven-crear-funcion', 'citation-verification', 'econometria', 'excel-consultant',
                    'statistical-analysis', 'unslop-academic')

# Lo que NO debe viajar: pruebas del repositorio, cache de Python y la ontologia de desarrollo
# (docs\ontologia\neven-core lleva rutas del repositorio del autor).
$forbiddenPaths = @('startup\tests', 'docs\ontologia\neven-core')

$problemas = @()

foreach ($rel in $requiredFiles) {
    if (-not (Test-Path (Join-Path $dist $rel) -PathType Leaf)) {
        $problemas += "FALTA fichero: $rel"
    }
}

foreach ($c in $requiredCounts) {
    $d = Join-Path $dist $c.Dir
    $n = 0
    if (Test-Path $d) {
        $n = @(Get-ChildItem -LiteralPath $d -File -ErrorAction SilentlyContinue |
               Where-Object { $_.Extension -ieq $c.Ext }).Count
    }
    if ($n -lt $c.Min) {
        $problemas += ("FALTAN ficheros: {0}\*{1} = {2}, se exigen {3} o mas" -f $c.Dir, $c.Ext, $n, $c.Min)
    }
}

$skillsDir = Join-Path $dist 'skills'
$skillDirs = @()
if (Test-Path $skillsDir) {
    $skillDirs = @(Get-ChildItem -LiteralPath $skillsDir -Directory -ErrorAction SilentlyContinue)
}
foreach ($s in $requiredSkills) {
    if (-not (Test-Path (Join-Path $skillsDir "$s\SKILL.md") -PathType Leaf)) {
        $problemas += "FALTA SKILL: skills\$s\SKILL.md"
    }
}
if ($skillDirs.Count -ne $requiredSkills.Count) {
    $problemas += ("SKILLS: skills\ tiene {0} carpetas, se esperan {1}" -f $skillDirs.Count, $requiredSkills.Count)
}

foreach ($rel in $forbiddenPaths) {
    if (Test-Path (Join-Path $dist $rel)) {
        $problemas += "SOBRA: $rel"
    }
}
foreach ($p in @(Get-ChildItem -LiteralPath $dist -Recurse -Directory -Force -Filter '__pycache__' -ErrorAction SilentlyContinue)) {
    $problemas += ("SOBRA: " + $p.FullName.Substring($dist.Length).TrimStart('\'))
}

if ($problemas.Count -gt 0) {
    Write-Host "Piezas obligatorias del paquete: $($problemas.Count) problema(s) en $dist" -ForegroundColor Red
    foreach ($p in $problemas) {
        Write-Host "  $p" -ForegroundColor Red
    }
    exit 1
}

$total = $requiredFiles.Count + $requiredCounts.Count + $requiredSkills.Count
Write-Host "OK: el paquete lleva las piezas obligatorias ($($requiredFiles.Count) ficheros, $($requiredCounts.Count) recuentos, $($requiredSkills.Count) SKILLS; $total comprobaciones) y ninguna de las prohibidas." -ForegroundColor Green
exit 0
