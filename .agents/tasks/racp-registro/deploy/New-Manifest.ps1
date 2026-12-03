# Correccion del registro de R.ACP: genera deploy\files\ (solo el .R cambiado, desde el worktree racp-registro) y deploy\manifest.json.
# No toca C:\NEVEN: solo lee los hashes actuales de destino.
$ErrorActionPreference = 'Stop'
$repoSrc = 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\racp-registro\src'
$root = 'C:\NEVEN'
$filesDir = Join-Path $PSScriptRoot 'files'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$map = @(, @('libreria\R\R4XCL-AD-ACP.R', 'functions\R4XCL-AD-ACP.R', 'R'))
if (Test-Path $filesDir) { Remove-Item $filesDir -Recurse -Force }
New-Item -ItemType Directory $filesDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$files = @()
foreach ($m in $map) {
  $s = Join-Path $repoSrc $m[0]
  $dst = Join-Path $root $m[1]
  $art = Join-Path $filesDir ($m[1] -replace '\\', '__')
  $bytes = [IO.File]::ReadAllBytes($s)
  if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { throw "BOM en $s" }
  [IO.File]::WriteAllText($art, $utf8NoBom.GetString($bytes), $utf8NoBom)
  if ((Sha $art) -ne (Sha $s)) { throw "El .R no es UTF-8 limpio (la recodificacion cambia el hash): $s" }
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  $files += [ordered]@{
    name = [IO.Path]::GetFileName($dst); mode = $m[2]; repoPath = ('src\' + $m[0]);
    source = $art; destination = $dst; sourceSha256 = (Sha $art); destSha256Current = $dh }
}
$out = [ordered]@{
  commit = (git -C 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\racp-registro' rev-parse --short HEAD)
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root
  backupDir = "C:\NEVEN_backup_racp_registro_$stamp"; neverenConfigModified = $false; files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), $utf8NoBom)
$files | ForEach-Object { '{0,-24} {1,-3} src {2} dest {3}' -f $_.name, $_.mode, $_.sourceSha256.Substring(0, 12), $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 12) } else { '(nuevo)' }) }
"backup: $($out.backupDir)  commit: $($out.commit)"