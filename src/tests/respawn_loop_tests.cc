// Bounded child relaunch (ControlJulia respawn loop, 18-12 09:12 and 09:26).
//
// The real LanguageService::Connect/Call/ReconnectChild run here. Only the child
// process is replaced: StartChildProcess creates a Named Pipe server that plays the
// child and dies right after the client connects, which is what ControlJulia.exe
// does with an empty JULIA_DEPOT_PATH (JuliaInit fails after the first pipe is up).
// No Excel, R, Julia or real child process is involved.
#include <gtest/gtest.h>
#include <atomic>
#include <thread>
#include <vector>
#include "language_service.h"
#include "callback_info.h"
#include "com_object_map.h"
#include "respawn_budget.h"
#include "json11/json11.hpp"

namespace rj2xcl {

// ---- RespawnBudget: pure policy ----

TEST(RespawnBudgetTest, BackoffDoublesFromOneSecondAndStopsAtTheCap) {
    RespawnBudget b(6, 1000, 8000);
    std::vector<uint32_t> waits;
    for (int i = 0; i < 6; ++i) { waits.push_back(b.BackoffBeforeNextLaunchMs()); b.RecordLaunch(); }
    EXPECT_EQ(waits, (std::vector<uint32_t>{0, 1000, 2000, 4000, 8000, 8000}));
}

TEST(RespawnBudgetTest, DefaultsAllowFourLaunchesWithOneTwoFourSecondBackoff) {
    RespawnBudget b;
    std::vector<uint32_t> waits;
    int launched = 0;
    while (b.CanLaunch()) { waits.push_back(b.BackoffBeforeNextLaunchMs()); b.RecordLaunch(); ++launched; }
    EXPECT_EQ(launched, 4);
    EXPECT_EQ(waits, (std::vector<uint32_t>{0, 1000, 2000, 4000}));
}

TEST(RespawnBudgetTest, HealthyAnswerAndExplicitResetRestoreTheBudget) {
    RespawnBudget b;
    while (b.CanLaunch()) b.RecordLaunch();
    EXPECT_FALSE(b.CanLaunch());
    b.RecordHealthy();
    EXPECT_TRUE(b.CanLaunch());
    EXPECT_EQ(b.BackoffBeforeNextLaunchMs(), 0u);
    b.RecordLaunch(); b.RecordLaunch();
    b.Reset();
    EXPECT_EQ(b.launches(), 0);
}

TEST(RespawnBudgetTest, WatchdogOutlastsAColdDepotJuliaStart) {
    // Empty depot recompiling took ~80-86 s on 18-12; the child must not be replaced before that.
    EXPECT_GE(Constants::kChildStartupWatchdogMs, 2u * 86'000u);
}

// ---- The old control flow, as a model ----

namespace {
// Before the fix: Call() kept `reconnected` as a local, Initialize() called Call() again,
// so every nested Call had a fresh guard and relaunched the child again.
struct LegacyCallModel {
    int launches = 0;
    int cap;                       // only here so the test terminates
    explicit LegacyCallModel(int c) : cap(c) {}
    void Call() {
        bool reconnected = false;  // local guard: reset on every nested call
        if (!reconnected) {
            if (++launches >= cap) return;
            Initialize();
            reconnected = true;
        }
    }
    void Initialize() { Call(); }  // startup script goes through Call()
};
}  // namespace

TEST(RespawnLoopReproduction, LegacyLocalGuardRelaunchesUntilSomethingElseStopsIt) {
    LegacyCallModel m(1000);
    m.Call();
    EXPECT_EQ(m.launches, 1000);   // nothing in the control flow stops it earlier
}

// ---- Real LanguageService against a child that dies at startup ----

namespace {

class DyingChildService : public LanguageService {
public:
    DyingChildService(CallbackInfo &cb, COMObjectMap &map)
        : LanguageService(cb, map, 0, json11::Json::object{}, "", json11::Json::object{}) {
        pipe_name_ = "NEVEN-RESPAWN-TEST-" + std::to_string(GetCurrentProcessId());   // empty for an unconfigured descriptor
        job_handle_.reset(CreateEventA(nullptr, TRUE, FALSE, nullptr));  // any valid handle: Connect only duplicates it
    }
    ~DyingChildService() {
        for (auto &t : servers_) if (t.joinable()) t.join();
    }

    std::atomic<int> launches{0};
    std::vector<DWORD> backoffs;
    ULONGLONG now = 1'000'000;
    bool child_alive = false;        // pretend the last child is still running
    bool die_after_connect = true;   // false: nobody ever answers, the child just exits

    void SetLaunchTick(ULONGLONG t) { child_launch_tick_ = t; }
    HealthStatus health() const { return health_status_; }

    // Same shape as production: Initialize() sends a startup script bigger than the pipe buffer through Call().
    void Initialize() override {
        if (!connected_) return;
        RJ2XCLBuffers::CallResponse call, response;
        call.set_wait(false);
        auto code = call.mutable_code();
        for (int i = 0; i < 200; ++i) code->add_line(std::string(70, 'x'));   // ~14 KB > 4 KB pipe buffer
        code->set_startup(true);
        Call(response, call);
    }

    int StartChildProcess(HANDLE) override {
        ++launches;
        std::string full = "\\\\.\\pipe\\" + pipe_name_;
        HANDLE srv = CreateNamedPipeA(full.c_str(), PIPE_ACCESS_DUPLEX,
                                      PIPE_TYPE_MESSAGE | PIPE_READMODE_MESSAGE | PIPE_WAIT, 1, 4096, 4096, 0, nullptr);
        if (srv == INVALID_HANDLE_VALUE) return (int)GetLastError();
        servers_.emplace_back([srv]() {
            if (ConnectNamedPipe(srv, nullptr) || GetLastError() == ERROR_PIPE_CONNECTED) {
                Sleep(100);        // the child dies while the client is writing the startup script
            }
            CloseHandle(srv);
        });
        return 0;
    }

protected:
    ULONGLONG NowMs() override { return now; }
    void BackoffSleep(DWORD ms) override { backoffs.push_back(ms); }
    bool ChildStillRunning() override { return child_alive; }

private:
    std::vector<std::thread> servers_;
};

class RespawnLoopTest : public ::testing::Test {
protected:
    CallbackInfo cb_info_;
    COMObjectMap map_;

    static RJ2XCLBuffers::CallResponse Ping() {
        RJ2XCLBuffers::CallResponse call;
        call.set_wait(true);
        call.mutable_function_call()->set_function("ping");
        call.mutable_function_call()->set_target(RJ2XCLBuffers::CallTarget::system);
        return call;
    }
};

}  // namespace

TEST_F(RespawnLoopTest, ChildThatDiesAtStartupIsRelaunchedAtMostFourTimesThenUnavailable) {
    DyingChildService svc(cb_info_, map_);

    // Excel startup: ConnectLanguages -> InitializeConnectedLanguages
    svc.Connect(nullptr);
    ASSERT_TRUE(svc.connected());
    svc.Initialize();

    // Afterwards every J.* call from the sheet hits the same dead engine.
    for (int i = 0; i < 25; ++i) {
        RJ2XCLBuffers::CallResponse call = Ping(), response;
        svc.Call(response, call);
        EXPECT_TRUE(response.has_err()) << "call " << i;
    }

    EXPECT_EQ(svc.launches.load(), 4);                       // not 346, not 93
    EXPECT_EQ(svc.child_launches(), 4);
    EXPECT_EQ(svc.health(), HealthStatus::Unavailable);
    EXPECT_FALSE(svc.connected());
    EXPECT_EQ(svc.backoffs, (std::vector<DWORD>{1000, 2000, 4000}));

    RJ2XCLBuffers::CallResponse call = Ping(), response;
    svc.Call(response, call);
    EXPECT_NE(response.err().find("unavailable"), std::string::npos) << response.err();
    EXPECT_EQ(svc.launches.load(), 4);                       // still four
}

TEST_F(RespawnLoopTest, NestedCallInsideInitializeNeverLaunchesAnotherChild) {
    DyingChildService svc(cb_info_, map_);
    svc.Connect(nullptr);
    ASSERT_TRUE(svc.connected());
    svc.Initialize();   // one Initialize: at most one replacement child, no recursion
    EXPECT_LE(svc.launches.load(), 2);
}

TEST_F(RespawnLoopTest, ConnectItselfRefusesToLaunchOnceTheBudgetIsSpent) {
    // BackgroundConnector, ConnectLanguages and NEVEN_IniciarJulia call Connect() directly.
    DyingChildService svc(cb_info_, map_);
    for (int i = 0; i < 4; ++i) { svc.Connect(nullptr); }
    EXPECT_EQ(svc.launches.load(), 4);
    svc.Connect(nullptr);
    svc.Connect(nullptr);
    EXPECT_EQ(svc.launches.load(), 4);
    EXPECT_EQ(svc.health(), HealthStatus::Unavailable);
}

TEST_F(RespawnLoopTest, ExplicitUserActivationStartsWithAFreshBudget) {
    DyingChildService svc(cb_info_, map_);
    for (int i = 0; i < 6; ++i) svc.Connect(nullptr);
    ASSERT_EQ(svc.launches.load(), 4);
    svc.ResetRespawnBudget();                                // NEVEN.iniciar.J
    svc.Connect(nullptr);
    EXPECT_EQ(svc.launches.load(), 5);
}

TEST_F(RespawnLoopTest, SlowButAliveChildIsNeverReplacedInsideTheStartupWindow) {
    DyingChildService svc(cb_info_, map_);
    svc.child_alive = true;                                  // Julia recompiling a cold depot
    svc.SetLaunchTick(svc.now);

    for (ULONGLONG elapsed : {1'000ull, 60'000ull, 86'000ull, 179'000ull}) {
        svc.now = 1'000'000 + elapsed;
        RJ2XCLBuffers::CallResponse call = Ping(), response;
        svc.Call(response, call);
        EXPECT_NE(response.err().find("still starting"), std::string::npos) << elapsed << ": " << response.err();
    }
    EXPECT_EQ(svc.launches.load(), 0);
    EXPECT_TRUE(svc.backoffs.empty());
    EXPECT_NE(svc.health(), HealthStatus::Unavailable);

    // Past the watchdog it is declared dead and replaced, still inside the budget.
    svc.now = 1'000'000 + Constants::kChildStartupWatchdogMs + 1;
    svc.child_alive = false;
    RJ2XCLBuffers::CallResponse call = Ping(), response;
    svc.Call(response, call);
    EXPECT_EQ(svc.launches.load(), 1);
}

TEST_F(RespawnLoopTest, ShutdownNeverRelaunchesTheChild) {
    // Excel closing: the child is gone, Shutdown() sends "shutdown" through Call(), the pipe is broken.
    DyingChildService svc(cb_info_, map_);
    svc.Connect(nullptr);
    ASSERT_TRUE(svc.connected());
    ASSERT_EQ(svc.launches.load(), 1);
    Sleep(400);   // the child has died by now: the pipe is broken when Shutdown() writes to it
    svc.Shutdown();
    EXPECT_EQ(svc.launches.load(), 1);
    EXPECT_TRUE(svc.backoffs.empty());
    EXPECT_FALSE(svc.connected());
}

TEST_F(RespawnLoopTest, CallAndConnectAfterShutdownNeverLaunch) {
    DyingChildService svc(cb_info_, map_);
    svc.Connect(nullptr);
    Sleep(400);
    svc.Shutdown();
    for (int i = 0; i < 3; ++i) {
        RJ2XCLBuffers::CallResponse call = Ping(), response;
        svc.Call(response, call);
        EXPECT_TRUE(response.has_err());
    }
    svc.Connect(nullptr);
    EXPECT_EQ(svc.launches.load(), 1);
    EXPECT_TRUE(svc.backoffs.empty());
}

TEST_F(RespawnLoopTest, WithoutShutdownABrokenPipeStillRelaunches) {
    // Guard for fix-julia-respawn-loop: the shutdown rule must not disable normal recovery.
    DyingChildService svc(cb_info_, map_);
    svc.Connect(nullptr);
    ASSERT_TRUE(svc.connected());
    svc.Initialize();
    EXPECT_GE(svc.launches.load(), 2);
    EXPECT_FALSE(svc.backoffs.empty());
}
}  // namespace rj2xcl
