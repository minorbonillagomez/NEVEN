$o='F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\controljulia-crash'
$wins=@(@('2026-11-28 12:20:16','2026-11-28 12:20:40'),@('2026-11-28 12:15:50','2026-11-28 12:16:10'),@('2026-11-27 17:40:40','2026-11-27 17:40:55'),@('2026-11-27 17:57:39','2026-11-27 17:58:10'),@('2026-11-28 19:34:48','2026-11-28 19:34:55'))
$sr=New-Object IO.StreamReader((New-Object IO.FileStream('C:\NEVEN\neven.log',[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)),[Text.Encoding]::UTF8)
$w=New-Object IO.StreamWriter("$o\windows.txt",$false,[Text.Encoding]::UTF8)
while(($l=$sr.ReadLine()) -ne $null){ if($l.Length -lt 21 -or $l[0] -ne '['){continue}; $ts=$l.Substring(1,19)
 foreach($x in $wins){ if($ts -ge $x[0] -and $ts -le $x[1] -and $l -notmatch 'Registered function|Startup script line'){ $w.WriteLine($l.Substring(0,[Math]::Min(220,$l.Length))); break } } }
$w.Close(); $sr.Close()

