#pragma once
// Resolucion del Julia que usa NEVEN (decision D5: manda NEVEN.Julia.home de
// neven-config.json) y deteccion de Pluto en el entorno @pluto. Solo cabeceras
// y sin dependencia de libjulia, para poder probarlo con GTest.
//
// - XLL (language_service.cc): fija JULIA_BINDIR=<home>\bin al lanzar ControlJulia
//   y restaura el valor previo (ScopedEnvVar).
// - ControlJulia (julia_interface.cc): calcula el bindir del modulo ya cargado,
//   sin buffers de MAX_PATH.
// - PlutoManager: usa el mismo Julia y avisa si Pluto no esta en @pluto.
#include <windows.h>
#include <string>
#include <vector>
#include <fstream>
#include <functional>
#include <sstream>

namespace rj2xcl {
namespace julia_env {

/// Lee una variable de entorno con un buffer del tamano que pide la API.
/// `get(buf, size)` imita GetEnvironmentVariableA: con buf nulo devuelve el
/// tamano requerido (con el nulo final); con buffer suficiente devuelve los
/// caracteres copiados (sin el nulo); 0 si la variable no existe.
template <typename Getter>
std::string ReadEnvWith(Getter get) {
  DWORD needed = get(nullptr, 0);
  while (needed > 0) {
    std::vector<char> buf(static_cast<size_t>(needed) + 1, '\0');
    DWORD n = get(buf.data(), static_cast<DWORD>(buf.size()));
    if (n == 0) return std::string();
    if (n < buf.size()) return std::string(buf.data(), n);
    needed = n;  // el valor crecio entre las dos llamadas: reintentar
  }
  return std::string();
}

inline std::string GetEnvDynamic(const char* name) {
  return ReadEnvWith([name](char* buf, DWORD size) {
    return ::GetEnvironmentVariableA(name, buf, size);
  });
}

/// Directorio del modulo ya cargado en el proceso (p. ej. "libjulia.dll"),
/// sin barra final. Cadena vacia si el modulo no esta cargado.
inline std::string LoadedModuleDir(const char* module_name) {
  HMODULE h = ::GetModuleHandleA(module_name);
  if (!h) return std::string();
  std::vector<char> buf(512);
  for (;;) {
    DWORD n = ::GetModuleFileNameA(h, buf.data(), static_cast<DWORD>(buf.size()));
    if (n == 0) return std::string();
    if (n < buf.size()) { buf.resize(n); break; }
    if (buf.size() >= 32768) return std::string();
    buf.resize(buf.size() * 2);
  }
  std::string path(buf.begin(), buf.end());
  size_t slash = path.find_last_of("\\/");
  if (slash == std::string::npos) return std::string();
  return path.substr(0, slash);
}

/// Primer elemento de una lista tipo PATH ("a;b;c" -> "a").
inline std::string FirstPathEntry(const std::string& path_list) {
  size_t semi = path_list.find(';');
  return semi == std::string::npos ? path_list : path_list.substr(0, semi);
}

/// bindir con el que ControlJulia llama a jl_init_with_image. Orden: carpeta del
/// libjulia ya cargado, JULIA_BINDIR, primer elemento de PATH.
inline std::string ChooseJuliaBindir(const std::string& module_dir,
                                     const std::string& env_bindir,
                                     const std::string& path_list) {
  if (!module_dir.empty()) return module_dir;
  if (!env_bindir.empty()) return env_bindir;
  return FirstPathEntry(path_list);
}

inline std::string TrimTrailingSlashes(std::string s) {
  while (!s.empty() && (s.back() == '\\' || s.back() == '/')) s.pop_back();
  return s;
}

/// `<home>\bin`. Vacio si home esta vacio.
inline std::string JuliaBinDirFromHome(const std::string& home) {
  std::string h = TrimTrailingSlashes(home);
  return h.empty() ? std::string() : h + "\\bin";
}

/// `<home>\bin\julia.exe`. Vacio si home esta vacio.
inline std::string JuliaExeFromHome(const std::string& home) {
  std::string b = JuliaBinDirFromHome(home);
  return b.empty() ? std::string() : b + "\\julia.exe";
}

/// Fija una variable de entorno del proceso y restaura el valor previo (o la
/// borra si no existia) al destruirse. Mismo patron que PrependPath/SetPath.
class ScopedEnvVar {
 public:
  ScopedEnvVar(const char* name, const std::string& value)
      : name_(name), active_(!value.empty()) {
    if (!active_) return;
    had_previous_ = ::GetEnvironmentVariableA(name_.c_str(), nullptr, 0) > 0;
    if (had_previous_) previous_ = GetEnvDynamic(name_.c_str());
    ::SetEnvironmentVariableA(name_.c_str(), value.c_str());
  }
  ~ScopedEnvVar() {
    if (!active_) return;
    ::SetEnvironmentVariableA(name_.c_str(), had_previous_ ? previous_.c_str() : nullptr);
  }
  ScopedEnvVar(const ScopedEnvVar&) = delete;
  ScopedEnvVar& operator=(const ScopedEnvVar&) = delete;

 private:
  std::string name_;
  std::string previous_;
  bool had_previous_ = false;
  bool active_;
};

// ─── Pluto en el entorno @pluto ────────────────────────────────────────────

/// NEVEN no instala paquetes de Julia: Pluto lo instala el usuario.
inline std::string PlutoInstallCommand() {
  return "julia --project=@pluto -e \"import Pkg; Pkg.add(\\\"Pluto\\\"); Pkg.precompile()\"";
}

inline std::string PlutoMissingMessage() {
  return "Pluto no esta instalado en el entorno @pluto de Julia. NEVEN no instala paquetes de Julia: "
         "la instalacion es responsabilidad del usuario. Cierre Excel y ejecute en una consola: " +
         PlutoInstallCommand() +
         " (con la cache fria la compilacion tarda unos 150 segundos, mas la descarga). "
         "Despues vuelva a iniciar Pluto.";
}

/// True when `text` is the "Pluto missing" message (what PlutoManager::StartPluto returns in that case).
inline bool IsPlutoMissingMessage(const std::string& text) { return text == PlutoMissingMessage(); }
/// Calls notify(title, text) once when `result` is the "Pluto missing" message. True if it did.
/// The ribbon command uses it: a command has no cell to show the returned text in.
inline bool NotifyIfPlutoMissing(const std::string& result,
                                 const std::function<void(const std::string&, const std::string&)>& notify) {
  if (!notify || !IsPlutoMissingMessage(result)) return false;
  notify("NEVEN - Pluto", result);
  return true;
}
enum class PlutoEnvStatus { Installed, NoEnvironment, NoPlutoPackage };

/// Texto de un Project.toml: true si declara el paquete Pluto en [deps].
inline bool ProjectTomlDeclaresPluto(const std::string& toml) {
  std::istringstream in(toml);
  std::string line;
  bool in_deps = false;
  while (std::getline(in, line)) {
    size_t b = line.find_first_not_of(" \t\r");
    if (b == std::string::npos) continue;
    line = line.substr(b);
    while (!line.empty() && (line.back() == '\r' || line.back() == ' ' || line.back() == '\t')) line.pop_back();
    if (line[0] == '#') continue;
    if (line[0] == '[') { in_deps = (line == "[deps]"); continue; }
    if (in_deps && line.compare(0, 5, "Pluto") == 0) {
      size_t k = line.find_first_not_of(" \t", 5);
      if (k != std::string::npos && line[k] == '=') return true;
    }
  }
  return false;
}

/// Carpetas de depot en el orden de busqueda de Julia: JULIA_DEPOT_PATH
/// (separado por ';'; un elemento vacio significa el depot por defecto) o, si
/// no existe, `<userprofile>\.julia`.
inline std::vector<std::string> DepotRoots(const std::string& julia_depot_path,
                                           const std::string& userprofile) {
  std::string def = userprofile.empty() ? std::string() : TrimTrailingSlashes(userprofile) + "\\.julia";
  std::vector<std::string> out;
  if (julia_depot_path.empty()) {
    if (!def.empty()) out.push_back(def);
    return out;
  }
  std::stringstream ss(julia_depot_path);
  std::string item;
  while (std::getline(ss, item, ';')) {
    if (item.empty()) { if (!def.empty()) out.push_back(def); }
    else out.push_back(TrimTrailingSlashes(item));
  }
  // getline no devuelve el elemento vacio final de "a;": tambien es el depot por defecto
  if (julia_depot_path.back() == ';' && !def.empty()) out.push_back(def);
  return out;
}

/// Busca el entorno con nombre `pluto` (`<depot>\environments\pluto`) en los
/// depots y mira si su Project.toml declara Pluto. `read_file(path, &text)`
/// devuelve false si el archivo no existe.
template <typename ReadFile>
PlutoEnvStatus CheckPlutoEnvironment(const std::vector<std::string>& depots, ReadFile read_file) {
  for (const auto& depot : depots) {
    std::string text;
    std::string dir = depot + "\\environments\\pluto\\";
    if (read_file(dir + "Project.toml", &text) || read_file(dir + "JuliaProject.toml", &text)) {
      return ProjectTomlDeclaresPluto(text) ? PlutoEnvStatus::Installed : PlutoEnvStatus::NoPlutoPackage;
    }
  }
  return PlutoEnvStatus::NoEnvironment;
}

inline bool ReadTextFile(const std::string& path, std::string* out) {
  std::ifstream f(path, std::ios::binary);
  if (!f) return false;
  std::ostringstream ss;
  ss << f.rdbuf();
  *out = ss.str();
  return true;
}

/// Comprobacion real con el entorno del proceso (JULIA_DEPOT_PATH, USERPROFILE).
inline PlutoEnvStatus CheckPlutoEnvironmentNow() {
  auto depots = DepotRoots(GetEnvDynamic("JULIA_DEPOT_PATH"), GetEnvDynamic("USERPROFILE"));
  return CheckPlutoEnvironment(depots, ReadTextFile);
}

}  // namespace julia_env
}  // namespace rj2xcl
