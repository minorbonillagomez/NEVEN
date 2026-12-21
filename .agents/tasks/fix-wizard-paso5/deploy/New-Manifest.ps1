# Genera deploy\files\ (copias byte a byte de lo que se despliega) y manifest.json del encargo fix-wizard-paso5.
# Este paquete SI reemplaza archivos existentes de C:\NEVEN. Por archivo guarda: destination, sourceSha256,
# destSha256Current (hash de lo desplegado HOY, leido de C:\NEVEN en solo lectura), baseSha256 (hash del mismo archivo en el
# checkout principal sobre master, para detectar si produccion tiene cambios que master no tiene) y action (replace | copy).
# No escribe en C:\NEVEN: solo LEE. Se puede rehacer cuando se quiera.
# Uso: New-Manifest.ps1 [-Worktree ...] [-ProdRoot C:\NEVEN] [-BackupBase C:\] [-MainCheckout ...]
param(
  [string]$Worktree = 'F:\ANTIGRAVITY\2026\NEVEN_wt\fix-wizard-paso5',
  [string]$ProdRoot = 'C:\NEVEN',
  [string]$BackupBase = 'C:\',
  [string]$MainCheckout = 'F:\ANTIGRAVITY\2026\NEVEN'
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
$sinCommit = git -C $Worktree status --porcelain -- src
if ($sinCommit) { throw "Hay cambios sin commitear en src\: $sinCommit" }
New-Item -ItemType Directory -Force $filesDir | Out-Null
Get-ChildItem $filesDir -Recurse -File -ErrorAction SilentlyContinue | Remove-Item -Force
$src = Join-Path $Worktree 'src'
# origen (relativo a src\) -> destino (relativo a la raiz de produccion)
$mapa = @(
  @('startup\creador_funciones.py',                    'startup\creador_funciones.py'),
  @('TaskPane\taskpane.html',                          'taskpane\taskpane.html'),
  @('TaskPane\creador-funciones.js',                   'taskpane\creador-funciones.js'),
  @('Install\prompts\creador_funciones.txt',           'prompts\creador_funciones.txt')
)
$items = @()
foreach ($m in $mapa) { $items += [pscustomobject]@{ kind = 'codigo'; src = (Join-Path $src $m[0]); rel = $m[1]; base = (Join-Path $MainCheckout ('src\' + $m[0])) } }
$files = @(); $omitidos = 0
foreach ($i in $items) {
  if (-not (Test-Path -LiteralPath $i.src)) { throw "Falta el origen $($i.src)" }
  $dst = Join-Path $root $i.rel
  $sh = Sha $i.src
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  if ($dh -eq $sh) { $omitidos++; continue }                     # ya esta desplegado igual: no se toca
  $art = Join-Path $filesDir ('{0:D2}__{1}' -f ($files.Count + 1), ($i.rel -replace '[\\/]', '__'))
  [IO.File]::Copy($i.src, $art, $true)
  if ((Sha $art) -ne $sh) { throw "Copia infiel de $($i.src)" }
  $bh = if (Test-Path -LiteralPath $i.base) { Sha $i.base } else { $null }
  $files += [ordered]@{
    name = [IO.Path]::GetFileName($dst); kind = $i.kind; action = $(if ($null -ne $dh) { 'replace' } else { 'copy' })
    source = $art; destination = $dst; relative = $i.rel; sourceSha256 = $sh; destSha256Current = $dh; baseSha256 = $bh
    prodEqualsBase = $(if ($null -ne $dh -and $null -ne $bh) { (ShaLF $dst) -eq (ShaLF $i.base) } else { $null })
  }
}
$out = [ordered]@{
  commit = (git -C $Worktree rev-parse --short HEAD); branch = (git -C $Worktree rev-parse --abbrev-ref HEAD)
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root; backupBase = $BackupBase
  backupPattern = 'NEVEN_backup_<AAAAMMDD-HHMMSS>'; neverenConfigModified = $false; startupRDeployed = $false
  omitidosPorIgualesAlDesplegado = $omitidos; files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), (New-Object System.Text.UTF8Encoding($false)))
$files | ForEach-Object { '{0,-8} {1,-7} {2,-32} src {3} prod {4}{5}' -f $_.kind, $_.action, $_.name, $_.sourceSha256.Substring(0, 10),
    $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 10) } else { '(nuevo)' }),
    $(if ($_.action -eq 'replace' -and $_.prodEqualsBase -eq $false) { '  <-- PRODUCCION DIFIERE DE master (contenido)' } else { '' }) }
"commit: $($out.commit)  a desplegar: $($files.Count) (replace: $(@($files | Where-Object { $_.action -eq 'replace' }).Count), copy: $(@($files | Where-Object { $_.action -eq 'copy' }).Count))  omitidos por ser identicos: $omitidos"
