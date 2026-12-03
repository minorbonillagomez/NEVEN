<#
.SYNOPSIS
  Despliegue J.ACP / P.ACP / R.ACP (rama acp-paridad) hacia C:\NEVEN.
.DESCRIPTION
  Lee manifest.json y copia deploy\files\* a sus destinos.
  - Un solo respaldo en $BackupDir (si ya existe, se niega a sobrescribirlo).
  - Se niega a ejecutar si Excel esta abierto (en -DryRun solo avisa).
  - Requiere -Aprobado (salvo en -DryRun, que no escribe nada).
  - -Rollback restaura el respaldo y borra los archivos que no existian antes.
  - Postcheck: SHA256 de cada destino contra el origen del manifiesto.
  - Archivos .R: UTF-8 sin BOM (ReadAllText/WriteAllText). Resto: [System.IO.File]::Copy.
  No detiene ni inicia servicios; reiniciar servidor HTTP y Excel es manual.
.EXAMPLE
  .\Deploy-NEVEN.ps1 -DryRun
  .\Deploy-NEVEN.ps1 -Aprobado
  .\Deploy-NEVEN.ps1 -Rollback -Aprobado
#>
[CmdletBinding()]
param(
    [switch]$Aprobado,
    [switch]$Rollback,
    [switch]$DryRun,
    [string]$BackupDir = 'C:\NEVEN_backups\acp-paridad'
)
$ErrorActionPreference = 'Stop'
$here     = Split-Path -Parent $MyInvocation.MyCommand.Path
$filesDir = Join-Path $here 'files'
$manifest = Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json
$backupFiles = Join-Path $BackupDir 'files'
$backupIndex = Join-Path $BackupDir 'index.json'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Get-Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function Say([string]$m) { $pre = ''; if ($DryRun) { $pre = '[DRY-RUN] ' }; Write-Host ($pre + $m) }

# --- Guardas ---------------------------------------------------------------
if ($DryRun -and $Rollback) { }  # permitido: simula el rollback
if (-not $DryRun -and -not $Aprobado) {
    throw 'Falta -Aprobado. Sin aprobacion explicita no se ejecuta (use -DryRun para simular).'
}
$excel = @(Get-Process -Name EXCEL -ErrorAction SilentlyContinue)
if ($excel.Count -gt 0) {
    if ($DryRun) { Write-Warning "Excel esta abierto (PID $($excel.Id -join ',')). En ejecucion real el script se negaria a correr." }
    else { throw "Excel esta abierto (PID $($excel.Id -join ',')). Cierrelo y reintente." }
}

# --- Verificacion de origen ------------------------------------------------
$bad = 0
foreach ($it in $manifest.items) {
    $src = Join-Path $filesDir $it.file
    if (-not (Test-Path -LiteralPath $src)) { Write-Host "FALTA origen: $src"; $bad++; continue }
    if ((Get-Sha $src) -ne $it.sha256_origin) { Write-Host "HASH de origen distinto al manifiesto: $($it.file)"; $bad++ }
}
if ($bad -gt 0 -and -not $Rollback) { throw "Origen inconsistente ($bad). Regenerar manifest y files." }

# --- Rollback --------------------------------------------------------------
if ($Rollback) {
    if (-not (Test-Path -LiteralPath $backupIndex)) { throw "No hay respaldo en $BackupDir." }
    $idx = Get-Content $backupIndex -Raw | ConvertFrom-Json
    foreach ($e in $idx.items) {
        if ($e.existed) {
            $b = Join-Path $backupFiles $e.file
            Say "RESTAURA $($e.destination) <- $b"
            if (-not $DryRun) { [System.IO.File]::Copy($b, $e.destination, $true) }
        } else {
            Say "BORRA (no existia antes) $($e.destination)"
            if (-not $DryRun -and (Test-Path -LiteralPath $e.destination)) { Remove-Item -LiteralPath $e.destination }
        }
    }
    if (-not $DryRun) {
        $fail = 0
        foreach ($e in $idx.items) {
            if ($e.existed) {
                if ((Get-Sha $e.destination) -ne $e.sha256_before) { Write-Host "POSTCHECK rollback FALLA: $($e.destination)"; $fail++ }
            } elseif (Test-Path -LiteralPath $e.destination) { Write-Host "POSTCHECK rollback FALLA (aun existe): $($e.destination)"; $fail++ }
        }
        if ($fail -gt 0) { throw "Rollback con $fail diferencias." }
        Write-Host 'Rollback OK. Reinicie el servidor HTTP y Excel manualmente.'
    }
    return
}

# --- Respaldo unico --------------------------------------------------------
if (Test-Path -LiteralPath $backupIndex) {
    throw "Ya existe un respaldo en $BackupDir. Haga -Rollback o muevalo antes de volver a desplegar (el respaldo es unico)."
}
$index = @()
foreach ($it in $manifest.items) {
    $dest = $it.destination
    $existed = Test-Path -LiteralPath $dest
    $sha = $null; if ($existed) { $sha = Get-Sha $dest }
    $index += [ordered]@{ file = $it.file; destination = $dest; existed = $existed; sha256_before = $sha }
    if ($existed) { Say "RESPALDA $dest -> $(Join-Path $backupFiles $it.file)" } else { Say "NUEVO (sin respaldo) $dest" }
}
if (-not $DryRun) {
    New-Item -ItemType Directory -Force $backupFiles | Out-Null
    foreach ($e in $index) {
        if ($e.existed) { [System.IO.File]::Copy($e.destination, (Join-Path $backupFiles $e.file), $false) }
    }
    ([ordered]@{ created = (Get-Date -Format s); commit = $manifest.commit; items = $index }) |
        ConvertTo-Json -Depth 5 | Set-Content $backupIndex -Encoding UTF8
}

# --- Copia -----------------------------------------------------------------
foreach ($it in $manifest.items) {
    $src = Join-Path $filesDir $it.file
    Say "COPIA $src -> $($it.destination) ($($it.kind))"
    if ($DryRun) { continue }
    if ($it.kind -eq 'R') {
        $c = [System.IO.File]::ReadAllText($src, $utf8NoBom)
        [System.IO.File]::WriteAllText($it.destination, $c, $utf8NoBom)
    } else {
        [System.IO.File]::Copy($src, $it.destination, $true)
    }
}

# --- Postcheck -------------------------------------------------------------
if ($DryRun) {
    foreach ($it in $manifest.items) {
        $now = '(no existe)'; if (Test-Path -LiteralPath $it.destination) { $now = (Get-Sha $it.destination).Substring(0,12) }
        Say ("POSTCHECK previsto {0}: destino actual {1} -> esperado {2}" -f $it.file, $now, $it.sha256_origin.Substring(0,12))
    }
    Say 'Sin cambios en disco.'
    return
}
$fail = 0
foreach ($it in $manifest.items) {
    $h = Get-Sha $it.destination
    if ($h -ne $it.sha256_origin) { Write-Host "POSTCHECK FALLA $($it.destination): $h != $($it.sha256_origin)"; $fail++ }
    if ($it.kind -eq 'R') {
        $b = [System.IO.File]::ReadAllBytes($it.destination)
        if ($b.Length -ge 3 -and $b[0] -eq 239 -and $b[1] -eq 187 -and $b[2] -eq 191) { Write-Host "POSTCHECK FALLA (BOM): $($it.destination)"; $fail++ }
    }
}
if ($fail -gt 0) { throw "Postcheck con $fail fallos. Considere -Rollback -Aprobado." }
Write-Host 'Despliegue OK, hashes verificados. Pendiente manual: limpiar __pycache__, reiniciar servidor HTTP y Excel.'
