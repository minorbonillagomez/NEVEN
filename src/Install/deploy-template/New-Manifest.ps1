# Plantilla de generacion de manifest.json (src\Install\deploy-template). Genera files\ (copias byte a byte de lo que se despliega)
# y manifest.json con el campo task, que Deploy-NEVEN.ps1 usa para localizar la autorizacion (deploy-<task>.ok).
# Solo LEE la produccion (-ProdRoot) para guardar el hash de lo desplegado hoy; no escribe en ella.
# Los archivos cuyo hash ya coincide con produccion se omiten. neven-config.json y aliases.json no se pueden incluir.
# Spec (deploy-spec.json junto al script, o -Spec): lista de items y sus archivos. Ejemplo:
#   { "requiredItems": [], "itemsFueraDeAll": [],
#     "items": [ { "item": "studio", "files": [ { "source": "src\\startup\\neven_http_server.py", "relative": "startup\\neven_http_server.py" } ] } ] }
#   "source" es relativo a -Worktree; "relative" es la ruta bajo la raiz de destino.
# Uso: New-Manifest.ps1 -Task <nombre> -Worktree F:\ANTIGRAVITY\2026\NEVEN_wt\<tarea> [-Spec ...] [-ProdRoot C:\NEVEN] [-Base <hash>]
# Despues de cada merge a master y antes de desplegar hay que regenerar el manifiesto y autorizar ese manifiesto.
param(
  [Parameter(Mandatory = $true)][string]$Task,
  [Parameter(Mandatory = $true)][string]$Worktree,
  [string]$Spec = '',
  [string]$ProdRoot = 'C:\NEVEN',
  [string]$BackupBase = 'C:\',
  [string]$Base = ''
)
$ErrorActionPreference = 'Stop'
if (-not $Spec) { $Spec = Join-Path $PSScriptRoot 'deploy-spec.json' }
if ($Task -notmatch '^[A-Za-z0-9._-]+$') { throw "Nombre de tarea no valido '$Task' (letras, numeros, punto, guion y guion bajo)." }
$root = $ProdRoot.TrimEnd('\')
$filesDir = Join-Path $PSScriptRoot 'files'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
# Hash con CRLF normalizado a LF: dice si un archivo que difiere de produccion difiere solo en el fin de linea
function ShaLf($p) { $b = [IO.File]::ReadAllBytes($p); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10) { continue }; $o.Add($b[$i]) }; [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray())) }
if (-not (Test-Path -LiteralPath $Spec)) { throw "Falta la especificacion $Spec (ver el ejemplo en la cabecera)." }
$sp = Get-Content -LiteralPath $Spec -Raw -Encoding UTF8 | ConvertFrom-Json
$sinCommit = git -C $Worktree status --porcelain -- src
if ($sinCommit) { throw "Hay cambios sin commitear en src\: $sinCommit" }
New-Item -ItemType Directory -Force $filesDir | Out-Null
Get-ChildItem $filesDir -Recurse -File -ErrorAction SilentlyContinue | Remove-Item -Force
$lista = New-Object System.Collections.Generic.List[object]
foreach ($it in @($sp.items)) {
  foreach ($f in @($it.files)) { $lista.Add([pscustomobject]@{ item = [string]$it.item; origen = (Join-Path $Worktree $f.source); rel = [string]$f.relative }) }
}
$files = @(); $omitidos = @()
foreach ($e in $lista) {
  if (-not (Test-Path -LiteralPath $e.origen)) { throw "Falta el origen $($e.origen)" }
  $dst = Join-Path $root $e.rel
  $sh = Sha $e.origen
  $dh = $null
  if (Test-Path -LiteralPath $dst) { $dh = Sha $dst }
  if ($dh -eq $sh) { $omitidos += $e.rel; continue }
  $art = Join-Path $filesDir ('{0:D3}__{1}' -f ($files.Count + 1), ($e.rel -replace '[\\/]', '__'))
  [IO.File]::Copy($e.origen, $art, $true)
  if ((Sha $art) -ne $sh) { throw "Copia infiel de $($e.origen)" }
  $act = 'copy'; if ($null -ne $dh) { $act = 'replace' }
  $soloEol = $false; if ($null -ne $dh) { $soloEol = ((ShaLf $art) -eq (ShaLf $dst)) }
  $files += [ordered]@{
    name = [IO.Path]::GetFileName($dst); item = $e.item; required = $false; action = $act
    source = $art; destination = $dst; relative = $e.rel; sourceSha256 = $sh; destSha256Current = $dh; bytes = (Get-Item -LiteralPath $art).Length
    soloDifiereEnFinDeLinea = $soloEol }
}
$items = @($files | ForEach-Object { $_.item } | Select-Object -Unique)
$out = [ordered]@{
  task = $Task; commit = (git -C $Worktree rev-parse --short HEAD); branch = (git -C $Worktree rev-parse --abbrev-ref HEAD); base = $Base
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root; backupBase = $BackupBase
  backupPattern = 'NEVEN_backup_<AAAAMMDD-HHMMSS>'; items = $items; itemsFueraDeAll = @($sp.itemsFueraDeAll); requiredItems = @($sp.requiredItems)
  omitidosPorIgualesAlDesplegado = $omitidos.Count; files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 6), (New-Object System.Text.UTF8Encoding($false)))
$files | ForEach-Object { '{0,-10} {1,-7} {2,-60} src {3} prod {4}' -f $_.item, $_.action, $_.relative, $_.sourceSha256.Substring(0, 10), $(if ($_.destSha256Current) { $_.destSha256Current.Substring(0, 10) } else { '(nuevo)' }) }
"omitidos por ser identicos a produccion: $($omitidos.Count)"
foreach ($it in $items) {
  $g = @($files | Where-Object { $_.item -eq $it })
  "item $it`: $($g.Count) archivos (replace: $(@($g | Where-Object { $_.action -eq 'replace' }).Count), copy: $(@($g | Where-Object { $_.action -eq 'copy' }).Count))"
}
"task: $Task  commit: $($out.commit)  a desplegar: $($files.Count)  items: $($items -join ', ')"
"SHA-256 del manifest.json (lo que autoriza el orquestador): $(Sha (Join-Path $PSScriptRoot 'manifest.json'))"
