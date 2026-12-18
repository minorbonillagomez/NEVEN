# Genera deploy\files\ (copias byte a byte) y manifest.json de la rama fix-referencias-lint-pluto.
# No toca C:\NEVEN: solo lee los hashes de destino (= lo desplegado hoy). Ejecutar de nuevo si cambia la rama o un destino.
# El NEVEN64.xll es la copia byte a byte de NEVEN64.dll compilada (src\Build\Core\Release); *.xll no se versiona (.gitignore).
param([string]$ProdRoot = 'C:\NEVEN', [string]$Worktree = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path)
$ErrorActionPreference = 'Stop'
$root = $ProdRoot.TrimEnd('\')
$wt = $Worktree
$built = "$wt\src\Build\Core\Release\NEVEN64.dll"
$filesDir = Join-Path $PSScriptRoot 'files'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
function PeInfo($p) {
  $b = [IO.File]::ReadAllBytes($p); $pe = [BitConverter]::ToInt32($b, 0x3C)
  $nsec = [BitConverter]::ToUInt16($b, $pe + 6); $optSize = [BitConverter]::ToUInt16($b, $pe + 20); $opt = $pe + 24
  $dllc = [BitConverter]::ToUInt16($b, $pe + 94); $expRva = [BitConverter]::ToUInt32($b, $opt + 112); $names = -1
  if ($expRva -ne 0) {
    $sec = $opt + $optSize
    for ($i = 0; $i -lt $nsec; $i++) {
      $s = $sec + 40 * $i; $va = [BitConverter]::ToUInt32($b, $s + 12); $vs = [BitConverter]::ToUInt32($b, $s + 8); $raw = [BitConverter]::ToUInt32($b, $s + 20)
      if ($expRva -ge $va -and $expRva -lt $va + [Math]::Max($vs, [BitConverter]::ToUInt32($b, $s + 16))) { $names = [BitConverter]::ToUInt32($b, $raw + ($expRva - $va) + 24); break }
    }
  }
  [pscustomobject]@{ DllCharacteristics = $dllc; Exports = $names }
}
if (git -C $wt status --porcelain -- src) { throw 'El worktree tiene cambios sin commitear en src.' }
New-Item -ItemType Directory -Force $filesDir | Out-Null
Get-ChildItem $filesDir -File -ErrorAction SilentlyContinue | Remove-Item -Force
$sk = 'src/skills/neven-crear-funcion/scripts/vendor/'
$items = @(
  @($built, 'NEVEN64.xll'),
  @('src/libreria/R/R4XCL-0-UT-Ayuda.R', 'functions\R4XCL-0-UT-Ayuda.R'),
  @('src/libreria/R/R4XCL-0-NevenX.R', 'functions\R4XCL-0-NevenX.R'),
  @('src/Install/functions/aliases.json', 'functions\aliases.json'),
  @("${sk}excel_visibility.h", 'skills\neven-crear-funcion\scripts\vendor\excel_visibility.h'),
  @("${sk}LEEME.md", 'skills\neven-crear-funcion\scripts\vendor\LEEME.md'),
  @("${sk}listar_funciones_excel.py", 'skills\neven-crear-funcion\scripts\vendor\listar_funciones_excel.py'),
  @("${sk}neven_lint.py", 'skills\neven-crear-funcion\scripts\vendor\neven_lint.py'),
  @("${sk}neven_lint_allowlist.json", 'skills\neven-crear-funcion\scripts\vendor\neven_lint_allowlist.json')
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
$pe = PeInfo (Join-Path $filesDir 'NEVEN64.xll')
$peProd = if (Test-Path -LiteralPath (Join-Path $root 'NEVEN64.xll')) { PeInfo (Join-Path $root 'NEVEN64.xll') } else { $null }
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$bkRoot = $(if ($root -ieq 'C:\NEVEN') { 'C:\NEVEN_backup' } else { "$root`_backup" })
$out = [ordered]@{
  commit = (git -C $wt log -1 --format=%h -- src); branch = (git -C $wt rev-parse --abbrev-ref HEAD); base = '6bed5f4'
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root
  backupDir = "$bkRoot`_referencias_$stamp"; nevenConfigModified = $false
  expectedExports = $pe.Exports; expectedDllCharacteristics = ('0x{0:X4}' -f $pe.DllCharacteristics)
  files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot $(if ($root -ieq 'C:\NEVEN') { 'manifest.json' } else { 'manifest.prueba.json' })), ($out | ConvertTo-Json -Depth 5), $utf8NoBom)
$files | ForEach-Object { '{0,-30} nuevo {1} previo {2}' -f $_.name, $_.sourceSha256, $(if ($_.destSha256Current) { $_.destSha256Current } else { '(no existe hoy en destino)' }) }
'XLL nuevo: DllCharacteristics 0x{0:X4}, {1} exports' -f $pe.DllCharacteristics, $pe.Exports
if ($peProd) { 'XLL en produccion hoy: DllCharacteristics 0x{0:X4}, {1} exports' -f $peProd.DllCharacteristics, $peProd.Exports }
"backup: $($out.backupDir)  commit: $($out.commit)  archivos: $($files.Count)"