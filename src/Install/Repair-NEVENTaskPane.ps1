<#
.SYNOPSIS
    Registers (or repairs, or unregisters) the NEVEN Studio Office add-in for the current user.

.DESCRIPTION
    Single mechanism: a value named after the manifest Id under
    HKCU\Software\Microsoft\Office\16.0\WEF\Developer, whose data is the path of the single
    Studio manifest, <InstallDir>\manifest.xml (developer sideload, per user, no admin rights). Name = Id, data = path is the format written
    by Microsoft's office-addin-dev-settings (registerAddIn). The older value name 'NEVENStudio' is
    treated as legacy: it is replaced by the Id-named value.

    The script also removes legacy NEVEN registrations of the same add-in Id
    (a1b2c3d4-e5f6-7890-abcd-ef1234567890):
      - TrustedCatalogs\{NEVEN-STUDIO-CATALOG}
      - Developer\<Id> subkey, only when its Manifest points to a legacy NEVEN copy
      - Developer values that point to a legacy NEVEN copy of the manifest
      - stale manifest copies: taskpane\manifest.xml, catalog\manifest.xml,
        manifest-share\manifest.xml (only when their <Id> is the Studio Id)
    It never touches organization catalogs, GUID catalogs created by the user, other add-ins
    (BUKLO, NEVEN AI, ...) or other Developer values.

    Default mode is -DryRun (prints the plan, changes nothing). -Apply performs the plan after
    backing up the affected registry keys (reg export) and files to -BackupRoot.

    Exit codes: 0 = ok, 1 = post-change verification failed (warning), 2 = error.

.PARAMETER InstallDir
    NEVEN home. Default C:\NEVEN.
.PARAMETER ManifestSource
    Optional manifest to install as <InstallDir>\manifest.xml when it differs from the current one.
.PARAMETER DryRun
    Print what would change and do nothing (default).
.PARAMETER Apply
    Make the changes.
.PARAMETER Uninstall
    Remove only what NEVEN created (value named after the Id when it points to <InstallDir>\manifest.xml,
    plus legacy entries). Leaves manifest.xml itself to the uninstaller.
.PARAMETER Silent
    No banner. The script never prompts.
.PARAMETER BackupRoot
    Backup folder used by -Apply. Default C:\NEVEN_backup_taskpane_<yyyyMMdd-HHmmss>.
.PARAMETER RegistryRoot
    Office WEF key. Default HKCU:\Software\Microsoft\Office\16.0\WEF. Tests pass another path.
#>
[CmdletBinding()]
param(
    [string]$InstallDir = 'C:\NEVEN',
    [string]$ManifestSource = '',
    [switch]$DryRun,
    [switch]$Apply,
    [switch]$Uninstall,
    [switch]$Silent,
    [string]$BackupRoot = '',
    [string]$RegistryRoot = 'HKCU:\Software\Microsoft\Office\16.0\WEF'
)

$ErrorActionPreference = 'Stop'

$script:StudioId       = 'a1b2c3d4-e5f6-7890-abcd-ef1234567890'
$script:ValueName      = $script:StudioId   # Developer value name = manifest Id (office-addin-dev-settings format)
$script:LegacyValueName = 'NEVENStudio'
$script:LegacyCatalog  = '{NEVEN-STUDIO-CATALOG}'
$script:StudioOrigin   = 'https://localhost:5555/'
$script:LegacyRelPaths = @('taskpane\manifest.xml', 'catalog\manifest.xml', 'manifest-share\manifest.xml')

# ---------------------------------------------------------------------------
#  Registry access. Everything goes through these functions so tests can
#  replace them with an in-memory store. Paths use the HKCU:\ drive syntax.
# ---------------------------------------------------------------------------
function Reg-KeyExists([string]$Path) {
    return (Test-Path -LiteralPath $Path)
}

function Reg-GetValues([string]$Path) {
    $r = [ordered]@{}
    if (Test-Path -LiteralPath $Path) {
        $k = Get-Item -LiteralPath $Path
        foreach ($n in $k.GetValueNames()) {
            if ($n -ne '') { $r[$n] = [string]$k.GetValue($n) }
        }
    }
    return $r
}

function Reg-GetSubKeyNames([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    return @((Get-Item -LiteralPath $Path).GetSubKeyNames())
}

function Reg-GetValue([string]$Path, [string]$Name) {
    $v = Reg-GetValues $Path
    if ($v.Contains($Name)) { return [string]$v[$Name] }
    return $null
}

function Reg-SetValue([string]$Path, [string]$Name, [string]$Data) {
    if (-not (Test-Path -LiteralPath $Path)) { New-Item -Path $Path -Force | Out-Null }
    New-ItemProperty -LiteralPath $Path -Name $Name -Value $Data -PropertyType String -Force | Out-Null
}

function Reg-RemoveValue([string]$Path, [string]$Name) {
    Remove-ItemProperty -LiteralPath $Path -Name $Name -Force
}

function Reg-RemoveKey([string]$Path) {
    Remove-Item -LiteralPath $Path -Recurse -Force
}

function Reg-Export([string]$Path, [string]$File) {
    $native = $Path -replace '^HKCU:\\?', 'HKCU\'
    & reg.exe export $native $File /y 2>&1 | Out-Null
    return ($LASTEXITCODE -eq 0)
}

# ---------------------------------------------------------------------------
#  Helpers
# ---------------------------------------------------------------------------
function Normalize-ManifestPath([string]$Text) {
    if ([string]::IsNullOrWhiteSpace($Text)) { return '' }
    $t = $Text.Trim().Trim('"')
    if ($t -match '^file:///') {
        $t = [uri]::UnescapeDataString($t.Substring(8))
    }
    $t = $t.Replace('/', '\')
    try { $t = [System.IO.Path]::GetFullPath($t) } catch { }
    return $t.TrimEnd('\')
}

function Test-SamePath([string]$A, [string]$B) {
    $na = Normalize-ManifestPath $A
    $nb = Normalize-ManifestPath $B
    if ($na -eq '' -or $nb -eq '') { return $false }
    return [string]::Equals($na, $nb, [System.StringComparison]::OrdinalIgnoreCase)
}

function Get-FileSha256([string]$Path) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [System.IO.File]::ReadAllBytes($Path)
        return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-', '')
    } finally { $sha.Dispose() }
}

function Test-FileIsStudioManifest([string]$Path) {
    try {
        $text = [System.IO.File]::ReadAllText($Path, (New-Object System.Text.UTF8Encoding($false)))
        return ($text -match ('<Id>\s*' + [regex]::Escape($script:StudioId) + '\s*</Id>'))
    } catch { return $false }
}

# Maps a catalog Url such as \\host\C$\NEVEN\catalog to C:\NEVEN\catalog (admin share) or $null.
function Get-CatalogLocalPath([string]$Url) {
    if ([string]::IsNullOrWhiteSpace($Url)) { return $null }
    if ($Url -match '^\\\\[^\\]+\\([A-Za-z])\$(\\.*)?$') {
        $rest = $Matches[2]
        if ($null -eq $rest) { $rest = '' }
        return ($Matches[1].ToUpper() + ':' + $rest).TrimEnd('\')
    }
    return $null
}

function New-PlanItem([string]$Kind, [string]$Target, [string]$Reason, [string]$Extra = '') {
    return [pscustomobject]@{ Kind = $Kind; Target = $Target; Reason = $Reason; Extra = $Extra }
}

# ---------------------------------------------------------------------------
#  Plan
# ---------------------------------------------------------------------------
function Get-RepairPlan {
    param(
        [string]$InstallDir,
        [string]$ManifestSource,
        [string]$RegistryRoot,
        [switch]$Uninstall
    )
    $plan = New-Object System.Collections.ArrayList
    $canonical = Join-Path $InstallDir 'manifest.xml'
    $devKey = "$RegistryRoot\Developer"
    $catKey = "$RegistryRoot\TrustedCatalogs"

    # 1. Manifest file
    $manifestUsable = (Test-Path -LiteralPath $canonical -PathType Leaf)
    if (-not $Uninstall -and $ManifestSource) {
        if (-not (Test-Path -LiteralPath $ManifestSource -PathType Leaf)) {
            [void]$plan.Add((New-PlanItem 'Warn' $ManifestSource 'ManifestSource not found, ignored'))
        } elseif (-not $manifestUsable) {
            [void]$plan.Add((New-PlanItem 'CopyFile' $canonical 'manifest.xml missing' $ManifestSource))
            $manifestUsable = $true
        } elseif ((Get-FileSha256 $ManifestSource) -ne (Get-FileSha256 $canonical)) {
            [void]$plan.Add((New-PlanItem 'ReplaceFile' $canonical 'content differs from ManifestSource' $ManifestSource))
        }
    }

    # 2. Developer values
    $devValues = Reg-GetValues $devKey
    if (-not $Uninstall) {
        if (-not $manifestUsable) {
            [void]$plan.Add((New-PlanItem 'Warn' $canonical 'manifest.xml missing, registration not created'))
        } elseif (-not $devValues.Contains($script:ValueName)) {
            [void]$plan.Add((New-PlanItem 'SetValue' "$devKey [$($script:ValueName)]" 'value missing' $canonical))
        } elseif (-not (Test-SamePath $devValues[$script:ValueName] $canonical) -or $devValues[$script:ValueName] -ne $canonical) {
            [void]$plan.Add((New-PlanItem 'SetValue' "$devKey [$($script:ValueName)]" ("value points to '" + $devValues[$script:ValueName] + "'") $canonical))
        }
    } else {
        if ($devValues.Contains($script:ValueName) -and (Test-SamePath $devValues[$script:ValueName] $canonical)) {
            [void]$plan.Add((New-PlanItem 'RemoveValue' "$devKey [$($script:ValueName)]" 'uninstall: value created by NEVEN'))
        }
    }
    foreach ($n in @($devValues.Keys)) {
        if ($n -eq $script:ValueName) { continue }
        $data = $devValues[$n]
        $isLegacy = $false
        foreach ($rel in $script:LegacyRelPaths) {
            if (Test-SamePath $data (Join-Path $InstallDir $rel)) { $isLegacy = $true }
        }
        if ($isLegacy -or (Test-SamePath $data $canonical)) {
            [void]$plan.Add((New-PlanItem 'RemoveValue' "$devKey [$n]" "duplicate or legacy-named NEVEN registration (data: $data)"))
        }
    }

    # 3. Developer\<Id> subkey, only when it points to a legacy NEVEN copy
    $idKey = "$devKey\$($script:StudioId)"
    if (Reg-KeyExists $idKey) {
        $mf = Reg-GetValue $idKey 'Manifest'
        $legacy = $false
        foreach ($rel in $script:LegacyRelPaths) {
            if ($mf -and (Test-SamePath $mf (Join-Path $InstallDir $rel))) { $legacy = $true }
        }
        if ($legacy) {
            [void]$plan.Add((New-PlanItem 'RemoveKey' $idKey "Manifest points to legacy copy ($mf)"))
        } else {
            [void]$plan.Add((New-PlanItem 'Warn' $idKey "kept: Manifest is '$mf' (not a legacy NEVEN copy)"))
        }
    }

    # 4. Legacy trusted catalog written by old installers
    $legacyCat = "$catKey\$($script:LegacyCatalog)"
    if (Reg-KeyExists $legacyCat) {
        [void]$plan.Add((New-PlanItem 'RemoveKey' $legacyCat 'legacy NEVEN catalog (not a GUID)'))
    }

    # 5. GUID catalogs that point into the install dir: report only
    foreach ($sk in @(Reg-GetSubKeyNames $catKey)) {
        if ($sk -eq $script:LegacyCatalog) { continue }
        $url = Reg-GetValue "$catKey\$sk" 'Url'
        $local = Get-CatalogLocalPath $url
        if ($local) {
            $root = (Normalize-ManifestPath $InstallDir)
            if ($local.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
                [void]$plan.Add((New-PlanItem 'Warn' "$catKey\$sk" "not touched: user catalog Url=$url points into the NEVEN folder; remove it in Excel Trust Center if no longer wanted"))
            }
        }
    }

    # 6. Legacy manifest copies
    foreach ($rel in $script:LegacyRelPaths) {
        $f = Join-Path $InstallDir $rel
        if (Test-Path -LiteralPath $f -PathType Leaf) {
            if (Test-FileIsStudioManifest $f) {
                [void]$plan.Add((New-PlanItem 'RemoveFile' $f 'stale copy of the Studio manifest'))
            } else {
                [void]$plan.Add((New-PlanItem 'Warn' $f 'kept: Id is not the Studio Id'))
            }
        }
    }
    return @($plan)
}

# ---------------------------------------------------------------------------
#  Verification (read-only)
# ---------------------------------------------------------------------------
function Test-StudioRegistration {
    param([string]$InstallDir, [string]$RegistryRoot)
    $res = New-Object System.Collections.ArrayList
    $add = { param($ok, $msg) [void]$res.Add([pscustomobject]@{ Ok = $ok; Message = $msg }) }

    $devKey = "$RegistryRoot\Developer"
    $data = Reg-GetValue $devKey $script:ValueName
    if (-not $data) {
        & $add $false "Developer value $($script:ValueName) not found under $devKey"
        return @($res)
    }
    & $add $true "Developer value $($script:ValueName) = $data"
    if (-not (Test-SamePath $data (Join-Path $InstallDir 'manifest.xml'))) {
        & $add $false "value does not point to $(Join-Path $InstallDir 'manifest.xml')"
    }
    if (-not (Test-Path -LiteralPath $data -PathType Leaf)) {
        & $add $false "manifest file not found: $data"
        return @($res)
    }
    & $add $true 'manifest file exists'
    try {
        $text = [System.IO.File]::ReadAllText($data, (New-Object System.Text.UTF8Encoding($false)))
        $xml = New-Object System.Xml.XmlDocument
        $xml.LoadXml($text)
    } catch {
        & $add $false "manifest is not valid XML: $($_.Exception.Message)"
        return @($res)
    }
    $idNode = $xml.SelectSingleNode("//*[local-name()='OfficeApp']/*[local-name()='Id']")
    if ($idNode -and $idNode.InnerText.Trim() -eq $script:StudioId) {
        & $add $true 'Id matches the Studio Id'
    } else {
        & $add $false "manifest Id is not $($script:StudioId)"
    }
    # SourceLocation with DefaultValue plus every other URL-valued DefaultValue (icons, bt:Url)
    $bad = @()
    $locs = @($xml.SelectNodes("//*[local-name()='SourceLocation'][@DefaultValue]"))
    foreach ($a in @($xml.SelectNodes("//@DefaultValue"))) {
        $v = [string]$a.Value
        if ($v -match '^https?://' -and -not $v.StartsWith($script:StudioOrigin)) { $bad += $v }
    }
    if ($locs.Count -eq 0) {
        & $add $false 'no SourceLocation found'
    } elseif ($bad.Count -gt 0) {
        & $add $false ("SourceLocation not under $($script:StudioOrigin): " + ($bad -join ', '))
    } else {
        & $add $true "SourceLocation starts with $($script:StudioOrigin)"
    }
    if ($text.Contains('http://localhost:5555')) {
        & $add $false 'manifest still contains http://localhost:5555'
    }
    if ($xml.SelectSingleNode("//*[local-name()='VersionOverrides']")) {
        & $add $true 'VersionOverrides present'
    } else {
        & $add $false 'VersionOverrides missing (no NEVEN tab/button in the ribbon)'
    }
    return @($res)
}

# ---------------------------------------------------------------------------
#  Backup and execution
# ---------------------------------------------------------------------------
function Backup-RepairState {
    param($Plan, [string]$BackupRoot, [string]$InstallDir, [string]$RegistryRoot)
    New-Item -Path $BackupRoot -ItemType Directory -Force | Out-Null
    foreach ($leaf in @('Developer', 'TrustedCatalogs')) {
        $key = "$RegistryRoot\$leaf"
        if (Reg-KeyExists $key) {
            $file = Join-Path $BackupRoot ("$leaf.reg")
            if (-not (Reg-Export $key $file) -or -not (Test-Path -LiteralPath $file)) {
                throw "registry backup failed for $key"
            }
            Write-Host "  backup: $key -> $file"
        }
    }
    $installRoot = Normalize-ManifestPath $InstallDir
    foreach ($it in $Plan) {
        if ($it.Kind -in @('RemoveFile', 'ReplaceFile') -and (Test-Path -LiteralPath $it.Target -PathType Leaf)) {
            $full = Normalize-ManifestPath $it.Target
            if ($full.StartsWith($installRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
                $rel = $full.Substring($installRoot.Length).TrimStart('\')
            } else {
                $rel = Split-Path -Leaf $full
            }
            $dst = Join-Path (Join-Path $BackupRoot 'files') $rel
            $dstDir = Split-Path -Parent $dst
            if (-not (Test-Path -LiteralPath $dstDir)) { New-Item -Path $dstDir -ItemType Directory -Force | Out-Null }
            [System.IO.File]::Copy($it.Target, $dst, $true)
            if ((Get-FileSha256 $it.Target) -ne (Get-FileSha256 $dst)) { throw "file backup mismatch for $($it.Target)" }
            Write-Host "  backup: $($it.Target) -> $dst"
        }
    }
}

function Invoke-PlanItem($Item) {
    switch ($Item.Kind) {
        'CopyFile'    { [System.IO.File]::Copy($Item.Extra, $Item.Target, $true) }
        'ReplaceFile' { [System.IO.File]::Copy($Item.Extra, $Item.Target, $true) }
        'SetValue'    {
            $i = $Item.Target.LastIndexOf(' [')
            $key = $Item.Target.Substring(0, $i)
            $name = $Item.Target.Substring($i + 2).TrimEnd(']')
            Reg-SetValue $key $name $Item.Extra
        }
        'RemoveValue' {
            $i = $Item.Target.LastIndexOf(' [')
            $key = $Item.Target.Substring(0, $i)
            $name = $Item.Target.Substring($i + 2).TrimEnd(']')
            Reg-RemoveValue $key $name
        }
        'RemoveKey'   { Reg-RemoveKey $Item.Target }
        'RemoveFile'  {
            Remove-Item -LiteralPath $Item.Target -Force
            $dir = Split-Path -Parent $Item.Target
            if ((Test-Path -LiteralPath $dir) -and -not @(Get-ChildItem -LiteralPath $dir -Force).Count) {
                if ((Split-Path -Leaf $dir) -ne 'taskpane') { Remove-Item -LiteralPath $dir -Force }
            }
        }
    }
}

function Invoke-Repair {
    param(
        [string]$InstallDir = 'C:\NEVEN',
        [string]$ManifestSource = '',
        [switch]$Apply,
        [switch]$Uninstall,
        [string]$BackupRoot = '',
        [string]$RegistryRoot = 'HKCU:\Software\Microsoft\Office\16.0\WEF'
    )
    if (-not $BackupRoot) {
        $BackupRoot = 'C:\NEVEN_backup_taskpane_' + (Get-Date -Format 'yyyyMMdd-HHmmss')
    }
    $mode = 'DRY-RUN (nothing will be changed)'
    if ($Apply) { $mode = 'APPLY' }
    Write-Host "Mode        : $mode"
    Write-Host "InstallDir  : $InstallDir"
    Write-Host "Registry    : $RegistryRoot"
    if ($Apply) { Write-Host "BackupRoot  : $BackupRoot" }

    $plan = @(Get-RepairPlan -InstallDir $InstallDir -ManifestSource $ManifestSource -RegistryRoot $RegistryRoot -Uninstall:$Uninstall)
    $changes = @($plan | Where-Object { $_.Kind -ne 'Warn' })
    Write-Host ''
    if ($plan.Count -eq 0) {
        Write-Host 'Plan: nothing to change.'
    } else {
        Write-Host 'Plan:'
        foreach ($p in $plan) {
            $line = "  [{0}] {1}" -f $p.Kind.ToUpper(), $p.Target
            if ($p.Extra) { $line += "  <= $($p.Extra)" }
            Write-Host $line
            Write-Host "         reason: $($p.Reason)"
        }
    }

    $exit = 0
    if ($Apply -and $changes.Count -gt 0) {
        Write-Host ''
        Write-Host 'Backing up before changes:'
        try {
            Backup-RepairState -Plan $plan -BackupRoot $BackupRoot -InstallDir $InstallDir -RegistryRoot $RegistryRoot
        } catch {
            Write-Host "[ERROR] backup failed, nothing was changed: $($_.Exception.Message)"
            return 2
        }
        Write-Host 'Applying:'
        foreach ($p in $changes) {
            try {
                Invoke-PlanItem $p
                Write-Host "  done: $($p.Kind) $($p.Target)"
            } catch {
                Write-Host "[ERROR] $($p.Kind) $($p.Target): $($_.Exception.Message)"
                $exit = 2
            }
        }
    } elseif (-not $Apply -and $changes.Count -gt 0) {
        Write-Host ''
        Write-Host 'DryRun: no changes made. Re-run with -Apply to perform the plan.'
    }

    if (-not $Uninstall) {
        Write-Host ''
        if ($Apply) { Write-Host 'Verification:' } else { Write-Host 'Verification of the current state (read-only):' }
        $failed = 0
        foreach ($r in @(Test-StudioRegistration -InstallDir $InstallDir -RegistryRoot $RegistryRoot)) {
            if ($r.Ok) { Write-Host "  [OK]   $($r.Message)" } else { Write-Host "  [WARN] $($r.Message)"; $failed++ }
        }
        if ($exit -eq 0 -and $failed -gt 0) { $exit = 1 }
    }
    return $exit
}

# ---------------------------------------------------------------------------
#  Main (skipped when dot-sourced by tests)
# ---------------------------------------------------------------------------
if ($MyInvocation.InvocationName -ne '.') {
    if ($Apply -and $DryRun) {
        Write-Host '[ERROR] -Apply and -DryRun cannot be used together.'
        exit 2
    }
    if (-not $Silent) {
        Write-Host '=== NEVEN Studio task pane registration ==='
    }
    $code = Invoke-Repair -InstallDir $InstallDir -ManifestSource $ManifestSource -Apply:$Apply -Uninstall:$Uninstall -BackupRoot $BackupRoot -RegistryRoot $RegistryRoot
    exit ([int]$code)
}
