# Genera deploy\files\ (copias byte a byte de lo que se despliega) y manifest.json del encargo julia-sin-imagen.
# Solo LEE C:\NEVEN (no escribe nada alli). Se puede rehacer cuando se quiera, p. ej. si produccion cambia.
# Alcance: SOLO skills\neven-crear-funcion\ del worktree. Los docs que cambio el commit no se despliegan (no existen en C:\NEVEN).
# Por archivo guarda: destination, sourceSha256, destSha256Current (hash de lo desplegado HOY en C:\NEVEN), baseSha256 (hash del
# mismo archivo en master, para detectar si produccion tiene cambios que master no tiene) y action (replace | copy).
# Los archivos con el mismo contenido que produccion (aunque cambie el fin de linea) se omiten; los demas se copian con el fin de linea que ya tiene el archivo en produccion. neven_julia.dll no se lee ni se despliega: solo se registra su
# tamano y fecha para comprobar al final que el despliegue no la toco.
# Uso: New-Manifest.ps1 [-Worktree ...] [-ProdRoot C:\NEVEN] [-BackupBase C:\] [-BaseRef master]
param(
  [string]$Worktree = 'F:\ANTIGRAVITY\2026\NEVEN',
  [string]$ProdRoot = 'C:\NEVEN',
  [string]$BackupBase = 'C:\',
  [string]$BaseRef = 'master'
)
$ErrorActionPreference = 'Stop'
$root = $ProdRoot.TrimEnd('\')
$filesDir = Join-Path $PSScriptRoot 'files'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
# Hash ignorando el fin de linea (CRLF/LF): produccion mezcla ambos y eso no es una diferencia de contenido
function ShaLF($p) {
  $b = [IO.File]::ReadAllBytes($p); $o = New-Object System.Collections.Generic.List[byte]
  for ($k = 0; $k -lt $b.Length; $k++) { if ($b[$k] -eq 13 -and ($k + 1) -lt $b.Length -and $b[$k + 1] -eq 10) { continue }; $o.Add($b[$k]) }
  $h = (New-Object System.Security.Cryptography.SHA256Managed).ComputeHash($o.ToArray())
  ($h | ForEach-Object { $_.ToString('X2') }) -join ''
}
# Bytes con el fin de linea indicado (el worktree usa CRLF por autocrlf; produccion mezcla LF y CRLF por archivo)
function ConvertEol([byte[]]$b, [bool]$crlf) {
  $o = New-Object System.Collections.Generic.List[byte]
  for ($k = 0; $k -lt $b.Length; $k++) {
    if ($b[$k] -eq 13 -and ($k + 1) -lt $b.Length -and $b[$k + 1] -eq 10) { continue }
    if ($b[$k] -eq 10 -and $crlf) { $o.Add(13) }
    $o.Add($b[$k])
  }
  , $o.ToArray()
}
$sinCommit = git -C $Worktree status --porcelain -- src
if ($sinCommit) { throw "Hay cambios sin commitear en src\: $sinCommit" }
New-Item -ItemType Directory -Force $filesDir | Out-Null
Get-ChildItem $filesDir -Recurse -File -ErrorAction SilentlyContinue | Remove-Item -Force
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('nm_' + [guid]::NewGuid().ToString('N') + '.bin')
$sk = Join-Path $Worktree 'src\skills\neven-crear-funcion'
$items = foreach ($g in (Get-ChildItem $sk -Recurse -File | Where-Object { $_.FullName -notmatch '__pycache__|\.pyc$' } | Sort-Object FullName)) {
  [pscustomobject]@{ src = $g.FullName; rel = 'skills\neven-crear-funcion\' + $g.FullName.Substring($sk.Length + 1) }
}
# Ademas del SKILL se despliega functions.jl (con 'import REPL'); su destino en produccion es functions\functions.jl
$items = @($items) + [pscustomobject]@{ src = (Join-Path $Worktree 'src\libreria\JULIA\functions.jl'); rel = 'functions\functions.jl'; git = 'src/libreria/JULIA/functions.jl'; kind = 'functions' }
$files = @(); $omitidos = 0
foreach ($i in $items) {
  $dst = Join-Path $root $i.rel
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  if ($null -ne $dh -and (ShaLF $i.src) -eq (ShaLF $dst)) { $omitidos++; continue }   # mismo contenido (a lo sumo cambia el fin de linea): no se toca
  # El artefacto conserva el fin de linea que ya tiene el archivo en produccion (CRLF si el actual tiene algun CR; LF si no; CRLF si es nuevo)
  $crlf = if ($null -ne $dh) { @([IO.File]::ReadAllBytes($dst) | Where-Object { $_ -eq 13 }).Count -gt 0 } else { $true }
  $art = Join-Path $filesDir ('{0:D2}__{1}' -f ($files.Count + 1), ($i.rel -replace '[\\/]', '__'))
  [IO.File]::WriteAllBytes($art, [byte[]](ConvertEol ([IO.File]::ReadAllBytes($i.src)) $crlf))
  $sh = Sha $art
  if ((ShaLF $art) -ne (ShaLF $i.src)) { throw "Copia infiel de $($i.src)" }
  # contenido en master (git show a archivo, binario)
  $gitPath = if ($i.git) { $i.git } else { 'src/' + ($i.rel -replace '\\', '/') }
  cmd /c "git -C `"$Worktree`" show ${BaseRef}:$gitPath > `"$tmp`" 2>nul"
  $enBase = ($LASTEXITCODE -eq 0) -and (Test-Path -LiteralPath $tmp) -and ((Get-Item -LiteralPath $tmp).Length -gt 0)
  $bh = if ($enBase) { Sha $tmp } else { $null }
  $files += [ordered]@{
    name = [IO.Path]::GetFileName($dst); kind = $(if ($i.kind) { $i.kind } else { 'skill' }); action = $(if ($null -ne $dh) { 'replace' } else { 'copy' })
    source = $art; destination = $dst; relative = $i.rel; sourceSha256 = $sh; destSha256Current = $dh; baseSha256 = $bh
    prodEqualsBase = $(if ($null -ne $dh -and $enBase) { (ShaLF $dst) -eq (ShaLF $tmp) } else { $null })
  }
}
if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
$img = Join-Path $root 'neven_julia.dll'
$imgInfo = if (Test-Path -LiteralPath $img) { $f = Get-Item -LiteralPath $img; [ordered]@{ path = $img; length = $f.Length; lastWriteUtcTicks = $f.LastWriteTimeUtc.Ticks } } else { $null }
$out = [ordered]@{
  commit = (git -C $Worktree rev-parse --short HEAD); branch = (git -C $Worktree rev-parse --abbrev-ref HEAD)
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root; backupBase = $BackupBase
  backupPattern = 'NEVEN_backup_<AAAAMMDD-HHMMSS>'; docsDeployed = $false; neverenConfigModified = $false; startupRDeployed = $false
  neven_julia_dll_no_tocada = $imgInfo
  omitidosPorIgualesAlDesplegado = $omitidos; files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), (New-Object System.Text.UTF8Encoding($false)))
$files | ForEach-Object { '{0,-7} {1,-34} src {2} prod {3}{4}' -f $_.action, $_.name, $_.sourceSha256.Substring(0, 10),
    $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 10) } else { '(nuevo)' }),
    $(if ($_.action -eq 'replace' -and $_.prodEqualsBase -eq $false) { '  <-- PRODUCCION DIFIERE DE ' + $BaseRef + ' (contenido)' } else { '' }) }
"commit: $($out.commit)  a desplegar: $($files.Count) (replace: $(@($files | Where-Object { $_.action -eq 'replace' }).Count), copy: $(@($files | Where-Object { $_.action -eq 'copy' }).Count))  omitidos por ser identicos: $omitidos"
