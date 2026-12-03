$o='F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\controljulia-crash'
$pat='ERR in GORE|Callback pipe|Force-terminated|xlAutoOpen called|CancelAndWait called|Zombie cleanup|StartChildProcess:|Pipe connected OK|Callback thread started|callback pipe error|Init complete'
$sr=New-Object IO.StreamReader('C:\NEVEN\neven.log',[Text.Encoding]::UTF8)
$w=New-Object IO.StreamWriter("$o\lifecycle-events.txt",$false,[Text.Encoding]::UTF8)
while(($l=$sr.ReadLine()) -ne $null){ if($l.Length -gt 20 -and $l.Substring(1,10) -ge '2026-11-26' -and $l -match $pat){ $w.WriteLine($l.Substring(0,[Math]::Min(200,$l.Length))) } }
$w.Close()
