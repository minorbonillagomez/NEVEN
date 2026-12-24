/**
 * Copyright (c) 2026 NEVEN Project
 *
 * Size-based log rotation shared by LogService (neven.log) and ChildProcessLog
 * (%TEMP%\control<name>.log).
 */
#pragma once
#include <string>
#include <cstdint>

namespace rj2xcl {

/**
 * @brief Rotates `path` into numbered backups: path -> path.1 -> path.2 ... path.<max_files>.
 *
 * The oldest backup is deleted. The live file must not be open for writing by the caller
 * (close it first, reopen afterwards). Failures to rename or delete are ignored: logging
 * must never raise.
 * @param path Live log file.
 * @param max_files Number of backups to keep (clamped to >= 1).
 */
void RotateLogFiles(const std::string& path, int max_files);

/**
 * @brief Rotates only when `path` exists and its size is at least `max_bytes`.
 * @return true if a rotation happened.
 */
bool RotateLogFilesIfLarger(const std::string& path, uint64_t max_bytes, int max_files);

/** @brief Size in bytes of `path`, or 0 if it does not exist. */
uint64_t LogFileSize(const std::string& path);

}  // namespace rj2xcl