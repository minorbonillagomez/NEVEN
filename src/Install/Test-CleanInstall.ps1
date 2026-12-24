<#
.SYNOPSIS
    Audita una instalacion de NEVEN (solo lectura): ficheros, registro, motores y permisos.
.DESCRIPTION
    No cambia nada en el equipo. Comprueba:
      1. Los ficheros de install-manifest.json existen y su SHA-256 coincide (neven-config.json
         es 'mutable': el instalador le escribe la deteccion de motores, solo se exige que exista;
         los ficheros 'optional', como NEVEN-SIM, pueden faltar).
      2. HKCU\Software\NEVEN apunta a InstallDir.
      3. El valor de Excel WEF\Developer cuyo nombre es el <Id> de manifest.xml apunta a
         <InstallDir>\manifest.xml (misma convencion que Repair-NEVENTaskPane.ps1).
      4. NEVENRibbon.Connect esta registrado como COM (InprocServer32 = NEVENRibbon.dll de
         InstallDir) y su LoadBehavior es 3.
      5. Las banderas enabled de R, Julia y Python en neven-config.json frente a los motores
         que hay en el disco: activado sin motor es FALLO; motor presente y desactivado es AVISO
         (puede ser una decision del usuario, no cuenta como fallo).
      6. Set-InstallPermissions.ps1 -AuditOnly (codigo 0 = sin hallazgos).
    Imprime una tabla PASS/FAIL/WARN/SKIP. El codigo de salida es el numero de fallos.
.PARAMETER InstallDir
    Carpeta instalada. Por defecto C:\NEVEN.
.PARAMETER ReportPath
    Si se indica, guarda tambien el informe en ese fichero (texto UTF-8 sin BOM).
.PARAMETER SkipRegistry
    Omite las comprobaciones de registro (2, 3 y 4). Para probar un arbol temporal que no se instalo.
.PARAMETER SkipAcl
    Omite la auditoria de permisos (6). Un arbol temporal fuera de C:\NEVEN no esta endurecido.
.PARAMETER ManifestPath
    install-manifest.json a usar. Por defecto <InstallDir>\install-manifest.json.
.PARAMETER RegistryRoot
    Raiz WEF de Office. Por defecto HKCU:\Software\Microsoft\Office\16.0\WEF.
.EXAMPLE
    powershell -NoProfile -File C:\NEVEN\Test-CleanInstall.ps1
.EXAMPLE
    powershell -NoProfile -File Test-CleanInstall.ps1 -InstallDir $env:TEMP\neven-test -SkipRegistry -SkipAcl
#>
[CmdletBinding()]
param(
    [string]$InstallDir = 'C:\NEVEN',
    [string]$ReportPath = '',
    [switch]$SkipRegistry,
    [switch]$SkipAcl,
    [string]$ManifestPath = '',
    [string]$RegistryRoot = 'HKCU:\Software\Microsoft\Office\16.0\WEF'
)
$ErrorActionPreference = 'Stop'
$InstallDir = $InstallDir.TrimEnd('\')
$script:Rows = @()

function Add-Row([string]$Check, [string]$Result, [string]$Detail) {
    $script:Rows += [PSCustomObject]@{ Check = $Check; Result = $Result; Detail = $Detail }
}

function Get-Sha256([string]$Path) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $stream = [System.IO.File]::OpenRead($Path)
    try { return ([System.BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-', '') }
    finally { $stream.Dispose(); $sha.Dispose() }
}

function Get-RegValue([string]$Path, [string]$Name) {
    try {
        $item = Get-ItemProperty -LiteralPath $Path -ErrorAction Stop
        $p = $item.PSObject.Properties[$Name]
        if ($p) { return $p.Value }
    } catch { }
    return $null
}

function Get-DefaultRegValue([string]$Path) {
    try {
        $k = Get-Item -LiteralPath $Path -ErrorAction Stop
        return [string]$k.GetValue('')
    } catch { return $null }
}

# ---------------------------------------------------------------- 1. ficheros y SHA-256
if (-not (Test-Path -LiteralPath $InstallDir -PathType Container)) {
    Add-Row 'Carpeta de instalacion' 'FAIL' "No existe: $InstallDir"
} else {
    Add-Row 'Carpeta de instalacion' 'PASS' $InstallDir
    if (-not $ManifestPath) { $ManifestPath = Join-Path $InstallDir 'install-manifest.json' }
    if (-not (Test-Path -LiteralPath $ManifestPath)) {
        Add-Row 'install-manifest.json' 'FAIL' "No se encuentra: $ManifestPath"
    } else {
        $manifest = $null
        try { $manifest = [System.IO.File]::ReadAllText($ManifestPath) | ConvertFrom-Json }
        catch { Add-Row 'install-manifest.json' 'FAIL' "JSON no valido: $($_.Exception.Message)" }
        if ($manifest) {
            $missing = @(); $differ = @(); $okCount = 0; $optSkipped = 0; $mutableSeen = 0
            foreach ($e in $manifest.files) {
                $full = Join-Path $InstallDir $e.path
                $isOptional = ($e.PSObject.Properties['optional'] -and $e.optional)
                $isMutable  = ($e.PSObject.Properties['mutable'] -and $e.mutable)
                if (-not (Test-Path -LiteralPath $full -PathType Leaf)) {
                    if ($isOptional) { $optSkipped++ } else { $missing += $e.path }
                    continue
                }
                if ($isMutable) { $mutableSeen++; $okCount++; continue }
                if ((Get-Sha256 $full) -ne $e.sha256) { $differ += $e.path } else { $okCount++ }
            }
            $total = @($manifest.files).Count
            $detail = "$total en el manifiesto, $okCount correctos, $optSkipped opcionales ausentes, $mutableSeen modificables (solo existencia)"
            if ($missing.Count -eq 0) { Add-Row 'Ficheros presentes' 'PASS' $detail }
            else { Add-Row 'Ficheros presentes' 'FAIL' ("Faltan $($missing.Count): " + (($missing | Select-Object -First 10) -join ', ')) }
            if ($differ.Count -eq 0) { Add-Row 'SHA-256 de los ficheros' 'PASS' 'Todos coinciden con install-manifest.json' }
            else { Add-Row 'SHA-256 de los ficheros' 'FAIL' ("Distintos $($differ.Count): " + (($differ | Select-Object -First 10) -join ', ')) }
        }
    }
}

# ---------------------------------------------------------------- 2-4. registro
if ($SkipRegistry) {
    Add-Row 'Registro HKCU\Software\NEVEN' 'SKIP' '-SkipRegistry'
    Add-Row 'Excel WEF\Developer = Id del manifiesto' 'SKIP' '-SkipRegistry'
    Add-Row 'NEVENRibbon.Connect (COM y LoadBehavior)' 'SKIP' '-SkipRegistry'
} else {
    $regDir = Get-RegValue 'HKCU:\Software\NEVEN' 'InstallDir'
    if (-not $regDir) { Add-Row 'Registro HKCU\Software\NEVEN' 'FAIL' 'No existe HKCU\Software\NEVEN\InstallDir' }
    elseif ($regDir.TrimEnd('\') -ne $InstallDir) { Add-Row 'Registro HKCU\Software\NEVEN' 'FAIL' "InstallDir=$regDir, se esperaba $InstallDir" }
    else { Add-Row 'Registro HKCU\Software\NEVEN' 'PASS' "InstallDir=$regDir, Version=$(Get-RegValue 'HKCU:\Software\NEVEN' 'Version')" }

    $manifestXml = Join-Path $InstallDir 'manifest.xml'
    $studioId = $null
    if (Test-Path -LiteralPath $manifestXml) {
        $m = [regex]::Match([System.IO.File]::ReadAllText($manifestXml), '<Id>\s*([^<\s]+)\s*</Id>')
        if ($m.Success) { $studioId = $m.Groups[1].Value }
    }
    if (-not $studioId) {
        Add-Row 'Excel WEF\Developer = Id del manifiesto' 'FAIL' "No se pudo leer <Id> de $manifestXml"
    } else {
        $dev = Get-RegValue (Join-Path $RegistryRoot 'Developer') $studioId
        if (-not $dev) { Add-Row 'Excel WEF\Developer = Id del manifiesto' 'FAIL' "No hay valor $studioId en $RegistryRoot\Developer" }
        elseif ($dev.TrimEnd('\') -ne $manifestXml) { Add-Row 'Excel WEF\Developer = Id del manifiesto' 'FAIL' "El valor apunta a $dev, se esperaba $manifestXml" }
        else { Add-Row 'Excel WEF\Developer = Id del manifiesto' 'PASS' "$studioId -> $dev" }
    }

    $progKey = 'Registry::HKEY_CLASSES_ROOT\NEVENRibbon.Connect\CLSID'
    $clsid = Get-DefaultRegValue $progKey
    $comDetail = ''; $comOk = $false
    if (-not $clsid) { $comDetail = 'NEVENRibbon.Connect no esta registrado como COM (regsvr32 NEVENRibbon.dll)' }
    else {
        $server = Get-DefaultRegValue "Registry::HKEY_CLASSES_ROOT\CLSID\$clsid\InprocServer32"
        $expected = Join-Path $InstallDir 'NEVENRibbon.dll'
        if (-not $server) { $comDetail = "CLSID $clsid sin InprocServer32" }
        elseif ($server.Trim('"') -ne $expected) { $comDetail = "InprocServer32=$server, se esperaba $expected" }
        else { $comOk = $true; $comDetail = "CLSID $clsid -> $server" }
    }
    $lb = Get-RegValue 'HKCU:\Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect' 'LoadBehavior'
    if ($comOk -and $lb -eq 3) { Add-Row 'NEVENRibbon.Connect (COM y LoadBehavior)' 'PASS' "$comDetail; LoadBehavior=3" }
    elseif (-not $comOk) { Add-Row 'NEVENRibbon.Connect (COM y LoadBehavior)' 'FAIL' $comDetail }
    else { Add-Row 'NEVENRibbon.Connect (COM y LoadBehavior)' 'FAIL' "LoadBehavior=$lb, se esperaba 3" }
}

# ---------------------------------------------------------------- 5. motores
function Find-EngineOnDisk([string]$Engine, [string]$EngHome) {
    if ($EngHome -and (Test-Path -LiteralPath $EngHome)) { return $EngHome }
    $pf = @($env:ProgramFiles, ${env:ProgramFiles(x86)}, (Join-Path $env:LOCALAPPDATA 'Programs')) | Where-Object { $_ -and (Test-Path $_) }
    switch ($Engine) {
        'R' {
            foreach ($root in $pf) {
                $hit = Get-ChildItem -Path (Join-Path $root 'R') -Directory -Filter 'R-*' -ErrorAction SilentlyContinue |
                    Where-Object { Test-Path (Join-Path $_.FullName 'bin\Rscript.exe') } | Select-Object -First 1
                if ($hit) { return $hit.FullName }
            }
            $c = Get-Command Rscript.exe -ErrorAction SilentlyContinue
            if ($c) { return $c.Source }
        }
        'Julia' {
            foreach ($root in $pf) {
                $hit = Get-ChildItem -Path $root -Directory -Filter 'Julia-*' -ErrorAction SilentlyContinue |
                    Where-Object { Test-Path (Join-Path $_.FullName 'bin\julia.exe') } | Select-Object -First 1
                if ($hit) { return $hit.FullName }
            }
            $c = Get-Command julia.exe -ErrorAction SilentlyContinue
            if ($c) { return $c.Source }
        }
        'Python' {
            foreach ($root in $pf) {
                $hit = Get-ChildItem -Path $root -Directory -Filter 'Python3*' -ErrorAction SilentlyContinue |
                    Where-Object { Test-Path (Join-Path $_.FullName 'python.exe') } | Select-Object -First 1
                if ($hit) { return $hit.FullName }
            }
            foreach ($rk in @('HKCU:\Software\Python\PythonCore', 'HKLM:\Software\Python\PythonCore')) {
                foreach ($ver in (Get-ChildItem -Path $rk -ErrorAction SilentlyContinue)) {
                    $ip = Get-DefaultRegValue (Join-Path $ver.PSPath 'InstallPath')
                    if ($ip -and (Test-Path (Join-Path $ip 'python.exe'))) { return $ip }
                }
            }
            $own = Join-Path $InstallDir 'python\python.exe'
            if (Test-Path $own) { return $own }
            $c = Get-Command python.exe -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch 'WindowsApps' } | Select-Object -First 1
            if ($c) { return $c.Source }
        }
    }
    return $null
}
$cfgPath = Join-Path $InstallDir 'neven-config.json'
if (-not (Test-Path -LiteralPath $cfgPath)) {
    Add-Row 'Motores (neven-config.json)' 'FAIL' "No existe $cfgPath"
} else {
    $cfg = $null
    try { $cfg = [System.IO.File]::ReadAllText($cfgPath) | ConvertFrom-Json } catch { Add-Row 'Motores (neven-config.json)' 'FAIL' "JSON no valido: $($_.Exception.Message)" }
    if ($cfg) {
        foreach ($eng in @('R', 'Julia', 'Python')) {
            $node = $null
            if ($cfg.PSObject.Properties['NEVEN'] -and $cfg.NEVEN.PSObject.Properties[$eng]) { $node = $cfg.NEVEN.$eng }
            if (-not $node) { Add-Row "Motor $eng" 'FAIL' "Falta NEVEN.$eng en neven-config.json"; continue }
            $enabled = [bool]$node.enabled
            $engHome = ''
            if ($node.PSObject.Properties['home']) { $engHome = [string]$node.home }
            $found = Find-EngineOnDisk $eng $engHome
            if ($enabled -and -not $found) { Add-Row "Motor $eng" 'FAIL' 'enabled=true pero no se encontro en el disco' }
            elseif (-not $enabled -and $found) { Add-Row "Motor $eng" 'WARN' "enabled=false aunque hay un motor en $found (puede ser una decision del usuario)" }
            elseif ($enabled) { Add-Row "Motor $eng" 'PASS' "enabled=true, encontrado en $found" }
            else { Add-Row "Motor $eng" 'PASS' 'enabled=false y no hay motor en el disco' }
        }
    }
}

# ---------------------------------------------------------------- 6. permisos
if ($SkipAcl) {
    Add-Row 'Permisos (Set-InstallPermissions -AuditOnly)' 'SKIP' '-SkipAcl'
} else {
    $permScript = Join-Path $InstallDir 'Set-InstallPermissions.ps1'
    if (-not (Test-Path -LiteralPath $permScript)) { $permScript = Join-Path $PSScriptRoot 'Set-InstallPermissions.ps1' }
    if (-not (Test-Path -LiteralPath $permScript)) {
        Add-Row 'Permisos (Set-InstallPermissions -AuditOnly)' 'FAIL' 'No se encuentra Set-InstallPermissions.ps1'
    } else {
        $psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $out = & $psExe -NoProfile -ExecutionPolicy Bypass -File $permScript -InstallDir $InstallDir -AuditOnly 2>&1 | Out-String
        $code = $LASTEXITCODE
        $tail = (($out -split "`r?`n") | Where-Object { $_.Trim() } | Select-Object -Last 3) -join ' | '
        if ($code -eq 0) { Add-Row 'Permisos (Set-InstallPermissions -AuditOnly)' 'PASS' 'Sin hallazgos de ACL' }
        else { Add-Row 'Permisos (Set-InstallPermissions -AuditOnly)' 'FAIL' "codigo $code. $tail" }
    }
}

# ---------------------------------------------------------------- informe
$failures = @($script:Rows | Where-Object { $_.Result -eq 'FAIL' }).Count
$lines = @()
$lines += "NEVEN - auditoria de instalacion  ($InstallDir)  $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += ''
foreach ($r in $script:Rows) { $lines += ('{0,-5} {1,-45} {2}' -f $r.Result, $r.Check, $r.Detail) }
$lines += ''
$lines += "Fallos: $failures"
$lines | ForEach-Object {
    $color = 'Gray'
    if ($_ -like 'FAIL*') { $color = 'Red' } elseif ($_ -like 'PASS*') { $color = 'Green' } elseif ($_ -like 'WARN*') { $color = 'Yellow' }
    Write-Host $_ -ForegroundColor $color
}
if ($ReportPath) {
    $dir = Split-Path -Parent $ReportPath
    if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    [System.IO.File]::WriteAllText($ReportPath, ($lines -join "`r`n") + "`r`n", (New-Object System.Text.UTF8Encoding($false)))
}
exit $failures
