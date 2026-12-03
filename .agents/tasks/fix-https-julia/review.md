# Studio clients follow the server scheme; Julia reconnect reloads function files

Two commits on top of 5fac7fd. The first adds `Common/StudioEndpoint.h`, which detects whether the Studio server on port 5555 answers over HTTPS or HTTP (probing https first, then http, then falling back to `TaskPane.certPath/keyPath` in `neven-config.json`). All C++ clients now use it, and certificate validation stays on. The second adds `LanguageService::LoadFunctionFiles` and calls it after each of the four reconnect paths in `Call()`, so a restarted ControlJulia gets `C:\NEVEN\functions\*.jl` again and `J.ACP` stops returning `#VALOR!`.

Watch for: (1) the reconnect fix is not covered by a test that exercises `Call()` itself, only the loader (confirmed); (2) `reloading_` is a plain bool on a class with no locking (possible); (3) the reason ControlJulia dies 1-5 s after `xlAutoOpen` is still unknown, so the first J.* call after the death pays a reconnect plus a full reload (confirmed, acknowledged in diagnosis.md).

**Verdict**: APPROVED

## High-level view

Scheme detection lives in one header-only helper. Every WinHTTP and WebView2 client of 5555 asks it for the scheme instead of hard-coding `http`: the three Ribbon liveness checks, the Ribbon `show-taskpane` and `shutdown` POSTs, `RJ_TaskPaneOpen`, `RJ_AgenteIA`, and the four places in `RJ_IA_Contexto`. The WebView2 navigation filter now accepts both schemes on the Studio port. A grep of `src` finds no remaining plain-HTTP client of 5555. The external AI service and Pluto (port 1234) stay on HTTP on purpose.

The Julia fix follows the diagnosis: the user-function files were loaded only in `Init` and `NEVEN.Julia.Start`, never after the automatic reconnect inside `Call`. Reloading before the retry means the original call finds the function. Nothing is registered in Excel (INV-CORE-01 intact), and only existing services reconnect, so a disabled Julia is never started. `NEVEN.Julia.Start` now shares the helper.

ControlJulia needs no code change: c5175ca is already an ancestor of the base. The rebuild depends on the git-ignored `libjulia.lib`, regenerated from the versioned `.def`; the procedure is already in P4 and `ControlJulia/lib/rebuild-julia-lib.ps1`.

<details>
<summary>Issues (6)</summary>

1. **Reconnect path untested** (confirmed) — the two new tests call `LoadFunctionFiles` directly. Add a test where a mock service drops its connection and `Call()` reconnects, reloads, then retries, plus one showing a service not in `language_services_` is never started.
2. **`reloading_` not thread-safe or exception-safe** (possible) — `Call()` has no mutex, and the file-watcher thread also calls `ReadSourceFile`. Make it `std::atomic<bool>` and reset it with a scope guard.
3. **Reload result ignored** (likely) — `Call()` discards the count and any `ReadSourceFile` failure, so a partial reload is silent. Log the count and failures after a reconnect.
4. **Longer probe timeouts on UI threads** (likely) — the Ribbon liveness probe went from 300 ms to 1500 ms per scheme, so a hung server blocks Excel for up to 3 s per check. Pass a shorter timeout from the Ribbon call sites.
5. **Repeated scheme probing in `RJ_IA_Contexto`** (likely) — `StudioResolveHttps` runs up to three times per invocation, each a network probe. Resolve once and reuse the value.
6. **Config fallback parser is naive** (possible) — `StudioHttpsFromConfigFile` reads `NEVEN_HOME` while the rest of `RJ_IA_Contexto` hard-codes `C:\NEVEN`. It also does not expand `%VAR%` in cert paths or handle relative paths the way the server does. This is used only when no server answers.

</details>

<details>
<summary>Details</summary>

## Scheme probing in StudioEndpoint.h

The design avoids guessing: a live server is asked over HTTPS then HTTP, and the config is consulted only when nothing answers (for example, to pick the URL before Studio is launched). Validation is not weakened. If the server runs HTTPS with an untrusted certificate, both probes fail and the client reports the server as down, which is the correct fail-closed result. The 8 new tests cover URL building, the `WINHTTP_FLAG_SECURE` flag, the cert-path parser, the navigation policy and a closed port. They do not cover the live probe against a real HTTP or HTTPS listener, so the https-then-http order is verified only by reading.

Probe timeouts rose from 300 ms (Ribbon) and 500 ms (Core) to a uniform 1500 ms per scheme. With the server down both probes fail on connection refusal immediately, so the cost shows up only when a server accepts the connection and stalls. Ribbon handlers run on the Office UI thread.

In `RJ_IA_Contexto`, `StudioResolveHttps(5555)` is called when building the default URL, again in the not-enabled AI branch, and again before the POST. Each call probes the network. The wait loop correctly diverts to `StudioIsAlive` only when the check port is 5555, and the POST applies the secure flag only when `post_port == 5555`, so an external AI service on another port keeps plain HTTP.

## Function reload after reconnect in LanguageService::Call

`reconnected = reloading_` stops the nested `read-source-file` calls from triggering another reconnect, and `LoadFunctionFiles` refuses re-entry. The guard is a plain bool released at the end of the function, with no scope guard. `Call()` has no mutex, so a second thread (Excel recalculation threads or the file watcher) could observe the flag mid-reload and skip its own reconnect, then fail with "not connected". This is an edge case but cheap to close.

The reload runs for every engine that reconnects, not only Julia. R and Python now also re-source their function files after a restart, which matches what `Init` does for all connected services. The loop in `Init` stays duplicated rather than using the new helper; only `NEVEN.Julia.Start` was switched.

The fix repairs the symptom, not the death of ControlJulia. After a death, the first J.* call blocks while the process restarts, runs `startup.jl` and reads every `.jl` file. Whether that fits inside the per-call timeout on a cold Julia was not measured here.

## Tests

Covered: loader reads only valid files, skips directories, refuses nested reload, releases the guard, handles empty and missing directories; all Studio URL, flag, parser and policy logic. Not tested: `Call()` reconnect and retry ordering, a disabled engine staying stopped, any client against a live HTTPS server. The coder reports 438 of 438 passing and 4 unrelated failures in the Python suite caused by the running production server's mutex.

</details>

<details>
<summary>File map</summary>

- `src/Common/StudioEndpoint.h`: new scheme detection and URL helpers
- `src/Common/ViewerWindow.cc`: navigation filter accepts http and https
- `src/Core/include/language_service.h`, `src/Core/src/language_service.cc`: `LoadFunctionFiles`, reload after four reconnect paths
- `src/Core/src/basic_functions.cc`: Studio clients use the helper; `NEVEN.Julia.Start` uses the shared loader
- `src/Ribbon/ribbon_connect.h`: three liveness checks and two POSTs use the helper
- `src/tests/studio_endpoint_tests.cc`, `language_service_tests.cc`, `CMakeLists.txt`: new tests

Full diff: `git -C .worktrees\fix-https-julia diff 5fac7fd...HEAD`

</details>
