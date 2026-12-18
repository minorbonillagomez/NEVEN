# Genera deploy\files\NEVEN64.xll (copia byte a byte de NEVEN64.dll compilada) y manifest.json de la rama fix-julia-respawn-loop.
# No toca C:\NEVEN: solo lee los hashes de destino (= lo desplegado hoy). Ejecutar de nuevo si cambia la rama o un destino.
# ControlJulia.exe no cambia en esta correccion (ningun archivo de src\ControlJulia modificado): no se despliega, solo se comprueba su hash.
param([string]$ProdRoot = 'C:\NEVEN')
$ErrorActionPreference = 'Stop'
$root = $ProdRoot.TrimEnd('\')
$wt = 'F:\ANTIGRAVITY\2026\NEVEN_wt\fix-julia-respawn-loop'
$built = "$wt\src\Build\Core\Release\NEVEN64.dll"
$filesDir = Join-Path $PSScriptRoot 'files'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
if (git -C $wt status --porcelain -- src) { throw 'El worktree tiene cambios sin commitear en src.' }
New-Item -ItemType Directory -Force $filesDir | Out-Null
$art = Join-Path $filesDir 'NEVEN64.xll'
[IO.File]::Copy($built, $art, $true)
if ((Sha $art) -ne (Sha $built)) { throw 'Copia infiel de NEVEN64.dll' }
$dst = Join-Path $root 'NEVEN64.xll'
$dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
$cj = Join-Path $root 'ControlJulia.exe'
$cjh = if (Test-Path -LiteralPath $cj) { Sha $cj } else { $null }
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$bkRoot = $(if ($root -ieq 'C:\NEVEN') { 'C:\NEVEN_backup' } else { "$root`_backup" })
$files = @([ordered]@{ name = 'NEVEN64.xll'; mode = 'COPY'; repoPath = "(compilado) $built"; source = $art; destination = $dst; sourceSha256 = (Sha $art); destSha256Current = $dh; destinoExistiaHoy = ($null -ne $dh) })
$out = [ordered]@{
  commit = (git -C $wt log -1 --format=%h -- src); branch = (git -C $wt rev-parse --abbrev-ref HEAD); base = 'bcd4ef9'
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root
  backupDir = "$bkRoot`_respawn_$stamp"; nevenConfigModified = $false
  expectedExports = 2111; expectedDllCharacteristics = '0x4160'
  controlJuliaUnchanged = [ordered]@{ destination = $cj; sha256 = $cjh }
  files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot $(if ($root -ieq 'C:\NEVEN') { 'manifest.json' } else { 'manifest.prueba.json' })), ($out | ConvertTo-Json -Depth 5), $utf8NoBom)
$files | ForEach-Object { '{0,-18} nuevo {1} previo {2}' -f $_.name, $_.sourceSha256, $(if ($_.destSha256Current) { $_.destSha256Current } else { '(no existe hoy en destino)' }) }
"ControlJulia.exe en destino (no se despliega): $cjh"
"backup: $($out.backupDir)  commit: $($out.commit)  archivos: $($files.Count)"