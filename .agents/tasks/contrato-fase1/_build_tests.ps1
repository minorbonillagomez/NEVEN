$ErrorActionPreference = 'Continue'
$cmake = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
$main  = 'F:/ANTIGRAVITY/2026/NEVEN/src/Build/_deps'
$src   = 'F:/ANTIGRAVITY/2026/NEVEN/.worktrees/contrato-fase1/src'
$bld   = "$src/Build"
& $cmake -S $src -B $bld -G 'Visual Studio 17 2022' -A x64 `
  "-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST=$main/googletest-src" `
  "-DFETCHCONTENT_SOURCE_DIR_PROTOBUF=$main/protobuf-src" `
  "-DFETCHCONTENT_SOURCE_DIR_RAPIDCHECK=$main/rapidcheck-src" `
  "-DFETCHCONTENT_SOURCE_DIR_WEBVIEW2=$main/webview2-src" `
  -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DBUILD_NEVEN_SIM=OFF 2>&1
Write-Output "=== CONFIGURE EXIT $LASTEXITCODE"
& $cmake --build $bld --config Release --target rj2xcl_tests -- /m /v:minimal 2>&1
Write-Output "=== BUILD EXIT $LASTEXITCODE"
