$ErrorActionPreference = 'Continue'
$cmake = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
$bld = 'F:/ANTIGRAVITY/2026/NEVEN/.worktrees/contrato-fase1/src/Build'
& $cmake -S 'F:/ANTIGRAVITY/2026/NEVEN/.worktrees/contrato-fase1/src' -B $bld 2>&1 | Select-Object -Last 6
Write-Output "=== CONFIGURE2 EXIT $LASTEXITCODE"
Select-String "$bld/CMakeCache.txt" -Pattern 'NEVEN_PYTHON_HOME' | ForEach-Object { $_.Line }
& $cmake --build $bld --config Release --target controlpython_convert_tests -- /m /v:minimal 2>&1 | Select-Object -Last 8
Write-Output "=== BUILD2 EXIT $LASTEXITCODE"
