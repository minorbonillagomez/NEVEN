# Paquete UNIFICADO (Fase 1 + arreglo del Filtro). Genera deploy\files\ (archivos del checkout principal en la punta de master; EOL del checkout, igual que produccion) y deploy\manifest.json.
# No toca C:\NEVEN: solo lee los hashes actuales de destino.
$ErrorActionPreference = 'Stop'
$repo = 'F:\ANTIGRAVITY\2026\NEVEN'
$commit = 'e3447f2'   # punta de master (Fase 1 13f902c + filtro-fix)
if ((git -C $repo rev-parse --short HEAD) -ne $commit) { throw 'HEAD del checkout principal no es la punta esperada' }
if (git -C $repo status --porcelain -- src) { throw 'src tiene cambios sin commitear' }
$root = 'C:\NEVEN'
$filesDir = Join-Path $PSScriptRoot 'files'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

# Origen en el repo, subcarpeta de destino en C:\NEVEN, tipo (R = UTF-8 sin BOM; COPY = copia binaria)
$map = @()
foreach ($n in 'R4XCL-0-Interno-1.R', 'R4XCL-0-Interno-2.R', 'R4XCL-0-Interno-3.R', 'R4XCL-0-NevenX.R',
  'R4XCL-AD-ACP.R', 'R4XCL-AD-ClusteringJerarquico.R', 'R4XCL-RG-Econometria.R', 'R4XCL-ST-Multivariadas.R',
  'R4XCL-RG-ML-Avanzado.R', 'R4XCL-FX-Aleatorios.R', 'R4XCL-RG-Binaria.R',
  'RG_Davidson_MacKinnon.Studio.R', 'RG_Newey_West.Studio.R', 'RG_RESET.Studio.R', 'ST_ECM.Studio.R') {
  $map += , @("libreria\R\$n", "functions\$n", 'R')
}
$map += , @('libreria\JULIA\functions.jl', 'functions\functions.jl', 'COPY')
foreach ($n in 'R4XCL-AD-ACP.json', 'R4XCL-AD-ClusteringJerarquico.json', 'RG_Davidson_MacKinnon.json', 'RG_FGLS.json',
  'RG_HECKIT.json', 'RG_Newey_West.json', 'RG_RESET.json', 'ST_ECM.json', 'ST_VAR.json', 'aliases.json') {
  $map += , @("Install\functions\$n", "functions\$n", 'COPY')
}
$map += , @('ControlPython\startup\functions_catalog.json', 'startup\functions_catalog.json', 'COPY')

if (Test-Path $filesDir) { Remove-Item $filesDir -Recurse -Force }
New-Item -ItemType Directory $filesDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$files = @()
foreach ($m in $map) {
  $s = Join-Path (Join-Path $repo 'src') $m[0]
  $dst = Join-Path $root $m[1]
  $art = Join-Path $filesDir ($m[1] -replace '\\', '__')
  $bytes = [IO.File]::ReadAllBytes($s)
  if ($m[2] -eq 'R') {
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { throw "BOM en $s" }
    $txt = $utf8NoBom.GetString($bytes)
    [IO.File]::WriteAllText($art, $txt, $utf8NoBom)
    if ((Sha $art) -ne (Sha $s)) { throw "El .R no es UTF-8 limpio (la recodificacion cambia el hash): $s" }
  } else {
    [IO.File]::Copy($s, $art, $true)
  }
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  $files += [ordered]@{
    name = [IO.Path]::GetFileName($dst); mode = $m[2]; repoPath = ('src\' + $m[0]);
    source = $art; destination = $dst; sourceSha256 = (Sha $art); destSha256Current = $dh }
}
$out = [ordered]@{
  commit = (git -C $repo rev-parse --short $commit)
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root
  backupDir = "C:\NEVEN_backup_fase1_filtro_$stamp"; neverenConfigModified = $false; files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), $utf8NoBom)
$files | ForEach-Object { '{0,-40} {1,-5} src {2} dest {3}' -f $_.name, $_.mode, $_.sourceSha256.Substring(0, 12), $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 12) } else { '(nuevo)' }) }
"backup: $($out.backupDir)  commit: $($out.commit)"
