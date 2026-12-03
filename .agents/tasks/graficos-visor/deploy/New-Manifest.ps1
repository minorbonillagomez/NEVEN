# Genera deploy\files (artefactos) y deploy\manifest.json desde el worktree graficos-visor.
# No toca C:\NEVEN: solo lee los hashes actuales de destino. Volver a ejecutar si cambia el
# codigo del worktree o si cambia produccion antes de desplegar.
$ErrorActionPreference = 'Stop'
$wt    = 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\graficos-visor'
$root  = 'C:\NEVEN'
$base  = '3082b98'
$files = Join-Path $PSScriptRoot 'files'
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
function ShaLf($p) {   # hash del contenido con CRLF normalizado a LF (el repo guarda LF, el disco CRLF)
  $b = [IO.File]::ReadAllBytes($p); $ms = New-Object IO.MemoryStream
  for ($i = 0; $i -lt $b.Length; $i++) { if ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10) { continue }; $ms.WriteByte($b[$i]) }
  $sha = [Security.Cryptography.SHA256]::Create(); ([BitConverter]::ToString($sha.ComputeHash($ms.ToArray())) -replace '-', '')
}
function BaseLfSha($rel) {
  $tmp = [IO.Path]::GetTempFileName()
  $psi = New-Object Diagnostics.ProcessStartInfo 'git', "-C `"$wt`" show ${base}:$($rel.Replace('\','/'))"
  $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true; $psi.UseShellExecute = $false
  $p = [Diagnostics.Process]::Start($psi); $fs = [IO.File]::Create($tmp); $p.StandardOutput.BaseStream.CopyTo($fs); $fs.Close(); $p.WaitForExit()
  $h = if ($p.ExitCode -eq 0) { ShaLf $tmp } else { $null }
  Remove-Item $tmp -Force; $h
}
# origen en el worktree | destino bajo C:\NEVEN | modo: utf8 (UTF-8 sin BOM, R) o copy (bytes exactos)
# 4.o elemento opcional: otro worktree de origen para ese archivo
$map = @(
  @('src\libreria\R\R4XCL-0-Visor.R',           'functions\R4XCL-0-Visor.R',           'utf8'),
  @('src\libreria\R\R4XCL-AD-ACP.R',            'functions\R4XCL-AD-ACP.R',            'utf8'),
  @('src\libreria\R\R4XCL-AD-D3.R',             'functions\R4XCL-AD-D3.R',             'utf8'),
  @('src\libreria\R\R4XCL-AD-Dashboard.R',      'functions\R4XCL-AD-Dashboard.R',      'utf8'),
  @('src\libreria\R\R4XCL-AD-Esquisse.R',       'functions\R4XCL-AD-Esquisse.R',       'utf8'),
  @('src\libreria\R\R4XCL-AD-Map.R',            'functions\R4XCL-AD-Map.R',            'utf8'),
  @('src\libreria\R\R4XCL-AD-NonParRolCor.R',   'functions\R4XCL-AD-NonParRolCor.R',   'utf8'),
  @('src\libreria\R\R4XCL-AD-Pivot.R',          'functions\R4XCL-AD-Pivot.R',          'utf8'),
  @('src\libreria\R\R4XCL-AD-TextMining.R',     'functions\R4XCL-AD-TextMining.R',     'utf8'),
  @('src\libreria\R\R4XCL-GR-Graficacion.R',    'functions\R4XCL-GR-Graficacion.R',    'utf8'),
  @('src\libreria\R\R4XCL-GR-Mapa.R',           'functions\R4XCL-GR-Mapa.R',           'utf8'),
  @('src\libreria\R\R4XCL-GR-PlotlyView.R',     'functions\R4XCL-GR-PlotlyView.R',     'utf8'),
  @('src\libreria\R\R4XCL-GR-QuickPlot.R',      'functions\R4XCL-GR-QuickPlot.R',      'utf8'),
  @('src\libreria\JULIA\J4XCL-Visor.jl',        'functions\J4XCL-Visor.jl',            'copy', 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\visor-julia-json'),  # sin JSON3 (visor-julia-json)
  @('src\libreria\PYTHON\neven_visor.py',       'functions\neven_visor.py',            'copy'),
  @('src\startup\startup.r',                    'startup\startup.r',                   'utf8'),
  @('src\startup\neven_http_server.py',         'startup\neven_http_server.py',        'copy'),
  @('src\TaskPane\datalab.js',                  'taskpane\datalab.js',                 'copy'),
  @('src\TaskPane\visor.js',                    'taskpane\visor.js',                   'copy'),
  @('src\TaskPane\taskpane.html',               'taskpane\taskpane.html',              'copy')
)
if (Test-Path -LiteralPath $files) { Remove-Item -LiteralPath $files -Recurse -Force }
$utf8 = New-Object Text.UTF8Encoding($false)
$list = @()
foreach ($m in $map) {
  $s = Join-Path $(if ($m.Count -gt 3) { $m[3] } else { $wt }) $m[0]; $rel = $m[1]; $dst = Join-Path $root $rel; $art = Join-Path $files $rel
  [IO.Directory]::CreateDirectory((Split-Path $art -Parent)) | Out-Null
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  $dl = if ($dh) { ShaLf $dst } else { $null }
  $bl = BaseLfSha $m[0]
  $merged = $false
  if ($dh -and $dl -ne $bl) {
    # Produccion tiene cambios que la rama no tiene (p. ej. R.ACP de acp-paridad, startup.r sin precarga):
    # el artefacto es produccion + los cambios de esta rama (git merge-file base/produccion/rama), nunca la rama sola.
    $merged = $true
    $t = [IO.Path]::GetTempPath() + [guid]::NewGuid().ToString('N')
    $baseTxt = (& git -C $wt show "${base}:$($m[0].Replace('\','/'))") -join "`n"
    $prodRaw = [IO.File]::ReadAllText($dst, $utf8); $crlf = $prodRaw.Contains("`r`n")
    [IO.File]::WriteAllText("$t.base", $baseTxt.TrimEnd("`n") + "`n", $utf8)
    [IO.File]::WriteAllText("$t.prod", $prodRaw.Replace("`r`n", "`n"), $utf8)
    [IO.File]::WriteAllText("$t.mine", [IO.File]::ReadAllText($s, $utf8).Replace("`r`n", "`n"), $utf8)
    $out = & git merge-file -p "$t.prod" "$t.base" "$t.mine"
    if ($LASTEXITCODE -ne 0) { throw "Conflicto al fusionar $($m[0]) con produccion ($LASTEXITCODE conflictos). Resolver a mano." }
    $txt = ($out -join "`n") + "`n"
    if ($crlf) { $txt = $txt.Replace("`n", "`r`n") }
    [IO.File]::WriteAllText($art, $txt, $utf8)
    Remove-Item "$t.base", "$t.prod", "$t.mine" -Force
  } elseif ($m[2] -eq 'utf8') { [IO.File]::WriteAllText($art, [IO.File]::ReadAllText($s, $utf8), $utf8) } else { [IO.File]::Copy($s, $art, $true) }
  $list += [ordered]@{
    source = $art; destination = $dst; mode = $m[2]; worktreeSource = $s
    sourceSha256 = (Sha $art); destSha256Current = $dh
    baseLfSha256 = $bl; destMatchesBase = ($null -ne $dl -and $dl -eq $bl); mergedWithProduction = $merged
  }
}
$out = [ordered]@{
  commit = (git -C $wt rev-parse --short HEAD); baseline = $base; generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
  prodRoot = $root; backupDir = "C:\NEVEN_backup_graficos_visor_$stamp"; neverenConfigModified = $false
  cleanPycache = @('C:\NEVEN\startup\__pycache__')
  restart = @('NEVEN Studio (start_studio.py), por neven_http_server.py', 'Excel, por R4XCL-0-Visor.R nuevo y las funciones R cambiadas')
  files = $list
}
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), $utf8)
$list | ForEach-Object { '{0} | src {1} | dest {2} | ={3}' -f $_.destination.Substring(8), $_.sourceSha256.Substring(0, 10), $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 10) } else { '(nuevo)' }), $_.destMatchesBase }
"backup: $($out.backupDir)  commit: $($out.commit)"
