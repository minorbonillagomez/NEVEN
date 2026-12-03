$cm="C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
$d="F:/ANTIGRAVITY/2026/NEVEN/src/Build/_deps"
& $cm -S "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/r-named-args/src" -B "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/r-named-args/src/Build" -G "Visual Studio 17 2022" -A x64 -DR_HOME="C:/Program Files/R/R-4.6.1" -DBUILD_NEVEN_SIM=OFF "-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST=$d/googletest-src" "-DFETCHCONTENT_SOURCE_DIR_PROTOBUF=$d/protobuf-src" "-DFETCHCONTENT_SOURCE_DIR_RAPIDCHECK=$d/rapidcheck-src" "-DFETCHCONTENT_SOURCE_DIR_WEBVIEW2=$d/webview2-src"

