$cm='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
$w='f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia'
$lib='C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\lib.exe'
Push-Location "$w\src\ControlJulia\lib"
& $lib /nologo /machine:X64 /def:libjulia.def /out:libjulia.lib *> "$w\build-fix-libjulia.log"
"lib rc=$LASTEXITCODE" | Out-File "$w\build-fix-status.txt"
Pop-Location
& $cm --build "$w\build-fix" --config Release --target ControlJulia --parallel *> "$w\build-fix-controljulia.log"
"build rc=$LASTEXITCODE" | Out-File "$w\build-fix-status.txt" -Append
