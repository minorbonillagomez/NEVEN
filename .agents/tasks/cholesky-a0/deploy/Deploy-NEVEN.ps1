<#
Deploy-NEVEN.ps1 - despliega la correccion de posicion de MM_Cholesky (sidecar a0 + dispatcher) a C:\NEVEN\functions.
No arranca ni detiene servicios. Tras desplegar: reiniciar Studio y Excel.
Uso: .\Deploy-NEVEN.ps1 [-WhatIf] [-Force]
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param([switch]$Force)
$ErrorActionPreference = 'Stop'
$Manifest = 'F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\cholesky-a0\deploy\manifest.json'
$NevenRoot = 'C:\NEVEN'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) {
    throw 'Excel esta abierto. Cierrelo y vuelva a ejecutar. No se copio nada.'
}
$m = [System.IO.File]::ReadAllText($Manifest, $utf8NoBom) | ConvertFrom-Json

# Validacion previa: origen intacto y destino sin cambios respecto al manifest
foreach ($e in $m.archivos) {
    if (-not (Test-Path -LiteralPath $e.origen)) { throw "Falta origen: $($e.origen)" }
    $h = (Get-FileHash -LiteralPath $e.origen -Algorithm SHA256).Hash
    if ($h -ne $e.sha256_origen) { throw "El origen cambio desde el manifest: $($e.origen)" }
    $exists = Test-Path -LiteralPath $e.destino
    $cur = if ($exists) { (Get-FileHash -LiteralPath $e.destino -Algorithm SHA256).Hash } else { $null }
    if (-not $Force -and $cur -ne $e.sha256_destino_actual) {
        throw "El destino cambio desde el manifest (use -Force si es intencional): $($e.destino)"
    }
    if ($e.tipo -eq 'R') {
        $bytes = [System.IO.File]::ReadAllBytes($e.origen)
        if ($bytes.Length -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191) { throw "BOM en $($e.origen) (INV-NX-01)" }
        if ($bytes | Where-Object { $_ -gt 127 } | Select-Object -First 1) { throw "No ASCII en $($e.origen) (INV-NX-01)" }
    }
}

# Backup de nombre unico (fecha, hora y sufijo aleatorio; nunca reutiliza una carpeta)
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
do { $Backup = "C:\NEVEN_backup_cholesky-a0_${stamp}_" + ([guid]::NewGuid().ToString('N').Substring(0, 6)) } while (Test-Path -LiteralPath $Backup)
$restore = @()
if ($PSCmdlet.ShouldProcess($Backup, 'Crear backup de destinos existentes')) {
    New-Item -ItemType Directory -Path $Backup | Out-Null
}
foreach ($e in $m.archivos) {
    $leaf = Split-Path $e.destino -Leaf
    $existed = Test-Path -LiteralPath $e.destino
    $restore += [ordered]@{ destino = $e.destino; backup = $(if ($existed) { Join-Path $Backup $leaf } else { $null }); existia = $existed }
    if ($existed -and $PSCmdlet.ShouldProcess($e.destino, "Backup en $Backup")) {
        [System.IO.File]::Copy($e.destino, (Join-Path $Backup $leaf), $false)
    }
}
if (-not $WhatIfPreference) {
    $json = [ordered]@{ creado = (Get-Date -Format s); archivos = $restore } | ConvertTo-Json -Depth 4
    [System.IO.File]::WriteAllText((Join-Path $Backup 'restore.json'), $json, $utf8NoBom)
}

# Copia
foreach ($e in $m.archivos) {
    if (-not $PSCmdlet.ShouldProcess($e.destino, 'Copiar')) { continue }
    if ($e.tipo -eq 'R') {
        $c = [System.IO.File]::ReadAllText($e.origen, $utf8NoBom)
        [System.IO.File]::WriteAllText($e.destino, $c, $utf8NoBom)
    } else {
        [System.IO.File]::Copy($e.origen, $e.destino, $true)
    }
}

# Verificacion de hashes
$bad = 0
foreach ($e in $m.archivos) {
    if ($WhatIfPreference) { Write-Host "[WhatIf] $($e.destino) <- $($e.sha256_origen.Substring(0,12))"; continue }
    $h = (Get-FileHash -LiteralPath $e.destino -Algorithm SHA256).Hash
    if ($h -eq $e.sha256_origen) { Write-Host "OK   $($e.destino)" } else { Write-Host "FALLA $($e.destino)"; $bad++ }
}

# Limpiar __pycache__
foreach ($p in 'C:\NEVEN\functions', 'C:\NEVEN\startup') {
    if (Test-Path -LiteralPath $p) {
        Get-ChildItem -LiteralPath $p -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue |
            ForEach-Object { if ($PSCmdlet.ShouldProcess($_.FullName, 'Eliminar')) { Remove-Item -LiteralPath $_.FullName -Recurse -Force } }
    }
}
if ($bad -gt 0) { Write-Host "Hubo $bad archivos con hash distinto. Ejecute Rollback-NEVEN.ps1 -BackupDir '$Backup'"; exit 1 }
Write-Host "Backup: $Backup"
Write-Host 'SIGUIENTE: reinicie NEVEN Studio y Excel para que carguen los cambios. Luego ejecute Postcheck-NEVEN.ps1.'