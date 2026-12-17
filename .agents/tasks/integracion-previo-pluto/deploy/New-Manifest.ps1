# Genera deploy\files\ (copias byte a byte) y manifest.json de la rama integracion-previo-pluto.
# No toca C:\NEVEN: solo lee los hashes de destino (= lo desplegado hoy). Ejecutar de nuevo si cambia la rama o un destino.
param([string]$ProdRoot = 'C:\NEVEN')
$ErrorActionPreference = 'Stop'
$root = $ProdRoot.TrimEnd('\')
$wt = 'F:\ANTIGRAVITY\2026\NEVEN_wt_integracion-previo-pluto'
$dist = 'F:\ANTIGRAVITY\2026\NEVEN_build_integracion\Dist'
$filesDir = Join-Path $PSScriptRoot 'files'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
if (git -C $wt status --porcelain) { throw 'El worktree tiene cambios sin commitear.' }
New-Item -ItemType Directory -Force $filesDir | Out-Null
Get-ChildItem $filesDir -File -ErrorAction SilentlyContinue | Remove-Item -Force
# Union de los dos paquetes. repo (relativo al worktree o binario compilado) -> destino relativo a C:\NEVEN
$sk = 'src/skills/neven-crear-funcion/'
$items = @(
  @("$dist\NEVEN64.xll", 'NEVEN64.xll'),
  @("$dist\ControlJulia.exe", 'ControlJulia.exe'),
  @('src/libreria/R/R4XCL-0-UT-Ayuda.R', 'functions\R4XCL-0-UT-Ayuda.R'),
  @("${sk}scripts/vendor/LEEME.md", 'skills\neven-crear-funcion\scripts\vendor\LEEME.md'),
  @("${sk}scripts/vendor/listar_funciones_excel.py", 'skills\neven-crear-funcion\scripts\vendor\listar_funciones_excel.py'),
  @("${sk}scripts/vendor/neven_lint_allowlist.json", 'skills\neven-crear-funcion\scripts\vendor\neven_lint_allowlist.json'),
  @("${sk}scripts/vendor/neven_lint.py", 'skills\neven-crear-funcion\scripts\vendor\neven_lint.py'),
  @("${sk}references/librerias.md", 'skills\neven-crear-funcion\references\librerias.md'),
  @("${sk}scripts/evaluar_entorno.py", 'skills\neven-crear-funcion\scripts\evaluar_entorno.py')
)
$files = @()
foreach ($it in $items) {
  $isBin = $it[0] -like '*:\*'
  $src = if ($isBin) { $it[0] } else { Join-Path $wt ($it[0] -replace '/', '\') }
  if (-not (Test-Path -LiteralPath $src)) { throw "Falta $src" }
  $dst = Join-Path $root $it[1]
  $art = Join-Path $filesDir ($it[1].Replace('\', '__'))
  [IO.File]::Copy($src, $art, $true)
  if ((Sha $art) -ne (Sha $src)) { throw "Copia infiel de $src" }
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  $files += [ordered]@{ name = [IO.Path]::GetFileName($dst); mode = 'COPY'; repoPath = $(if ($isBin) { "(compilado) $src" } else { $it[0] -replace '/', '\' }); source = $art; destination = $dst; sourceSha256 = (Sha $art); destSha256Current = $dh; destinoExistiaHoy = ($null -ne $dh) }
}
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$bkRoot = $(if ($root -ieq 'C:\NEVEN') { 'C:\NEVEN_backup' } else { "$root`_backup" })
$out = [ordered]@{
  commit = (git -C $wt log -1 --format=%h); branch = (git -C $wt rev-parse --abbrev-ref HEAD); base = '0bf6f6f'
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root
  backupDir = "$bkRoot`_integracion_$stamp"; nevenConfigModified = $false
  files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot $(if ($root -ieq 'C:\NEVEN') { 'manifest.json' } else { 'manifest.prueba.json' })), ($out | ConvertTo-Json -Depth 5), $utf8NoBom)
$files | ForEach-Object { '{0,-30} nuevo {1} previo {2}' -f $_.name, $_.sourceSha256, $(if ($_.destSha256Current) { $_.destSha256Current } else { '(no existe hoy en destino)' }) }
"backup: $($out.backupDir)  commit: $($out.commit)  archivos: $($files.Count)"