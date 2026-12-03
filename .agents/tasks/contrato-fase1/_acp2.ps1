Set-Location F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1
"--- usos ACP (repo)"
git grep -n -i -E "\bACP\b|AD_ACP|J\.ACP|P\.ACP|PCA\b" -- src ':!src/docs/Docusaurus' ':!*.jsonl' ':!*.html' ':!src/libreria/R/R4XCL-AD-ACP.R' ':!src/libreria/R/R4XCL-AD-ACP.Studio.R' | % { $_.Substring(0,[Math]::Min(200,$_.Length)) } | select -first 90
