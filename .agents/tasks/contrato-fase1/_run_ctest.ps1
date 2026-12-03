$ctest = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\ctest.exe'
Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\Build'
& $ctest -C Release --output-on-failure --timeout 600 2>&1 | ForEach-Object { "$_" }
Write-Output "=== CTEST EXIT $LASTEXITCODE"
