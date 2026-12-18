/**
 * Pruebas de julia_env.h: resolucion del Julia de NEVEN (D5) y deteccion de
 * Pluto en el entorno @pluto. No necesitan Julia, Excel ni red.
 */
#include <gtest/gtest.h>
#include <windows.h>
#include <map>
#include <string>
#include <vector>
#include "julia_env.h"
#include "DiscoveryService.h"
#include "PlutoManager.h"

using namespace rj2xcl::julia_env;

namespace {
std::string TempDir(const char* leaf) {
  char tmp[MAX_PATH];
  GetTempPathA(MAX_PATH, tmp);
  std::string d = std::string(tmp) + leaf;
  CreateDirectoryA(d.c_str(), nullptr);
  return d;
}
}  // namespace

// ─── Julia que manda: NEVEN.Julia.home ────────────────────────────────────

TEST(JuliaEnvTests, BinDirAndExeComeFromHome) {
  EXPECT_EQ(JuliaBinDirFromHome("C:\\j\\julia-1.12.6"), "C:\\j\\julia-1.12.6\\bin");
  EXPECT_EQ(JuliaBinDirFromHome("C:\\j\\julia-1.12.6\\"), "C:\\j\\julia-1.12.6\\bin");
  EXPECT_EQ(JuliaExeFromHome("C:\\j\\julia-1.12.6/"), "C:\\j\\julia-1.12.6\\bin\\julia.exe");
  EXPECT_EQ(JuliaBinDirFromHome(""), "");
  EXPECT_EQ(JuliaExeFromHome(""), "");
}

TEST(JuliaEnvTests, PlutoManagerResolvesJuliaFromConfiguredHome) {
  // El override existente gana sobre la heuristica (mismo camino que ControlJulia).
  std::string home = TempDir("neven_julia_home_test");
  auto best = rj2xcl::DiscoveryService::Instance().GetBestVersion("Julia", "", home);
  EXPECT_EQ(best.version, "Override");
  EXPECT_EQ(JuliaExeFromHome(best.home_path), home + "\\bin\\julia.exe");
  RemoveDirectoryA(home.c_str());
}

TEST(JuliaEnvTests, ScopedEnvVarSetsAndRestoresPreviousValue) {
  SetEnvironmentVariableA("NEVEN_TEST_JBD", "usuario");
  {
    ScopedEnvVar s("NEVEN_TEST_JBD", "C:\\juliaup\\bin");
    EXPECT_EQ(GetEnvDynamic("NEVEN_TEST_JBD"), "C:\\juliaup\\bin");
  }
  EXPECT_EQ(GetEnvDynamic("NEVEN_TEST_JBD"), "usuario");
  SetEnvironmentVariableA("NEVEN_TEST_JBD", nullptr);
}

TEST(JuliaEnvTests, ScopedEnvVarRemovesVariableThatDidNotExist) {
  SetEnvironmentVariableA("NEVEN_TEST_JBD2", nullptr);
  {
    ScopedEnvVar s("NEVEN_TEST_JBD2", "x");
    EXPECT_EQ(GetEnvDynamic("NEVEN_TEST_JBD2"), "x");
  }
  EXPECT_EQ(::GetEnvironmentVariableA("NEVEN_TEST_JBD2", nullptr, 0), 0u);
}

TEST(JuliaEnvTests, ScopedEnvVarWithEmptyValueLeavesEnvironmentUntouched) {
  SetEnvironmentVariableA("NEVEN_TEST_JBD3", "previo");
  {
    ScopedEnvVar s("NEVEN_TEST_JBD3", "");
    EXPECT_EQ(GetEnvDynamic("NEVEN_TEST_JBD3"), "previo");
  }
  EXPECT_EQ(GetEnvDynamic("NEVEN_TEST_JBD3"), "previo");
  SetEnvironmentVariableA("NEVEN_TEST_JBD3", nullptr);
}

// ─── bindir de ControlJulia sin MAX_PATH ──────────────────────────────────

TEST(JuliaEnvTests, ReadEnvWithHandlesLongValueAndMissingVariable) {
  std::string big(5000, 'a');
  auto getter = [&](char* buf, DWORD size) -> DWORD {
    if (!buf || size <= big.size()) return static_cast<DWORD>(big.size() + 1);
    memcpy(buf, big.c_str(), big.size() + 1);
    return static_cast<DWORD>(big.size());
  };
  EXPECT_EQ(ReadEnvWith(getter), big);
  auto missing = [](char*, DWORD) -> DWORD { return 0; };
  EXPECT_EQ(ReadEnvWith(missing), "");
}

TEST(JuliaEnvTests, GetEnvDynamicReadsValuesLongerThanMaxPath) {
  std::string big = "C:\\primero;" + std::string(3000, 'x');
  SetEnvironmentVariableA("NEVEN_TEST_LONG", big.c_str());
  EXPECT_EQ(GetEnvDynamic("NEVEN_TEST_LONG"), big);
  EXPECT_EQ(FirstPathEntry(GetEnvDynamic("NEVEN_TEST_LONG")), "C:\\primero");
  SetEnvironmentVariableA("NEVEN_TEST_LONG", nullptr);
  EXPECT_EQ(GetEnvDynamic("NEVEN_TEST_LONG"), "");
}

TEST(JuliaEnvTests, ChooseBindirPrefersLoadedModuleThenEnvThenPath) {
  EXPECT_EQ(ChooseJuliaBindir("C:\\m\\bin", "C:\\e\\bin", "C:\\p\\bin;C:\\q"), "C:\\m\\bin");
  EXPECT_EQ(ChooseJuliaBindir("", "C:\\e\\bin", "C:\\p\\bin;C:\\q"), "C:\\e\\bin");
  EXPECT_EQ(ChooseJuliaBindir("", "", "C:\\p\\bin;C:\\q"), "C:\\p\\bin");
  EXPECT_EQ(ChooseJuliaBindir("", "", ""), "");
}

TEST(JuliaEnvTests, LoadedModuleDirComesFromTheLoadedModule) {
  char sysdir[MAX_PATH];
  GetSystemDirectoryA(sysdir, MAX_PATH);
  std::string d = LoadedModuleDir("kernel32.dll");
  EXPECT_FALSE(d.empty());
  EXPECT_EQ(_stricmp(d.c_str(), sysdir), 0);
  EXPECT_EQ(LoadedModuleDir("neven_modulo_inexistente.dll"), "");
}

// ─── Pluto ausente en @pluto ──────────────────────────────────────────────

TEST(PlutoEnvTests, ProjectTomlDetection) {
  EXPECT_TRUE(ProjectTomlDeclaresPluto("[deps]\nPluto = \"c3e4b0f8-55cb-11ea-2926-15256bba5781\"\n"));
  EXPECT_TRUE(ProjectTomlDeclaresPluto("[deps]\r\nPluto=\"c3e4\"\r\n"));
  EXPECT_FALSE(ProjectTomlDeclaresPluto(""));
  EXPECT_FALSE(ProjectTomlDeclaresPluto("[deps]\nPlutoUI = \"abc\"\n"));
  EXPECT_FALSE(ProjectTomlDeclaresPluto("[compat]\nPluto = \"1\"\n"));
  EXPECT_FALSE(ProjectTomlDeclaresPluto("[deps]\n# Pluto = \"x\"\n"));
}

TEST(PlutoEnvTests, DepotRootsFollowJuliaDepotPath) {
  EXPECT_EQ(DepotRoots("", "C:\\Users\\u"), std::vector<std::string>{"C:\\Users\\u\\.julia"});
  EXPECT_EQ(DepotRoots("D:\\tmp;C:\\Users\\u\\.julia", "C:\\Users\\x"),
            (std::vector<std::string>{"D:\\tmp", "C:\\Users\\u\\.julia"}));
  EXPECT_EQ(DepotRoots("D:\\tmp;", "C:\\Users\\u"),
            (std::vector<std::string>{"D:\\tmp", "C:\\Users\\u\\.julia"}));
}

TEST(PlutoEnvTests, StatusFromEnvironmentFiles) {
  std::map<std::string, std::string> files;
  auto reader = [&](const std::string& p, std::string* out) {
    auto it = files.find(p);
    if (it == files.end()) return false;
    *out = it->second;
    return true;
  };
  std::vector<std::string> depots = {"D:\\tmp", "C:\\u\\.julia"};
  EXPECT_EQ(CheckPlutoEnvironment(depots, reader), PlutoEnvStatus::NoEnvironment);

  files["C:\\u\\.julia\\environments\\pluto\\Project.toml"] = "[deps]\nPluto = \"c3e4\"\n";
  EXPECT_EQ(CheckPlutoEnvironment(depots, reader), PlutoEnvStatus::Installed);

  // el primer depot con entorno @pluto manda, como en Julia
  files["D:\\tmp\\environments\\pluto\\Project.toml"] = "[deps]\nJSON = \"682c\"\n";
  EXPECT_EQ(CheckPlutoEnvironment(depots, reader), PlutoEnvStatus::NoPlutoPackage);
}

TEST(PlutoEnvTests, StatusReadsRealFiles) {
  std::string depot = TempDir("neven_pluto_env_test");
  std::string envdir = depot + "\\environments";
  CreateDirectoryA(envdir.c_str(), nullptr);
  envdir += "\\pluto";
  CreateDirectoryA(envdir.c_str(), nullptr);
  std::vector<std::string> depots = {depot};
  EXPECT_EQ(CheckPlutoEnvironment(depots, ReadTextFile), PlutoEnvStatus::NoEnvironment);
  std::string toml = envdir + "\\Project.toml";
  HANDLE h = CreateFileA(toml.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
  ASSERT_NE(h, INVALID_HANDLE_VALUE);
  const char* body = "[deps]\nPluto = \"c3e4\"\n";
  DWORD w = 0;
  WriteFile(h, body, static_cast<DWORD>(strlen(body)), &w, nullptr);
  CloseHandle(h);
  EXPECT_EQ(CheckPlutoEnvironment(depots, ReadTextFile), PlutoEnvStatus::Installed);
  DeleteFileA(toml.c_str());
  RemoveDirectoryA(envdir.c_str());
  RemoveDirectoryA((depot + "\\environments").c_str());
  RemoveDirectoryA(depot.c_str());
}

TEST(PlutoEnvTests, MissingMessageHasExactCommandAndUserResponsibility) {
  std::string m = PlutoMissingMessage();
  EXPECT_NE(m.find("julia --project=@pluto -e \"import Pkg; Pkg.add(\\\"Pluto\\\"); Pkg.precompile()\""),
            std::string::npos);
  EXPECT_NE(m.find("NEVEN no instala paquetes de Julia"), std::string::npos);
  EXPECT_NE(m.find("responsabilidad del usuario"), std::string::npos);
  EXPECT_NE(m.find("Cierre Excel"), std::string::npos);
  EXPECT_NE(m.find("150 segundos"), std::string::npos);
  for (unsigned char c : m) EXPECT_LT(c, 128);  // ASCII: se muestra en una celda
}

TEST(PlutoEnvTests, RibbonCommandNotifiesTheMissingMessageOnce) {
  // Boton "Pluto.jl" de la cinta: el comando no tiene celda donde mostrar el resultado, asi que el
  // mensaje con el comando de instalacion se entrega a notify (MessageBox en el XLL).
  int calls = 0;
  std::string title, text;
  auto notify = [&](const std::string& t, const std::string& m) { ++calls; title = t; text = m; };
  EXPECT_TRUE(NotifyIfPlutoMissing(PlutoMissingMessage(), notify));
  EXPECT_EQ(calls, 1);
  EXPECT_EQ(text, PlutoMissingMessage());
  EXPECT_NE(text.find(PlutoInstallCommand()), std::string::npos);
  EXPECT_FALSE(title.empty());
}
TEST(PlutoEnvTests, RibbonCommandDoesNotNotifyOtherResults) {
  int calls = 0;
  auto notify = [&](const std::string&, const std::string&) { ++calls; };
  EXPECT_FALSE(NotifyIfPlutoMissing("Pluto started on port 1234", notify));
  EXPECT_FALSE(NotifyIfPlutoMissing("Pluto already running on port 1234", notify));
  EXPECT_FALSE(NotifyIfPlutoMissing("", notify));
  EXPECT_FALSE(NotifyIfPlutoMissing(PlutoMissingMessage(), nullptr));  // sin callback: no falla
  EXPECT_EQ(calls, 0);
}
TEST(PlutoEnvTests, StartPlutoNotifyingWithoutJuliaDoesNotShowThePlutoMessage) {
  // En el proceso de tests PlutoManager::Initialize() no se llama: sin Julia el resultado es el mensaje
  // de Julia, no el de Pluto, y el MessageBox de Pluto no debe salir.
  int calls = 0;
  std::string result = rj2xcl::PlutoManager::Instance().StartPlutoNotifying(
      [&](const std::string&, const std::string&) { ++calls; });
  EXPECT_EQ(calls, 0);
  EXPECT_FALSE(IsPlutoMissingMessage(result));
  EXPECT_EQ(result, rj2xcl::PlutoManager::Instance().StartPluto());
}
TEST(PlutoEnvTests, PlutoManagerReportsMissingPlutoFromProcessDepots) {
  // Contrato que usara la etapa 1: vacio si Pluto esta en @pluto; si no, el mensaje con el comando.
  std::string depot = TempDir("neven_pluto_mgr_test");
  std::string envdir = depot + "\\environments";
  CreateDirectoryA(envdir.c_str(), nullptr);
  envdir += "\\pluto";
  std::string previous = GetEnvDynamic("JULIA_DEPOT_PATH");
  bool had_previous = ::GetEnvironmentVariableA("JULIA_DEPOT_PATH", nullptr, 0) > 0;
  SetEnvironmentVariableA("JULIA_DEPOT_PATH", depot.c_str());

  std::string missing = rj2xcl::PlutoManager::Instance().PlutoMissingMessage();
  EXPECT_EQ(missing, PlutoMissingMessage());

  CreateDirectoryA(envdir.c_str(), nullptr);
  std::string toml = envdir + "\\Project.toml";
  HANDLE h = CreateFileA(toml.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
  ASSERT_NE(h, INVALID_HANDLE_VALUE);
  const char* body = "[deps]\nPluto = \"c3e4\"\n";
  DWORD w = 0;
  WriteFile(h, body, static_cast<DWORD>(strlen(body)), &w, nullptr);
  CloseHandle(h);
  EXPECT_EQ(rj2xcl::PlutoManager::Instance().PlutoMissingMessage(), "");

  SetEnvironmentVariableA("JULIA_DEPOT_PATH", had_previous ? previous.c_str() : nullptr);
  DeleteFileA(toml.c_str());
  RemoveDirectoryA(envdir.c_str());
  RemoveDirectoryA((depot + "\\environments").c_str());
  RemoveDirectoryA(depot.c_str());
}