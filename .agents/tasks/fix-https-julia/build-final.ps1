$env:Path='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;'+$env:Path
cmake --build f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix --config Release --parallel *> f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix\final-build.log
"BUILD_RC=$LASTEXITCODE" | Out-File f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\build-fix\final-build.rc
