# Genera deploy\files (artefactos) y deploy\manifest.json desde el worktree julia-argnames.
# No toca C:\NEVEN: solo lee los hashes actuales de destino. Volver a ejecutar si cambia el
# codigo del worktree o si cambia produccion antes de desplegar.
$ErrorActionPreference = 'Stop'
$wt    = 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\julia-argnames'
$root  = 'C:\NEVEN'
$base  = 'e8e9acb'
$files = Join-Path $PSScriptRoot 'files'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
function ShaLf($p) {   # hash con CRLF normalizado a LF (el repo guarda LF, el disco CRLF)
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
# origen en el worktree | destino bajo C:\NEVEN | modo | paquete que tambien lo despliega (opcional)
# J4XCL-Visor.jl lo despliega tambien graficos-visor (mismo contenido): DataLab Julia lo incluye.
$map = @(
  @('src\libreria\JULIA\functions.jl',          'functions\functions.jl',      'copy'),
  @('src\libreria\JULIA\J4XCL-Visor.jl',        'functions\J4XCL-Visor.jl',    'copy', 'graficos-visor'),
  @('src\ControlPython\startup\datalab_handler.py', 'startup\datalab_handler.py', 'copy')
)
# sha256 de origen que el otro paquete deja en destino (destino actual esperado si ya se desplego)
$otro = @{ 'graficos-visor' = (Get-Content -LiteralPath 'F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\graficos-visor\deploy\manifest.json' -Raw | ConvertFrom-Json).files |
          Where-Object { $_.destination -eq 'C:\NEVEN\functions\J4XCL-Visor.jl' } | ForEach-Object { $_.sourceSha256 } }
if (Test-Path -LiteralPath $files) { Remove-Item -LiteralPath $files -Recurse -Force }
$utf8 = New-Object Text.UTF8Encoding($false)
$list = @()
foreach ($m in $map) {
  $s = Join-Path $wt $m[0]; $rel = $m[1]; $dst = Join-Path $root $rel; $art = Join-Path $files $rel
  [IO.Directory]::CreateDirectory((Split-Path $art -Parent)) | Out-Null
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  $dl = if ($dh) { ShaLf $dst } else { $null }
  $bl = BaseLfSha $m[0]
  $compartido = if ($m.Count -gt 3) { $m[3] } else { $null }
  $merged = $false
  if ($dh -and -not $compartido -and $dl -ne $bl) {
    # Produccion tiene cambios que la rama no tiene: el artefacto es produccion + los cambios de esta rama.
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
  } else { [IO.File]::Copy($s, $art, $true) }
  $list += [ordered]@{
    source = $art; destination = $dst; mode = $m[2]; worktreeSource = $s
    sourceSha256 = (Sha $art); destSha256Current = $dh
    baseLfSha256 = $bl; destMatchesBase = ($null -ne $dl -and $dl -eq $bl); mergedWithProduction = $merged
    sharedWith = $compartido
    destSha256AfterOther = $(if ($compartido) { $otro[$compartido] } else { $null })
  }
}
$out = [ordered]@{
  commit = (git -C $wt rev-parse --short HEAD); baseline = $base; generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
  prodRoot = $root; backupPrefix = 'NEVEN_backup_julia_argnames'; neverenConfigModified = $false
  cleanPycache = @('C:\NEVEN\startup\__pycache__', 'C:\NEVEN\functions\__pycache__')
  restart = @('NEVEN Studio (start_studio.py), por datalab_handler.py', 'Excel (y ControlJulia), por functions.jl')
  files = $list
}
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), $utf8)
$list | ForEach-Object { '{0} | src {1} | dest {2} | ={3}' -f $_.destination.Substring(8), $_.sourceSha256.Substring(0, 10), $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 10) } else { '(nuevo)' }), $_.destMatchesBase }
"commit: $($out.commit)"
