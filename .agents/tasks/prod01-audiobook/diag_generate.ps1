$ErrorActionPreference = 'Continue'
"AHORA=$(Get-Date -Format 'HH:mm:ss')"
"--- puertos ---"
foreach ($p in 5555,5557) {
  $c = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
  if ($c) { $pr = Get-CimInstance Win32_Process -Filter "ProcessId=$($c[0].OwningProcess)"; "  $p -> pid $($c[0].OwningProcess) inicio=$(([Management.ManagementDateTimeConverter]::ToDateTime($pr.CreationDate)).ToString('HH:mm:ss')) | $($pr.CommandLine.Substring(0,[Math]::Min(120,$pr.CommandLine.Length)))" } else { "  $p -> libre" }
}
"--- logs de audiolibros escritos en las ultimas 3 h ---"
$cands = Get-ChildItem 'C:\NEVEN\Audiobook','C:\NEVEN\logs','C:\NEVEN\startup' -Recurse -File -Include *.log,*.txt -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt (Get-Date).AddHours(-3) }
foreach ($f in $cands) {
  "== $($f.FullName) | $($f.Length) B | $($f.LastWriteTime.ToString('HH:mm:ss'))"
  Get-Content $f.FullName -Tail 400 -ErrorAction SilentlyContinue |
    Where-Object { $_ -match 'Traceback|Error|ERROR|Exception|exception|generat|Generat|tts|TTS|edge|killed|exit|restart|reinic|MemoryError|timeout' } |
    Select-Object -Last 15 | ForEach-Object { "   $($_.Substring(0,[Math]::Min(200,$_.Length)))" }
}
"--- donde escribe su log el servidor (codigo desplegado) ---"
Select-String -Path 'C:\NEVEN\Audiobook\neven_audiobook_server.py','C:\NEVEN\startup\neven_http_server.py' -Pattern '\.log["'']|open\(.*log|FileHandler|stdout=|stderr=' -ErrorAction SilentlyContinue | Select-Object -First 8 | ForEach-Object { "  $($_.Filename):$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(140,$_.Line.Trim().Length)))" }
"--- eventos de error de Windows para python en las ultimas 3 h ---"
Get-WinEvent -FilterHashtable @{ LogName='Application'; StartTime=(Get-Date).AddHours(-3) } -ErrorAction SilentlyContinue | Where-Object { $_.Message -match 'python' -and $_.LevelDisplayName -match 'Error|Crítico|Critical' } | Select-Object -First 4 | ForEach-Object { "  $($_.TimeCreated.ToString('HH:mm:ss')) $(($_.Message -replace '\s+',' ').Substring(0,[Math]::Min(220,($_.Message -replace '\s+',' ').Length)))" }
