$ErrorActionPreference = 'Continue'
$script = 'f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl\src\Install\Set-InstallPermissions.ps1'
$work = Join-Path $env:TEMP ('neven-acl-try-' + [guid]::NewGuid().ToString('N').Substring(0,8))

New-Item -ItemType Directory -Path $work -Force | Out-Null
foreach ($d in @('startup', 'TaskPane', 'functions', 'certs')) {
    New-Item -ItemType Directory -Path (Join-Path $work $d) -Force | Out-Null
}
Set-Content -Path (Join-Path $work 'NEVEN64.xll') -Value 'x'
Set-Content -Path (Join-Path $work 'startup\neven_http_server.py') -Value 'x'
Set-Content -Path (Join-Path $work 'TaskPane\datalab.js') -Value 'x'
Set-Content -Path (Join-Path $work 'functions\R4XCL-0-NevenX.R') -Value 'x'
Set-Content -Path (Join-Path $work 'neven-config.json') -Value '{}'

# Herencia permisiva como la de C:\
& icacls $work /grant '*S-1-5-11:(OI)(CI)(M)' | Out-Null
Write-Host "=== grant inicial: $LASTEXITCODE"

Write-Host '=== AUDIT antes de endurecer'
& powershell -NoProfile -ExecutionPolicy Bypass -File $script -InstallDir $work -AuditOnly
Write-Host "exit=$LASTEXITCODE"

Write-Host '=== PROBE'
& powershell -NoProfile -ExecutionPolicy Bypass -File $script -InstallDir $work -Probe
Write-Host "exit=$LASTEXITCODE"
Write-Host "resto de .neven-acl-probe: $(Test-Path (Join-Path $work '.neven-acl-probe'))"

Write-Host '=== APPLY'
& powershell -NoProfile -ExecutionPolicy Bypass -File $script -InstallDir $work
Write-Host "exit=$LASTEXITCODE"

Write-Host '=== AUDIT json despues de endurecer'
$json = & powershell -NoProfile -ExecutionPolicy Bypass -File $script -InstallDir $work -AuditOnly -Json
Write-Host "exit=$LASTEXITCODE"
$parsed = $json | ConvertFrom-Json
Write-Host "clases de hallazgo: $(($parsed.Findings | ForEach-Object { $_.Class } | Sort-Object -Unique) -join ', ')"
Write-Host '--- findings:'
$parsed.Findings | ForEach-Object { Write-Host "  [$($_.Class)] $($_.Path) :: $($_.Detail)" }

Write-Host '=== icacls raiz'
& icacls $work
Write-Host '=== icacls startup'
& icacls (Join-Path $work 'startup')
Write-Host '=== icacls functions'
& icacls (Join-Path $work 'functions')
Write-Host '=== icacls neven-config.json'
& icacls (Join-Path $work 'neven-config.json')

Write-Host '=== APPLY sobre ruta inexistente'
& powershell -NoProfile -ExecutionPolicy Bypass -File $script -InstallDir (Join-Path $work 'no-existe\nada')
Write-Host "exit=$LASTEXITCODE"

Write-Host "work=$work"
