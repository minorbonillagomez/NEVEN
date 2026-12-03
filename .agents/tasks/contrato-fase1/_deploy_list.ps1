$wt = 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src'
$prod = 'C:\NEVEN\functions'
function Norm($p) { $b = [IO.File]::ReadAllBytes($p); $t = [Text.Encoding]::UTF8.GetString($b).Replace("`r`n", "`n"); [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::UTF8.GetBytes($t))) }
$rows = @()
foreach ($d in 'libreria\R', 'libreria\JULIA', 'libreria\PYTHON', 'Install\functions') {
  Get-ChildItem (Join-Path $wt $d) -File | Where-Object { $_.Extension -in '.R', '.r', '.jl', '.py', '.json' } | ForEach-Object {
    $q = Join-Path $prod $_.Name
    if (-not (Test-Path $q)) { $rows += [pscustomobject]@{ Archivo = $_.Name; Estado = 'NUEVO (no existe en produccion)'; Origen = $d } }
    elseif ((Norm $_.FullName) -ne (Norm $q)) { $rows += [pscustomobject]@{ Archivo = $_.Name; Estado = 'CAMBIADO'; Origen = $d } }
  }
}
$rows | Sort-Object Estado, Archivo | Format-Table -AutoSize | Out-String -Width 200
