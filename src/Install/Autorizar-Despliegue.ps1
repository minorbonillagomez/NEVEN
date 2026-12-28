# Autoriza UN despliegue real: crea C:\NEVEN_autorizaciones\deploy-<tarea>.ok con el SHA-256 del manifest.json del paquete.
# LO EJECUTA SOLO EL ORQUESTADOR, despues de que el autor apruebe el despliegue (p. ej. "Cerrado Excel") y de regenerar el manifiesto.
# Los pasos de un workflow NUNCA lo ejecutan ni crean ese archivo por otra via.
# La autorizacion vale para ese manifest.json exacto, caduca a los -Minutos (30 por defecto, maximo 60) y Deploy-NEVEN.ps1 la borra tras un despliegue correcto.
# No despliega nada. Uso: Autorizar-Despliegue.ps1 -Task <tarea> -Manifest <ruta\manifest.json> [-Minutos 30]
#      Autorizar-Despliegue.ps1 -Task <tarea> -Revocar     (borra la autorizacion pendiente)
param(
  [Parameter(Mandatory = $true)][string]$Task,
  [string]$Manifest = '',
  [ValidateRange(1, 60)][int]$Minutos = 30,
  [switch]$Revocar,
  # Solo pruebas: otra carpeta de autorizaciones. Deploy-NEVEN.ps1 solo la honra con un -DestRoot de prueba.
  [string]$AuthDir = 'C:\NEVEN_autorizaciones'
)
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
if ($Task -notmatch '^[A-Za-z0-9._-]+\z') { Fail "Nombre de tarea no valido '$Task' (letras, numeros, punto, guion y guion bajo)." }
$ok = Join-Path $AuthDir "deploy-$Task.ok"
if ($Revocar) {
  if (Test-Path -LiteralPath $ok) { Remove-Item -LiteralPath $ok -Force; Write-Host "Autorizacion revocada: $ok" } else { Write-Host "No habia autorizacion pendiente para $Task." }
  exit 0
}
if (-not $Manifest) { Fail 'Indique -Manifest (ruta del manifest.json del paquete que se va a desplegar).' }
if (-not (Test-Path -LiteralPath $Manifest)) { Fail "No existe el manifiesto $Manifest." }
$mBytes = [IO.File]::ReadAllBytes($Manifest)
$hash = ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($mBytes))) -replace '-', ''
$m = (New-Object System.Text.UTF8Encoding($false)).GetString($mBytes).TrimStart([char]0xFEFF) | ConvertFrom-Json
if ([string]$m.task -cne $Task) { Fail "El manifiesto declara la tarea '$($m.task)', no '$Task'. No se autoriza." }
$desp = @($m.files)
if ($desp.Count -eq 0) { Fail 'El manifiesto no tiene archivos a desplegar.' }
$creada = (Get-Date).ToUniversalTime()
$caduca = $creada.AddMinutes($Minutos)
$aut = [ordered]@{
  task = $Task; manifestSha256 = $hash; manifestPath = (Resolve-Path -LiteralPath $Manifest).Path
  createdUtc = $creada.ToString('o'); expiresUtc = $caduca.ToString('o'); createdBy = "$env:USERDOMAIN\$env:USERNAME"
}
[IO.Directory]::CreateDirectory($AuthDir) | Out-Null
[IO.File]::WriteAllText($ok, ($aut | ConvertTo-Json), (New-Object System.Text.UTF8Encoding($false)))
Write-Host "AUTORIZADO un despliegue real (un solo uso):" -ForegroundColor Green
Write-Host "  tarea:      $Task"
Write-Host "  manifiesto: $($aut.manifestPath)"
Write-Host "  SHA-256:    $hash"
Write-Host "  commit:     $($m.commit) (rama $($m.branch)), generado $($m.generated)"
Write-Host "  destino:    $($m.prodRoot)  |  archivos: $($desp.Count)  |  items: $((@($m.items)) -join ', ')"
Write-Host "  caduca:     $($caduca.ToLocalTime().ToString('yyyy-MM-dd HH:mm:ss')) hora local ($Minutos min)"
Write-Host "  archivo:    $ok"
Write-Host 'Siguiente: Deploy-NEVEN.ps1 -Aprobado (del mismo paquete). Si cambia manifest.json, hay que autorizar de nuevo.'
