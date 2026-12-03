$ErrorActionPreference='Continue'
$env:Path = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;' + $env:Path
$w='f:\ANTIGRAVITY\2026\NEVEN\.worktrees\a03-descarga'
$b="$w\src\Build"
cmake -S "$w\src" -B $b -G "Visual Studio 17 2022" -A x64
cmake --build $b --config Release --parallel
Set-Location $b
ctest -C Release --output-on-failure
"CTEST_EXIT=$LASTEXITCODE"
