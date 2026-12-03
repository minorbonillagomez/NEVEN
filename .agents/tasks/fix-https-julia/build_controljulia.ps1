$ErrorActionPreference='Continue'
$cm='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
$w='f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia'
& $cm -S "$w\src" -B "$w\build-fix" -A x64 *> "$w\build-fix-configure.log"
"configure rc=$LASTEXITCODE" | Out-File "$w\build-fix-status.txt"
& $cm --build "$w\build-fix" --config Release --target ControlJulia --parallel *> "$w\build-fix-controljulia.log"
"build rc=$LASTEXITCODE" | Out-File "$w\build-fix-status.txt" -Append
