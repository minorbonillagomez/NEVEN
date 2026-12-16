# Genera deploy\files\ (copias byte a byte de lo que se despliega) y manifest.json del encargo skill-funciones.
# Despliega SOLO archivos nuevos: (1) las dos funciones del piloto en C:\NEVEN\functions (usr_* y UC_*.json)
# y (2) la carpeta del SKILL en C:\NEVEN\skills\neven-crear-funcion (ruta propuesta en plan.md, seccion 3).
# No toca C:\NEVEN: solo LEE si el destino existe. Ejecutar de nuevo si cambia la rama o algun destino.
param([string]$Worktree = 'F:\ANTIGRAVITY\2026\NEVEN-wt\skill-funciones')
$ErrorActionPreference = 'Stop'
$root = 'C:\NEVEN'
$filesDir = Join-Path $PSScriptRoot 'files'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$dirty = git -C $Worktree status --porcelain -- src/skills NEVEN-funciones .agents/tasks/skill-funciones/piloto
if ($dirty) { throw "Hay cambios sin commitear en lo desplegable: $dirty" }
New-Item -ItemType Directory -Force $filesDir | Out-Null
Get-ChildItem $filesDir -Recurse -File -ErrorAction SilentlyContinue | Remove-Item -Force
$items = @()   # kind, srcFull, relDest (relativo a C:\NEVEN), art
# 1. Funciones del piloto
$fun = @(
  @{ s = 'NEVEN-funciones\RegresionBoxCoxMV\usr_RegresionBoxCoxMV.R' },
  @{ s = 'NEVEN-funciones\RegresionBoxCoxMV\UC_RegresionBoxCoxMV_R.json' },
  @{ s = '.agents\tasks\skill-funciones\piloto\julia\NEVEN-funciones\TrayectoriaEDO\usr_TrayectoriaEDO.jl' },
  @{ s = '.agents\tasks\skill-funciones\piloto\julia\NEVEN-funciones\TrayectoriaEDO\UC_TrayectoriaEDO_Julia.json' })
foreach ($f in $fun) { $full = Join-Path $Worktree $f.s; $n = [IO.Path]::GetFileName($full); $items += [pscustomobject]@{ kind = 'functions'; src = $full; rel = "functions\$n"; art = "functions__$n" } }
# 2. Carpeta del SKILL
$sk = Join-Path $Worktree 'src\skills\neven-crear-funcion'
foreach ($g in (Get-ChildItem $sk -Recurse -File | Where-Object { $_.FullName -notmatch '__pycache__|\.pyc$' } | Sort-Object FullName)) {
  $r = $g.FullName.Substring($sk.Length + 1)
  $items += [pscustomobject]@{ kind = 'skill'; src = $g.FullName; rel = "skills\neven-crear-funcion\$r"; art = 'skill__' + ($r -replace '[\\/]', '__') }
}
$files = @()
foreach ($i in $items) {
  if (-not (Test-Path -LiteralPath $i.src)) { throw "Falta el origen $($i.src)" }
  $art = Join-Path $filesDir $i.art
  [IO.File]::Copy($i.src, $art, $true)
  if ((Sha $art) -ne (Sha $i.src)) { throw "Copia infiel de $($i.src)" }
  $dst = Join-Path $root $i.rel
  $dh = if (Test-Path -LiteralPath $dst) { Sha $dst } else { $null }
  $files += [ordered]@{ name = [IO.Path]::GetFileName($dst); kind = $i.kind; action = 'copy'; source = $art; destination = $dst; sourceSha256 = (Sha $art); destSha256Current = $dh }
}
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$out = [ordered]@{
  commit = (git -C $Worktree rev-parse --short HEAD); branch = (git -C $Worktree rev-parse --abbrev-ref HEAD)
  generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); prodRoot = $root
  backupDir = "C:\NEVEN_backup_skill_$stamp"; neverenConfigModified = $false; startupRDeployed = $false; files = $files }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'manifest.json'), ($out | ConvertTo-Json -Depth 5), (New-Object System.Text.UTF8Encoding($false)))
$files | ForEach-Object { '{0,-10} {1,-44} src {2} dest {3}' -f $_.kind, $_.name, $_.sourceSha256.Substring(0, 12), $(if ($_.destSha256Current) { 'EXISTE ' + $_.destSha256Current.Substring(0, 12) } else { '(nuevo)' }) }
"backup: $($out.backupDir)  commit: $($out.commit)  archivos: $($files.Count)  con destino existente: $(@($files | Where-Object { $_.destSha256Current }).Count)"