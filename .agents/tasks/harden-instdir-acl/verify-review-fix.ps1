$ErrorActionPreference = 'Continue'
$wt = 'f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl'
$cmake = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
$ctest = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\ctest.exe'

Set-Location $wt
Write-Host '=== cmake configure ==='
& $cmake -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON
Write-Host "configure exit: $LASTEXITCODE"

Write-Host '=== build ==='
& $cmake --build src/Build --config Release --target NEVEN_Core rj2xcl_tests mock_engine_backend -- /m
Write-Host "build exit: $LASTEXITCODE"

Write-Host '=== ctest ==='
Set-Location (Join-Path $wt 'src\Build')
& $ctest --output-on-failure -C Release --timeout 120
Write-Host "ctest exit: $LASTEXITCODE"

Write-Host '=== pytest ==='
Set-Location $wt
& python -m pytest src/tests/test_install_permissions.py src/tests/test_configure_only.py -v
Write-Host "pytest exit: $LASTEXITCODE"
