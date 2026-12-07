/**
 * Copyright (c) 2026 NEVEN Project
 *
 * Build verification tests for MSVC security compilation flags.
 * Validates that the root CMakeLists.txt declares /GS, /guard:cf,
 * /DYNAMICBASE, and /NXCOMPAT so all targets inherit these protections.
 *
 * Validates: Requirements 4.1, 4.2, 4.3
 */

#include <gtest/gtest.h>
#include <fstream>
#include <string>
#include <sstream>

class BuildVerificationTests : public ::testing::Test {
protected:
    void SetUp() override {
        // Read the root CMakeLists.txt content once for all tests.
        // CMAKE_SOURCE_DIR is the project root; the test binary runs from
        // the build tree, so we use a relative path that works from the
        // typical build directory layout (build/<config>/ or build/).
        // We try several candidate paths to be resilient across build configs.
        const std::string candidates[] = {
            CMAKE_SOURCE_DIR "/CMakeLists.txt",  // Defined via CMake
        };

        for (const auto& path : candidates) {
            std::ifstream file(path);
            if (file.is_open()) {
                std::ostringstream ss;
                ss << file.rdbuf();
                cmake_content_ = ss.str();
                file.close();
                return;
            }
        }

        // If CMAKE_SOURCE_DIR macro isn't available, try relative fallbacks
        const std::string fallbacks[] = {
            "../../CMakeLists.txt",
            "../../../CMakeLists.txt",
            "../CMakeLists.txt",
            "CMakeLists.txt",
        };

        for (const auto& path : fallbacks) {
            std::ifstream file(path);
            if (file.is_open()) {
                std::ostringstream ss;
                ss << file.rdbuf();
                cmake_content_ = ss.str();
                file.close();
                return;
            }
        }
    }

    /**
     * @brief Checks if the CMakeLists.txt content contains a given flag string.
     */
    bool ContainsFlag(const std::string& flag) const {
        return cmake_content_.find(flag) != std::string::npos;
    }

    std::string cmake_content_;
};

// Requirement 4.1: /GS (buffer security check / stack canaries)
TEST_F(BuildVerificationTests, CMakeListsContainsGSFlag) {
    ASSERT_FALSE(cmake_content_.empty())
        << "Could not read root CMakeLists.txt — verify CMAKE_SOURCE_DIR is set";
    EXPECT_TRUE(ContainsFlag("/GS"))
        << "Root CMakeLists.txt must declare /GS (buffer security check)";
}

// Requirement 4.2: /guard:cf (Control Flow Guard)
TEST_F(BuildVerificationTests, CMakeListsContainsGuardCFFlag) {
    ASSERT_FALSE(cmake_content_.empty())
        << "Could not read root CMakeLists.txt — verify CMAKE_SOURCE_DIR is set";
    EXPECT_TRUE(ContainsFlag("/guard:cf"))
        << "Root CMakeLists.txt must declare /guard:cf (Control Flow Guard)";
}

// Requirement 4.3: /DYNAMICBASE (ASLR)
TEST_F(BuildVerificationTests, CMakeListsContainsDynamicBaseFlag) {
    ASSERT_FALSE(cmake_content_.empty())
        << "Could not read root CMakeLists.txt — verify CMAKE_SOURCE_DIR is set";
    EXPECT_TRUE(ContainsFlag("/DYNAMICBASE"))
        << "Root CMakeLists.txt must declare /DYNAMICBASE (ASLR)";
}

// Requirement 4.3: /NXCOMPAT (DEP — Data Execution Prevention)
TEST_F(BuildVerificationTests, CMakeListsContainsNXCompatFlag) {
    ASSERT_FALSE(cmake_content_.empty())
        << "Could not read root CMakeLists.txt — verify CMAKE_SOURCE_DIR is set";
    EXPECT_TRUE(ContainsFlag("/NXCOMPAT"))
        << "Root CMakeLists.txt must declare /NXCOMPAT (DEP)";
}

// A-06: the flag in CMakeLists is not enough (compile-only /guard:cf left the XLL
// without CFG). Read DllCharacteristics from the built NEVEN64.xll itself.
// Skipped when the XLL has not been built yet.
#include <cstdint>
#include <vector>
#ifdef NEVEN_XLL_PATH
TEST(BuiltBinaryVerification, XllDllCharacteristicsHasGuardCfDynamicBaseNxCompat) {
    std::ifstream f(NEVEN_XLL_PATH, std::ios::binary);
    if (!f.is_open()) GTEST_SKIP() << "NEVEN64.xll not built: " << NEVEN_XLL_PATH;
    std::vector<unsigned char> h(4096);
    f.read(reinterpret_cast<char*>(h.data()), static_cast<std::streamsize>(h.size()));
    ASSERT_GT(f.gcount(), 0x100);
    ASSERT_EQ(h[0], 'M');
    ASSERT_EQ(h[1], 'Z');
    uint32_t pe = h[0x3C] | (h[0x3D] << 8) | (h[0x3E] << 16) | (static_cast<uint32_t>(h[0x3F]) << 24);
    ASSERT_LT(pe + 24 + 72, h.size());
    ASSERT_EQ(std::string(reinterpret_cast<char*>(&h[pe]), 4), std::string("PE\0\0", 4));
    // optional header starts at pe+24; DllCharacteristics is at offset 70
    uint16_t dc = static_cast<uint16_t>(h[pe + 24 + 70] | (h[pe + 24 + 71] << 8));
    EXPECT_NE(dc & 0x0040, 0) << "DYNAMIC_BASE missing, DllCharacteristics=0x" << std::hex << dc;
    EXPECT_NE(dc & 0x0100, 0) << "NX_COMPAT missing, DllCharacteristics=0x" << std::hex << dc;
    EXPECT_NE(dc & 0x4000, 0) << "GUARD_CF missing in NEVEN64.xll, DllCharacteristics=0x" << std::hex << dc;
}
#endif