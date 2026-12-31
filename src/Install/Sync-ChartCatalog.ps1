<#
.SYNOPSIS
    Copia a un arbol de distribucion el catalogo de graficos de anyplot que NEVEN redistribuye.

.DESCRIPTION
    Fuente unica de lo que viaja del catalogo. La usan Build-Setup.ps1 (empaquetado del ZIP),
    Sync-Dist.ps1 y las pruebas del instalador, para que no haya dos listas que mantener.

    Por cada grafico del catalogo (un .yaml de docs\ontologia\graficos, sin los que empiezan por '_')
    copia <Source>\plots\<id>\implementations\ completo y <Source>\plots\<id>\specification.md.
    No copia plots\<id>\metadata\: son los informes de calidad de anyplot y no hacen falta ni para
    renderizar el grafico ni para mostrar su codigo. Tampoco copia los marcadores de git (.gitkeep y
    cualquier otro fichero que empiece por '.'): no son implementaciones.

    LICENCIA (MIT de anyplot): el aviso tiene que viajar con el codigo. El script termina con error
    si falta <Source>\LICENSE, antes de copiar nada, y vuelve a comprobarlo en el destino al final.
    Asi el instalador no puede entregar las implementaciones sin su aviso. El mismo fichero se deja
    como <Dest>\docs\ontologia\graficos\LICENSE-anyplot, para que los YAML derivados lleven su aviso
    al lado; es una copia byte a byte de <Source>\LICENSE y no un segundo fichero que mantener.

    El destino <Dest>\external\anyplot se vacia antes de copiar, para que un grafico retirado del
    catalogo deje de viajar.

.PARAMETER Source
    Catalogo vendorizado en el repositorio. Por defecto src\external\anyplot.
.PARAMETER Dest
    Raiz del arbol de distribucion (Dist\ o una carpeta de instalacion). Se escribe en
    <Dest>\external\anyplot, que es la ruta que ChartOntology resuelve bajo NEVEN_HOME.
.PARAMETER CatalogDir
    Carpeta de los YAML del catalogo. Por defecto src\docs\ontologia\graficos.
.EXAMPLE
    .\Sync-ChartCatalog.ps1 -Dest ..\Install\Dist
.NOTES
    Usa [System.IO.File]::Copy() en vez de Copy-Item: los ficheros se entregan byte a byte.
#>

param(
    [string]$Source = '',
    [Parameter(Mandatory = $true)][string]$Dest,
    [string]$CatalogDir = ''
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Los valores por defecto se calculan aqui y no en el bloque param: con un parametro Mandatory,
# PowerShell 5.1 evalua los defaults durante el enlace, cuando $PSScriptRoot todavia esta vacio.
$repoRoot = Split-Path $PSScriptRoot -Parent
if (-not $Source) { $Source = Join-Path $repoRoot 'external\anyplot' }
if (-not $CatalogDir) { $CatalogDir = Join-Path $repoRoot 'docs\ontologia\graficos' }

$srcLicense = Join-Path $Source 'LICENSE'
if (-not (Test-Path $srcLicense)) {
    throw "Catalogo de graficos: falta el aviso MIT de anyplot ($srcLicense). La licencia exige que acompane al codigo, asi que no se copia nada."
}
if (-not (Test-Path (Join-Path $Source 'plots'))) {
    throw "Catalogo de graficos: no existe $Source\plots"
}
if (-not (Test-Path $CatalogDir)) {
    throw "Catalogo de graficos: no existe la carpeta de los YAML: $CatalogDir"
}

$ids = @(Get-ChildItem $CatalogDir -Filter '*.yaml' -File |
    Where-Object { -not $_.Name.StartsWith('_') } |
    ForEach-Object { [System.IO.Path]::GetFileNameWithoutExtension($_.Name) } |
    Sort-Object)
if ($ids.Count -eq 0) {
    throw "Catalogo de graficos: ningun .yaml de grafico en $CatalogDir"
}

$dstRoot = Join-Path $Dest 'external\anyplot'
if (Test-Path $dstRoot) { Remove-Item $dstRoot -Recurse -Force }
New-Item -ItemType Directory -Path $dstRoot -Force | Out-Null

function Copy-One {
    param([string]$SrcFile, [string]$DstFile)
    $d = Split-Path $DstFile -Parent
    if (-not (Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null }
    [System.IO.File]::Copy($SrcFile, $DstFile, $true)
}

Copy-One $srcLicense (Join-Path $dstRoot 'LICENSE')

$copied  = 1
$bytes   = (Get-Item $srcLicense).Length
$missing = @()
foreach ($id in $ids) {
    $plotSrc = Join-Path $Source "plots\$id"
    $implSrc = Join-Path $plotSrc 'implementations'
    if (-not (Test-Path $implSrc)) {
        $missing += "plots\$id\implementations"
        continue
    }
    $deEsteGrafico = 0
    foreach ($f in (Get-ChildItem $implSrc -Recurse -File -Force | Where-Object { -not $_.Name.StartsWith('.') })) {
        $rel = $f.FullName.Substring($Source.Length).TrimStart('\')
        Copy-One $f.FullName (Join-Path $dstRoot $rel)
        $copied++
        $deEsteGrafico++
        $bytes += $f.Length
    }
    # Un grafico del catalogo cuya carpeta solo tiene marcadores de git se entregaria sin codigo:
    # la Galeria mostraria una ficha sin ninguna implementacion. Se trata como ruta ausente.
    if ($deEsteGrafico -eq 0) {
        $missing += "plots\$id\implementations (sin implementaciones, solo marcadores)"
    }
    $specSrc = Join-Path $plotSrc 'specification.md'
    if (Test-Path $specSrc) {
        Copy-One $specSrc (Join-Path $dstRoot "plots\$id\specification.md")
        $copied++
        $bytes += (Get-Item $specSrc).Length
    } else {
        $missing += "plots\$id\specification.md"
    }
}

if ($missing.Count -gt 0) {
    throw "Catalogo de graficos: faltan $($missing.Count) rutas en $Source. Primeras: $(($missing | Select-Object -First 5) -join ', ')"
}
if (-not (Test-Path (Join-Path $dstRoot 'LICENSE'))) {
    throw "Catalogo de graficos: el aviso MIT no quedo en $dstRoot"
}

# El mismo aviso, junto a los YAML derivados. Se genera desde <Source>\LICENSE en vez de guardarse una
# segunda vez en el repositorio: asi no puede divergir del original (antes de esta fase, la copia del
# repositorio llegaba al disco con CRLF y dejaba de coincidir byte a byte con el upstream).
$dstAviso = Join-Path $Dest 'docs\ontologia\graficos\LICENSE-anyplot'
Copy-One $srcLicense $dstAviso
$copied++
$bytes += (Get-Item $srcLicense).Length
if (-not (Test-Path $dstAviso)) {
    throw "Catalogo de graficos: el aviso MIT no quedo junto a los YAML ($dstAviso)"
}

$mib = [math]::Round($bytes / 1MB, 2)
Write-Host "  synced chart catalog: external/anyplot/ ($($ids.Count) graficos, $copied files, $mib MiB)" -ForegroundColor Gray
