Set-Location F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\contrato-unico
"--- CF-06 en linea-base.md"
$t=Get-Content linea-base.md -Raw -Encoding UTF8
$i=$t.IndexOf('CF-06'); $t.Substring($i, [Math]::Min(4500,$t.Length-$i))
"--- report.md menciones"
Select-String -Path report.md,argumentos-directos.md -Pattern 'fantasma|FGLS|Heckit|HECKIT|Newey|RESET|Davidson|ECM|ClusteringJer|Histograma|BoxPlot' -Encoding UTF8 | % { "{0}:{1}: {2}" -f $_.Filename,$_.LineNumber,$_.Line.Trim().Substring(0,[Math]::Min(400,$_.Line.Trim().Length)) }
