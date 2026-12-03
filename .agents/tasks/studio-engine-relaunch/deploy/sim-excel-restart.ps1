$ErrorActionPreference='Continue'
function CallR([string]$label){
  $html=(curl.exe -s --max-time 8 https://localhost:5555/taskpane.html) -join "`n"
  $tok=[regex]::Match($html,'name="neven-token"\s+content="([^"]+)"').Groups[1].Value
  if(-not $tok){ $tok=[regex]::Match($html,'content="([^"]+)"\s+name="neven-token"').Groups[1].Value }
  $body='{"code":"1+1"}'
  $tmp=[IO.Path]::GetTempFileName(); [IO.File]::WriteAllText($tmp,$body)
  $out=curl.exe -s --max-time 60 -w "`nHTTP %{http_code}" -X POST -H 'Content-Type: application/json' -H 'Origin: https://localhost:5555' -H "X-NEVEN-Token: $tok" --data-binary "@$tmp" https://localhost:5555/api/r
  Remove-Item $tmp
  $txt=($out -join ' ')
  if($txt.Length -gt 300){ $txt=$txt.Substring(0,300) }
  "[$label] token=$([bool]$tok) -> $txt"
}
$pid0=(Get-Content C:\NEVEN\studio.pid -Raw | ConvertFrom-Json).r
"ControlR de Studio antes: $pid0 vivo=$([bool](Get-Process -Id $pid0 -ErrorAction SilentlyContinue))"
CallR 'antes'
Stop-Process -Id $pid0 -Force
Start-Sleep 2
"ControlR $pid0 vivo tras simular Excel: $([bool](Get-Process -Id $pid0 -ErrorAction SilentlyContinue))"
CallR 'intento 1'
foreach($i in 2..6){ Start-Sleep 5; CallR "intento $i" }
"ControlR vivos: $((Get-Process ControlR -ErrorAction SilentlyContinue | ForEach-Object Id) -join ', ')"
"studio.pid: $(Get-Content C:\NEVEN\studio.pid -Raw)"
