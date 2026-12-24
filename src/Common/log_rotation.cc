/**
 * Copyright (c) 2026 NEVEN Project
 *
 * Size-based log rotation. See log_rotation.h.
 */
#include "log_rotation.h"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>

namespace rj2xcl {

uint64_t LogFileSize(const std::string& path) {
    WIN32_FILE_ATTRIBUTE_DATA info;
    if (!GetFileAttributesExA(path.c_str(), GetFileExInfoStandard, &info)) return 0;
    return (static_cast<uint64_t>(info.nFileSizeHigh) << 32) | info.nFileSizeLow;
}

void RotateLogFiles(const std::string& path, int max_files) {
    if (max_files < 1) max_files = 1;
    DeleteFileA((path + "." + std::to_string(max_files)).c_str());
    for (int i = max_files - 1; i >= 1; --i) {
        MoveFileExA((path + "." + std::to_string(i)).c_str(),
                    (path + "." + std::to_string(i + 1)).c_str(), MOVEFILE_REPLACE_EXISTING);
    }
    MoveFileExA(path.c_str(), (path + ".1").c_str(), MOVEFILE_REPLACE_EXISTING);
}

bool RotateLogFilesIfLarger(const std::string& path, uint64_t max_bytes, int max_files) {
    if (path.empty() || LogFileSize(path) < max_bytes) return false;
    RotateLogFiles(path, max_files);
    return true;
}

}  // namespace rj2xcl