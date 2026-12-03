Set-Location F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src
"--- definiciones en libreria R que coinciden"
Select-String -Path libreria\R\*.R -Pattern '^\s*"?([A-Za-z_][A-Za-z0-9_.]*)"?\s*(<-|=)\s*function' | ? { $_.Matches[0].Groups[1].Value -match '^(GR_|AD_Corr|AD_Clust|AD_ACP|MR_(FGLS|HECK|Newey|RESET|Davidson)|RG_|ST_(ECM|VAR)|ACP|Histo|Box|Scatter|Barras|Correl)' } | % { "{0}: {1}" -f (Split-Path $_.Path -Leaf), $_.Matches[0].Groups[1].Value }
"--- Julia/Python con esos nombres"
Select-String -Path libreria\JULIA\*.jl,libreria\PYTHON\*.py -Pattern 'Histograma|BoxPlot|Scatter|Correlacion|Clustering|FGLS|Heckit|HECKIT|Newey|RESET|Davidson|\bECM\b|\bVAR\b' | select -first 25 | % { "{0}:{1}: {2}" -f (Split-Path $_.Path -Leaf), $_.LineNumber, $_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)) }
"--- NevenX.R: manejo de alias"
Select-String -Path libreria\R\R4XCL-0-NevenX.R -Pattern 'neven_aliases|no existe|not found|exists\(' | select -first 25 | % { "{0}: {1}" -f $_.LineNumber, $_.Line.Trim() }
