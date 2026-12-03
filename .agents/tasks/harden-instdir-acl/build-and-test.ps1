$ErrorActionPreference = 'Continue'
$cmake = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
$ctest = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\ctest.exe'
$tree = 'f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl'
$logDir = 'f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\harden-instdir-acl'

Set-Location $tree
& $cmake --build src/Build --config Release --target NEVEN_Core rj2xcl_tests mock_engine_backend *>&1 |
    Out-File (Join-Path $logDir 'build.log') -Encoding UTF8
$buildCode = $LASTEXITCODE
"BUILD exit=$buildCode" | Out-File (Join-Path $logDir 'build.log') -Append -Encoding UTF8

if ($buildCode -eq 0) {
    Set-Location (Join-Path $tree 'src\Build')
    & $ctest --output-on-failure -C Release --timeout 120 *>&1 |
        Out-File (Join-Path $logDir 'ctest.log') -Encoding UTF8
    "CTEST exit=$LASTEXITCODE" | Out-File (Join-Path $logDir 'ctest.log') -Append -Encoding UTF8
}
