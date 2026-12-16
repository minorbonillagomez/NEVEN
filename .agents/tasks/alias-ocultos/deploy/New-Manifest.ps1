# Genera deploy\files\ (copias byte a byte de lo que cambia la rama alias-ocultos respecto de 6be8ad6) y manifest.json.
# No toca C:\NEVEN: solo lee los hashes de destino (= lo desplegado hoy). Ejecutar de nuevo si cambia la rama o algun destino.
$ErrorActionPreference = 'Stop'
$root = 'C:\NEVEN'
$wt = 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\alias-ocultos'
$base = '6be8ad6'
$xllSrc = 'F:\aliasbuild\Dist\NEVEN64.xll'
$filesDir = Join-Path $PSScriptRoot 'files'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
if (git -C $wt status --porcelain) { throw 'El worktree tiene cambios sin commitear: commitear antes de generar el manifiesto.' }
if (-not (Test-Path -LiteralPath $xllSrc)) { throw "Falta el XLL compilado $xllSrc" }
New-Item -ItemType Directory -Force $filesDir | Out-Null
Get-ChildItem $filesDir -File -ErrorAction SilentlyContinue | Remove-Item -Force
# Correspondencia repo -> produccion. Todo archivo cambiado por la rama debe estar aqui o en $noDespliega (si no, se detiene).
$vendor = 'src/skills/neven-crear-funcion/scripts/vendor/'
$changed = @(git -C $wt diff --name-only --diff-filter=AM "$base...HEAD")
$noDespliega = @('src/Core/include/excel_visibility.h', 'src/Core/src/excel_api_functions.cc', 'src/docs/CONTRATO_FUNCIONES.md',
  'src/scripts/listar_funciones_excel.py', 'src/scripts/neven_lint.py', 'src/scripts/simular_registro.py')
$map = @()
$sin = @()
foreach ($rel in $changed) {
  if ($rel -like '.agents/*') { continue }   # informe y paquete de despliegue: no son produccion
  if ($rel -like 'src/tests/*' -or $noDespliega -contains $rel) { $sin += $rel; continue }
  $repoPath = $rel -replace '/', '\'
  $name = [IO.Path]::GetFileName($repoPath)
  if ($rel -like 'src/libreria/*') { $dst = "functions\$name" }
  elseif ($rel.StartsWith($vendor)) { $dst = 'skills\neven-crear-funcion\scripts\vendor\' + $rel.Substring($vendor.Length).Replace('/', '\') }
  else { throw "Archivo cambiado sin destino ni exclusion: $rel" }
  $ext = [IO.Path]::GetExtension($name).ToLowerInvariant()
  $mode = 'COPY'
  $srcFull = Join-Path $wt $repoPath
  if ($ext -eq '.r' -or $ext -eq '.jl') {
    $b = [IO.File]::ReadAllBytes($srcFull)
    $bom = ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF)
    $rt = $utf8NoBom.GetBytes([IO.File]::ReadAllText($srcFull, $utf8NoBom))
    if (-not $bom -and ([Convert]::ToBase64String($rt) -eq [Convert]::ToBase64String($b))) { $mode = $(if ($ext -eq '.r') { 'R' } else { 'J' }) }
  }
  $map += , @($repoPath, $dst, $mode)
}
$files = @()
foreach ($m in $map) {
  $src = Join-Path $wt $m[0]; $dst = Join-Path $root $m[1]
  $art = Join-Path $filesDir ($m[1].Replace('\', '__'))
  [IO.File]::Copy($src, $art, $true)
  if ((Sha $art) -ne (Sha $src)) { throw "Copia infiel de $src" }
  $b = [IO.File]::ReadAllBytes($art)
  if ($m[0] -match '\.(R|r)$' -and $b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { throw "BOM en $art" }
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  $files += [ordered]@{ name = [IO.Path]::GetFileName($dst); mode = $m[2]; repoPath = $m[0]; source = $art; destination = $dst; sourceSha256 = (Sha $art); destSha256Current = $dh }
}
# XLL: se copia por bytes. Excel debe estar cerrado.
$artX = Join-Path $filesDir 'NEVEN64.xll'
[IO.File]::Copy($xllSrc, $artX, $true)
$dstX = Join-Path $root 'NEVEN64.xll'
$dhX = if (Test-Path -LiteralPath $dstX) { Sha $dstX } else { $null }
$files += [ordered]@{ name = 'NEVEN64.xll'; mode = 'COPY'; repoPath = "(compilado) $xllSrc"; source = $artX; destination = $dstX; sourceSha256 = (Sha $artX); destSha256Current = $dhX }
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$out = [ordered]@{
  commit = (git -C $wt log -1 --format=%h -- src); branch = (git -C $wt rev-parse --abbrev-ref HEAD); base = $base
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root
  backupDir = "C:\NEVEN_backup_alias_$stamp"; neverenConfigModified = $false; startupRDeployed = $false
  notDeployed = $sin; files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), $utf8NoBom)
$files | ForEach-Object { '{0,-30} {1,-4} src {2} dest {3}' -f $_.name, $_.mode, $_.sourceSha256.Substring(0, 12), $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 12) } else { '(nuevo)' }) }
"backup: $($out.backupDir)  commit: $($out.commit)  archivos: $($files.Count)  no desplegados: $($sin.Count)"