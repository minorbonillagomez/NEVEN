$env:Path='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;'+$env:Path
cmake --build f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix --config Release --parallel --target NEVEN_Core NEVENRibbon ControlJulia rj2xcl_tests mock_engine_backend *> f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix\final-build2.log
"BUILD_RC=$LASTEXITCODE" | Out-File f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix\final-build2.rc
Set-Location f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix
ctest -C Release --output-on-failure *> f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix\final-ctest.log
"CTEST_RC=$LASTEXITCODE" | Out-File f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix\final-ctest.rc
