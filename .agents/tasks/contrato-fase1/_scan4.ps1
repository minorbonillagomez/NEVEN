Set-Location F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src
"--- NevenX 338-470"
Get-Content libreria\R\R4XCL-0-NevenX.R -Encoding UTF8 | select -skip 337 -first 135
"--- firmas Studio"
foreach($f in 'RG_Davidson_MacKinnon','RG_FGLS','RG_HECKIT','RG_Newey_West','RG_RESET','ST_ECM','ST_VAR'){ "## $f"; $t=Get-Content "libreria\R\$f.Studio.R" -Raw -Encoding UTF8; $i=$t.IndexOf("$f.Studio <- function"); $t.Substring($i,[Math]::Min(420,$t.Length-$i)); "RETURN: "+ (([regex]::Matches($t,'(?m)^\s*(return\(|list\(|slots|result).*')|select -last 3|%{$_.Value.Trim()}) -join ' || ') }
"## AD_ClusteringJerarquico"; $t=Get-Content libreria\R\R4XCL-AD-ClusteringJerarquico.Studio.R -Raw -Encoding UTF8; $i=$t.IndexOf("AD_ClusteringJerarquico.Studio <-"); $t.Substring($i,400)
