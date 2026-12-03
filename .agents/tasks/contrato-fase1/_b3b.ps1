Set-Location F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1
foreach($f in 'src/libreria/JULIA/functions.jl','src/libreria/R/R4XCL-0-UT-InstalaPaqueterias.R','src/libreria/R/R4XCL-AD-ACP.R','src/libreria/R/R4XCL-FX-Aleatorios.R','src/libreria/R/R4XCL-RG-Binaria.R','src/libreria/R/R4XCL-RG-2SLS.R'){ "## $f"; git log --format='%h %ad %s' --date=short -n 4 -- $f | % {$_.Substring(0,[Math]::Min(120,$_.Length))} }
"--- defs JML_KNN / JML_Regresion / KNN / Regresion en Julia"
Select-String -Path src\libreria\JULIA\*.jl -Pattern '^\s*(function\s+)?(JML_KNN|JML_Regresion|KNN|Regresion|JML_Clasificacion|TestAdd|EigenValues)\b' -Encoding UTF8 | % { "{0}:{1}: {2}" -f (Split-Path $_.Path -Leaf),$_.LineNumber,$_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)) }
"--- usos TestAdd/EigenValues"
git grep -n -E "TestAdd|EigenValues|J\.KNN|J\.Regresion" -- src ':!src/docs/Docusaurus' | % { $_.Substring(0,[Math]::Min(150,$_.Length)) } | select -first 15
"--- usos UT_INSTALACION_LOCAL / InstalaPaqueterias"
git grep -n -E "UT_INSTALACION_LOCAL|R4XCL-0-UT-InstalaPaqueterias" -- src | % { $_.Substring(0,[Math]::Min(150,$_.Length)) } | select -first 12
"--- Binaria: R4XCL_INT_DESCRIPCION"
git grep -n "R4XCL_INT_DESCRIPCION" -- src | % { $_.Substring(0,[Math]::Min(150,$_.Length)) } | select -first 8
"--- Aleatorios: BERT2"
git grep -n "BERT2" -- src/libreria | % { $_.Substring(0,[Math]::Min(150,$_.Length)) } | select -first 8
"--- ACP debug 98 en prod"
Select-String -Path C:\NEVEN\functions\R4XCL-AD-ACP.R -Pattern '98' | % { $_.LineNumber.ToString()+": "+$_.Line.Trim() }
"--- InstalaPaqueterias funciones"
Select-String -Path C:\NEVEN\functions\R4XCL-0-UT-InstalaPaqueterias.R -Pattern 'function' | % { "PROD "+$_.LineNumber.ToString()+": "+$_.Line.Trim() }
Select-String -Path src\libreria\R\R4XCL-0-UT-InstalaPaqueterias.R -Pattern 'function' | % { "REPO "+$_.LineNumber.ToString()+": "+$_.Line.Trim() }