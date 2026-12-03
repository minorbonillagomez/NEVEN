$ErrorActionPreference = 'Continue'
$cmakeBin = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin'
$tree = 'f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl'
$log = 'f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\harden-instdir-acl\final-verify.log'
Remove-Item $log -ErrorAction SilentlyContinue

function Step($name, $block) {
    "=== $name" | Out-File $log -Append -Encoding UTF8
    $out = & $block 2>&1 | Out-String
    $code = $LASTEXITCODE
    $out | Out-File $log -Append -Encoding UTF8
    "--- $name exit=$code" | Out-File $log -Append -Encoding UTF8
}

Set-Location $tree
Step 'cmake configure' { & "$cmakeBin\cmake.exe" -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON }
Step 'cmake build' { & "$cmakeBin\cmake.exe" --build src/Build --config Release --target NEVEN_Core rj2xcl_tests mock_engine_backend }
Set-Location (Join-Path $tree 'src\Build')
Step 'ctest' { & "$cmakeBin\ctest.exe" --output-on-failure -C Release --timeout 120 }
Set-Location $tree
Step 'pytest' { python -m pytest src/tests/test_install_permissions.py src/tests/test_configure_only.py -v }
Step 'check-nsis' { & powershell -NoProfile -File (Join-Path $tree 'src\Install\Check-NSISSyntax.ps1') }
