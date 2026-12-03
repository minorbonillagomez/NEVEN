# Genera manifest.json del despliegue unificado (sin-rownames + racp-registro). No toca C:\NEVEN: solo lee hashes de destino.
# Los artefactos de deploy\files\ ya estan copiados; este script solo los hashea y los compara con el origen.
$ErrorActionPreference = 'Stop'
$root = 'C:\NEVEN'
$filesDir = Join-Path $PSScriptRoot 'files'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$wt = 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\sin-rownames'
$racpSha = '3735A5B9D7AF1549B12D1B9E6542D7D2CB83284245878BEFB733711448089B0F'  # manifest de racp-registro
$map = @(
  @('functions__R4XCL-AD-ACP.R', 'functions\R4XCL-AD-ACP.R', 'R', 'src\libreria\R\R4XCL-AD-ACP.R'),
  @('ControlR.exe', 'ControlR.exe', 'B', 'src\Build\ControlR\Release\ControlR.exe'))
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$files = @()
foreach ($m in $map) {
  $art = Join-Path $filesDir $m[0]; $dst = Join-Path $root $m[1]
  if ($m[2] -eq 'R') {
    $b = [IO.File]::ReadAllBytes($art)
    if ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { throw "BOM en $art" }
    if ((Sha $art) -ne $racpSha) { throw "El .R no coincide con el sha256 del paquete racp-registro" }
  } else {
    if ((Sha $art) -ne (Sha (Join-Path $wt $m[3]))) { throw "ControlR.exe de files\ distinto al del worktree" }
  }
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  $files += [ordered]@{ name = [IO.Path]::GetFileName($dst); mode = $m[2]; repoPath = $m[3]; source = $art; destination = $dst; sourceSha256 = (Sha $art); destSha256Current = $dh }
}
$out = [ordered]@{
  commit = (git -C $wt rev-parse --short HEAD)
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root
  backupDir = "C:\NEVEN_backup_sin_rownames_$stamp"; neverenConfigModified = $false; files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
$files | ForEach-Object { '{0,-16} {1,-2} src {2} dest {3}' -f $_.name, $_.mode, $_.sourceSha256.Substring(0, 12), $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 12) } else { '(nuevo)' }) }
"backup: $($out.backupDir)  commit: $($out.commit)"