$w='F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\libreria'
$pairs=@(@('JULIA\functions.jl','functions.jl'),@('R\R4XCL-0-UT-InstalaPaqueterias.R','R4XCL-0-UT-InstalaPaqueterias.R'),@('R\R4XCL-AD-ACP.R','R4XCL-AD-ACP.R'),@('R\R4XCL-FX-Aleatorios.R','R4XCL-FX-Aleatorios.R'),@('R\R4XCL-RG-Binaria.R','R4XCL-RG-Binaria.R'),@('R\R4XCL-RG-2SLS.R','R4XCL-RG-2SLS.R'))
foreach($p in $pairs){ $a=Join-Path $w $p[0]; $b='C:\NEVEN\functions\'+$p[1]
 "##### "+$p[0]
 $ta=[IO.File]::ReadAllText($a); $tb=[IO.File]::ReadAllText($b)
 "repo bytes {0} prod bytes {1} | CRLF repo {2} prod {3} | sha repo {4} prod {5}" -f $ta.Length,$tb.Length,($ta -match "`r`n"),($tb -match "`r`n"),(Get-FileHash $a).Hash.Substring(0,10),(Get-FileHash $b).Hash.Substring(0,10)
 $la=$ta -replace "`r`n","`n" -split "`n"; $lb=$tb -replace "`r`n","`n" -split "`n"
 "lineas repo {0} prod {1}; iguales ignorando CRLF: {2}" -f $la.Count,$lb.Count,(($ta -replace "`r`n","`n") -ceq ($tb -replace "`r`n","`n"))
 $d=Compare-Object $la $lb -SyncWindow 5
 $d | select -first 70 | % { ($(if($_.SideIndicator -eq '<='){'REPO '}else{'PROD '}))+$_.InputObject.Trim().Substring(0,[Math]::Min(150,$_.InputObject.Trim().Length)) }
 "   (total lineas dif: {0})" -f @($d).Count }