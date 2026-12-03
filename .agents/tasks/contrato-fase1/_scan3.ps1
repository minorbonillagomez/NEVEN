Set-Location F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src
"--- sidecars (id, function_name, function_name_xll)"
Get-ChildItem Install\functions\*.json | ? Name -ne 'aliases.json' | % { try { $j=Get-Content $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json; "{0} | fn={1} | xll={2} | file={3}" -f $_.Name,$j.function_name,$j.function_name_xll,$j.file } catch { $_.Name+" ERR" } }
"--- NevenX 270-335"
Get-Content libreria\R\R4XCL-0-NevenX.R -Encoding UTF8 | select -skip 268 -first 70
"--- uso de function_name_xll"
Select-String -Path startup\neven_http_server.py,TaskPane\*.js,TaskPane\taskpane.html,startup\*.py -Pattern 'function_name_xll' | select -first 20 | % { "{0}:{1}: {2}" -f (Split-Path $_.Path -Leaf), $_.LineNumber, $_.Line.Trim().Substring(0,[Math]::Min(140,$_.Line.Trim().Length)) }
