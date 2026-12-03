$script = 'f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl\src\Install\Set-InstallPermissions.ps1'
$work = Join-Path $env:TEMP ('neven-probe-' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $work -Force | Out-Null
Set-Content -Path (Join-Path $work 'NEVEN64.xll') -Value 'x'

$json = & powershell -NoProfile -ExecutionPolicy Bypass -File $script -InstallDir $work -Probe -Json
Write-Host "exit=$LASTEXITCODE"
$parsed = $json | ConvertFrom-Json
Write-Host '--- operations:'
$parsed.Operations | ForEach-Object { Write-Host "  [$($_.ExitCode)] $($_.Purpose) :: $($_.Path)" }
Write-Host '--- findings:'
$parsed.Findings | ForEach-Object { Write-Host "  [$($_.Class)] $($_.Path) :: $($_.Detail)" }
Write-Host "resto: $(Test-Path (Join-Path $work '.neven-acl-probe'))"
if (Test-Path (Join-Path $work '.neven-acl-probe')) { & icacls (Join-Path $work '.neven-acl-probe') }
Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "limpieza del arbol: $(-not (Test-Path $work))"
