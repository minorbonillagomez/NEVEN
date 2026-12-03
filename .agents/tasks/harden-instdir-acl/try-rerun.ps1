$script = 'f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl\src\Install\Set-InstallPermissions.ps1'
$root = Join-Path $env:TEMP ('neven-rerun-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory -Path $root | Out-Null
New-Item -ItemType Directory -Path (Join-Path $root 'startup') | Out-Null
Set-Content -Path (Join-Path $root 'startup\neven_http_server.py') -Value 'x'
Set-Content -Path (Join-Path $root 'NEVEN64.xll') -Value 'x'
# La herencia de C:\
& "$env:SystemRoot\System32\icacls.exe" $root /grant '*S-1-5-11:(OI)(CI)(M)' | Out-Null

foreach ($pass in 1, 2) {
    $json = & powershell -NoProfile -ExecutionPolicy Bypass -File $script -InstallDir $root -Json
    $report = $json | ConvertFrom-Json
    $granted = @($report.DataClass | Where-Object { $_.Granted } | ForEach-Object { $_.Path })
    Write-Host "pase ${pass}: concedidas $($granted.Count) -> $($granted -join ', ')"
    $acl = Get-Acl -LiteralPath (Join-Path $root 'functions')
    $hit = @($acl.Access | Where-Object {
        $_.AccessControlType -eq 'Allow' -and
        $_.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value -eq 'S-1-5-11' -and
        ([int]$_.FileSystemRights -band [int][System.Security.AccessControl.FileSystemRights]::Modify) -eq [int][System.Security.AccessControl.FileSystemRights]::Modify
    })
    Write-Host "pase ${pass}: functions escribible por S-1-5-11 -> $($hit.Count -gt 0)"
}

& "$env:SystemRoot\System32\icacls.exe" $root /reset /T /C /Q | Out-Null
Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue
