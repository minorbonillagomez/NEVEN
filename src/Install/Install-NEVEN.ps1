<#
.SYNOPSIS
    NEVEN Installer - Automates the full deployment of the NEVEN Excel add-in.

.DESCRIPTION
    Single-script installer for NEVEN (R, Julia, and Python to Excel).
    Executes six sequential phases:
      1. Pre-flight checks (OS, PowerShell, language runtimes, Excel)
      2. User choices (install dir, shortcut)
      3. File deployment (binaries, configs, startup scripts, examples)
      4. Registration (XLL, Ribbon COM, Quarto junction)
      5. User setup (directories, example files, shortcut)
      6. Verification and uninstaller generation

    Requires Windows 10+ (64-bit) and PowerShell 5.1+.
    No external module dependencies.

.PARAMETER InstallDir
    Target installation directory. Default: C:\NEVEN

.PARAMETER DistDir
    Path to the Dist folder containing compiled artifacts. Default: .\Dist

.PARAMETER Silent
    Run without interactive prompts, using all defaults.

.PARAMETER ConfigureOnly
    Re-detect the engines (R, Julia, Python) and rewrite the 'enabled' and 'home'
    entries of an existing <InstallDir>\neven-config.json, then exit. Nothing is
    deployed and nothing is registered. This is the way to reconfigure engines
    after installing one, without reinstalling NEVEN.
    NEVEN never installs an engine: it only reports what it found and links to
    the official download pages.

.PARAMETER PreflightOnly
    Run only phase 1 (the environment checks) and exit: nothing is deployed,
    nothing is registered, nothing is written. Exits with a code other than 0
    when Excel is 32-bit, so NEVEN-Setup.nsi can stop before copying the first
    file. Everything else (an undetermined bitness, a missing WebView2 runtime)
    exits 0.

.PARAMETER RegisterOnly
    Assume the files are already deployed in -InstallDir and do only what the
    .exe installer does not do by itself: detect the engines and patch
    neven-config.json, clear Excel's DisabledItems, write the OPEN<n> value that
    loads the XLL, generate the localhost certificate of NEVEN Studio, print the
    R, Julia, Python and Audiobook package notices, and verify the result.
    It deploys no file and it does not register the Ribbon COM server, the Excel
    trusted location, the Studio manifest or the directory permissions: the .exe
    has its own sections for those four.

.PARAMETER GenerarSysimage
    Opcional y avanzado. Genera la imagen de Julia (neven_julia.dll, ~1 GiB,
    5-10 minutos con PackageCompiler). NEVEN no la requiere ni la distribuye y no
    se le da mantenimiento: sin ella ControlJulia arranca con jl_init(). Sin este
    parametro la instalacion no la construye, tampoco con -Silent.
.EXAMPLE
    .\Install-NEVEN.ps1
    .\Install-NEVEN.ps1 -InstallDir D:\NEVEN -Silent
    .\Install-NEVEN.ps1 -ConfigureOnly -InstallDir C:\NEVEN
#>
param(
    [string]$InstallDir = 'C:\NEVEN',
    [string]$DistDir    = (Join-Path $PSScriptRoot 'Dist'),
    [switch]$Silent,
    [switch]$ConfigureOnly,
    [switch]$PreflightOnly,
    [switch]$RegisterOnly,
    [switch]$GenerarSysimage
)

$ErrorActionPreference = 'Continue'
$script:LogFile     = $null
$script:HasWarnings = $false
$script:StartTime   = Get-Date

# ─── Ensure console stays open on error ───
trap {
    Write-Host ''
    Write-Host "  UNEXPECTED ERROR: $_" -ForegroundColor Red
    Write-Host ''
    Read-Host '  Press Enter to close'
}

function Exit-Installer {
    param([int]$Code = 0)
    if (-not $Silent) {
        Write-Host ''
        if ($Code -eq 0) {
            Read-Host '  Installation complete. Press Enter to close'
        } else {
            Read-Host '  Press Enter to close'
        }
    }
    exit $Code
}

# ============================================================
#  Logging
# ============================================================

function Write-Log {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Message,
        [ValidateSet('INFO','WARN','ERROR')][string]$Level = 'INFO'
    )
    $timestamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    $entry = "[$timestamp] $($Level.PadRight(5)) $Message"
    if ($script:LogFile) {
        try { Add-Content -Path $script:LogFile -Value $entry -Encoding UTF8 } catch { }
    }
    switch ($Level) {
        'WARN'  { Write-Host $entry -ForegroundColor Yellow }
        'ERROR' { Write-Host $entry -ForegroundColor Red }
        default { Write-Host $entry -ForegroundColor White }
    }
}

function Initialize-LogFile {
    param([string]$Path)
    $script:LogFile = $Path
    $now = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    $banner = "========================================`r`nNEVEN Installer Log`r`nStarted: $now`r`n========================================"
    try { Set-Content -Path $script:LogFile -Value $banner -Encoding UTF8 } catch { }
}

# Resuelve una carpeta de la carga util. Hay dos disposiciones soportadas y la fase 5 tiene que servir a las
# dos: el ZIP deja Dist\ junto a los scripts (y el instalador corre desde la raiz, con -DistDir .\Dist),
# mientras que el .exe de NSIS copia el CONTENIDO de Dist\ a $INSTDIR y ejecuta el script desde ahi. Mirar
# solo a $PSScriptRoot era la causa del aviso 'libreria/ not found alongside installer'.
function Get-PayloadDir {
    param([Parameter(Mandatory)][string]$Name)
    foreach ($base in @($PSScriptRoot, $DistDir)) {
        if (-not $base) { continue }
        $candidate = Join-Path $base $Name
        if (Test-Path $candidate) { return $candidate }
    }
    return (Join-Path $PSScriptRoot $Name)
}

function Close-LogFile {
    $endTime = Get-Date
    $duration = $endTime - $script:StartTime
    $now = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    $secs = [math]::Round($duration.TotalSeconds)
    $footer = "========================================`r`nCompleted: $now`r`nDuration: $secs seconds`r`n========================================"
    if ($script:LogFile) {
        try { Add-Content -Path $script:LogFile -Value $footer -Encoding UTF8 } catch { }
    }
}

# ============================================================
#  Phase 1: Pre-flight Checks
# ============================================================

function Test-WindowsVersion {
    [OutputType([bool])]
    param()
    $build = [Environment]::OSVersion.Version.Build
    $is64  = [Environment]::Is64BitOperatingSystem
    $ver   = [Environment]::OSVersion.Version
    $verStr = "$($ver.Major).$($ver.Minor).$build"
    if ($is64 -and $build -ge 10240) {
        Write-Log "Windows $verStr 64-bit - OK"
        return $true
    }
    Write-Log "Windows $verStr (64-bit=$is64) - FAIL" -Level ERROR
    return $false
}

function Test-PowerShellVersion {
    [OutputType([bool])]
    param()
    $v = $PSVersionTable.PSVersion
    $vStr = "$($v.Major).$($v.Minor)"
    if ($v.Major -gt 5 -or ($v.Major -eq 5 -and $v.Minor -ge 1)) {
        Write-Log "PowerShell $vStr - OK"
        return $true
    }
    Write-Log "PowerShell $vStr - requires 5.1+" -Level ERROR
    return $false
}

# Bitness de Office, por tres vias y de la mas fiable a la menos. Importa porque un Excel de
# 32 bits registra NEVEN64.xll y nunca lo carga, sin decir por que: es el peor escenario para
# el usuario, peor que no instalar. Solo un hallazgo POSITIVO de 32 bits detiene la
# instalacion; si ninguna via resuelve, se informa 'no determinado' y se continua.
function Test-ExcelBitness {
    [OutputType([PSCustomObject])]
    param()
    $result = [PSCustomObject]@{ Bitness = 'unknown'; Source = 'no determinado' }

    # 1. Click-to-Run declara la plataforma de toda la suite en una sola clave.
    $c2rKey = 'HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\Configuration'
    $platform = $null
    if (Test-Path $c2rKey) {
        $platform = (Get-ItemProperty -Path $c2rKey -Name 'Platform' -ErrorAction SilentlyContinue).Platform
    }
    if ($platform -eq 'x64' -or $platform -eq 'x86') {
        $result.Bitness = $platform
        $result.Source  = "ClickToRun\Configuration Platform=$platform"
        return $result
    }

    # 2. Las instalaciones MSI escriben Bitness bajo Outlook.
    foreach ($ver in @('16.0','15.0','14.0')) {
        $outlookKey = "HKLM:\SOFTWARE\Microsoft\Office\$ver\Outlook"
        if (-not (Test-Path $outlookKey)) { continue }
        $bitness = (Get-ItemProperty -Path $outlookKey -Name 'Bitness' -ErrorAction SilentlyContinue).Bitness
        if ($bitness -eq 'x64' -or $bitness -eq 'x86') {
            $result.Bitness = $bitness
            $result.Source  = "Office\$ver\Outlook Bitness=$bitness"
            return $result
        }
    }

    # 3. InstallRoot de Excel: un Office de 32 bits sobre un Windows de 64 solo aparece
    #    bajo WOW6432Node. La clave nativa implica 64 bits.
    foreach ($ver in @('16.0','15.0','14.0')) {
        $nativeKey = "HKLM:\SOFTWARE\Microsoft\Office\$ver\Excel\InstallRoot"
        $wowKey    = "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Office\$ver\Excel\InstallRoot"
        if (Test-Path $nativeKey) {
            $result.Bitness = 'x64'
            $result.Source  = "Office\$ver\Excel\InstallRoot (clave nativa)"
            return $result
        }
        if (Test-Path $wowKey) {
            $result.Bitness = 'x86'
            $result.Source  = "WOW6432Node\Microsoft\Office\$ver\Excel\InstallRoot sin clave nativa"
            return $result
        }
    }

    return $result
}

# Runtime de WebView2. Si falta, NEVEN se instala igual: solo afecta al visor, que en tiempo
# de uso devuelve 'WebView2 not available' (Common/REPLManager.cc). Por eso avisa y continua.
function Test-WebView2Runtime {
    [OutputType([bool])]
    param()
    $clientId = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
    foreach ($base in @('HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients',
                        'HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients',
                        'HKCU:\SOFTWARE\Microsoft\EdgeUpdate\Clients')) {
        $key = "$base\$clientId"
        if (-not (Test-Path $key)) { continue }
        $pv = (Get-ItemProperty -Path $key -Name 'pv' -ErrorAction SilentlyContinue).pv
        if ($pv -and $pv -ne '0.0.0.0') {
            Write-Log "WebView2 runtime $pv found in $base"
            Write-Host "   [OK] Runtime de WebView2 $pv" -ForegroundColor Green
            return $true
        }
    }
    Write-Log 'WebView2 runtime not found - the viewer will report "WebView2 not available"' -Level WARN
    Write-Host '   [!!] El runtime de WebView2 no esta instalado. NEVEN se instala igual, pero el' -ForegroundColor Yellow
    Write-Host '        visor HTML dira "WebView2 not available" hasta que usted lo instale desde:' -ForegroundColor Yellow
    Write-Host '        https://developer.microsoft.com/microsoft-edge/webview2/' -ForegroundColor Yellow
    $script:HasWarnings = $true
    return $false
}

function Find-R {
    [OutputType([PSCustomObject])]
    param()
    $result = [PSCustomObject]@{ Found = $false; Path = ''; Version = ''; Adequate = $false }

    # 1. Registry
    try {
        $regPath = 'HKLM:\SOFTWARE\R-core\R'
        if (Test-Path $regPath) {
            $rHome = (Get-ItemProperty -Path $regPath -Name 'InstallPath' -ErrorAction SilentlyContinue).InstallPath
            if ($rHome -and (Test-Path (Join-Path $rHome 'bin\Rscript.exe'))) {
                $result.Found = $true
                $result.Path  = $rHome
            }
        }
    } catch { }

    # 2. PATH
    if (-not $result.Found) {
        $cmd = Get-Command 'Rscript.exe' -ErrorAction SilentlyContinue
        if ($cmd) {
            $result.Found = $true
            $binDir = Split-Path $cmd.Source -Parent
            $result.Path = Split-Path $binDir -Parent
            if ((Split-Path $result.Path -Leaf) -eq 'bin') {
                $result.Path = Split-Path $result.Path -Parent
            }
        }
    }

    # 3. Filesystem
    if (-not $result.Found) {
        $candidates = Get-ChildItem 'C:\Program Files\R\R-*' -Directory -ErrorAction SilentlyContinue |
                      Sort-Object Name -Descending
        foreach ($dir in $candidates) {
            if (Test-Path (Join-Path $dir.FullName 'bin\Rscript.exe')) {
                $result.Found = $true
                $result.Path  = $dir.FullName
                break
            }
        }
    }

    # Extract version
    if ($result.Found) {
        try {
            $rscript = Join-Path $result.Path 'bin\Rscript.exe'
            $output = & $rscript --version 2>&1 | Out-String
            if ($output -match '(\d+\.\d+\.\d+)') {
                $result.Version = $Matches[1]
                $parts = $result.Version.Split('.')
                $major = [int]$parts[0]; $minor = [int]$parts[1]; $patch = [int]$parts[2]
                if ($major -gt 4 -or ($major -eq 4 -and $minor -gt 4) -or ($major -eq 4 -and $minor -eq 4 -and $patch -ge 1)) {
                    $result.Adequate = $true
                }
            }
        } catch { }
        Write-Log "R $($result.Version) found at $($result.Path) (adequate=$($result.Adequate))"
    } else {
        Write-Log 'R not found' -Level WARN
    }
    return $result
}

function Find-Julia {
    [OutputType([PSCustomObject])]
    param()
    $result = [PSCustomObject]@{ Found = $false; Path = ''; Version = ''; Adequate = $false }

    # 1. PATH (refresh environment first)
    $env:Path = [System.Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path', 'User')
    $cmd = Get-Command 'julia.exe' -ErrorAction SilentlyContinue
    if ($cmd) {
        $binDir = Split-Path $cmd.Source -Parent
        # Exclude WindowsApps stub — it's a placeholder that doesn't contain Julia
        if ($binDir -notmatch 'WindowsApps') {
            $result.Found = $true
            # Handle both "Julia-1.12.6/bin" and "Julia/bin" structures
            $parent = Split-Path $binDir -Parent
            if ((Split-Path $parent -Leaf) -eq 'bin') { $parent = Split-Path $parent -Parent }
            $result.Path = $parent
        }
    }

    # 2. Filesystem - check multiple known locations
    if (-not $result.Found) {
        $searchPaths = @(
            (Join-Path $env:LOCALAPPDATA 'Programs'),
            (Join-Path $env:LOCALAPPDATA 'Programs\Julia'),
            'C:\Julia',
            (Join-Path $env:ProgramFiles 'Julia'),
            (Join-Path ${env:ProgramFiles(x86)} 'Julia')
        )
        foreach ($basePath in $searchPaths) {
            if (-not (Test-Path $basePath)) { continue }
            # Check direct bin/julia.exe (modern installer: Julia/bin/julia.exe)
            $directBin = Join-Path $basePath 'bin\julia.exe'
            if (Test-Path $directBin) {
                $result.Found = $true
                $result.Path  = $basePath
                break
            }
            # Check versioned folders (legacy: Julia-1.12.6/bin/julia.exe)
            $candidates = Get-ChildItem (Join-Path $basePath 'Julia*') -Directory -ErrorAction SilentlyContinue |
                          Sort-Object Name -Descending
            foreach ($dir in $candidates) {
                $juliaExe = Join-Path $dir.FullName 'bin\julia.exe'
                if (Test-Path $juliaExe) {
                    $result.Found = $true
                    $result.Path  = $dir.FullName
                    break
                }
            }
            if ($result.Found) { break }
        }
    }

    # Extract version
    if ($result.Found) {
        try {
            $julia = Join-Path $result.Path 'bin\julia.exe'
            $output = & $julia --version 2>&1 | Out-String
            if ($output -match '(\d+\.\d+\.\d+)') {
                $result.Version = $Matches[1]
                $parts = $result.Version.Split('.')
                $major = [int]$parts[0]; $minor = [int]$parts[1]; $patch = [int]$parts[2]
                if ($major -gt 1 -or ($major -eq 1 -and $minor -gt 12) -or ($major -eq 1 -and $minor -eq 12 -and $patch -ge 6)) {
                    $result.Adequate = $true
                }
            }
        } catch { }
        Write-Log "Julia $($result.Version) found at $($result.Path) (adequate=$($result.Adequate))"
    } else {
        Write-Log 'Julia not found' -Level WARN
    }
    return $result
}

function Find-Python {
    [OutputType([PSCustomObject])]
    param()
    $result = [PSCustomObject]@{ Found = $false; Path = ''; Version = ''; Adequate = $false }

    # 1. PATH (skip Microsoft Store stub which doesn't have python3.dll)
    $cmd = Get-Command 'python.exe' -ErrorAction SilentlyContinue
    if ($cmd) {
        $pyDir = Split-Path $cmd.Source -Parent
        # Exclude WindowsApps stub — it's a placeholder that doesn't contain python3.dll
        if ($pyDir -notmatch 'WindowsApps') {
            $result.Found = $true
            $result.Path  = $pyDir
        }
    }

    # 2. Registry
    if (-not $result.Found) {
        try {
            $pyReg = 'HKLM:\SOFTWARE\Python\PythonCore'
            if (Test-Path $pyReg) {
                $versions = Get-ChildItem $pyReg -ErrorAction SilentlyContinue | Sort-Object Name -Descending
                foreach ($v in $versions) {
                    $ip = Join-Path $v.PSPath 'InstallPath'
                    if (Test-Path $ip) {
                        $pyPath = (Get-ItemProperty -Path $ip -Name '(Default)' -ErrorAction SilentlyContinue).'(Default)'
                        if ($pyPath -and (Test-Path (Join-Path $pyPath 'python.exe'))) {
                            $result.Found = $true
                            $result.Path  = $pyPath
                            break
                        }
                    }
                }
            }
        } catch { }
    }

    # 3. Filesystem
    if (-not $result.Found) {
        $basePath = Join-Path $env:LOCALAPPDATA 'Programs\Python'
        if (Test-Path $basePath) {
            $candidates = Get-ChildItem (Join-Path $basePath 'Python3*') -Directory -ErrorAction SilentlyContinue |
                          Sort-Object Name -Descending
            foreach ($dir in $candidates) {
                if (Test-Path (Join-Path $dir.FullName 'python.exe')) {
                    $result.Found = $true
                    $result.Path  = $dir.FullName
                    break
                }
            }
        }
    }

    # Extract version
    if ($result.Found) {
        try {
            $python = Join-Path $result.Path 'python.exe'
            $output = & $python --version 2>&1 | Out-String
            if ($output -match '(\d+\.\d+\.\d+)') {
                $result.Version = $Matches[1]
                $parts = $result.Version.Split('.')
                $major = [int]$parts[0]; $minor = [int]$parts[1]
                if ($major -ge 3 -and $minor -ge 10) {
                    $result.Adequate = $true
                }
            }
        } catch { }
        Write-Log "Python $($result.Version) found at $($result.Path) (adequate=$($result.Adequate))"
    } else {
        Write-Log 'Python not found' -Level WARN
    }
    return $result
}

function Find-ExcelVersions {
    [OutputType([string[]])]
    param()
    $versions = @()
    foreach ($ver in @('15.0','16.0')) {
        $regPath = "HKCU:\Software\Microsoft\Office\$ver\Excel\Options"
        if (Test-Path $regPath) {
            $versions += $ver
            Write-Log "Excel $ver detected"
        }
    }
    if ($versions.Count -eq 0) {
        Write-Log 'No Excel installation detected in registry' -Level WARN
    }
    return $versions
}

function Find-ExistingInstall {
    [OutputType([PSCustomObject])]
    param([string]$TargetPath)
    $result = [PSCustomObject]@{ Found = $false; Path = $TargetPath; HasConfig = $false }
    if (Test-Path $TargetPath) {
        $xll = Join-Path $TargetPath 'NEVEN64.xll'
        if (Test-Path $xll) {
            $result.Found = $true
            Write-Log "Existing NEVEN installation found at $TargetPath"
        }
        $cfg = Join-Path $TargetPath 'neven-config.json'
        if (Test-Path $cfg) {
            $result.HasConfig = $true
        }
    }
    return $result
}

function Show-PreflightSummary {
    param(
        [ref]$RInfoRef,
        [ref]$JuliaInfoRef,
        [ref]$PythonInfoRef,
        [string[]]$ExcelVersions,
        [PSCustomObject]$ExistingInstall
    )

    $RInfo = $RInfoRef.Value
    $JuliaInfo = $JuliaInfoRef.Value
    $PythonInfo = $PythonInfoRef.Value

    Write-Host ''
    Write-Host '  ============================================' -ForegroundColor Cyan
    Write-Host '   NEVEN Installer - Pre-flight Summary' -ForegroundColor Cyan
    Write-Host '  ============================================' -ForegroundColor Cyan
    Write-Host ''

    # --- R ---
    if ($RInfo.Found -and $RInfo.Adequate) {
        Write-Host "   [OK] R $($RInfo.Version)  $($RInfo.Path)" -ForegroundColor Green
    } else {
        if ($RInfo.Found) {
            Write-Host "   [!!] R $($RInfo.Version) (need R 4.4 or newer; measured with 4.6.1)  $($RInfo.Path)" -ForegroundColor Yellow
        } else {
            Write-Host '   [!!] R not found (optional - R functions)' -ForegroundColor Yellow
        }
        Write-Host '        NEVEN does not install engines: you install R yourself.' -ForegroundColor Yellow
        Write-Host '        Official download: https://cran.r-project.org/bin/windows/base/' -ForegroundColor Yellow
        if (-not $Silent) {
            $open = Read-Host '        Open download page? (y/n) [n]'
            if ($open -eq 'y') { Start-Process 'https://cran.r-project.org/bin/windows/base/' }
            Write-Host ''
            $done = Read-Host '        Have you finished installing R? (y/n) [n]'
            if ($done -eq 'y') {
                Write-Host '        Re-detecting R...' -ForegroundColor Cyan
                $RInfoRef.Value = Find-R
                $RInfo = $RInfoRef.Value
                if ($RInfo.Found -and $RInfo.Adequate) {
                    Write-Host "   [OK] R $($RInfo.Version) detected at $($RInfo.Path)" -ForegroundColor Green
                } elseif ($RInfo.Found) {
                    Write-Host "   [!!] R $($RInfo.Version) detected but version is below 4.4 (R 4.4 or newer; measured with 4.6.1)" -ForegroundColor Yellow
                } else {
                    Write-Host '   [XX] R still not detected. You can install it later.' -ForegroundColor Yellow
                }
            }
        }
    }

    # --- Julia ---
    if ($JuliaInfo.Found -and $JuliaInfo.Adequate) {
        Write-Host "   [OK] Julia $($JuliaInfo.Version)  $($JuliaInfo.Path)" -ForegroundColor Green
    } else {
        if ($JuliaInfo.Found) {
            Write-Host "   [!!] Julia $($JuliaInfo.Version) (need >= 1.12.6)  $($JuliaInfo.Path)" -ForegroundColor Yellow
        } else {
            Write-Host '   [!!] Julia not found (optional - math/ML functions)' -ForegroundColor Yellow
        }
        Write-Host '        NEVEN does not install engines: you install Julia yourself.' -ForegroundColor Yellow
        Write-Host '        Official download: https://julialang.org/downloads/' -ForegroundColor Yellow
        if (-not $Silent) {
            $open = Read-Host '        Open download page? (y/n) [n]'
            if ($open -eq 'y') { Start-Process 'https://julialang.org/downloads/' }
            Write-Host ''
            $done = Read-Host '        Have you finished installing Julia? (y/n) [n]'
            if ($done -eq 'y') {
                Write-Host '        Re-detecting Julia...' -ForegroundColor Cyan
                $JuliaInfoRef.Value = Find-Julia
                $JuliaInfo = $JuliaInfoRef.Value
                if ($JuliaInfo.Found -and $JuliaInfo.Adequate) {
                    Write-Host "   [OK] Julia $($JuliaInfo.Version) detected at $($JuliaInfo.Path)" -ForegroundColor Green
                } elseif ($JuliaInfo.Found) {
                    Write-Host "   [!!] Julia $($JuliaInfo.Version) detected but version is below 1.12.6" -ForegroundColor Yellow
                } else {
                    Write-Host '   [!!] Julia still not detected. You can install it later.' -ForegroundColor Yellow
                }
            }
        }
    }

    # --- Python ---
    if ($PythonInfo.Found -and $PythonInfo.Adequate) {
        Write-Host "   [OK] Python $($PythonInfo.Version)  $($PythonInfo.Path)" -ForegroundColor Green
    } else {
        if ($PythonInfo.Found) {
            Write-Host "   [!!] Python $($PythonInfo.Version) (need >= 3.10)  $($PythonInfo.Path)" -ForegroundColor Yellow
        } else {
            Write-Host '   [!!] Python not found (optional - AI functions)' -ForegroundColor Yellow
        }
        Write-Host '        NEVEN does not install engines: you install Python yourself.' -ForegroundColor Yellow
        Write-Host '        Official download: https://www.python.org/downloads/' -ForegroundColor Yellow
        if (-not $Silent) {
            $open = Read-Host '        Open download page? (y/n) [n]'
            if ($open -eq 'y') { Start-Process 'https://www.python.org/downloads/' }
            Write-Host ''
            $done = Read-Host '        Have you finished installing Python? (y/n) [n]'
            if ($done -eq 'y') {
                Write-Host '        Re-detecting Python...' -ForegroundColor Cyan
                $PythonInfoRef.Value = Find-Python
                $PythonInfo = $PythonInfoRef.Value
                if ($PythonInfo.Found -and $PythonInfo.Adequate) {
                    Write-Host "   [OK] Python $($PythonInfo.Version) detected at $($PythonInfo.Path)" -ForegroundColor Green
                } elseif ($PythonInfo.Found) {
                    Write-Host "   [!!] Python $($PythonInfo.Version) detected but version is below 3.10" -ForegroundColor Yellow
                } else {
                    Write-Host '   [!!] Python still not detected. You can install it later.' -ForegroundColor Yellow
                }
            }
        }
    }

    # --- Excel ---
    if ($ExcelVersions.Count -gt 0) {
        $verStr = $ExcelVersions -join ', '
        Write-Host "   [OK] Excel detected (versions: $verStr)" -ForegroundColor Green
    } else {
        Write-Host '   [!!] Excel not detected - XLL registration will be skipped' -ForegroundColor Yellow
    }

    # --- Existing install ---
    if ($ExistingInstall.Found) {
        Write-Host "   [!!] Existing NEVEN installation at $($ExistingInstall.Path)" -ForegroundColor Yellow
    }

    Write-Host ''
}

# ============================================================
#  Phase 2: User Choices
# ============================================================

function Get-UserChoices {
    [OutputType([PSCustomObject])]
    param(
        [PSCustomObject]$RInfo,
        [PSCustomObject]$JuliaInfo,
        [PSCustomObject]$PythonInfo,
        [PSCustomObject]$ExistingInstall
    )
    $choices = [PSCustomObject]@{
        InstallDir       = $InstallDir
        ContinueWithoutR = $false
        CreateShortcut   = $true
        IsUpdate         = $false
    }

    if ($Silent) {
        if (-not ($RInfo.Found -or $JuliaInfo.Found -or $PythonInfo.Found)) { $choices.ContinueWithoutR = $true }
        if ($ExistingInstall.Found) { $choices.IsUpdate = $true }
        return $choices
    }

    # 1. Installation directory
    $dirInput = Read-Host "  Installation directory [$InstallDir]"
    if ($dirInput.Trim()) { $choices.InstallDir = $dirInput.Trim() }

    # 2. No engine at all - continue? (the three engines are optional and
    #    symmetric: NEVEN installs with none of them)
    $anyEngine = ($RInfo.Found -and $RInfo.Adequate) -or
                 ($JuliaInfo.Found -and $JuliaInfo.Adequate) -or
                 ($PythonInfo.Found -and $PythonInfo.Adequate)
    if (-not $anyEngine) {
        Write-Host '  No engine was detected (R, Julia, Python).' -ForegroundColor Yellow
        Write-Host '  NEVEN installs anyway; you can install an engine later and enable it' -ForegroundColor Yellow
        Write-Host '  from NEVEN Studio > Settings > Motores or with -ConfigureOnly.' -ForegroundColor Yellow
        $answer = Read-Host '  Continue without engines? (y/n) [y]'
        if ($answer -eq 'n') {
            Write-Host '  Installation aborted by user.' -ForegroundColor Red
            Exit-Installer 0
        }
        $choices.ContinueWithoutR = $true
        Write-Log 'User chose to continue without any engine' -Level WARN
    }


    # 4. Desktop shortcut
    $answer = Read-Host '  Create desktop shortcut for NEVEN? (y/n) [y]'
    if ($answer -eq 'n') { $choices.CreateShortcut = $false }

    # 5. Existing install
    if ($ExistingInstall.Found) {
        $answer = Read-Host '  Existing installation found. Update/reinstall? (y/n) [y]'
        if ($answer -eq 'n') {
            Write-Host '  Installation aborted by user.' -ForegroundColor Red
            Exit-Installer 0
        }
        $choices.IsUpdate = $true
    }

    return $choices
}

# ============================================================
#  Phase 3: File Deployment
# ============================================================

function Install-NEVENFiles {
    [OutputType([bool])]
    param(
        [Parameter(Mandatory)][string]$TargetDir,
        [Parameter(Mandatory)][string]$SourceDir,
        [bool]$IsUpdate = $false
    )
    Write-Log "Deploying files to $TargetDir"

    # Create install directory
    if (-not (Test-Path $TargetDir)) {
        try {
            New-Item -Path $TargetDir -ItemType Directory -Force | Out-Null
            Write-Log "Created directory $TargetDir"
        } catch {
            Write-Log "Failed to create directory ${TargetDir}: $_" -Level ERROR
            return $false
        }
    }

    # Backup existing config on update
    if ($IsUpdate) {
        $cfgPath = Join-Path $TargetDir 'neven-config.json'
        if (Test-Path $cfgPath) {
            try {
                Copy-Item -Path $cfgPath -Destination "$cfgPath.bak" -Force
                Write-Log 'Backed up neven-config.json to neven-config.json.bak'
            } catch {
                Write-Log "Failed to backup neven-config.json: $_" -Level WARN
                $script:HasWarnings = $true
            }
        }
    }

    # Critical and non-critical files
    $criticalFiles = @('NEVEN64.xll')
    $binaryFiles   = @('NEVEN64.xll', 'ControlR.exe', 'ControlJulia.exe', 'ControlPython.exe',
                        'NEVENRibbon.dll', 'neven-config.json', 'neven-languages.json')
    $criticalOk = $true

    foreach ($file in $binaryFiles) {
        $src = Join-Path $SourceDir $file
        $dst = Join-Path $TargetDir $file
        if (Test-Path $src) {
            try {
                Copy-Item -Path $src -Destination $dst -Force
                Write-Log "Copied $file"
            } catch {
                Write-Log "Failed to copy ${file}: $_" -Level ERROR
                $script:HasWarnings = $true
                if ($criticalFiles -contains $file) { $criticalOk = $false }
            }
        } else {
            if ($criticalFiles -contains $file) {
                Write-Log "$file not found in $SourceDir" -Level ERROR
                $criticalOk = $false
            } else {
                Write-Log "$file not found in $SourceDir - skipping" -Level WARN
            }
        }
    }

    # Startup scripts and Python modules (all .py, .r, .jl files)
    $startupDir = Join-Path $TargetDir 'startup'
    if (-not (Test-Path $startupDir)) {
        New-Item -Path $startupDir -ItemType Directory -Force | Out-Null
    }
    
    # Copy ALL Python modules from startup (RAG, ontology, handlers, etc.)
    $srcStartup = Join-Path $SourceDir 'startup'
    if (Test-Path $srcStartup) {
        Get-ChildItem -Path $srcStartup -File | ForEach-Object {
            $dst = Join-Path $startupDir $_.Name
            try {
                Copy-Item -Path $_.FullName -Destination $dst -Force
                Write-Log "Copied startup\$($_.Name)"
            } catch {
                Write-Log "Failed to copy startup\$($_.Name): $_" -Level WARN
                $script:HasWarnings = $true
            }
        }
    }

    # Documentation and ontologies (for RAG engine)
    $srcDocs = Join-Path $SourceDir 'docs'
    $dstDocs = Join-Path $TargetDir 'docs'
    if (Test-Path $srcDocs) {
        try {
            if (-not (Test-Path $dstDocs)) {
                New-Item -Path $dstDocs -ItemType Directory -Force | Out-Null
            }
            Copy-Item -Path (Join-Path $srcDocs '*') -Destination $dstDocs -Recurse -Force
            Write-Log 'Copied docs directory (includes ontologies and RAG guide)'
        } catch {
            Write-Log "Failed to copy docs: $_" -Level ERROR
            $script:HasWarnings = $true
        }
    } else {
        Write-Log "Docs directory not found in $SourceDir - skipping" -Level WARN
    }

    # Data directory for RAG index
    $srcData = Join-Path $SourceDir 'data'
    $dstData = Join-Path $TargetDir 'data'
    if (-not (Test-Path $dstData)) {
        New-Item -Path $dstData -ItemType Directory -Force | Out-Null
        Write-Log 'Created data directory for RAG index'
    }
    if (Test-Path $srcData) {
        # Only copy non-database files (README, configs) - index is created on first use
        Get-ChildItem -Path $srcData -File | Where-Object { $_.Extension -notin @('.duckdb', '.wal') } | ForEach-Object {
            $dst = Join-Path $dstData $_.Name
            Copy-Item -Path $_.FullName -Destination $dst -Force -ErrorAction SilentlyContinue
        }
    }

    # Examples
    $srcExamples = Join-Path $SourceDir 'examples'
    $dstExamples = Join-Path $TargetDir 'examples'
    if (Test-Path $srcExamples) {
        try {
            if (-not (Test-Path $dstExamples)) {
                New-Item -Path $dstExamples -ItemType Directory -Force | Out-Null
            }
            Copy-Item -Path (Join-Path $srcExamples '*') -Destination $dstExamples -Recurse -Force
            Write-Log 'Copied examples directory'
        } catch {
            Write-Log "Failed to copy examples: $_" -Level ERROR
            $script:HasWarnings = $true
        }
    } else {
        Write-Log "Examples directory not found in $SourceDir - skipping" -Level WARN
    }

    return $criticalOk
}

# ============================================================
#  Phase 4: Registration
# ============================================================

function Register-XLL {
    [OutputType([bool])]
    param(
        [Parameter(Mandatory)][string]$XllPath,
        [Parameter(Mandatory)][string[]]$ExcelVersions
    )
    $registered = $false
    foreach ($ver in $ExcelVersions) {
        $regPath = "HKCU:\Software\Microsoft\Office\$ver\Excel\Options"
        if (-not (Test-Path $regPath)) {
            Write-Log "Registry key $regPath does not exist - skipping" -Level WARN
            continue
        }

        $props = Get-ItemProperty -Path $regPath -ErrorAction SilentlyContinue
        $nevenValue = "/R `"$XllPath`""
        $existingKey = $null
        $maxIndex = -1

        # Scan existing OPEN keys
        $propNames = $props.PSObject.Properties | Where-Object { $_.Name -match '^OPEN\d*$' }
        foreach ($prop in $propNames) {
            $name = $prop.Name
            $val  = $prop.Value
            # Track highest index
            if ($name -eq 'OPEN') {
                if ($maxIndex -lt 0) { $maxIndex = 0 }
            } else {
                $idx = [int]($name -replace 'OPEN', '')
                if ($idx -gt $maxIndex) { $maxIndex = $idx }
            }
            # Check if this is an existing NEVEN entry
            if ($val -match 'NEVEN') {
                $existingKey = $name
            }
        }

        if ($existingKey) {
            # Update existing entry
            Set-ItemProperty -Path $regPath -Name $existingKey -Value $nevenValue
            Write-Log "Updated existing XLL entry ($existingKey) for Excel $ver"
        } else {
            # Find next available slot
            if ($maxIndex -lt 0) {
                $newKey = 'OPEN'
            } else {
                $newKey = 'OPEN' + ($maxIndex + 1)
            }
            New-ItemProperty -Path $regPath -Name $newKey -Value $nevenValue -PropertyType String -Force | Out-Null
            Write-Log "Registered XLL as $newKey for Excel $ver"
        }
        $registered = $true
    }
    return $registered
}

function Unregister-XLL {
    [OutputType([void])]
    param(
        [string]$XllPath,
        [string[]]$ExcelVersions
    )
    foreach ($ver in $ExcelVersions) {
        $regPath = "HKCU:\Software\Microsoft\Office\$ver\Excel\Options"
        if (-not (Test-Path $regPath)) { continue }
        $props = Get-ItemProperty -Path $regPath -ErrorAction SilentlyContinue
        $propNames = $props.PSObject.Properties | Where-Object { $_.Name -match '^OPEN\d*$' }
        foreach ($prop in $propNames) {
            if ($prop.Value -match 'NEVEN') {
                Remove-ItemProperty -Path $regPath -Name $prop.Name -ErrorAction SilentlyContinue
                Write-Log "Removed XLL entry $($prop.Name) from Excel $ver"
            }
        }
    }
}

function Register-RibbonCOM {
    [OutputType([bool])]
    param([Parameter(Mandatory)][string]$DllPath)

    if (-not (Test-Path $DllPath)) {
        Write-Log "NEVENRibbon.dll not found at $DllPath - skipping COM registration" -Level WARN
        return $false
    }

    Write-Log "Registering COM: $DllPath"
    $success = $false

    try {
        $proc = Start-Process -FilePath 'regsvr32' -ArgumentList "/s `"$DllPath`"" -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -eq 0) {
            $success = $true
            Write-Log 'regsvr32 succeeded'
        } else {
            Write-Log "regsvr32 failed (exit code $($proc.ExitCode)). Elevation may be required." -Level WARN
        }
    } catch {
        Write-Log "regsvr32 failed: $_" -Level WARN
    }

    # Retry with elevation if needed
    if (-not $success) {
        $retry = $true
        if (-not $Silent) {
            $answer = Read-Host '  Retry COM registration with administrator privileges? (y/n) [y]'
            if ($answer -eq 'n') { $retry = $false }
        }
        if ($retry) {
            try {
                $proc = Start-Process -FilePath 'regsvr32' -ArgumentList "/s `"$DllPath`"" -Verb RunAs -Wait -PassThru
                if ($proc.ExitCode -eq 0) {
                    $success = $true
                    Write-Log 'Elevated regsvr32 succeeded'
                } else {
                    Write-Log "Elevated regsvr32 failed (exit code $($proc.ExitCode))" -Level ERROR
                }
            } catch {
                Write-Log "Elevated regsvr32 failed: $_" -Level ERROR
            }
        } else {
            Write-Log 'User declined elevation. Ribbon will not be available.' -Level WARN
            $script:HasWarnings = $true
        }
    }

    # Create Ribbon registry key on success
    if ($success) {
        $ribbonKey = 'HKCU:\Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect'
        try {
            if (-not (Test-Path $ribbonKey)) {
                New-Item -Path $ribbonKey -Force | Out-Null
            }
            Set-ItemProperty -Path $ribbonKey -Name 'FriendlyName'  -Value 'NEVEN'              -Type String
            Set-ItemProperty -Path $ribbonKey -Name 'Description'   -Value 'NEVEN Ribbon Menu'   -Type String
            Set-ItemProperty -Path $ribbonKey -Name 'LoadBehavior'  -Value 3                     -Type DWord
            Write-Log 'Ribbon COM registry key created'
        } catch {
            Write-Log "Failed to create Ribbon registry key: $_" -Level ERROR
            $script:HasWarnings = $true
        }
    }

    return $success
}

function Unregister-RibbonCOM {
    [OutputType([void])]
    param([string]$DllPath)
    if (Test-Path $DllPath) {
        try {
            Start-Process -FilePath 'regsvr32' -ArgumentList "/u /s `"$DllPath`"" -Wait -NoNewWindow
            Write-Log "Unregistered COM: $DllPath"
        } catch {
            Write-Log "Failed to unregister COM: $_" -Level WARN
        }
    }
    $ribbonKey = 'HKCU:\Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect'
    if (Test-Path $ribbonKey) {
        Remove-Item -Path $ribbonKey -Recurse -Force -ErrorAction SilentlyContinue
        Write-Log 'Removed Ribbon registry key'
    }
}

function Register-TrustedLocation {
    [OutputType([void])]
    param(
        [Parameter(Mandatory)][string]$Path,
        [Parameter(Mandatory)][string[]]$ExcelVersions
    )

    foreach ($ver in $ExcelVersions) {
        $trustedBase = "HKCU:\Software\Microsoft\Office\$ver\Excel\Security\Trusted Locations"
        if (-not (Test-Path $trustedBase)) {
            Write-Log "Trusted Locations key not found for Excel $ver - skipping" -Level WARN
            continue
        }

        # Check if NEVEN is already a trusted location
        $existing = Get-ChildItem $trustedBase -ErrorAction SilentlyContinue
        $alreadyTrusted = $false
        foreach ($loc in $existing) {
            $locPath = (Get-ItemProperty -Path $loc.PSPath -Name 'Path' -ErrorAction SilentlyContinue).Path
            if ($locPath -and $locPath.TrimEnd('\') -eq $Path.TrimEnd('\')) {
                $alreadyTrusted = $true
                Write-Log "Trusted Location already exists for $Path in Excel $ver"
                break
            }
        }

        if (-not $alreadyTrusted) {
            # Find next available slot (Location0, Location1, ...)
            $maxIdx = -1
            foreach ($loc in $existing) {
                if ($loc.PSChildName -match 'Location(\d+)') {
                    $idx = [int]$Matches[1]
                    if ($idx -gt $maxIdx) { $maxIdx = $idx }
                }
            }
            $newIdx = $maxIdx + 1
            $newKey = Join-Path $trustedBase "Location$newIdx"

            try {
                New-Item -Path $newKey -Force | Out-Null
                Set-ItemProperty -Path $newKey -Name 'Path' -Value "$Path\" -Type String
                Set-ItemProperty -Path $newKey -Name 'AllowSubFolders' -Value 1 -Type DWord
                Set-ItemProperty -Path $newKey -Name 'Description' -Value 'NEVEN Add-in' -Type String
                Write-Log "Added Trusted Location: $Path (Excel $ver, Location$newIdx)"
                Write-Host "   [OK] Trusted Location added: $Path" -ForegroundColor Green
            } catch {
                Write-Log "Failed to add Trusted Location: $_" -Level WARN
                $script:HasWarnings = $true
            }
        }
    }
}

function New-QuartoJunction {
    [OutputType([bool])]
    param()
    $quartoSrc = 'C:\Program Files\Quarto'
    $quartoJunction = 'C:\Quarto'

    if (-not (Test-Path $quartoSrc)) {
        Write-Log "Quarto not detected at $quartoSrc - skipping junction"
        return $false
    }

    if (Test-Path $quartoJunction) {
        $item = Get-Item $quartoJunction -Force -ErrorAction SilentlyContinue
        if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            Write-Log "Quarto junction already configured at $quartoJunction"
            return $true
        } else {
            Write-Log 'C:\Quarto exists but is not a junction - skipping' -Level WARN
            return $false
        }
    }

    Write-Log "Creating Quarto junction: $quartoJunction -> $quartoSrc"
    try {
        $proc = Start-Process -FilePath 'cmd.exe' -ArgumentList "/c mklink /J `"$quartoJunction`" `"$quartoSrc`"" -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -eq 0) {
            Write-Log 'Quarto junction created'
            return $true
        }
    } catch { }

    # Offer elevation
    Write-Log 'Junction creation failed - elevation may be required' -Level WARN
    $retry = $true
    if (-not $Silent) {
        $answer = Read-Host '  Retry Quarto junction with administrator privileges? (y/n) [y]'
        if ($answer -eq 'n') { $retry = $false }
    }
    if ($retry) {
        try {
            Start-Process -FilePath 'cmd.exe' -ArgumentList "/c mklink /J `"$quartoJunction`" `"$quartoSrc`"" -Verb RunAs -Wait
            if (Test-Path $quartoJunction) {
                Write-Log 'Quarto junction created (elevated)'
                return $true
            }
        } catch {
            Write-Log "Elevated junction creation failed: $_" -Level ERROR
        }
    } else {
        Write-Log 'User declined elevation. Run manually: mklink /J C:\Quarto "C:\Program Files\Quarto"' -Level WARN
        $script:HasWarnings = $true
    }
    return $false
}

# ============================================================
#  Phase 4b: Task Pane Deployment (NEVEN v2.0)
# ============================================================

# B-08: neven_http_server.py has a single copy, startup\. Older installs also carry
# taskpane\neven_http_server.py, which nothing loads any more. It is moved (not
# deleted blindly) to <TargetDir>_backup_<yyyyMMdd-HHmm>[-N]\taskpane\ and removed
# only after the copy is verified by SHA-256. Failures are logged and never abort.
function Remove-LegacyTaskPaneServer {
    [OutputType([void])]
    param(
        [Parameter(Mandatory)][string]$TargetDir
    )
    $legacy = Join-Path $TargetDir 'taskpane\neven_http_server.py'
    if (-not (Test-Path -LiteralPath $legacy)) { return }
    try {
        $stamp  = Get-Date -Format 'yyyyMMdd-HHmm'
        $base   = $TargetDir.TrimEnd('\') + '_backup_' + $stamp
        $backup = $base
        $n = 2
        while (Test-Path -LiteralPath $backup) { $backup = "$base-$n"; $n++ }
        $backupFile = Join-Path $backup 'taskpane\neven_http_server.py'
        New-Item -Path (Split-Path $backupFile -Parent) -ItemType Directory -Force | Out-Null
        [System.IO.File]::Copy($legacy, $backupFile, $false)
        $srcHash = (Get-FileHash -LiteralPath $legacy -Algorithm SHA256).Hash
        $dstHash = if (Test-Path -LiteralPath $backupFile) { (Get-FileHash -LiteralPath $backupFile -Algorithm SHA256).Hash } else { '' }
        if ($srcHash -ne $dstHash) {
            Write-Log "Legacy taskpane\neven_http_server.py kept: backup copy did not verify ($backupFile)" -Level WARN
            return
        }
        Remove-Item -LiteralPath $legacy -Force
        Write-Log "Retired legacy taskpane\neven_http_server.py (backup: $backupFile)"
    } catch {
        Write-Log "Could not retire legacy taskpane\neven_http_server.py: $($_.Exception.Message)" -Level WARN
    }
}

function Install-TaskPane {
    [OutputType([void])]
    param(
        [Parameter(Mandatory)][string]$TargetDir,
        [Parameter(Mandatory)][string]$SourceDir
    )
    Write-Log "Deploying Task Pane files..."

    # Single Studio manifest: <Dist>\manifest.xml -> <NEVEN home>\manifest.xml.
    # Registration is done later by Repair-NEVENTaskPane.ps1 (Register-TaskPaneManifest).
    $manifestSrc = Join-Path $SourceDir 'manifest.xml'
    $manifestDst = Join-Path $TargetDir 'manifest.xml'
    if (Test-Path $manifestSrc) {
        [System.IO.File]::Copy($manifestSrc, $manifestDst, $true)
        Write-Log "Copied manifest.xml"
    } else {
        Write-Log "manifest.xml not found at $manifestSrc - NEVEN Studio will not be registered in Office" -Level WARN
        $script:HasWarnings = $true
    }

    # Create taskpane directory
    $taskpaneDir = Join-Path $TargetDir 'taskpane'
    if (-not (Test-Path $taskpaneDir)) {
        New-Item -Path $taskpaneDir -ItemType Directory -Force | Out-Null
    }

    # Copy Task Pane core files from source
    $taskpaneSource = Join-Path $SourceDir 'taskpane'
    if (Test-Path $taskpaneSource) {
        $files = @('taskpane.html', 'taskpane.css', 'taskpane.js', 'start_http_server.py')
        foreach ($file in $files) {
            $src = Join-Path $taskpaneSource $file
            $dst = Join-Path $taskpaneDir $file
            if (Test-Path $src) {
                Copy-Item -Path $src -Destination $dst -Force
                Write-Log "Copied taskpane\$file"
            }
        }
    } else {
        Write-Log "TaskPane source not found at $taskpaneSource - skipping" -Level WARN
        return
    }

    # Copy Presentation Creator (NEVEN Studio → Presentaciones button)
    $presSource = Join-Path $taskpaneSource 'presentaciones'
    $presTarget = Join-Path $taskpaneDir 'presentaciones'
    if (Test-Path $presSource) {
        if (-not (Test-Path $presTarget)) {
            New-Item -Path $presTarget -ItemType Directory -Force | Out-Null
        }
        Copy-Item -Path (Join-Path $presSource '*') -Destination $presTarget -Recurse -Force
        Write-Log "Copied taskpane\presentaciones\ (Presentation Creator)"
    } else {
        Write-Log "taskpane\presentaciones\ not found in Dist - skipping" -Level WARN
    }

    # Copy neven_http_server.py to startup
    $httpServerSrc = Join-Path $SourceDir 'startup\neven_http_server.py'
    $httpServerDst = Join-Path $TargetDir 'startup\neven_http_server.py'
    if (Test-Path $httpServerSrc) {
        Copy-Item -Path $httpServerSrc -Destination $httpServerDst -Force
        Write-Log "Copied startup\neven_http_server.py"
    }

    # B-08: retire the legacy taskpane\neven_http_server.py (single copy lives in startup\)
    Remove-LegacyTaskPaneServer -TargetDir $TargetDir

    # Generate HTTPS certificate
    Install-TaskPaneCert -TargetDir $TargetDir
}

function Install-TaskPaneCert {
    [OutputType([void])]
    param([Parameter(Mandatory)][string]$TargetDir)

    $certDir = Join-Path $TargetDir 'certs'
    $certPath = Join-Path $certDir 'localhost.crt'
    $keyPath  = Join-Path $certDir 'localhost.key'

    # Skip if cert already exists
    if ((Test-Path $certPath) -and (Test-Path $keyPath)) {
        Write-Log "HTTPS certificate already exists at $certDir"
        return
    }

    Write-Log "Generating self-signed HTTPS certificate for Task Pane..."

    if (-not (Test-Path $certDir)) {
        New-Item -Path $certDir -ItemType Directory -Force | Out-Null
    }

    try {
        $cert = New-SelfSignedCertificate `
            -DnsName "localhost" `
            -CertStoreLocation "Cert:\CurrentUser\My" `
            -NotAfter (Get-Date).AddYears(5) `
            -FriendlyName "NEVEN Studio localhost" `
            -KeyUsage DigitalSignature, KeyEncipherment `
            -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.1")

        # Export PFX
        # One-shot password: the certificate is self-signed for localhost and the
        # private key is extracted via .NET below, so this password is never needed
        # again and protects no secret. Randomised to keep credential-looking
        # literals out of the repository.
        $pfxPassword = ConvertTo-SecureString -String ([guid]::NewGuid()) -Force -AsPlainText
        $pfxPath = Join-Path $certDir 'localhost.pfx'
        Export-PfxCertificate -Cert $cert -FilePath $pfxPath -Password $pfxPassword | Out-Null

        # Export key via .NET
        $rsaKey = [System.Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($cert)
        $keyBytes = $rsaKey.ExportRSAPrivateKey()
        $keyPem = "-----BEGIN RSA PRIVATE KEY-----`n"
        $keyPem += [Convert]::ToBase64String($keyBytes, [System.Base64FormattingOptions]::InsertLineBreaks)
        $keyPem += "`n-----END RSA PRIVATE KEY-----"
        [System.IO.File]::WriteAllText($keyPath, $keyPem)

        # Export cert PEM
        $certBytes = $cert.Export([System.Security.Cryptography.X509Certificates.X509ContentType]::Cert)
        $certPem = "-----BEGIN CERTIFICATE-----`n"
        $certPem += [Convert]::ToBase64String($certBytes, [System.Base64FormattingOptions]::InsertLineBreaks)
        $certPem += "`n-----END CERTIFICATE-----"
        [System.IO.File]::WriteAllText($certPath, $certPem)

        # Trust the certificate (add to Trusted Root)
        $store = New-Object System.Security.Cryptography.X509Certificates.X509Store("Root", "CurrentUser")
        $store.Open("ReadWrite")
        $store.Add($cert)
        $store.Close()

        Write-Log "HTTPS certificate generated and trusted"
    }
    catch {
        Write-Log "Certificate generation failed: $_ - Task Pane will use HTTP" -Level WARN
        $script:HasWarnings = $true
    }
}

function Register-TaskPaneManifest {
    [OutputType([void])]
    param([Parameter(Mandatory)][string]$TargetDir)

    # Single mechanism: value named after the manifest Id under HKCU\...\WEF\Developer pointing to
    # <TargetDir>\manifest.xml. Registration, legacy cleanup and verification live in
    # Repair-NEVENTaskPane.ps1 so the zip installer, the exe installer and the repair
    # command behave the same way.
    $manifestPath = Join-Path $TargetDir 'manifest.xml'
    if (-not (Test-Path $manifestPath)) {
        Write-Log "manifest.xml not found - Task Pane registration skipped" -Level WARN
        $script:HasWarnings = $true
        return
    }

    $repairName = 'Repair-NEVENTaskPane.ps1'
    $repairDst  = Join-Path $TargetDir $repairName
    $repairSrc  = Join-Path $PSScriptRoot $repairName
    if (-not (Test-Path $repairSrc)) { $repairSrc = $repairDst }
    if (-not (Test-Path $repairSrc)) {
        Write-Log "$repairName not found - NEVEN Studio not registered in Office" -Level WARN
        $script:HasWarnings = $true
        return
    }
    if ($repairSrc -ne $repairDst) {
        try { [System.IO.File]::Copy($repairSrc, $repairDst, $true) }
        catch { Write-Log "Could not copy $repairName to ${TargetDir}: $_" -Level WARN }
    }

    try {
        $output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $repairSrc -Apply -Silent -InstallDir $TargetDir 2>&1
        $code = $LASTEXITCODE
        foreach ($line in @($output)) { Write-Log "  $line" }
        if ($code -eq 0) {
            Write-Log "Task Pane registered for the current user (WEF\Developer\<Id>)"
        } else {
            Write-Log "Task Pane registration finished with exit code $code - see messages above" -Level WARN
            Write-Log "  Repair later with: powershell -File `"$repairDst`" -Apply" -Level WARN
            $script:HasWarnings = $true
        }
    }
    catch {
        Write-Log "Task Pane registration failed: $_ - run `"$repairDst`" -Apply" -Level WARN
        $script:HasWarnings = $true
    }
}
# ============================================================
#  Phase 5: User Setup
# ============================================================

function Initialize-UserDirectories {
    [OutputType([void])]
    param()
    # Use C:\NEVEN\ directly to avoid OneDrive redirection of Documents
    $nevenUserDir = $choices.InstallDir
    $functionsDir = Join-Path $nevenUserDir 'functions'
    $graphicsDir  = Join-Path $nevenUserDir 'graphics'
    $promptsDir   = Join-Path $nevenUserDir 'prompts'
    $notebooksDir = Join-Path $nevenUserDir 'notebooks'
    # Datos del Audiobook: carpeta madre Audiobook-Outputs con uploads, output y models (Set-InstallPermissions.ps1 las declara
    # en DataDirs y las crea antes de endurecer; el servidor las crea tambien si faltan)
    $audiobooksDir = Join-Path $nevenUserDir 'Audiobook-Outputs'
    foreach ($dir in @($functionsDir, $graphicsDir, $promptsDir, $notebooksDir, $audiobooksDir,
                       (Join-Path $audiobooksDir 'uploads'), (Join-Path $audiobooksDir 'output'),
                       (Join-Path $audiobooksDir 'models'))) {
        if (Test-Path $dir) {
            Write-Log "Directory already present: $dir"
        } else {
            try {
                New-Item -Path $dir -ItemType Directory -Force | Out-Null
                Write-Log "Created directory: $dir"
            } catch {
                Write-Log "Failed to create directory ${dir}: $_" -Level ERROR
                $script:HasWarnings = $true
            }
        }
    }
}

function Copy-ExampleFiles {
    [OutputType([void])]
    param(
        [Parameter(Mandatory)][string]$SourceExamplesDir,
        [Parameter(Mandatory)][string]$TargetFunctionsDir
    )
    if (-not (Test-Path $SourceExamplesDir)) {
        Write-Log "Examples source directory not found: $SourceExamplesDir" -Level WARN
        return
    }
    if (-not (Test-Path $TargetFunctionsDir)) {
        New-Item -Path $TargetFunctionsDir -ItemType Directory -Force | Out-Null
    }

    $exampleFiles = Get-ChildItem -Path $SourceExamplesDir -Recurse -File -ErrorAction SilentlyContinue |
                    Where-Object { $_.Extension -match '^\.(r|jl|py)$' }

    foreach ($file in $exampleFiles) {
        $dst = Join-Path $TargetFunctionsDir $file.Name
        if (Test-Path $dst) {
            Write-Log "Preserved existing: $($file.Name)"
        } else {
            try {
                Copy-Item -Path $file.FullName -Destination $dst -Force
                Write-Log "Copied example: $($file.Name)"
            } catch {
                Write-Log "Failed to copy example $($file.Name): $_" -Level ERROR
                $script:HasWarnings = $true
            }
        }
    }
}

# NEVEN no instala paquetes de R. Solo informa que paquetes usan las funciones R y como instalarlos.
function Get-RPackageList {
    @('stargazer','svDialogs','lmtest','sandwich','margins','plm',
      'rpart','rpart.plot','PerformanceAnalytics','tseries','mFilter',
      'e1071','wooldridge','lme4','survival','psych','car','Hmisc','forecast',
      'ResourceSelection','VGAM','usdm','cluster','dummies','writexl',
      'plotly','htmlwidgets','ggplot2','corrplot','rpivotTable',
      'highcharter','magrittr','rworldmap','RColorBrewer',
      'ragg','dplyr','scales','tidyr','tibble',
      'jsonlite','tm','SnowballC','wordcloud','fs','tcltk2',
      'NonParRolCor','gtools','pracma','doParallel',
      'randomForest','class','gbm','nnet','fitdistrplus')
}
function Write-RPackagesNotice {
    $pkgs = Get-RPackageList
    $pkgStr = ($pkgs | ForEach-Object { "'$_'" }) -join ','
    Write-Log "NEVEN does not install R packages (user action). The R functions use up to $($pkgs.Count) packages: $($pkgs -join ', ')"
    Write-Host '  R: NEVEN no instala paquetes de R. Cada funcion usa solo los que necesita; si falta uno,' -ForegroundColor Cyan
    Write-Host '     la celda muestra el nombre del paquete y el comando. Para instalar uno desde Excel:' -ForegroundColor Cyan
    Write-Host '       =R.Instalar("plotly")        (varios: =R.Instalar("plotly dplyr"))' -ForegroundColor White
    Write-Host '     Para instalar todos de una vez desde una consola (con Excel cerrado):' -ForegroundColor Cyan
    Write-Host "       Rscript -e `"install.packages(c($pkgStr), repos='https://cloud.r-project.org')`"" -ForegroundColor White
    Write-Host '     =R.Paquetes() lista lo instalado; Install\packages-manifest.json indica que funcion usa cada paquete.' -ForegroundColor Cyan
    Write-Log "To install them yourself: Rscript -e `"install.packages(c($pkgStr), repos='https://cloud.r-project.org')`"  (or =R.Instalar(`"pkg`") from a cell)"
}
function Write-JuliaFirstUseNotice {
    Write-Host '   AVISO sobre Julia: costo de la PRIMERA vez' -ForegroundColor Cyan
    Write-Host '   - Funciones J.* de NEVEN: la primera llamada tarda 5-6 s, con o sin imagen' -ForegroundColor Cyan
    Write-Host '     (compila el codigo propio de NEVEN) en cada sesion de Julia.' -ForegroundColor Cyan
    Write-Host '   - Los paquetes de usuario (DataFrames, Distributions, CairoMakie) se compilan la' -ForegroundColor Cyan
    Write-Host '     primera vez que se usan en un depot de Julia nuevo: hasta ~10 minutos, una sola vez' -ForegroundColor Cyan
    Write-Host '     (cota medida con depot vacio; CairoMakie ~6 min de esos).' -ForegroundColor Cyan
    Write-Host '   - Despues, en cada sesion de Julia: "using CairoMakie" ~3,5 s y el primer grafico' -ForegroundColor Cyan
    Write-Host '     ~11-14 s. Es el costo normal.' -ForegroundColor Cyan
    Write-Host '   - NEVEN no requiere la imagen de Julia (neven_julia.dll, ~1 GiB en disco y ~770 MB' -ForegroundColor Cyan
    Write-Host '     mas de memoria en reposo). Es una optimizacion opcional y avanzada.' -ForegroundColor Cyan
}
# NEVEN no instala paquetes de Julia. Solo informa que paquetes hacen falta y como instalarlos.
function Write-JuliaPackagesNotice {
    Write-Log 'NEVEN does not install Julia packages (user action). The Julia Chart Gallery needs CairoMakie, Colors and ColorSchemes.'
    Write-Host '  Julia: NEVEN no instala paquetes de Julia.' -ForegroundColor Cyan
    Write-Host '    - La Galeria de graficos en Julia necesita CairoMakie, Colors y ColorSchemes.' -ForegroundColor Cyan
    Write-Host '    Para instalarlos usted mismo (con Excel cerrado):' -ForegroundColor Cyan
    Write-Host '      julia -e "import Pkg; Pkg.add([\"CairoMakie\",\"Colors\",\"ColorSchemes\"])"' -ForegroundColor White
    Write-Host '    =J.Librerias() muestra lo que ya esta instalado.' -ForegroundColor Cyan
    Write-Log 'To install them yourself: julia -e "import Pkg; Pkg.add([\"CairoMakie\",\"Colors\",\"ColorSchemes\"])"  (=J.Librerias() lists what is installed)'
    Write-JuliaFirstUseNotice
}
# NEVEN no instala paquetes de Python. Solo informa que paquetes usan las funciones P.* y como instalarlos.
function Get-PythonPackageList {
    @('scikit-learn','numpy','PyPDF2','python-docx','folium','duckdb',
      'fastembed','pyyaml','pdfplumber','pymupdf','httpx','openai',
      'markitdown[pdf,docx,xlsx,pptx,xls]','ebooklib',
      'matplotlib','plotly','seaborn','pandas','Pillow','scipy','altair')
}
function Write-PythonPackagesNotice {
    param([Parameter(Mandatory)][string]$PythonExePath)
    $pkgs = Get-PythonPackageList
    $pipStr = ($pkgs | ForEach-Object { if ($_ -match '\[') { "`"$_`"" } else { $_ } }) -join ' '
    Write-Log "NEVEN does not install Python packages (user action). The Python functions and Studio use: $($pkgs -join ', ')"
    Write-Host '  Python: NEVEN no instala paquetes de Python. Cada funcion usa solo los que necesita; si falta' -ForegroundColor Cyan
    Write-Host '     uno, la celda muestra el nombre del paquete y el comando. Para instalar uno desde Excel:' -ForegroundColor Cyan
    Write-Host '       =P.Instalar("scikit-learn")  (varios separados por espacio)' -ForegroundColor White
    Write-Host '     Para instalar todos de una vez desde una consola:' -ForegroundColor Cyan
    Write-Host "       `"$PythonExePath`" -m pip install $pipStr" -ForegroundColor White
    Write-Host '     =P.Paquetes() lista lo instalado.' -ForegroundColor Cyan
    Write-Log "To install them yourself: `"$PythonExePath`" -m pip install $pipStr  (or =P.Instalar(`"pkg`") from a cell)"
}
# NEVEN no instala nada para el Audiobook (boton de Studio). Solo dice que necesita y como lo instala el usuario.
function Write-AudiobookNotice {
    param([Parameter(Mandatory)][string]$PythonExePath)
    $required = 'flask ebooklib lxml PyMuPDF markitdown pyttsx3 edge-tts'
    $optional = 'qrcode piper-tts argostranslate deepl marker-pdf'
    Write-Log "NEVEN does not install Audiobook dependencies (user action). Required Python packages: $required. Optional: $optional, PyYAML (Chart Gallery). FFmpeg is required for M4B."
    Write-Host '  Audiobook: NEVEN no instala sus dependencias. El boton Audiobook de Studio necesita estos paquetes de Python:' -ForegroundColor Cyan
    Write-Host "       $required" -ForegroundColor White
    Write-Host '     Opcionales segun la funcion: qrcode (codigo QR), piper-tts (voz sin conexion), argostranslate y deepl' -ForegroundColor Cyan
    Write-Host '     (traduccion), marker-pdf (OCR de PDF, pesado) y PyYAML (Galeria de graficos).' -ForegroundColor Cyan
    Write-Host '     Desde una consola:' -ForegroundColor Cyan
    Write-Host "       `"$PythonExePath`" -m pip install $required" -ForegroundColor White
    Write-Host "       `"$PythonExePath`" -m pip install $optional pyyaml" -ForegroundColor White
    Write-Host '     Desde Excel:  =P.Instalar("flask ebooklib lxml PyMuPDF markitdown pyttsx3 edge-tts")' -ForegroundColor White
    Write-Host '     Para generar el M4B hace falta FFmpeg; lo instala el usuario:  winget install Gyan.FFmpeg' -ForegroundColor Cyan
    $ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if ($ffmpeg) {
        Write-Host "     FFmpeg detectado: $($ffmpeg.Source)" -ForegroundColor Green
        Write-Log "FFmpeg detected: $($ffmpeg.Source)"
    } else {
        Write-Host '     FFmpeg no se detecto en el PATH (el Audiobook lo busca tambien en la carpeta de WinGet).' -ForegroundColor Yellow
        Write-Log 'FFmpeg not detected in PATH' -Level WARN
    }
    Write-Host '     Usan Internet: edge-tts, la descarga de la voz de Piper (Hugging Face) y los modelos de Argos.' -ForegroundColor Cyan
    Write-Log "To install them yourself: `"$PythonExePath`" -m pip install $required  (or =P.Instalar(`"$required`") from a cell)"
}
# ============================================================
#  LM Studio Detection and Setup
# ============================================================

function Find-LMStudio {
    [OutputType([PSCustomObject])]
    param()
    $result = [PSCustomObject]@{ Found = $false; Path = ''; Version = '' }

    # Common LM Studio installation paths
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'LM Studio\LM Studio.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\LM Studio\LM Studio.exe'),
        (Join-Path $env:ProgramFiles 'LM Studio\LM Studio.exe'),
        'C:\LM Studio\LM Studio.exe'
    )

    # Also check user profile (some versions install there)
    $userLmStudio = Join-Path $env:USERPROFILE '.lmstudio'
    if (Test-Path $userLmStudio) {
        # LM Studio data directory exists — app likely installed
        $result.Path = $userLmStudio
    }

    foreach ($path in $candidates) {
        if (Test-Path $path) {
            $result.Found = $true
            $result.Path  = Split-Path $path -Parent
            # Try to get version from file info
            try {
                $fileInfo = Get-Item $path
                $result.Version = $fileInfo.VersionInfo.FileVersion
                if (-not $result.Version) { $result.Version = 'detected' }
            } catch {
                $result.Version = 'detected'
            }
            break
        }
    }

    # Check Start Menu shortcuts as fallback
    if (-not $result.Found) {
        $startMenu = [Environment]::GetFolderPath('StartMenu')
        $allUsersStart = [Environment]::GetFolderPath('CommonStartMenu')
        $shortcuts = @(
            (Join-Path $startMenu 'Programs\LM Studio.lnk'),
            (Join-Path $allUsersStart 'Programs\LM Studio.lnk')
        )
        foreach ($lnk in $shortcuts) {
            if (Test-Path $lnk) {
                try {
                    $shell = New-Object -ComObject WScript.Shell
                    $shortcut = $shell.CreateShortcut($lnk)
                    $target = $shortcut.TargetPath
                    if ($target -and (Test-Path $target)) {
                        $result.Found = $true
                        $result.Path  = Split-Path $target -Parent
                        $result.Version = 'detected'
                    }
                } catch { }
                break
            }
        }
    }

    # Check if LM Studio API is responding (port 1234)
    if (-not $result.Found) {
        try {
            $tcp = New-Object System.Net.Sockets.TcpClient
            $tcp.Connect('127.0.0.1', 1234)
            $tcp.Close()
            $result.Found = $true
            $result.Path = 'running (API detected on port 1234)'
            $result.Version = 'active'
        } catch { }
    }

    if ($result.Found) {
        Write-Log "LM Studio found at $($result.Path) (version: $($result.Version))"
    } else {
        Write-Log 'LM Studio not found' -Level WARN
    }
    return $result
}

function Show-LMStudioSetup {
    [OutputType([void])]
    param(
        [PSCustomObject]$LMStudioInfo,
        [switch]$Silent
    )

    if ($LMStudioInfo.Found) {
        Write-Host "   [OK] LM Studio $($LMStudioInfo.Version)  $($LMStudioInfo.Path)" -ForegroundColor Green
        Write-Host '        AI Assistant requires CORS enabled in LM Studio settings.' -ForegroundColor Gray
    } else {
        Write-Host '   [!!] LM Studio not found (optional - AI Assistant)' -ForegroundColor Yellow
        Write-Host '        LM Studio enables the local AI Assistant in NEVEN.' -ForegroundColor Gray
        Write-Host '        Download: https://lmstudio.ai/download' -ForegroundColor Yellow
        if (-not $Silent) {
            $answer = Read-Host '        Download and install LM Studio? (y/n) [n]'
            if ($answer -eq 'y') {
                Start-Process 'https://lmstudio.ai/download'
                Write-Host '        Opening download page...' -ForegroundColor Cyan
                Write-Host '        After installing, enable CORS in LM Studio:' -ForegroundColor Gray
                Write-Host '          Settings > Network > Enable CORS' -ForegroundColor Gray
                Write-Host ''
                $done = Read-Host '        Have you finished installing LM Studio? (y/n) [n]'
                if ($done -eq 'y') {
                    Write-Host '        Re-detecting LM Studio...' -ForegroundColor Cyan
                    $newInfo = Find-LMStudio
                    if ($newInfo.Found) {
                        Write-Host "   [OK] LM Studio detected at $($newInfo.Path)" -ForegroundColor Green
                        $LMStudioInfo.Found = $newInfo.Found
                        $LMStudioInfo.Path  = $newInfo.Path
                        $LMStudioInfo.Version = $newInfo.Version
                    } else {
                        Write-Host '   [!!] LM Studio not detected yet. You can install it later.' -ForegroundColor Yellow
                        Write-Host '        The AI Assistant will work once LM Studio is running.' -ForegroundColor Gray
                    }
                }
            }
        }
    }
}

function New-DesktopShortcut {
    [OutputType([void])]
    param(
        [Parameter(Mandatory)][string]$XllPath
    )
    $desktopPath  = [Environment]::GetFolderPath('Desktop')
    $shortcutPath = Join-Path $desktopPath 'NEVEN.lnk'

    # Find Excel.exe
    $excelPath = ''
    try {
        $regPaths = @(
            'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\excel.exe',
            'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\excel.exe'
        )
        foreach ($rp in $regPaths) {
            if (Test-Path $rp) {
                $excelPath = (Get-ItemProperty -Path $rp -Name '(Default)' -ErrorAction SilentlyContinue).'(Default)'
                if ($excelPath -and (Test-Path $excelPath)) { break }
            }
        }
    } catch { }

    if (-not $excelPath -or -not (Test-Path $excelPath)) {
        $fallbacks = @(
            "${env:ProgramFiles}\Microsoft Office\root\Office16\EXCEL.EXE",
            "${env:ProgramFiles(x86)}\Microsoft Office\root\Office16\EXCEL.EXE",
            "${env:ProgramFiles}\Microsoft Office\Office16\EXCEL.EXE"
        )
        foreach ($fb in $fallbacks) {
            if (Test-Path $fb) { $excelPath = $fb; break }
        }
    }

    if (-not $excelPath) {
        Write-Log 'Excel.exe not found - cannot create shortcut' -Level WARN
        $script:HasWarnings = $true
        return
    }

    try {
        $wshell = New-Object -ComObject WScript.Shell
        $shortcut = $wshell.CreateShortcut($shortcutPath)
        $shortcut.TargetPath       = $excelPath
        $shortcut.Arguments        = "/r `"$XllPath`""
        $shortcut.WorkingDirectory = Split-Path $XllPath -Parent
        $shortcut.Description      = 'Open Excel with NEVEN add-in'
        $shortcut.IconLocation     = "$excelPath,0"
        $shortcut.Save()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($wshell) | Out-Null
        Write-Log "Desktop shortcut created: $shortcutPath"
    } catch {
        Write-Log "Failed to create desktop shortcut: $_" -Level WARN
        $script:HasWarnings = $true
    }
}

function New-StudioShortcut {
    <#
    .SYNOPSIS
        Creates "NEVEN Studio.lnk" on the Desktop.
    .DESCRIPTION
        Points to "NEVEN Studio.vbs" in the install directory.
        Double-clicking it starts the standalone browser UI without opening Excel.
        Also copies the .vbs launcher to the install directory if not already present.
    #>
    [OutputType([void])]
    param(
        [Parameter(Mandatory)][string]$InstallDir
    )

    $vbsSource = Join-Path $PSScriptRoot 'taskpane\NEVEN Studio.vbs'
    # Fallback: script may live alongside the VBS in Dist\
    if (-not (Test-Path $vbsSource)) {
        $vbsSource = Join-Path $PSScriptRoot 'NEVEN Studio.vbs'
    }
    $vbsDest = Join-Path $InstallDir 'NEVEN Studio.vbs'

    # Copy launcher and icon to install dir
    if (Test-Path $vbsSource) {
        try {
            Copy-Item -Path $vbsSource -Destination $vbsDest -Force
            Write-Log "Copied NEVEN Studio.vbs to $vbsDest"
        } catch {
            Write-Log "Failed to copy NEVEN Studio.vbs: $_" -Level WARN
            $script:HasWarnings = $true
        }
    } elseif (-not (Test-Path $vbsDest)) {
        Write-Log 'NEVEN Studio.vbs not found — Studio shortcut skipped' -Level WARN
        $script:HasWarnings = $true
        return
    }

    # Copy ICO to install dir
    $icoSource = Join-Path $PSScriptRoot 'NEVEN_studio.ico'
    if (-not (Test-Path $icoSource)) {
        $icoSource = Join-Path $PSScriptRoot 'taskpane\NEVEN_studio.ico'
    }
    $icoDest = Join-Path $InstallDir 'NEVEN_studio.ico'
    if (Test-Path $icoSource) {
        Copy-Item -Path $icoSource -Destination $icoDest -Force -ErrorAction SilentlyContinue
        Write-Log "Copied NEVEN_studio.ico to $icoDest"
    }

    # Create Desktop shortcut pointing to the .vbs
    $desktopPath  = [Environment]::GetFolderPath('Desktop')
    $shortcutPath = Join-Path $desktopPath 'NEVEN Studio.lnk'

    try {
        $wshell   = New-Object -ComObject WScript.Shell
        $shortcut = $wshell.CreateShortcut($shortcutPath)
        $shortcut.TargetPath       = $vbsDest
        $shortcut.WorkingDirectory = $InstallDir
        $shortcut.Description      = 'Abrir NEVEN Studio en el browser (sin Excel)'

        # Icon priority: custom ICO > NEVEN64.xll > wscript.exe
        if (Test-Path $icoDest) {
            $shortcut.IconLocation = "$icoDest,0"
        } elseif (Test-Path (Join-Path $InstallDir 'NEVEN64.xll')) {
            $shortcut.IconLocation = "$(Join-Path $InstallDir 'NEVEN64.xll'),0"
        } else {
            $shortcut.IconLocation = 'C:\Windows\System32\wscript.exe,0'
        }

        $shortcut.Save()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($wshell) | Out-Null
        Write-Log "NEVEN Studio shortcut created: $shortcutPath"
        Write-Host "   Acceso directo 'NEVEN Studio' creado en el escritorio" -ForegroundColor Green
    } catch {
        Write-Log "Failed to create NEVEN Studio shortcut: $_" -Level WARN
        $script:HasWarnings = $true
    }
}

# ============================================================
#  Phase 6: Verification & Uninstaller
# ============================================================

function Get-EngineStatus {
    [OutputType([PSCustomObject[]])]
    param(
        [PSCustomObject]$RInfo,
        [PSCustomObject]$JuliaInfo,
        [PSCustomObject]$PythonInfo
    )
    $engines = @(
        @{ Name = 'R';      Info = $RInfo;      Url = 'https://cran.r-project.org/bin/windows/base/' },
        @{ Name = 'Julia';  Info = $JuliaInfo;  Url = 'https://julialang.org/downloads/' },
        @{ Name = 'Python'; Info = $PythonInfo; Url = 'https://www.python.org/downloads/' }
    )
    $status = @()
    foreach ($e in $engines) {
        $info = $e.Info
        $found = [bool]($info -and $info.Found)
        $available = [bool]($found -and $info.Adequate)
        $version = ''
        $path    = ''
        if ($found) { $version = $info.Version }
        # 'Path' es lo que se escribe en NEVEN.<Lang>.home, y ese valor entra
        # en DiscoveryService::GetBestVersion como override de prioridad 1000
        # sin que LanguageService vuelva a comprobar la version. Una version
        # por debajo del minimo (Found pero no Adequate) no se escribe: si el
        # usuario habilita ese motor desde Studio, el override no debe saltarse
        # el chequeo de version que acaba de rechazarlo.
        $rejected = ''
        if ($available) { $path = $info.Path } elseif ($found) { $rejected = $info.Path }
        $status += [PSCustomObject]@{
            Name         = $e.Name
            Url          = $e.Url
            Available    = $available
            Version      = $version
            Path         = $path
            RejectedPath = $rejected
        }
    }
    return $status
}

function Show-EngineSummary {
    [OutputType([void])]
    param(
        [PSCustomObject]$RInfo,
        [PSCustomObject]$JuliaInfo,
        [PSCustomObject]$PythonInfo
    )
    $status  = Get-EngineStatus -RInfo $RInfo -JuliaInfo $JuliaInfo -PythonInfo $PythonInfo
    $enabled = @($status | Where-Object { $_.Available })
    $missing = @($status | Where-Object { -not $_.Available })

    Write-Host ''
    if ($enabled.Count -gt 0) {
        $names = ($enabled | ForEach-Object { "$($_.Name) $($_.Version)" }) -join ', '
        Write-Host "  Engines enabled: $names" -ForegroundColor Green
    } else {
        Write-Host '  Engines enabled: none' -ForegroundColor Yellow
    }
    foreach ($m in $missing) {
        Write-Host "  $($m.Name) not available - official download: $($m.Url)" -ForegroundColor Yellow
    }
    if ($missing.Count -gt 0) {
        Write-Host '  NEVEN does not install engines. Install them yourself and enable them from' -ForegroundColor Yellow
        Write-Host '  NEVEN Studio > Settings > Motores, or re-run this installer with -ConfigureOnly.' -ForegroundColor Yellow
    }
    Write-Host ''
}

function Test-Installation {
    [OutputType([PSCustomObject])]
    param(
        [Parameter(Mandatory)][string]$TargetDir,
        [Parameter(Mandatory)][string[]]$ExcelVersions,
        [PSCustomObject]$RInfo,
        [PSCustomObject]$JuliaInfo,
        [PSCustomObject]$PythonInfo
    )
    $results = @()

    # 1. NEVEN64.xll exists
    $xllOk = Test-Path (Join-Path $TargetDir 'NEVEN64.xll')
    $results += [PSCustomObject]@{ Check = 'NEVEN64.xll exists'; Passed = $xllOk }

    # 2. The three engine bridges exist (NEVEN always deploys them, with or
    #    without the engine installed)
    foreach ($bridge in @('ControlR.exe', 'ControlJulia.exe', 'ControlPython.exe')) {
        $bridgeOk = Test-Path (Join-Path $TargetDir $bridge)
        $results += [PSCustomObject]@{ Check = "$bridge exists"; Passed = $bridgeOk }
    }

    # 3. neven-config.json exists
    $cfgOk = Test-Path (Join-Path $TargetDir 'neven-config.json')
    $results += [PSCustomObject]@{ Check = 'neven-config.json exists'; Passed = $cfgOk }

    # 4. XLL registered in Excel registry
    $xllReg = $false
    foreach ($ver in $ExcelVersions) {
        $regPath = "HKCU:\Software\Microsoft\Office\$ver\Excel\Options"
        if (Test-Path $regPath) {
            $props = Get-ItemProperty -Path $regPath -ErrorAction SilentlyContinue
            $openKeys = $props.PSObject.Properties | Where-Object { $_.Name -match '^OPEN\d*$' -and $_.Value -match 'NEVEN' }
            if ($openKeys) { $xllReg = $true; break }
        }
    }
    $results += [PSCustomObject]@{ Check = 'XLL registered in Excel'; Passed = $xllReg }

    # 5. User functions directory exists
    $funcDir = Join-Path $TargetDir 'functions'
    $funcOk = Test-Path $funcDir
    $results += [PSCustomObject]@{ Check = 'User functions directory exists'; Passed = $funcOk }

    foreach ($r in $results) {
        if ($r.Passed) {
            Write-Log "Verification: $($r.Check) - PASS"
        } else {
            Write-Log "Verification: $($r.Check) - FAIL" -Level WARN
        }
    }

    # Engine status is informative, never a failure: the engines are optional
    # and the user installs them.
    foreach ($engine in (Get-EngineStatus -RInfo $RInfo -JuliaInfo $JuliaInfo -PythonInfo $PythonInfo)) {
        if ($engine.Available) {
            Write-Log "Engine: $($engine.Name) $($engine.Version) at $($engine.Path) - enabled"
        } else {
            Write-Log "Engine: $($engine.Name) not available - disabled, official download $($engine.Url)"
        }
    }

    $allPassed = @($results | Where-Object { -not $_.Passed }).Count -eq 0
    return [PSCustomObject]@{ AllPassed = $allPassed; Results = $results }
}

function Show-InstallationResult {
    param(
        [PSCustomObject]$VerificationResult,
        [string]$TargetDir,
        [string]$LogPath,
        [PSCustomObject]$RInfo,
        [PSCustomObject]$JuliaInfo,
        [PSCustomObject]$PythonInfo
    )
    Write-Host ''
    $passCount = @($VerificationResult.Results | Where-Object { $_.Passed }).Count
    $total     = $VerificationResult.Results.Count

    if ($VerificationResult.AllPassed) {
        Write-Host '  ============================================' -ForegroundColor Green
        Write-Host '   NEVEN installed successfully!' -ForegroundColor Green
        Write-Host '  ============================================' -ForegroundColor Green
        Write-Host ''
        Write-Host "  Install directory: $TargetDir" -ForegroundColor White
        Show-EngineSummary -RInfo $RInfo -JuliaInfo $JuliaInfo -PythonInfo $PythonInfo
        Write-Log "Verification: $passCount/$total checks passed"
    } else {
        Write-Host '  ============================================' -ForegroundColor Yellow
        Write-Host '   NEVEN installed with warnings' -ForegroundColor Yellow
        Write-Host '  ============================================' -ForegroundColor Yellow
        Write-Host ''
        $failed = $VerificationResult.Results | Where-Object { -not $_.Passed }
        foreach ($f in $failed) {
            Write-Host "   [FAIL] $($f.Check)" -ForegroundColor Red
        }
        Write-Host ''
        Write-Host "  See log for details: $LogPath" -ForegroundColor Yellow
        Write-Log "Verification: $passCount/$total checks passed" -Level WARN
    }
}

function New-Uninstaller {
    [OutputType([void])]
    param(
        [Parameter(Mandatory)][string]$TargetDir,
        [Parameter(Mandatory)][string[]]$ExcelVersions
    )
    $uninstallPath = Join-Path $TargetDir 'Uninstall-NEVEN.ps1'
    $excelVersionsStr = ($ExcelVersions | ForEach-Object { "'$_'" }) -join ','

    # Build uninstaller script as array of lines to avoid here-string nesting issues
    $lines = @()
    $lines += '<#'
    $lines += '.SYNOPSIS'
    $lines += '    NEVEN Uninstaller - Removes all NEVEN components from the system.'
    $lines += '.DESCRIPTION'
    $lines += '    Reverses all changes made by Install-NEVEN.ps1.'
    $lines += '#>'
    $lines += 'param([switch]$Silent)'
    $lines += ''
    $lines += '$ErrorActionPreference = ''Continue'''
    $lines += '$NEVENHome = $PSScriptRoot'
    $lines += '$ExcelVersions = @(' + $excelVersionsStr + ')'
    $lines += ''
    $lines += '# La instalacion esta endurecida (INV-INS-05): los ficheros que NEVEN ejecuta'
    $lines += '# solo los puede borrar un administrador. Sin elevacion el directorio se queda,'
    $lines += '# y eso se dice antes de prometer que se elimina.'
    $lines += '$IsElevated = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)'
    $lines += ''
    $lines += 'Write-Host '''''
    $lines += 'Write-Host ''  ============================================'' -ForegroundColor Cyan'
    $lines += 'Write-Host ''   NEVEN Uninstaller'' -ForegroundColor Cyan'
    $lines += 'Write-Host ''  ============================================'' -ForegroundColor Cyan'
    $lines += 'Write-Host '''''
    $lines += 'Write-Host "  This will remove NEVEN from: $NEVENHome" -ForegroundColor White'
    $lines += 'Write-Host '''''
    $lines += 'if (-not $IsElevated) {'
    $lines += '    Write-Host ''  [!!] Esta consola no esta elevada. Los ficheros que NEVEN ejecuta solo los'' -ForegroundColor Yellow'
    $lines += '    Write-Host "       puede borrar un administrador, asi que $NEVENHome puede quedarse." -ForegroundColor Yellow'
    $lines += '    Write-Host ''       Para retirarlo del todo, vuelva a ejecutar este desinstalador desde'' -ForegroundColor Yellow'
    $lines += '    Write-Host ''       PowerShell como administrador.'' -ForegroundColor Yellow'
    $lines += '    Write-Host '''''
    $lines += '}'
    $lines += ''
    $lines += '# Confirmation'
    $lines += 'if (-not $Silent) {'
    $lines += '    $confirm = Read-Host ''  Are you sure you want to uninstall NEVEN? (y/n)'''
    $lines += '    if ($confirm -ne ''y'') {'
    $lines += '        Write-Host ''  Uninstallation cancelled.'' -ForegroundColor Yellow'
    $lines += '        exit 0'
    $lines += '    }'
    $lines += '}'
    $lines += ''
    $lines += '# Check if Excel is running'
    $lines += '$excelProcs = Get-Process -Name ''EXCEL'' -ErrorAction SilentlyContinue'
    $lines += 'if ($excelProcs) {'
    $lines += '    Write-Host ''  Excel is currently running. Please close Excel before uninstalling.'' -ForegroundColor Red'
    $lines += '    if (-not $Silent) {'
    $lines += '        $wait = Read-Host ''  Press Enter after closing Excel, or type "skip" to continue anyway'''
    $lines += '        if ($wait -ne ''skip'') {'
    $lines += '            $excelProcs = Get-Process -Name ''EXCEL'' -ErrorAction SilentlyContinue'
    $lines += '            if ($excelProcs) {'
    $lines += '                Write-Host ''  Excel is still running. Some operations may fail.'' -ForegroundColor Yellow'
    $lines += '            }'
    $lines += '        }'
    $lines += '    }'
    $lines += '}'
    $lines += ''
    $lines += '$removed = @()'
    $lines += ''
    $lines += '# 1. Unregister COM'
    $lines += '$ribbonDll = Join-Path $NEVENHome ''NEVENRibbon.dll'''
    $lines += 'if (Test-Path $ribbonDll) {'
    $lines += '    try {'
    $lines += '        Start-Process -FilePath ''regsvr32'' -ArgumentList "/u /s `"$ribbonDll`"" -Wait -NoNewWindow -ErrorAction SilentlyContinue'
    $lines += '        $removed += ''COM registration (regsvr32 /u)'''
    $lines += '    } catch { Write-Host "  Warning: Failed to unregister COM: $_" -ForegroundColor Yellow }'
    $lines += '}'
    $lines += ''
    $lines += '# 2. Remove XLL registry entries'
    $lines += 'foreach ($ver in $ExcelVersions) {'
    $lines += '    $regPath = "HKCU:\Software\Microsoft\Office\$ver\Excel\Options"'
    $lines += '    if (Test-Path $regPath) {'
    $lines += '        $props = Get-ItemProperty -Path $regPath -ErrorAction SilentlyContinue'
    $lines += '        $openKeys = $props.PSObject.Properties | Where-Object { $_.Name -match ''^OPEN\d*$'' -and $_.Value -match ''NEVEN'' }'
    $lines += '        foreach ($key in $openKeys) {'
    $lines += '            Remove-ItemProperty -Path $regPath -Name $key.Name -ErrorAction SilentlyContinue'
    $lines += '            $removed += "XLL entry $($key.Name) (Excel $ver)"'
    $lines += '        }'
    $lines += '    }'
    $lines += '}'
    $lines += ''
    $lines += '# 3. Remove Ribbon registry key'
    $lines += '$ribbonKey = ''HKCU:\Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect'''
    $lines += 'if (Test-Path $ribbonKey) {'
    $lines += '    Remove-Item -Path $ribbonKey -Recurse -Force -ErrorAction SilentlyContinue'
    $lines += '    $removed += ''Ribbon registry key'''
    $lines += '}'
    $lines += ''
    $lines += '# 3b. Office task pane registration (NEVEN Studio): remove only what NEVEN created'
    $lines += '$repairTaskPane = Join-Path $NEVENHome ''Repair-NEVENTaskPane.ps1'''
    $lines += 'if (Test-Path $repairTaskPane) {'
    $lines += '    $tpBackup = Join-Path $env:TEMP ''NEVEN_backup_taskpane_uninstall'''
    $lines += '    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $repairTaskPane -Uninstall -Apply -Silent -InstallDir $NEVENHome -BackupRoot $tpBackup | Out-Null'
    $lines += '    if ($LASTEXITCODE -eq 0) { $removed += ''Task pane registration (WEF Developer)'' }'
    $lines += '    else { Write-Host "  Warning: task pane registration cleanup exited with $LASTEXITCODE" -ForegroundColor Yellow }'
    $lines += '}'
    $lines += ''
    $lines += '# 4. User scripts'
    $lines += '$userNevenDir = Join-Path ([Environment]::GetFolderPath(''MyDocuments'')) ''NEVEN'''
    $lines += 'if (Test-Path $userNevenDir) {'
    $lines += '    $deleteUser = ''n'''
    $lines += '    if (-not $Silent) {'
    $lines += '        Write-Host '''''
    $lines += '        Write-Host "  User scripts found at: $userNevenDir" -ForegroundColor White'
    $lines += '        $deleteUser = Read-Host ''  Delete user scripts and graphics? This cannot be undone. (y/n) [n]'''
    $lines += '    }'
    $lines += '    if ($deleteUser -eq ''y'') {'
    $lines += '        Remove-Item -Path $userNevenDir -Recurse -Force -ErrorAction SilentlyContinue'
    $lines += '        $removed += ''User scripts directory'''
    $lines += '    } else {'
    $lines += '        Write-Host "  Preserved user scripts at $userNevenDir" -ForegroundColor Green'
    $lines += '    }'
    $lines += '}'
    $lines += ''
    $lines += '# 5. Quarto junction'
    $lines += 'if (Test-Path ''C:\Quarto'') {'
    $lines += '    $item = Get-Item ''C:\Quarto'' -Force -ErrorAction SilentlyContinue'
    $lines += '    if ($item -and ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {'
    $lines += '        try {'
    $lines += '            cmd /c rmdir ''C:\Quarto'' 2>$null'
    $lines += '            $removed += ''Quarto junction (C:\Quarto)'''
    $lines += '        } catch {'
    $lines += '            Write-Host "  Warning: Could not remove Quarto junction: $_" -ForegroundColor Yellow'
    $lines += '        }'
    $lines += '    }'
    $lines += '}'
    $lines += ''
    $lines += '# 6. Desktop shortcuts (Excel and Studio)'
    $lines += '$shortcutPath = Join-Path ([Environment]::GetFolderPath(''Desktop'')) ''NEVEN.lnk'''
    $lines += 'if (Test-Path $shortcutPath) {'
    $lines += '    Remove-Item -Path $shortcutPath -Force -ErrorAction SilentlyContinue'
    $lines += '    $removed += ''Desktop shortcut (NEVEN)'''
    $lines += '}'
    $lines += '$studioShortcut = Join-Path ([Environment]::GetFolderPath(''Desktop'')) ''NEVEN Studio.lnk'''
    $lines += 'if (Test-Path $studioShortcut) {'
    $lines += '    Remove-Item -Path $studioShortcut -Force -ErrorAction SilentlyContinue'
    $lines += '    $removed += ''Desktop shortcut (NEVEN Studio)'''
    $lines += '}'
    $lines += ''
    $lines += '# 6b. NEVEN Studio localhost certificate: only the one NEVEN created'
    $lines += '$nevenCerts = @(Get-ChildItem -Path ''Cert:\CurrentUser\Root'', ''Cert:\CurrentUser\My'' -ErrorAction SilentlyContinue |'
    $lines += '                Where-Object { $_.FriendlyName -eq ''NEVEN Studio localhost'' -or ($_.Subject -eq ''CN=localhost'' -and $_.FriendlyName -like ''*NEVEN*'') })'
    $lines += 'foreach ($cert in $nevenCerts) { Remove-Item -Path $cert.PSPath -Force -ErrorAction SilentlyContinue }'
    $lines += 'if ($nevenCerts.Count -gt 0) { $removed += "NEVEN Studio localhost certificate ($($nevenCerts.Count) copies)" }'
    $lines += ''
    $lines += '# 7. Remove only what NEVEN installed, guided by install-manifest.json.'
    $lines += '# The uninstall does not delete what the user created: functions\, graphics\, notebooks\,'
    $lines += '# Audiobook-Outputs\, prompts\custom\ and neven-config.json are preserved, and the'
    $lines += '# install directory itself is removed only if it ends up empty.'
    $lines += '$manifestPath = Join-Path $NEVENHome ''install-manifest.json'''
    $lines += '$preservedFiles = @(''neven-config.json'')'
    $lines += '$preservedDirs = @(''functions'', ''graphics'', ''notebooks'', ''Audiobook-Outputs'', ''prompts\custom'')'
    $lines += '$manifestMissing = $false'
    $lines += 'if (-not (Test-Path -LiteralPath $manifestPath)) {'
    $lines += '    $manifestMissing = $true'
    $lines += '    Write-Host ''  [!!] install-manifest.json no esta en la instalacion: no se retira ningun fichero'' -ForegroundColor Yellow'
    $lines += '    Write-Host ''       y functions\ se conserva entera. Retire a mano lo que no quiera conservar.'' -ForegroundColor Yellow'
    $lines += '} else {'
    $lines += '    $manifest = $null'
    $lines += '    try { $manifest = [System.IO.File]::ReadAllText($manifestPath) | ConvertFrom-Json } catch { }'
    $lines += '    if (-not $manifest) {'
    $lines += '        $manifestMissing = $true'
    $lines += '    } else {'
    $lines += '        $deletedCount = 0'
    $lines += '        foreach ($entry in @($manifest.files)) {'
    $lines += '            $rel = $entry.path'
    $lines += '            if (-not $rel) { continue }'
    $lines += '            if ($preservedFiles -contains $rel) { continue }'
    $lines += '            $full = Join-Path $NEVENHome $rel'
    $lines += '            if (-not (Test-Path -LiteralPath $full)) { continue }'
    $lines += '            Remove-Item -LiteralPath $full -Force -ErrorAction SilentlyContinue'
    $lines += '            if (-not (Test-Path -LiteralPath $full)) { $deletedCount++ }'
    $lines += '        }'
    $lines += '        $dirs = @(Get-ChildItem -LiteralPath $NEVENHome -Recurse -Directory -Force -ErrorAction SilentlyContinue | Sort-Object { $_.FullName.Length } -Descending)'
    $lines += '        foreach ($dir in $dirs) {'
    $lines += '            $relDir = $dir.FullName.Substring($NEVENHome.Length).TrimStart(''\'')'
    $lines += '            $isUserDir = $false'
    $lines += '            foreach ($keep in $preservedDirs) {'
    $lines += '                if ($relDir -eq $keep -or $relDir -like "$keep\*") { $isUserDir = $true }'
    $lines += '            }'
    $lines += '            if ($isUserDir) { continue }'
    $lines += '            if (@(Get-ChildItem -LiteralPath $dir.FullName -Force -ErrorAction SilentlyContinue).Count -eq 0) {'
    $lines += '                Remove-Item -LiteralPath $dir.FullName -Force -ErrorAction SilentlyContinue'
    $lines += '            }'
    $lines += '        }'
    $lines += '        $removed += "$deletedCount files listed in install-manifest.json"'
    $lines += '    }'
    $lines += '}'
    $lines += '$installDirRemoved = $false'
    $lines += 'if ((Test-Path -LiteralPath $NEVENHome) -and (@(Get-ChildItem -LiteralPath $NEVENHome -Force -ErrorAction SilentlyContinue).Count -eq 0)) {'
    $lines += '    Remove-Item -LiteralPath $NEVENHome -Force -ErrorAction SilentlyContinue'
    $lines += '    $installDirRemoved = -not (Test-Path -LiteralPath $NEVENHome)'
    $lines += '}'
    $lines += ''
    $lines += '# Summary'
    $lines += 'Write-Host '''''
    $lines += 'Write-Host ''  ============================================'' -ForegroundColor Green'
    $lines += 'Write-Host ''   NEVEN Uninstallation Summary'' -ForegroundColor Green'
    $lines += 'Write-Host ''  ============================================'' -ForegroundColor Green'
    $lines += 'foreach ($item in $removed) {'
    $lines += '    Write-Host "   [OK] Removed: $item" -ForegroundColor Green'
    $lines += '}'
    $lines += 'if ($installDirRemoved) {'
    $lines += '    Write-Host "   [OK] $NEVENHome quedo vacia y se elimino" -ForegroundColor Green'
    $lines += '} elseif ($manifestMissing) {'
    $lines += '    Write-Host "   [!!] No se retiro ningun fichero de $NEVENHome (falta install-manifest.json)" -ForegroundColor Yellow'
    $lines += '} else {'
    $lines += '    Write-Host "   [OK] Se conserva $NEVENHome con lo que usted creo: functions, graphics," -ForegroundColor Green'
    $lines += '    Write-Host ''        notebooks, Audiobook-Outputs, prompts\custom y neven-config.json'' -ForegroundColor Green'
    $lines += '}'
    $lines += 'if (-not $IsElevated) {'
    $lines += '    Write-Host ''   [!!] Sin elevacion, los ficheros endurecidos pueden seguir ahi: compruebelo y,'' -ForegroundColor Yellow'
    $lines += '    Write-Host ''        si es asi, ejecute este desinstalador como administrador.'' -ForegroundColor Yellow'
    $lines += '}'
    $lines += 'Write-Host '''''
    $lines += 'Write-Host ''  NEVEN has been uninstalled.'' -ForegroundColor White'
    $lines += 'Write-Host '''''
    $lines += ''
    $lines += 'exit 0'

    try {
        Set-Content -Path $uninstallPath -Value ($lines -join "`r`n") -Encoding UTF8
        Write-Log "Uninstaller generated: $uninstallPath"
    } catch {
        Write-Log "Failed to generate uninstaller: $_" -Level ERROR
        $script:HasWarnings = $true
    }
}

# ============================================================
#  Config Patching
# ============================================================

function Set-ConfigValue {
    [OutputType([void])]
    param(
        [Parameter(Mandatory)][PSCustomObject]$Node,
        [Parameter(Mandatory)][string]$Name,
        $Value
    )
    # A config written by an older version may not carry the key yet, and
    # PSCustomObject refuses assignment to a property that does not exist.
    if ($Node.PSObject.Properties[$Name]) {
        $Node.$Name = $Value
    } else {
        $Node | Add-Member -MemberType NoteProperty -Name $Name -Value $Value
    }
}

function Update-NEVENConfig {
    param(
        [Parameter(Mandatory)][string]$ConfigPath,
        [Parameter(Mandatory)][string]$InstallDir,
        [PSCustomObject]$RInfo,
        [PSCustomObject]$JuliaInfo,
        [PSCustomObject]$PythonInfo,
        [PSCustomObject]$LMStudioInfo,
        [bool]$IsUpdate = $false
    )
    if (-not (Test-Path $ConfigPath)) {
        Write-Log "Config file not found for patching: $ConfigPath" -Level WARN
        return
    }
    try {
        $config = Get-Content -Path $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json

        # Patch install directory paths
        $config.NEVEN.functionsDirectory = Join-Path $InstallDir 'functions'
        $config.NEVEN.graphicsDirectory  = Join-Path $InstallDir 'graphics'
        $config.NEVEN.logFile            = Join-Path $InstallDir 'neven.log'
        if ($config.AI) {
            $config.AI.promptsDirectory  = Join-Path $InstallDir 'prompts'
        }

        # Patch the engine decision: 'home' for what was detected and 'enabled'
        # for whether it is usable. Writing only 'home' leaves the detection
        # without effect, because the engine is read from 'enabled'.
        # In update mode a previous enabled:false set by the user wins over the
        # detection (the original config is kept in neven-config.json.bak).
        foreach ($engine in (Get-EngineStatus -RInfo $RInfo -JuliaInfo $JuliaInfo -PythonInfo $PythonInfo)) {
            $node = $config.NEVEN.($engine.Name)
            if (-not $node) {
                Write-Log "Config: section NEVEN.$($engine.Name) missing - skipped" -Level WARN
                continue
            }
            if ($engine.Path) {
                Set-ConfigValue -Node $node -Name 'home' -Value $engine.Path
            } elseif ($node.home) {
                # Un 'home' escrito a mano es la unica via para apuntar a un
                # motor que la deteccion no inspecciona, asi que se conserva
                # mientras el directorio exista. Solo se vacia cuando ya no
                # existe: ahi deja de describir una instalacion y lo unico
                # que hace es tapar la deteccion automatica con un override
                # de prioridad 1000 en DiscoveryService.
                $homeValue = [string]$node.home
                $rejected  = [string]$engine.RejectedPath
                if ($rejected -and ($homeValue.TrimEnd('\') -ieq $rejected.TrimEnd('\'))) {
                    # Es la instalacion que la deteccion acaba de rechazar por
                    # version: dejarla en 'home' la colaria como override.
                    Set-ConfigValue -Node $node -Name 'home' -Value ''
                    Write-Log "Config: $($engine.Name) home cleared ('$homeValue' is version $($engine.Version), below the minimum)"
                } elseif (Test-Path -LiteralPath $homeValue -PathType Container) {
                    Write-Log "Config: $($engine.Name) home kept ('$homeValue' exists but was not detected by this installer)"
                } else {
                    Set-ConfigValue -Node $node -Name 'home' -Value ''
                    Write-Log "Config: $($engine.Name) home cleared (directory '$homeValue' no longer exists)"
                }
            }
            if ($IsUpdate -and ($node.enabled -eq $false)) {
                Write-Log "Config: $($engine.Name) keeps enabled = false (user decision preserved on update)"
            } else {
                Set-ConfigValue -Node $node -Name 'enabled' -Value $engine.Available
            }
            Write-Log "Config: $($engine.Name) enabled = $($node.enabled), home = '$($node.home)'"
        }

        # preferences.auto_start_engines gana sobre 'enabled' al arrancar
        # NEVEN Studio (start_studio.resolve_languages), asi que el instalador
        # la reescribe desde el 'enabled' ya persistido. Sin esto, una lista
        # guardada antes en Studio congelaba la eleccion frente a la deteccion
        # y un motor recien habilitado no arrancaba en Studio.
        $autoStart = @()
        foreach ($pair in @(@{ Name = 'R'; Id = 'r' }, @{ Name = 'Julia'; Id = 'julia' }, @{ Name = 'Python'; Id = 'python' })) {
            $node = $config.NEVEN.($pair.Name)
            if ($node -and ($node.enabled -ne $false)) { $autoStart += $pair.Id }
        }
        if (-not $config.PSObject.Properties['preferences']) {
            $config | Add-Member -MemberType NoteProperty -Name 'preferences' -Value ([PSCustomObject]@{})
        }
        Set-ConfigValue -Node $config.preferences -Name 'auto_start_engines' -Value $autoStart
        Write-Log "Config: preferences.auto_start_engines = [$($autoStart -join ', ')]"

        # Patch AI / LM Studio configuration
        if ($config.AI) {
            if ($LMStudioInfo -and $LMStudioInfo.Found) {
                $config.AI.enabled = $true
                $config.AI.provider = 'lmstudio'
                $config.AI.endpoint = 'http://localhost:1234/v1/chat/completions'
                Write-Log "Config: AI enabled (LM Studio detected at $($LMStudioInfo.Path))"
            } else {
                # Keep AI section but mark status — user can install later
                $config.AI.enabled = $true
                Write-Log 'Config: AI section preserved (LM Studio not detected, user can install later)'
            }
        }

        # Write back as properly formatted JSON (UTF8 without BOM for C++ json11 parser)
        $jsonStr = $config | ConvertTo-Json -Depth 10
        [System.IO.File]::WriteAllText($ConfigPath, $jsonStr, (New-Object System.Text.UTF8Encoding $false))
        Write-Log 'Patched neven-config.json with install dir and runtime paths'
        Write-Host '   [OK] Configuration patched with detected paths' -ForegroundColor Green
    } catch {
        Write-Log "Failed to patch neven-config.json: $_" -Level WARN
        $script:HasWarnings = $true
    }
}

function Restore-UserConfigFromBackup {
    <#
      Recupera de neven-config.json.bak lo que es del usuario y la plantilla no puede conocer.
      El .exe de NSIS renombra la configuracion existente a .bak antes de escribir la de la
      plantilla, de modo que sin esto una reinstalacion deja los perfiles de IA, las conexiones a
      bases de datos, los prompts del usuario y su decision sobre cada motor solo dentro del
      respaldo. Lo que NO vuelve del respaldo son las rutas (functionsDirectory, promptsDirectory
      y el 'home' de cada motor): esas las reescribe Update-NEVENConfig con lo que detecta esta
      instalacion, que es justo lo que una reinstalacion tiene que actualizar.
      Devuelve $true si recupero algo, para que quien llame sepa que esta parcheando la
      configuracion de una instalacion anterior y no una recien salida de la plantilla.
    #>
    [OutputType([bool])]
    param(
        [Parameter(Mandatory)][string]$ConfigPath,
        [Parameter(Mandatory)][string]$BackupPath
    )
    if (-not (Test-Path -LiteralPath $BackupPath)) { return $false }
    if (-not (Test-Path -LiteralPath $ConfigPath)) { return $false }
    $backup = $null
    $config = $null
    try {
        $backup = Get-Content -Path $BackupPath -Raw -Encoding UTF8 | ConvertFrom-Json
        $config = Get-Content -Path $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
    } catch {
        Write-Log "Could not read neven-config.json.bak; user settings not recovered: $_" -Level WARN
        $script:HasWarnings = $true
        return $false
    }
    if (-not $backup -or -not $config) { return $false }

    $recovered = @()
    foreach ($key in @('active_ai_profile', 'active_db_connection', 'ai_profiles', 'db_connections')) {
        if (-not $backup.PSObject.Properties[$key]) { continue }
        Set-ConfigValue -Node $config -Name $key -Value $backup.$key
        $recovered += $key
    }
    # Los prompts del usuario siguen en disco (la desinstalacion y la reinstalacion conservan
    # prompts\custom), asi que la lista que los nombra tiene que volver con ellos.
    if ($backup.prompts -and $config.prompts) {
        foreach ($key in @('active_system', 'custom_prompts')) {
            if (-not $backup.prompts.PSObject.Properties[$key]) { continue }
            Set-ConfigValue -Node $config.prompts -Name $key -Value $backup.prompts.$key
            $recovered += "prompts.$key"
        }
    }
    # La decision de habilitar o no cada motor vuelve al fichero para que Update-NEVENConfig
    # -IsUpdate $true la respete. Sin esto, un motor que el usuario desactivo a proposito
    # reaparece activado y la eleccion se propaga a preferences.auto_start_engines.
    foreach ($name in @('R', 'Julia', 'Python')) {
        $srcNode = $backup.NEVEN.$name
        $dstNode = $config.NEVEN.$name
        if (-not $srcNode -or -not $dstNode) { continue }
        if (-not $srcNode.PSObject.Properties['enabled']) { continue }
        Set-ConfigValue -Node $dstNode -Name 'enabled' -Value $srcNode.enabled
        $recovered += "NEVEN.$name.enabled"
    }
    if ($recovered.Count -eq 0) { return $false }

    try {
        $jsonStr = $config | ConvertTo-Json -Depth 10
        [System.IO.File]::WriteAllText($ConfigPath, $jsonStr, (New-Object System.Text.UTF8Encoding $false))
    } catch {
        Write-Log "Could not write the recovered configuration: $_" -Level WARN
        $script:HasWarnings = $true
        return $false
    }
    Write-Log "Config: recovered from neven-config.json.bak -> $($recovered -join ', ')"
    Write-Host '   [OK] Previous configuration recovered (AI profiles, database connections, engine choices)' -ForegroundColor Green
    return $true
}

# ============================================================
#  Install Directory Permissions
# ============================================================

function Get-InstallPermissionsScript {
    <#
      Devuelve la ruta de Set-InstallPermissions.ps1 junto al instalador, o cadena
      vacia si no esta. No se calla su ausencia: sin ese script el directorio queda
      con la DACL heredada de C:\ y el usuario tiene que saberlo.
    #>
    [OutputType([string])]
    param()
    $path = Join-Path $PSScriptRoot 'Set-InstallPermissions.ps1'
    if (Test-Path $path) { return $path }
    return ''
}

function Invoke-InstallPermissions {
    <#
      Corre Set-InstallPermissions.ps1 como proceso hijo y devuelve su codigo de
      salida y su salida completa: 0 sin hallazgos, 1 con hallazgos de ACL, 2 si
      alguna operacion de permisos fallo.
    #>
    [OutputType([hashtable])]
    param(
        [Parameter(Mandatory)][string]$ScriptPath,
        [Parameter(Mandatory)][string]$TargetDir,
        [switch]$Probe
    )
    $psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $arguments = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $ScriptPath,
                   '-InstallDir', $TargetDir)
    if ($Probe) { $arguments += '-Probe' }
    $output = ''
    $code = 0
    try {
        $output = (& $psExe @arguments 2>&1 |
                   ForEach-Object { if ($_ -is [System.Management.Automation.ErrorRecord]) { $_.ToString() } else { $_ } } |
                   Out-String)
        $code = $LASTEXITCODE
    } catch {
        $output = $_.Exception.Message
        $code = -1
    }
    return @{ ExitCode = $code; Output = $output }
}

function Write-PermissionsOutput {
    <#
      Imprime y registra en install.log lo que dijo el script de permisos: el motivo
      medido y la exposicion residual quedan en el log, que es lo que hace el
      endurecimiento verificable despues de instalar.
    #>
    [OutputType([void])]
    param([Parameter(Mandatory)][string]$Output)
    foreach ($line in ($Output -split "`r?`n")) {
        if ($line.Trim().Length -eq 0) { continue }
        Write-Host $line -ForegroundColor Gray
        Write-Log "permissions: $($line.Trim())"
    }
}

function Confirm-PermissionRisk {
    <#
      Pregunta si continuar sin el endurecimiento. Devuelve $true solo con una
      aceptacion explicita, que queda registrada en install.log con su motivo y su
      codigo. En modo -Silent no hay a quien preguntar, asi que no se continua.
    #>
    [OutputType([bool])]
    param(
        [Parameter(Mandatory)][int]$ExitCode,
        [Parameter(Mandatory)][string]$Stage,
        [Parameter(Mandatory)][string]$Consequence
    )
    Write-Host ''
    Write-Host "  Los permisos del directorio no se pudieron endurecer (codigo $ExitCode)." -ForegroundColor Yellow
    Write-Host '  Sin ese endurecimiento, cualquier usuario autenticado de esta maquina puede' -ForegroundColor Yellow
    Write-Host '  sustituir un fichero que NEVEN ejecuta (startup\*.py, functions\*.R,' -ForegroundColor Yellow
    Write-Host '  TaskPane\*, los ejecutables de los motores) y esperar a que NEVEN lo ejecute.' -ForegroundColor Yellow
    Write-Host '  Causas habituales: la consola no esta elevada, o el destino esta en un sistema' -ForegroundColor Yellow
    Write-Host '  de ficheros que no guarda permisos (FAT32, exFAT, una unidad de red).' -ForegroundColor Yellow
    Write-Host "  $Consequence" -ForegroundColor Yellow
    if ($Silent) {
        Write-Host '  Modo -Silent: no hay forma de pedirle que acepte el riesgo, asi que se aborta.' -ForegroundColor Red
        Write-Log "Hardening failed with code $ExitCode ($Stage) in silent mode: aborting, no explicit risk acceptance is possible" -Level ERROR
        return $false
    }
    $answer = Read-Host '  Desea continuar sin el endurecimiento, aceptando ese riesgo? (s/N)'
    if ($answer -match '^[SsYy]') {
        Write-Log "User explicitly accepted the residual risk at $Stage (hardening exit code $ExitCode)" -Level WARN
        $script:HasWarnings = $true
        return $true
    }
    Write-Log "User declined to continue without the hardening at $Stage (exit code $ExitCode)" -Level ERROR
    return $false
}

# ============================================================
#  Main Execution Flow
# ============================================================

Write-Host ''
Write-Host '  ============================================' -ForegroundColor Cyan
Write-Host '   NEVEN Installer v3.0.0' -ForegroundColor Cyan
Write-Host '   R, Julia & Python to Excel' -ForegroundColor Cyan
Write-Host '  ============================================' -ForegroundColor Cyan
Write-Host ''

# --- Phase 1: Pre-flight Checks ---
Write-Host '  Phase 1: Pre-flight checks...' -ForegroundColor White

if (-not (Test-WindowsVersion)) {
    Write-Host '  ERROR: This installer requires Windows 10 or later (64-bit).' -ForegroundColor Red
    Exit-Installer 1
}
if (-not (Test-PowerShellVersion)) {
    Write-Host '  ERROR: This installer requires PowerShell 5.1 or later.' -ForegroundColor Red
    Exit-Installer 1
}

$excelBitness = Test-ExcelBitness
if ($excelBitness.Bitness -eq 'x86') {
    Write-Log "Office is 32-bit ($($excelBitness.Source)) - NEVEN64.xll would be registered and never load" -Level ERROR
    Write-Host ''
    Write-Host '  ERROR: Microsoft Office es de 32 bits en este equipo.' -ForegroundColor Red
    Write-Host "  Detectado por: $($excelBitness.Source)" -ForegroundColor Red
    Write-Host '  NEVEN64.xll es un complemento de 64 bits: Excel lo registraria y nunca lo' -ForegroundColor Red
    Write-Host '  cargaria, sin decirle por que. Por eso la instalacion se detiene aqui en vez' -ForegroundColor Red
    Write-Host '  de dejarle un complemento que no funciona.' -ForegroundColor Red
    Write-Host '  Para usar NEVEN, reinstale Microsoft Office en su version de 64 bits.' -ForegroundColor Red
    Write-Host ''
    Exit-Installer 1
}
if ($excelBitness.Bitness -eq 'x64') {
    Write-Log "Office 64-bit ($($excelBitness.Source)) - OK"
    Write-Host "   [OK] Office de 64 bits ($($excelBitness.Source))" -ForegroundColor Green
} else {
    Write-Log 'Office bitness could not be determined - continuing' -Level WARN
    Write-Host '   [!!] No se pudo determinar si Office es de 32 o de 64 bits; la instalacion continua.' -ForegroundColor Yellow
}

Test-WebView2Runtime | Out-Null

# --- Preflight-only mode: solo la fase 1, para que el .exe pueda detenerse antes de
#     copiar el primer fichero. Un Excel de 32 bits ya salio arriba con codigo 1. ---
if ($PreflightOnly) {
    Write-Host '  Mode: -PreflightOnly (solo las comprobaciones de entorno)' -ForegroundColor White
    Write-Log 'PreflightOnly: environment checks done, nothing deployed or registered'
    Exit-Installer 0
}

# --- Configure-only mode: re-detect engines and patch the config, nothing else ---
if ($ConfigureOnly) {
    Write-Host '  Mode: -ConfigureOnly (engine detection and config patching only)' -ForegroundColor White
    $cfgOnlyPath = Join-Path $InstallDir 'neven-config.json'
    if (-not (Test-Path $cfgOnlyPath)) {
        Write-Host "  ERROR: config file not found: $cfgOnlyPath" -ForegroundColor Red
        Write-Host '  Install NEVEN first; -ConfigureOnly only reconfigures an existing installation.' -ForegroundColor Red
        Exit-Installer 1
    }
    # Append to the existing install log instead of starting a new one
    $cfgOnlyLog = Join-Path $InstallDir 'install.log'
    if (Test-Path $cfgOnlyLog) { $script:LogFile = $cfgOnlyLog }
    Write-Log 'ConfigureOnly: re-detecting engines'

    $rInfo        = Find-R
    $juliaInfo    = Find-Julia
    $pythonInfo   = Find-Python
    $lmStudioInfo = Find-LMStudio
    $excelVers    = Find-ExcelVersions
    $existingInst = Find-ExistingInstall -TargetPath $InstallDir

    Show-PreflightSummary -RInfoRef ([ref]$rInfo) -JuliaInfoRef ([ref]$juliaInfo) -PythonInfoRef ([ref]$pythonInfo) `
                          -ExcelVersions $excelVers -ExistingInstall $existingInst

    # The user asked for a reconfiguration, so the detection wins: this is not
    # an update of an existing install and no previous enabled:false is kept.
    Update-NEVENConfig -ConfigPath $cfgOnlyPath -InstallDir $InstallDir -RInfo $rInfo -JuliaInfo $juliaInfo `
                       -PythonInfo $pythonInfo -LMStudioInfo $lmStudioInfo -IsUpdate $false

    Show-EngineSummary -RInfo $rInfo -JuliaInfo $juliaInfo -PythonInfo $pythonInfo
    Write-Log 'ConfigureOnly: configuration updated, nothing deployed or registered'
    Write-Host '  Restart Excel for the new engine configuration to take effect.' -ForegroundColor Cyan
    Exit-Installer 0
}

# --- Register-only mode: los ficheros ya estan desplegados (los copio el .exe de NSIS) ---
# DELIMITACION DEL MODO. El .exe no reimplementa la logica del instalador: delega aqui. Este
# modo hace exactamente lo que al .exe le faltaba y este script ya sabe hacer: deteccion de
# motores y parcheo de neven-config.json, limpieza de DisabledItems de Excel, el valor OPEN<n>
# del XLL, el certificado de localhost de NEVEN Studio, los cuatro avisos de paquetes y la
# verificacion final, todo al install.log de -InstallDir.
# NO despliega ficheros, NO registra el COM del Ribbon, NO escribe la ubicacion de confianza de
# Excel, NO registra el manifiesto de NEVEN Studio y NO toca los permisos del directorio: esas
# cinco cosas las hacen las secciones propias de NEVEN-Setup.nsi y duplicarlas solo anadiria
# riesgo de dejarlas a medias dos veces.
if ($RegisterOnly) {
    Write-Host '  Mode: -RegisterOnly (engine detection, config patching and registration)' -ForegroundColor White
    $regCfgPath = Join-Path $InstallDir 'neven-config.json'
    if (-not (Test-Path $regCfgPath)) {
        Write-Host "  ERROR: config file not found: $regCfgPath" -ForegroundColor Red
        Write-Host '  -RegisterOnly assumes the files are already deployed in -InstallDir.' -ForegroundColor Red
        Exit-Installer 1
    }
    $regLogPath = Join-Path $InstallDir 'install.log'
    if (Test-Path $regLogPath) {
        $script:LogFile = $regLogPath
    } else {
        Initialize-LogFile -Path $regLogPath
    }
    Write-Log 'RegisterOnly: files already deployed by the .exe; detecting engines and registering'
    # Bajo que cuenta se registra. El .exe corre elevado (RequestExecutionLevel admin), asi que este
    # proceso puede pertenecer a una cuenta de administrador distinta de la del usuario interactivo,
    # y tanto el valor OPEN<n> de Excel (HKCU) como el certificado de localhost (Cert:\CurrentUser)
    # son por usuario: si las cuentas no coinciden, Excel no carga el complemento y el navegador no
    # reconoce el HTTPS de Studio. Dejarlo en el install.log es lo que permite diagnosticarlo sin
    # volver a instalar; quien vea aqui una cuenta que no es la suya rehace el registro con
    #   <InstallDir>\Install-NEVEN.ps1 -RegisterOnly
    # desde su propia sesion y sin elevar.
    Write-Log "RegisterOnly: HKCU and Cert:\CurrentUser are written for account $([Security.Principal.WindowsIdentity]::GetCurrent().Name)"

    $rInfo        = Find-R
    $juliaInfo    = Find-Julia
    $pythonInfo   = Find-Python
    $lmStudioInfo = Find-LMStudio
    $excelVers    = Find-ExcelVersions
    $existingInst = Find-ExistingInstall -TargetPath $InstallDir

    Show-PreflightSummary -RInfoRef ([ref]$rInfo) -JuliaInfoRef ([ref]$juliaInfo) -PythonInfoRef ([ref]$pythonInfo) `
                          -ExcelVersions $excelVers -ExistingInstall $existingInst

    # El .exe acaba de escribir el neven-config.json de la plantilla y dejo el anterior en .bak.
    # Primero vuelve lo que es del usuario (perfiles de IA, conexiones, prompts y su decision sobre
    # cada motor) y despues manda la deteccion sobre las rutas. -IsUpdate va ligado a que haya
    # respaldo: en una reinstalacion, un 'enabled: false' puesto por el usuario gana sobre la
    # deteccion; en una instalacion nueva no hay nada que conservar y la deteccion manda entera.
    $regBakPath   = "$regCfgPath.bak"
    $regRecovered = Restore-UserConfigFromBackup -ConfigPath $regCfgPath -BackupPath $regBakPath
    Update-NEVENConfig -ConfigPath $regCfgPath -InstallDir $InstallDir -RInfo $rInfo -JuliaInfo $juliaInfo `
                       -PythonInfo $pythonInfo -LMStudioInfo $lmStudioInfo -IsUpdate $regRecovered
    if ($regRecovered) {
        Write-Log "RegisterOnly: previous configuration recovered from $regBakPath"
        Write-Host "   [i] Su configuracion anterior se recupero de neven-config.json.bak" -ForegroundColor Cyan
    }
    Show-EngineSummary -RInfo $rInfo -JuliaInfo $juliaInfo -PythonInfo $pythonInfo

    # Excel bloquea un complemento que fallo al cargar: sin limpiar DisabledItems, el XLL
    # recien registrado no se vuelve a intentar.
    foreach ($ver in @('15.0','16.0')) {
        $regResiliencyKey = "HKCU:\Software\Microsoft\Office\$ver\Excel\Resiliency\DisabledItems"
        if (Test-Path $regResiliencyKey) {
            Remove-Item $regResiliencyKey -Force -ErrorAction SilentlyContinue
            Write-Log "Cleared Excel DisabledItems for version $ver"
            Write-Host '   [OK] Cleared previously disabled add-ins' -ForegroundColor Green
        }
    }

    # El valor OPEN<n> = /R "<xll>" es lo que hace que Excel cargue NEVEN. Es justo lo que el
    # .exe no escribia: el complemento quedaba copiado y Excel nunca lo abria.
    $regXllPath = Join-Path $InstallDir 'NEVEN64.xll'
    $regOk = $false
    if (-not (Test-Path $regXllPath)) {
        Write-Log "NEVEN64.xll not found in $InstallDir - XLL registration skipped" -Level WARN
        $script:HasWarnings = $true
    } elseif ($excelVers.Count -eq 0) {
        Write-Log 'No Excel versions detected - skipping XLL registration' -Level WARN
        $script:HasWarnings = $true
    } else {
        $regOk = (@(Register-XLL -XllPath $regXllPath -ExcelVersions $excelVers) | Select-Object -Last 1) -eq $true
    }

    # Certificado de localhost de NEVEN Studio (HTTPS del TaskPane), el otro hueco del .exe.
    Install-TaskPaneCert -TargetDir $InstallDir

    # NEVEN no instala paquetes de R, Julia ni Python: solo informa.
    if ($rInfo.Found) {
        Write-RPackagesNotice
    } else {
        Write-Log 'R not available - no R package notice'
    }
    if ($juliaInfo.Found -and $juliaInfo.Adequate) {
        Write-JuliaPackagesNotice
    } else {
        Write-Log 'Julia not available - no Julia package notice'
    }
    if ($pythonInfo.Found -and $pythonInfo.Adequate) {
        $regPythonExe = Join-Path $pythonInfo.Path 'python.exe'
        if (-not (Test-Path $regPythonExe)) {
            $regPythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
        }
        if ($regPythonExe -and (Test-Path $regPythonExe)) {
            Write-PythonPackagesNotice -PythonExePath $regPythonExe
            Write-AudiobookNotice -PythonExePath $regPythonExe
        }
    } else {
        Write-Log 'Python not available - no Python package notice'
        Write-Log 'Python not available - no Audiobook notice'
    }

    $regVerification = Test-Installation -TargetDir $InstallDir -ExcelVersions $excelVers `
                                         -RInfo $rInfo -JuliaInfo $juliaInfo -PythonInfo $pythonInfo
    Show-InstallationResult -VerificationResult $regVerification -TargetDir $InstallDir -LogPath $regLogPath `
                            -RInfo $rInfo -JuliaInfo $juliaInfo -PythonInfo $pythonInfo

    Close-LogFile
    Write-Host "  Log file: $regLogPath" -ForegroundColor Gray
    # El codigo de salida es lo unico que mira el .exe (NEVEN-Setup.nsi): 2 = el valor OPEN de Excel no se
    # escribio, 3 = la verificacion final fallo. Con 0 el .exe anuncia la instalacion como correcta.
    if (-not $regOk) {
        Write-Log 'RegisterOnly: XLL registration did not complete' -Level ERROR
        Write-Host '  ERROR: el registro de NEVEN en Excel no se completo.' -ForegroundColor Red
        Exit-Installer 2
    }
    if (-not $regVerification.AllPassed) {
        Write-Log 'RegisterOnly: final verification failed' -Level ERROR
        Exit-Installer 3
    }
    Write-Host '  Reinicie Excel para que NEVEN se cargue.' -ForegroundColor Cyan
    Exit-Installer 0
}

# Validate Dist directory
if (-not (Test-Path $DistDir)) {
    Write-Host "  ERROR: Distribution directory not found: $DistDir" -ForegroundColor Red
    Write-Host '  Ensure the Dist/ folder is present alongside this script.' -ForegroundColor Red
    Write-Host "  (Searched at: $DistDir)" -ForegroundColor DarkGray
    Exit-Installer 1
}
$distXll = Join-Path $DistDir 'NEVEN64.xll'
if (-not (Test-Path $distXll)) {
    Write-Host "  ERROR: NEVEN64.xll not found in $DistDir" -ForegroundColor Red
    Exit-Installer 1
}

$rInfo        = Find-R
$juliaInfo    = Find-Julia
$pythonInfo   = Find-Python
$lmStudioInfo = Find-LMStudio
$excelVers    = Find-ExcelVersions
$existingInst = Find-ExistingInstall -TargetPath $InstallDir

Show-PreflightSummary -RInfoRef ([ref]$rInfo) -JuliaInfoRef ([ref]$juliaInfo) -PythonInfoRef ([ref]$pythonInfo) `
                      -ExcelVersions $excelVers -ExistingInstall $existingInst

# LM Studio (AI Assistant)
Show-LMStudioSetup -LMStudioInfo $lmStudioInfo -Silent:$Silent

# --- Phase 2: User Choices ---
Write-Host '  Phase 2: Configuration...' -ForegroundColor White
$choices = Get-UserChoices -RInfo $rInfo -JuliaInfo $juliaInfo -PythonInfo $pythonInfo -ExistingInstall $existingInst

# Initialize log file now that install dir is confirmed
$logPath = Join-Path $choices.InstallDir 'install.log'
if (-not (Test-Path $choices.InstallDir)) {
    New-Item -Path $choices.InstallDir -ItemType Directory -Force | Out-Null
}
Initialize-LogFile -Path $logPath

# --- Permisos: sondeo antes de desplegar ---
# Se mide aqui, con el log ya abierto y antes de que la fase 3 copie el primer
# fichero: si el endurecimiento no es posible y el usuario no acepta el riesgo,
# abortar no deja ninguna instalacion a medias.
$script:PermissionRiskAccepted = $false
$permScript = Get-InstallPermissionsScript
if (-not $permScript) {
    Write-Host '  [!!] Set-InstallPermissions.ps1 no esta junto al instalador: el directorio' -ForegroundColor Yellow
    Write-Host '       conservara la DACL heredada de C:\ y quedara modificable por cualquier' -ForegroundColor Yellow
    Write-Host '       usuario autenticado de esta maquina.' -ForegroundColor Yellow
    Write-Log 'Set-InstallPermissions.ps1 not found next to the installer - the install directory will keep its inherited DACL' -Level WARN
    $script:HasWarnings = $true
} else {
    Write-Host '  Comprobando si se pueden endurecer los permisos del directorio...' -ForegroundColor White
    $permProbe = Invoke-InstallPermissions -ScriptPath $permScript -TargetDir $choices.InstallDir -Probe
    Write-Log "Permissions probe exit code: $($permProbe.ExitCode)"
    Write-PermissionsOutput -Output $permProbe.Output
    if ($permProbe.ExitCode -ne 0) {
        $accepted = Confirm-PermissionRisk -ExitCode $permProbe.ExitCode -Stage 'the probe before deploying' `
            -Consequence 'Todavia no se ha copiado nada: si responde que no, la instalacion se aborta sin dejar nada a medias.'
        if (-not $accepted) {
            Write-Host '  Instalacion abortada: los permisos del directorio no se pudieron endurecer.' -ForegroundColor Red
            Close-LogFile
            Exit-Installer 1
        }
        $script:PermissionRiskAccepted = $true
    }
}

Write-Log 'Installation started'
Write-Log "Install directory: $($choices.InstallDir)"
Write-Log "Dist directory: $DistDir"
Write-Log "Silent mode: $Silent"
Write-Log "Is update: $($choices.IsUpdate)"

# Re-log pre-flight results into the log file
if ($rInfo.Found)      { Write-Log "R $($rInfo.Version) at $($rInfo.Path)" }
else                   { Write-Log 'R not found' -Level WARN }
if ($juliaInfo.Found)  { Write-Log "Julia $($juliaInfo.Version) at $($juliaInfo.Path)" }
else                   { Write-Log 'Julia not found' -Level WARN }
if ($pythonInfo.Found) { Write-Log "Python $($pythonInfo.Version) at $($pythonInfo.Path)" }
else                   { Write-Log 'Python not found' -Level WARN }
if ($lmStudioInfo.Found) { Write-Log "LM Studio $($lmStudioInfo.Version) at $($lmStudioInfo.Path)" }
else                      { Write-Log 'LM Studio not found (AI Assistant optional)' -Level WARN }

# pip: solo se comprueba. NEVEN no instala nada en el Python del usuario (=P.Instalar necesita pip).
if ($pythonInfo.Found -and $pythonInfo.Path) {
    $pythonExe = Join-Path $pythonInfo.Path 'python.exe'
    $pipCheck = & $pythonExe -m pip --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Log 'pip not available in the detected Python' -Level WARN
        Write-Host '  [!!] pip no esta disponible en este Python (=P.Instalar lo necesita). Para habilitarlo, ejecute usted:' -ForegroundColor Yellow
        Write-Host "       `"$pythonExe`" -m ensurepip --upgrade" -ForegroundColor White
    } else {
        Write-Log "pip already available: $($pipCheck.ToString().Trim())"
    }
}# --- Phase 3: File Deployment ---
Write-Host ''
Write-Host '  Phase 3: Deploying files...' -ForegroundColor White
$deployOk = Install-NEVENFiles -TargetDir $choices.InstallDir -SourceDir $DistDir -IsUpdate $choices.IsUpdate
if (-not $deployOk) {
    Write-Log 'Critical file deployment failed - aborting' -Level ERROR
    Write-Host '  ERROR: Failed to deploy critical files. See install.log.' -ForegroundColor Red
    Close-LogFile
    Exit-Installer 1
}

# Patch config with detected paths
$configPath = Join-Path $choices.InstallDir 'neven-config.json'
Update-NEVENConfig -ConfigPath $configPath -InstallDir $choices.InstallDir -RInfo $rInfo -JuliaInfo $juliaInfo -PythonInfo $pythonInfo -LMStudioInfo $lmStudioInfo -IsUpdate $choices.IsUpdate

# --- Phase 4: Registration ---
Write-Host ''
Write-Host '  Phase 4: Registering components...' -ForegroundColor White

# Clear any disabled items from previous failed loads
foreach ($ver in @('15.0','16.0')) {
    $resiliencyKey = "HKCU:\Software\Microsoft\Office\$ver\Excel\Resiliency\DisabledItems"
    if (Test-Path $resiliencyKey) {
        Remove-Item $resiliencyKey -Force -ErrorAction SilentlyContinue
        Write-Log "Cleared Excel DisabledItems for version $ver"
        Write-Host '   [OK] Cleared previously disabled add-ins' -ForegroundColor Green
    }
}

$xllPath = Join-Path $choices.InstallDir 'NEVEN64.xll'
if ($excelVers.Count -gt 0) {
    Register-XLL -XllPath $xllPath -ExcelVersions $excelVers
} else {
    Write-Log 'No Excel versions detected - skipping XLL registration' -Level WARN
}

$ribbonDll = Join-Path $choices.InstallDir 'NEVENRibbon.dll'
Register-RibbonCOM -DllPath $ribbonDll

# Add C:\NEVEN as Office Trusted Location
Register-TrustedLocation -Path $choices.InstallDir -ExcelVersions $excelVers

New-QuartoJunction

# --- Phase 4b: Task Pane Deployment ---
Write-Host ''
Write-Host '  Phase 4b: Deploying Task Pane (NEVEN Studio v2.0)...' -ForegroundColor White
Install-TaskPane -TargetDir $choices.InstallDir -SourceDir $DistDir
Register-TaskPaneManifest -TargetDir $choices.InstallDir

# --- Phase 5: User Setup ---
Write-Host ''
Write-Host '  Phase 5: User setup...' -ForegroundColor White
Initialize-UserDirectories

$examplesDir  = Join-Path $choices.InstallDir 'examples'
$functionsDir = Join-Path $choices.InstallDir 'functions'
Copy-ExampleFiles -SourceExamplesDir $examplesDir -TargetFunctionsDir $functionsDir

# Deploy R/Julia/Python library functions to C:\NEVEN\functions\
$srcLibreria = Get-PayloadDir -Name 'libreria'
if (Test-Path $srcLibreria) {
    Write-Host '  Deploying function libraries...' -ForegroundColor White
    # R functions
    $srcR = Join-Path $srcLibreria 'R'
    if (Test-Path $srcR) {
        $rFiles = Get-ChildItem $srcR -Filter '*.R' -File -ErrorAction SilentlyContinue
        foreach ($f in $rFiles) {
            Copy-Item $f.FullName (Join-Path $functionsDir $f.Name) -Force -ErrorAction SilentlyContinue
        }
        Write-Log "Deployed $($rFiles.Count) R library files to functions/"
        Write-Host "   [OK] $($rFiles.Count) R functions deployed" -ForegroundColor Green
    }
    # Julia functions
    $srcJl = Join-Path $srcLibreria 'JULIA'
    if (Test-Path $srcJl) {
        $jlFiles = Get-ChildItem $srcJl -Filter '*.jl' -File -ErrorAction SilentlyContinue
        foreach ($f in $jlFiles) {
            Copy-Item $f.FullName (Join-Path $functionsDir $f.Name) -Force -ErrorAction SilentlyContinue
        }
        Write-Log "Deployed $($jlFiles.Count) Julia library files to functions/"
        Write-Host "   [OK] $($jlFiles.Count) Julia functions deployed" -ForegroundColor Green
    }
    # Python functions
    $srcPy = Join-Path $srcLibreria 'PYTHON'
    if (Test-Path $srcPy) {
        $pyFiles = Get-ChildItem $srcPy -Filter '*.py' -File -ErrorAction SilentlyContinue
        foreach ($f in $pyFiles) {
            Copy-Item $f.FullName (Join-Path $functionsDir $f.Name) -Force -ErrorAction SilentlyContinue
        }
        Write-Log "Deployed $($pyFiles.Count) Python library files to functions/"
        Write-Host "   [OK] $($pyFiles.Count) Python functions deployed" -ForegroundColor Green
    }
    # R package reference PDFs (used by R.Referencias) -> <InstallDir>\libreria\DOCUMENTACION\R
    $srcDocR = Join-Path $srcLibreria 'DOCUMENTACION\R'
    if (Test-Path $srcDocR) {
        $dstDocR = Join-Path $choices.InstallDir 'libreria\DOCUMENTACION\R'
        if (-not (Test-Path $dstDocR)) { New-Item -Path $dstDocR -ItemType Directory -Force | Out-Null }
        $pdfFiles = Get-ChildItem $srcDocR -Filter '*.pdf' -File -ErrorAction SilentlyContinue
        foreach ($f in $pdfFiles) {
            [System.IO.File]::Copy($f.FullName, (Join-Path $dstDocR $f.Name), $true)
        }
        Write-Log "Deployed $($pdfFiles.Count) R reference PDFs to libreria/DOCUMENTACION/R"
        Write-Host "   [OK] $($pdfFiles.Count) R reference PDFs deployed" -ForegroundColor Green
    }
} else {
    Write-Log 'libreria/ not found alongside installer - skipping function deployment' -Level WARN
}

# Deploy the SKILLS meant for the user's own AI agent (Agent Skills format) -> <InstallDir>\skills\<name>.
# Only NEVEN-owned folders are replaced; any other folder under skills\ belongs to the user.
foreach ($skillName in @('neven-crear-funcion','citation-verification','econometria','excel-consultant','statistical-analysis','unslop-academic')) {
    $srcSkill = Get-PayloadDir -Name "skills\$skillName"
    $dstSkill = Join-Path $choices.InstallDir "skills\$skillName"
    if (Test-Path (Join-Path $srcSkill 'SKILL.md')) {
        try {
            if (Test-Path $dstSkill) { Remove-Item $dstSkill -Recurse -Force }
            $skillFiles = @(Get-ChildItem $srcSkill -Recurse -File | Where-Object {
                $rel = $_.FullName.Substring($srcSkill.Length).TrimStart('\')
                ($rel -notmatch '(^|\\)(__pycache__|\.pytest_cache|tests)(\\|$)') -and ($_.Name -notmatch '\.(pyc|pyo)$') -and ($_.Name -notlike 'test_*')
            })
            foreach ($f in $skillFiles) {
                $rel = $f.FullName.Substring($srcSkill.Length).TrimStart('\')
                $dstFile = Join-Path $dstSkill $rel
                $dstDir = Split-Path $dstFile -Parent
                if (-not (Test-Path $dstDir)) { New-Item -Path $dstDir -ItemType Directory -Force | Out-Null }
                [System.IO.File]::Copy($f.FullName, $dstFile, $true)
            }
            Write-Log "Deployed SKILL $skillName ($($skillFiles.Count) files) to skills/$skillName"
            if ($skillName -eq 'neven-crear-funcion') {
                Write-Host "   [OK] SKILL $skillName deployed (see COMO_USAR_CON_TU_AGENTE.md)" -ForegroundColor Green
            } else {
                Write-Host "   [OK] SKILL $skillName deployed (used by Studio)" -ForegroundColor Green
            }
        } catch {
            Write-Log "Failed to deploy SKILL ${skillName}: $_" -Level ERROR
            $script:HasWarnings = $true
        }
    } else {
        Write-Log "skills/$skillName not found alongside installer - skipping SKILL deployment" -Level WARN
    }
}

# Deploy the Chart Gallery modules (Studio imports chart_handlers from <InstallDir>\scripts\ontology). The YAML
# files come with docs\ontologia\graficos. No packages are installed here (the Gallery needs PyYAML, user action).
$srcChartOnt = Get-PayloadDir -Name 'scripts\ontology'
$dstChartOnt = Join-Path $choices.InstallDir 'scripts\ontology'
if (Test-Path (Join-Path $srcChartOnt 'chart_handlers.py')) {
    try {
        if (Test-Path $dstChartOnt) { Remove-Item $dstChartOnt -Recurse -Force }
        New-Item -Path $dstChartOnt -ItemType Directory -Force | Out-Null
        $chartFiles = @(Get-ChildItem $srcChartOnt -File)
        foreach ($f in $chartFiles) {
            [System.IO.File]::Copy($f.FullName, (Join-Path $dstChartOnt $f.Name), $true)
        }
        Write-Log "Deployed Chart Gallery modules ($($chartFiles.Count) files) to scripts/ontology"
        Write-Host '   [OK] Chart Gallery modules deployed (scripts\ontology)' -ForegroundColor Green
    } catch {
        Write-Log "Failed to deploy Chart Gallery modules: $_" -Level ERROR
        $script:HasWarnings = $true
    }
} else {
    Write-Log 'scripts/ontology not found alongside installer - skipping Chart Gallery modules' -Level WARN
}
# Deploy the anyplot chart catalog (Studio reads the code of each chart from <InstallDir>\external\anyplot,
# endpoint /api/charts/{id}/code). The MIT notice must accompany the code, so if LICENSE is missing nothing is
# copied. The quality reports (plots\<id>\metadata) are not part of the payload.
$srcCatalog = Get-PayloadDir -Name 'external\anyplot'
$dstCatalog = Join-Path $choices.InstallDir 'external\anyplot'
if (Test-Path (Join-Path $srcCatalog 'plots')) {
    if (-not (Test-Path (Join-Path $srcCatalog 'LICENSE'))) {
        Write-Log 'anyplot chart catalog has no LICENSE alongside it - not deployed (the MIT notice must travel with the code)' -Level ERROR
        $script:HasWarnings = $true
    } else {
        try {
            if (Test-Path $dstCatalog) { Remove-Item $dstCatalog -Recurse -Force }
            New-Item -Path $dstCatalog -ItemType Directory -Force | Out-Null
            $catalogFiles = @(Get-ChildItem $srcCatalog -Recurse -File)
            foreach ($f in $catalogFiles) {
                $rel = $f.FullName.Substring($srcCatalog.Length).TrimStart('\')
                $dstFile = Join-Path $dstCatalog $rel
                $dstFileDir = Split-Path $dstFile -Parent
                if (-not (Test-Path $dstFileDir)) { New-Item -Path $dstFileDir -ItemType Directory -Force | Out-Null }
                [System.IO.File]::Copy($f.FullName, $dstFile, $true)
            }
            Write-Log "Deployed anyplot chart catalog ($($catalogFiles.Count) files) to external/anyplot"
            Write-Host '   [OK] Chart catalog deployed (external\anyplot, MIT notice included)' -ForegroundColor Green
        } catch {
            Write-Log "Failed to deploy the anyplot chart catalog: $_" -Level ERROR
            $script:HasWarnings = $true
        }
    }
} else {
    Write-Log 'external/anyplot not found alongside installer - skipping the chart catalog' -Level WARN
}
# Deploy the Audiobook server (Studio starts it from <InstallDir>\Audiobook). No packages are installed here.
$srcAudiobook = Get-PayloadDir -Name 'Audiobook'
$dstAudiobook = Join-Path $choices.InstallDir 'Audiobook'
if (Test-Path (Join-Path $srcAudiobook 'neven_audiobook_server.py')) {
    try {
        if (Test-Path $dstAudiobook) { Remove-Item $dstAudiobook -Recurse -Force }
        $audiobookFiles = @(Get-ChildItem $srcAudiobook -Recurse -File | Where-Object {
            $rel = $_.FullName.Substring($srcAudiobook.Length).TrimStart('\')
            ($rel -notmatch '(^|\\)(__pycache__|\.pytest_cache|tests)(\\|$)') -and ($_.Name -notmatch '\.(pyc|pyo|bat)$')
        })
        foreach ($f in $audiobookFiles) {
            $rel = $f.FullName.Substring($srcAudiobook.Length).TrimStart('\')
            $dstFile = Join-Path $dstAudiobook $rel
            $dstDir = Split-Path $dstFile -Parent
            if (-not (Test-Path $dstDir)) { New-Item -Path $dstDir -ItemType Directory -Force | Out-Null }
            [System.IO.File]::Copy($f.FullName, $dstFile, $true)
        }
        Write-Log "Deployed Audiobook ($($audiobookFiles.Count) files) to Audiobook"
        Write-Host '   [OK] Audiobook deployed' -ForegroundColor Green
    } catch {
        Write-Log "Failed to deploy Audiobook: $_" -Level ERROR
        $script:HasWarnings = $true
    }
} else {
    Write-Log 'Audiobook/ not found alongside installer - skipping Audiobook deployment' -Level WARN
}
# Deploy examples
$srcEjemplos = Get-PayloadDir -Name 'ejemplos'
if (Test-Path $srcEjemplos) {
    if (-not (Test-Path $examplesDir)) { New-Item -Path $examplesDir -ItemType Directory -Force | Out-Null }
    Copy-Item "$srcEjemplos\*" $examplesDir -Recurse -Force -ErrorAction SilentlyContinue
    $exCount = (Get-ChildItem $examplesDir -Recurse -File).Count
    Write-Log "Deployed $exCount example files"
    Write-Host "   [OK] $exCount examples deployed" -ForegroundColor Green
}

# Deploy startup scripts
$srcStartup = Get-PayloadDir -Name 'startup'
$dstStartup = Join-Path $choices.InstallDir 'startup'
if (Test-Path $srcStartup) {
    if (-not (Test-Path $dstStartup)) { New-Item -Path $dstStartup -ItemType Directory -Force | Out-Null }
    Copy-Item "$srcStartup\*" $dstStartup -Force -ErrorAction SilentlyContinue
    Write-Log 'Deployed startup scripts'
    Write-Host '   [OK] Startup scripts deployed' -ForegroundColor Green
}

# Copy default AI prompt templates (preserve user modifications)
$srcPromptsDir = Get-PayloadDir -Name 'prompts'
$dstPromptsDir = Join-Path $choices.InstallDir 'prompts'
if (Test-Path $srcPromptsDir) {
    # prompts_config.json viaja con los .txt: el servidor lo lee para agrupar los prompts por categoria y
    # sin el, la pestana de prompts de Studio se queda sin categorias en una instalacion limpia.
    $promptFiles = @(Get-ChildItem -Path $srcPromptsDir -File -ErrorAction SilentlyContinue |
                     Where-Object { $_.Extension -ieq '.txt' -or $_.Name -eq 'prompts_config.json' })
    foreach ($pf in $promptFiles) {
        $dst = Join-Path $dstPromptsDir $pf.Name
        if (Test-Path $dst) {
            Write-Log "Preserved existing prompt: $($pf.Name)"
        } else {
            try {
                Copy-Item -Path $pf.FullName -Destination $dst -Force
                Write-Log "Copied prompt template: $($pf.Name)"
            } catch {
                Write-Log "Failed to copy prompt $($pf.Name): $_" -Level ERROR
                $script:HasWarnings = $true
            }
        }
    }
} else {
    Write-Log 'Prompts source directory not found - skipping AI prompt deployment' -Level WARN
}

# R packages: NEVEN no los instala; solo se informa al usuario.
if ($rInfo.Found) {
    Write-RPackagesNotice
} else {
    Write-Log 'R not available - no R package notice'
}
# Julia packages: NEVEN no los instala; solo se informa al usuario.
if ($juliaInfo.Found -and $juliaInfo.Adequate) {
    Write-JuliaPackagesNotice
} else {
    Write-Log 'Julia not available - no Julia package notice'
}

# Python packages: NEVEN no los instala; solo se informa al usuario.
if ($pythonInfo.Found -and $pythonInfo.Adequate) {
    $pythonExe = Join-Path $pythonInfo.Path 'python.exe'
    if (-not (Test-Path $pythonExe)) {
        $pythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
    }
    if ($pythonExe -and (Test-Path $pythonExe)) {
        Write-PythonPackagesNotice -PythonExePath $pythonExe
        Write-AudiobookNotice -PythonExePath $pythonExe
    }
} else {
    Write-Log 'Python not available - no Python package notice'
    Write-Log 'Python not available - no Audiobook notice'
}
if ($choices.CreateShortcut) {
    New-DesktopShortcut -XllPath $xllPath
    New-StudioShortcut  -InstallDir $choices.InstallDir
}

# Deploy user documentation to Documents\NEVEN\docs\
Write-Host '  Deploying documentation...' -ForegroundColor White
$docsSource = Join-Path $PSScriptRoot '..\docs'
if (-not (Test-Path $docsSource)) { $docsSource = Join-Path $choices.InstallDir 'docs' }
$docsScript = Join-Path $PSScriptRoot 'Deploy-UserDocs.ps1'
if (Test-Path $docsScript) {
    & $docsScript -SourceDir $docsSource -TargetDir (Join-Path $choices.InstallDir 'docs')
} else {
    Write-Log 'Deploy-UserDocs.ps1 not found - skipping docs deployment' -Level WARN
}

# Deploy notebooks to Documents\NEVEN\notebooks\
$nbSource = Join-Path $choices.InstallDir 'notebooks'
$nbTarget = Join-Path $choices.InstallDir 'notebooks'
if (Test-Path $nbSource) {
    if (-not (Test-Path $nbTarget)) { New-Item -ItemType Directory -Path $nbTarget -Force | Out-Null }
    Copy-Item "$nbSource\*" $nbTarget -Force -Recurse -ErrorAction SilentlyContinue
    Write-Log "Notebooks deployed to $nbTarget"
    Write-Host "  Notebooks deployed to $nbTarget" -ForegroundColor White
}

# --- Phase 6: Julia Sysimage (optional, advanced, NOT built by default) ---
Write-Host ''
if ($juliaInfo.Found -and $juliaInfo.Adequate) {
    $sysimgPath = Join-Path $choices.InstallDir 'neven_julia.dll'
    $buildScript = Join-Path $choices.InstallDir 'scripts\build-julia-sysimage.jl'
    if (-not (Test-Path $sysimgPath)) {
        Write-Host '  Phase 6: Julia (imagen opcional, no se genera por defecto)' -ForegroundColor White
        Write-Host ''
        $buildSysimage = [bool]$GenerarSysimage
        if (-not $buildSysimage) {
            Write-Log 'Julia sysimage not requested (optional, advanced); skipping build'
            Write-Host '   No se genera la imagen de Julia. Opcional y avanzada, sin mantenimiento;' -ForegroundColor Gray
            Write-Host '   si la quiere: Install-NEVEN.ps1 -GenerarSysimage' -ForegroundColor Gray
        }
        if ($buildSysimage) {
            Write-Host '   Generando imagen de Julia (avanzado; tarda 5-10 minutos)...' -ForegroundColor Yellow
            Write-Log 'Starting Julia sysimage build...'
            
            $juliaExe = Join-Path $juliaInfo.Path 'bin\julia.exe'
            if (-not (Test-Path $juliaExe)) {
                # Try the path directly if it points to the bin dir
                $juliaExe = Get-Command julia -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
            }
            
            if ($juliaExe -and (Test-Path $juliaExe)) {
                $srcScript = Join-Path $PSScriptRoot '..\scripts\build-julia-sysimage.jl'
                if (Test-Path $srcScript) {
                    # Copy script to install dir
                    $scriptsDir = Join-Path $choices.InstallDir 'scripts'
                    if (-not (Test-Path $scriptsDir)) { New-Item -ItemType Directory -Path $scriptsDir -Force | Out-Null }
                    Copy-Item $srcScript $buildScript -Force -ErrorAction SilentlyContinue
                }
                
                if (Test-Path $buildScript) {
                    try {
                        $proc = Start-Process -FilePath $juliaExe -ArgumentList $buildScript -Wait -PassThru -NoNewWindow
                        if ($proc.ExitCode -eq 0 -and (Test-Path $sysimgPath)) {
                            $sizeMB = [math]::Round((Get-Item $sysimgPath).Length / 1MB)
                            Write-Host "   Sysimage generada: $sysimgPath ($sizeMB MB)" -ForegroundColor Green
                            Write-Log "Julia sysimage built successfully ($sizeMB MB)"
                        } else {
                            Write-Host '   No se pudo generar la sysimage (Julia arrancara con JIT)' -ForegroundColor Yellow
                            Write-Log 'Julia sysimage build failed' -Level WARN
                        }
                    } catch {
                        Write-Host "   Error al generar sysimage: $_" -ForegroundColor Yellow
                        Write-Log "Julia sysimage error: $_" -Level WARN
                    }
                } else {
                    Write-Host '   Script de sysimage no encontrado' -ForegroundColor Yellow
                    Write-Log 'build-julia-sysimage.jl not found' -Level WARN
                }
            } else {
                Write-Host '   julia.exe no encontrado' -ForegroundColor Yellow
                Write-Log 'julia.exe not found for sysimage build' -Level WARN
            }
        }
    } else {
        Write-Host '  Phase 6: la imagen de Julia ya existe (opcional) - se conserva' -ForegroundColor Gray
        Write-Log 'Julia sysimage already exists, skipping build'
    }
} else {
    Write-Host '  Phase 6: Julia not available - sysimage skipped' -ForegroundColor Gray
}

# --- Phase 7: Verification ---
Write-Host ''
Write-Host '  Phase 7: Verification...' -ForegroundColor White
$verification = Test-Installation -TargetDir $choices.InstallDir -ExcelVersions $excelVers `
                                 -RInfo $rInfo -JuliaInfo $juliaInfo -PythonInfo $pythonInfo
Show-InstallationResult -VerificationResult $verification -TargetDir $choices.InstallDir -LogPath $logPath `
                        -RInfo $rInfo -JuliaInfo $juliaInfo -PythonInfo $pythonInfo

# Generate uninstaller
New-Uninstaller -TargetDir $choices.InstallDir -ExcelVersions $excelVers

# Copy Uninstall-NEVEN.cmd alongside the generated .ps1
$uninstallCmd = Join-Path $PSScriptRoot 'Uninstall-NEVEN.cmd'
if (Test-Path $uninstallCmd) {
    Copy-Item $uninstallCmd (Join-Path $choices.InstallDir 'Uninstall-NEVEN.cmd') -Force
    Write-Log 'Copied Uninstall-NEVEN.cmd to install directory'
}

# --- Phase 8: Install Directory Permissions ---
# Va aqui y no en la fase 7: endurecer quita a los usuarios la escritura sobre la
# raiz, y New-Uninstaller acaba de escribir Uninstall-NEVEN.ps1 dentro de $INSTDIR.
if ($permScript) {
    Write-Host ''
    Write-Host '  Phase 8: Hardening install directory permissions...' -ForegroundColor White
    # El script se despliega para que el usuario pueda volver a auditar la
    # instalacion: Set-InstallPermissions.ps1 -InstallDir <dir> -AuditOnly.
    Copy-Item $permScript (Join-Path $choices.InstallDir 'Set-InstallPermissions.ps1') -Force -ErrorAction SilentlyContinue
    $permResult = Invoke-InstallPermissions -ScriptPath $permScript -TargetDir $choices.InstallDir
    Write-Log "Permissions hardening exit code: $($permResult.ExitCode)"
    Write-PermissionsOutput -Output $permResult.Output
    if ($permResult.ExitCode -eq 0) {
        Write-Host '   [OK] Solo Administradores y SYSTEM pueden modificar lo que NEVEN ejecuta' -ForegroundColor Green
    } elseif ($script:PermissionRiskAccepted) {
        # El riesgo ya se acepto en el sondeo: se registra, pero no se vuelve a preguntar.
        Write-Host '   [!!] El endurecimiento sigue incompleto; usted acepto este riesgo antes de desplegar' -ForegroundColor Yellow
        Write-Log "Hardening still incomplete (exit code $($permResult.ExitCode)); the user had already accepted this risk before deploying" -Level WARN
        $script:HasWarnings = $true
    } else {
        $uninstallPs1 = Join-Path $choices.InstallDir 'Uninstall-NEVEN.ps1'
        $accepted = Confirm-PermissionRisk -ExitCode $permResult.ExitCode -Stage 'the final hardening' `
            -Consequence "Si responde que no, NEVEN queda instalado y registrado pero sin endurecer: ejecute $uninstallPs1 para retirar lo copiado."
        if (-not $accepted) {
            Write-Host "  Retire la instalacion con: $uninstallPs1" -ForegroundColor Red
            Close-LogFile
            Exit-Installer 1
        }
    }
}

# Close log
Close-LogFile

Write-Host "  Log file: $logPath" -ForegroundColor Gray
Write-Host ''
Exit-Installer 0
