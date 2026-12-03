$ErrorActionPreference = 'Continue'
Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\contrato-fase1'
python _c3_fix1.py
& 'C:\Program Files\R\R-4.6.1\bin\Rscript.exe' c3_wrappers_check.R 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch 'svDialogs|NativeCommandError|^En l' } | Out-File c3_wrappers_check.out.txt -Encoding utf8
