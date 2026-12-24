/**
 * Copyright (c) 2026 NEVEN Project
 *
 * Log rotation (10 MB x 3 by default), INFO default level and the logging getters of ConfigService.
 */
#include <gtest/gtest.h>
#include <windows.h>
#include <fstream>
#include <sstream>
#include <string>
#include "LogService.h"
#include "ConfigService.h"
#include "log_rotation.h"

using namespace rj2xcl;

namespace {

std::string MakeTempDir() {
    char tmp[MAX_PATH];
    GetTempPathA(MAX_PATH, tmp);
    std::string dir = std::string(tmp) + "neven_logrot_" + std::to_string(GetCurrentProcessId()) + "_" + std::to_string(GetTickCount64());
    CreateDirectoryA(dir.c_str(), nullptr);
    return dir;
}

void RemoveDir(const std::string& dir) {
    WIN32_FIND_DATAA fd;
    HANDLE h = FindFirstFileA((dir + "\\*").c_str(), &fd);
    if (h != INVALID_HANDLE_VALUE) {
        do {
            if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) DeleteFileA((dir + "\\" + fd.cFileName).c_str());
        } while (FindNextFileA(h, &fd));
        FindClose(h);
    }
    RemoveDirectoryA(dir.c_str());
}

std::string ReadAll(const std::string& path) {
    std::ifstream f(path, std::ios::binary);
    std::stringstream ss;
    ss << f.rdbuf();
    return ss.str();
}

bool Exists(const std::string& path) { return GetFileAttributesA(path.c_str()) != INVALID_FILE_ATTRIBUTES; }

class LogRotationTest : public ::testing::Test {
protected:
    void SetUp() override { LogService::Instance().Close(); dir_ = MakeTempDir(); log_ = dir_ + "\\neven.log"; }
    void TearDown() override {
        LogService::Instance().Close();
        LogService::Instance().Configure(LogLevel::INFO_LVL, 10u * 1024u * 1024u, 3);
        RemoveDir(dir_);
    }
    std::string dir_, log_;
};

}  // namespace

TEST_F(LogRotationTest, KeepsAtMostNBackupsAndNewestDataStaysInTheLiveFile) {
    LogService::Instance().Configure(LogLevel::INFO_LVL, 4096, 3);
    LogService::Instance().Initialize(log_);
    for (int i = 0; i < 400; ++i) {
        LogService::Instance().Log(LogLevel::INFO_LVL, std::string("line-") + std::to_string(i) + std::string(80, 'x'));
    }
    LogService::Instance().Close();
    EXPECT_TRUE(Exists(log_));
    EXPECT_TRUE(Exists(log_ + ".1"));
    EXPECT_TRUE(Exists(log_ + ".2"));
    EXPECT_TRUE(Exists(log_ + ".3"));
    EXPECT_FALSE(Exists(log_ + ".4"));
    EXPECT_NE(ReadAll(log_).find("line-399"), std::string::npos);
    EXPECT_EQ(ReadAll(log_ + ".3").find("line-399"), std::string::npos);
    EXPECT_LE(LogFileSize(log_), 4096u + 200u);
}

TEST_F(LogRotationTest, RotateLogFilesShiftsAndDropsTheOldest) {
    for (const char* name : {"", ".1", ".2"}) {
        std::ofstream(log_ + name) << "gen" << (*name ? name : ".0");
    }
    RotateLogFiles(log_, 2);
    EXPECT_FALSE(Exists(log_));
    EXPECT_EQ(ReadAll(log_ + ".1"), "gen.0");
    EXPECT_EQ(ReadAll(log_ + ".2"), "gen.1");
    EXPECT_FALSE(Exists(log_ + ".3"));
}

TEST_F(LogRotationTest, InitializeRotatesAnOversizedFileFromAPreviousRun) {
    std::ofstream(log_) << std::string(5000, 'a');
    LogService::Instance().Configure(LogLevel::INFO_LVL, 4096, 3);
    LogService::Instance().Initialize(log_);
    LogService::Instance().Log(LogLevel::INFO_LVL, "fresh");
    LogService::Instance().Close();
    EXPECT_EQ(ReadAll(log_ + ".1"), std::string(5000, 'a'));
    EXPECT_NE(ReadAll(log_).find("fresh"), std::string::npos);
}

TEST_F(LogRotationTest, DebugIsSuppressedAtInfoAndEmittedAtDebug) {
    EXPECT_EQ(LogService::Instance().level(), LogLevel::INFO_LVL);   // default
    LogService::Instance().Initialize(log_);
    LogService::Instance().Log(LogLevel::DEBUG_LVL, "debug-hidden");
    LogService::Instance().Log(LogLevel::INFO_LVL, "info-shown");
    LogService::Instance().Configure(LogLevel::DEBUG_LVL, 10u * 1024u * 1024u, 3);
    LogService::Instance().Log(LogLevel::DEBUG_LVL, "debug-shown");
    LogService::Instance().Close();
    const std::string text = ReadAll(log_);
    EXPECT_EQ(text.find("debug-hidden"), std::string::npos);
    EXPECT_NE(text.find("info-shown"), std::string::npos);
    EXPECT_NE(text.find("debug-shown"), std::string::npos);
}

TEST(LogConfigGettersTest, DefaultsWhenConfigIsEmpty) {
    auto& c = ConfigService::Instance();
    EXPECT_EQ(c.GetLogLevel(), LogLevel::INFO_LVL);
    EXPECT_EQ(c.GetLogMaxBytes(), 10485760u);
    EXPECT_EQ(c.GetLogMaxFiles(), 3);
}

TEST(LogConfigGettersTest, BadValuesAreClamped) {
    EXPECT_EQ(ConfigService::ClampLogMaxBytes(0), 10485760u);
    EXPECT_EQ(ConfigService::ClampLogMaxBytes(-5), 10485760u);
    EXPECT_EQ(ConfigService::ClampLogMaxBytes(100), 65536u);
    EXPECT_EQ(ConfigService::ClampLogMaxBytes(2000000), 2000000u);
    EXPECT_EQ(ConfigService::ClampLogMaxBytes(2147483647), 1073741824u);
    EXPECT_EQ(ConfigService::ClampLogMaxFiles(0), 3);
    EXPECT_EQ(ConfigService::ClampLogMaxFiles(-1), 3);
    EXPECT_EQ(ConfigService::ClampLogMaxFiles(99), 20);
    EXPECT_EQ(ConfigService::ClampLogMaxFiles(5), 5);
    EXPECT_EQ(ConfigService::ParseLogLevel("DEBUG"), LogLevel::DEBUG_LVL);
    EXPECT_EQ(ConfigService::ParseLogLevel("Warning"), LogLevel::WARNING_LVL);
    EXPECT_EQ(ConfigService::ParseLogLevel("error"), LogLevel::ERROR_LVL);
    EXPECT_EQ(ConfigService::ParseLogLevel("info"), LogLevel::INFO_LVL);
    EXPECT_EQ(ConfigService::ParseLogLevel("garbage"), LogLevel::INFO_LVL);
    EXPECT_EQ(ConfigService::ParseLogLevel(""), LogLevel::INFO_LVL);
}