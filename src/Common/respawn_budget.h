/**
 * Copyright (c) 2026 RJ2XCL Project
 *
 * This file is part of RJ2XCL.
 *
 * RJ2XCL is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 */
#pragma once
#include <cstdint>
#include "Constants.h"

namespace rj2xcl {

/**
 * @brief Bounds how many times a language child process may be launched.
 *
 * One instance per LanguageService. Every launch (first start, ConnectLanguages
 * retry, reconnect after a broken pipe, user-initiated activation) goes through
 * Connect(), which consults this budget. Before this class existed the only
 * guard was a local flag inside LanguageService::Call(), so each nested call
 * (Initialize() calls Call()) started over and the child was relaunched without
 * limit.
 *
 * Pure logic (no Win32), so it is unit tested without Excel or a child process.
 */
class RespawnBudget {
public:
    RespawnBudget(int max_launches = Constants::kRespawnMaxLaunches,
                  uint32_t backoff_base_ms = Constants::kRespawnBackoffBaseMs,
                  uint32_t backoff_cap_ms = Constants::kRespawnBackoffCapMs)
        : max_launches_(max_launches), backoff_base_ms_(backoff_base_ms), backoff_cap_ms_(backoff_cap_ms) {}

    /** @brief True while another child may be launched. */
    bool CanLaunch() const { return launches_ < max_launches_; }

    /** @brief Records that a child was launched (successful or not). */
    void RecordLaunch() { ++launches_; }

    /** @brief A real (non-startup) call was answered: the child is healthy, start counting again. */
    void RecordHealthy() { launches_ = 0; }

    /** @brief Explicit user action (activation from the ribbon or a formula): fresh budget. */
    void Reset() { launches_ = 0; }

    /** @brief Launches since the last healthy answer or reset. */
    int launches() const { return launches_; }

    int max_launches() const { return max_launches_; }

    /**
     * @brief Delay to wait before the next launch: 0 before the first, then base, 2*base, 4*base... up to the cap.
     */
    uint32_t BackoffBeforeNextLaunchMs() const {
        if (launches_ <= 0) return 0;
        int shift = launches_ - 1 < 16 ? launches_ - 1 : 16;
        uint64_t ms = static_cast<uint64_t>(backoff_base_ms_) << shift;
        return ms < backoff_cap_ms_ ? static_cast<uint32_t>(ms) : backoff_cap_ms_;
    }

private:
    int launches_ = 0;
    int max_launches_;
    uint32_t backoff_base_ms_;
    uint32_t backoff_cap_ms_;
};

} // namespace rj2xcl
