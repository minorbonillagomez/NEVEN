<#
Postcheck-NEVEN.ps1 - verificacion de solo lectura. No arranca ni detiene nada.
1) Hash de los destinos = manifest. 2) GET https://localhost:5555/health y /api/functions
(Studio debe estar ya en ejecucion; el certificado local se acepta solo para localhost).
Uso: .\Postcheck-NEVEN.ps1 [-Port 5555]
#>
param([int]$Port = 5555)
$ErrorActionPreference = 'Stop'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$m = [System.IO.File]::ReadAllText('F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\roc-auc-cholesky\deploy\manifest.json', $utf8NoBom) | ConvertFrom-Json
$fail = 0
foreach ($e in $m.archivos) {
    $ok = (Test-Path -LiteralPath $e.destino) -and ((Get-FileHash -LiteralPath $e.destino -Algorithm SHA256).Hash -eq $e.sha256_origen)
    Write-Host ("{0,-5} {1}" -f $(if ($ok) { 'OK' } else { 'FALLA' }), $e.destino)
    if (-not $ok) { $fail++ }
}
Add-Type -TypeDefinition @"
using System.Net; using System.Net.Security; using System.Security.Cryptography.X509Certificates;
public static class NevenLocalTls {
  public static void Enable() {
    ServicePointManager.ServerCertificateValidationCallback = delegate(object s, X509Certificate c, X509Chain ch, SslPolicyErrors e) {
      var r = s as HttpWebRequest; return e == SslPolicyErrors.None || (r != null && r.RequestUri.Host == "localhost"); };
    ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
  } }
"@ -ErrorAction SilentlyContinue
[NevenLocalTls]::Enable()
function Get-Text($path) {
    $req = [System.Net.HttpWebRequest]::Create("https://localhost:$Port$path"); $req.Method = 'GET'; $req.Timeout = 8000
    $resp = $req.GetResponse(); $sr = New-Object System.IO.StreamReader($resp.GetResponseStream()); $t = $sr.ReadToEnd(); $sr.Close(); $resp.Close(); $t
}
try { $null = Get-Text '/health'; Write-Host 'OK    /health' } catch { Write-Host "FALLA /health: $($_.Exception.Message) (Studio esta en ejecucion?)"; $fail++ }
try {
    $t = Get-Text '/api/functions'
    foreach ($n in 'MR_ROC', 'MM_Cholesky', 'JM_Cholesky', 'PM_Cholesky') {
        if ($t -match [regex]::Escape($n)) { Write-Host "OK    /api/functions lista $n" } else { Write-Host "FALLA /api/functions no lista $n"; $fail++ }
    }
} catch { Write-Host "FALLA /api/functions: $($_.Exception.Message)"; $fail++ }
if ($fail) { Write-Host "Postcheck con $fail fallas."; exit 1 }
Write-Host 'Postcheck correcto.'