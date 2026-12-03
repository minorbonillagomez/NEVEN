$ErrorActionPreference='Continue'
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m=Get-Content -LiteralPath "$PSScriptRoot\manifest.json" -Raw | ConvertFrom-Json
$srv=($m.files | ? { $_.destination -like '*\startup\neven_http_server.py' })
"1) C:\NEVEN\taskpane\neven_http_server.py existe: $(Test-Path 'C:\NEVEN\taskpane\neven_http_server.py') (debe ser False)"
"2) startup\neven_http_server.py sha256 = origen del commit: $((Sha 'C:\NEVEN\startup\neven_http_server.py') -eq $srv.sourceSha256)"
$l=Get-NetTCPConnection -LocalPort 5555 -State Listen -ErrorAction SilentlyContinue
if(-not $l){ "5555 no escucha: Studio no esta en marcha; arranque NEVEN Studio y repita. No se arranca nada desde aqui."; return }
"3) 5555 escucha en: $(($l|%{$_.LocalAddress}|Sort-Object -Unique) -join ', ') (solo 127.0.0.1)"
"   /health -> $(curl.exe -s -o NUL -w '%{http_code}' --max-time 5 https://localhost:5555/health) (200)"
$html=(curl.exe -s --max-time 8 https://localhost:5555/taskpane.html) -join "`n"
"4) taskpane.html trae neven-token: $($html -match 'name=\"neven-token\"')"
"5) POST /api/r sin secreto -> $(curl.exe -s -o NUL -w '%{http_code}' --max-time 8 -X POST -H 'Content-Type: application/json' -H 'Origin: https://localhost:5555' -d '{\"code\":\"1+1\"}' https://localhost:5555/api/r) (401)"
$a=Get-NetTCPConnection -LocalPort 5557 -State Listen -ErrorAction SilentlyContinue
if($a){ "6) 5557 escucha en: $(($a|%{$_.LocalAddress}|Sort-Object -Unique) -join ', '); /api/audiobook/status -> $(curl.exe -s -o NUL -w '%{http_code}' --max-time 8 -H 'Origin: https://localhost:5555' https://localhost:5555/api/audiobook/status)" } else { "6) 5557 no escucha (el servidor de audiolibros lo arranca el boton de la pestana)" }
