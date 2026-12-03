#requires -Version 5.1
# Read-only postcheck: file hashes and HTTPS health. Starts and stops nothing.
param([string]$Manifest = (Join-Path $PSScriptRoot 'manifest.json'), [string]$BaseUrl = 'https://localhost:5555')
$ErrorActionPreference = 'Continue'
$fail = 0
$m = Get-Content $Manifest -Raw | ConvertFrom-Json
foreach ($f in $m.files) {
    $h = if (Test-Path -LiteralPath $f.destination) { (Get-FileHash -LiteralPath $f.destination -Algorithm SHA256).Hash } else { '<missing>' }
    if ($h -eq $f.sha256_source) { Write-Host "PASS hash  $($f.destination)" } else { Write-Host "FAIL hash  $($f.destination) actual=$h expected=$($f.sha256_source)"; $fail++ }
}
# Accept the local self-signed certificate (this process only).
if ($PSVersionTable.PSVersion.Major -ge 7) { $skip = @{ SkipCertificateCheck = $true } }
else {
    $skip = @{}
    if (-not ('NevenTrustAll' -as [type])) {
        Add-Type 'using System.Net; using System.Security.Cryptography.X509Certificates; public class NevenTrustAll : ICertificatePolicy { public bool CheckValidationResult(ServicePoint s, X509Certificate c, WebRequest r, int p) { return true; } }'
    }
    [System.Net.ServicePointManager]::CertificatePolicy = New-Object NevenTrustAll
    [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12
}
try {
    $r = Invoke-WebRequest -Uri "$BaseUrl/api/health" -UseBasicParsing -TimeoutSec 10 @skip
    Write-Host "PASS https $BaseUrl/api/health status=$($r.StatusCode) body=$($r.Content)"
} catch { Write-Host "FAIL https $BaseUrl/api/health : $($_.Exception.Message)"; $fail++ }
$p = Get-Process -Name ControlJulia -ErrorAction SilentlyContinue
if ($p) { Write-Host "INFO ControlJulia running, pid(s): $($p.Id -join ',')" } else { Write-Host 'INFO ControlJulia not running (normal if Excel/Studio has not launched it)' }
if ($fail) { Write-Host "POSTCHECK FAILED ($fail)"; exit 1 } else { Write-Host 'POSTCHECK OK' }
