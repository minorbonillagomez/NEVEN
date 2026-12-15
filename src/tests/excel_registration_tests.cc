// Tests de las reglas de texto de xlfRegister (excel_registration_text.h, FEAT-002 depuracion-2).
// Los casos dorados estan en tests/data/registro_reglas.json y los comparte el test de Python.
#include <gtest/gtest.h>
#include <windows.h>
#include <cctype>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
#include "excel_registration_text.h"
#include "type_conversions.h"

namespace rt = rj2xcl::registration_text;

namespace {

// Lector minimo de JSON (objetos, listas, cadenas, numeros) suficiente para el archivo dorado.
struct Json {
  enum Kind { Str, Num, List, Obj } kind = Str;
  std::string str;
  double num = 0;
  std::vector<Json> list;
  std::map<std::string, Json> obj;
};

class Parser {
 public:
  explicit Parser(const std::string& s) : s_(s) {}
  Json Parse() { return Value(); }

 private:
  void Skip() { while (p_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[p_]))) ++p_; }
  static void AppendUtf8(std::string& out, unsigned cp) {
    if (cp < 0x80) out += static_cast<char>(cp);
    else if (cp < 0x800) { out += static_cast<char>(0xC0 | (cp >> 6)); out += static_cast<char>(0x80 | (cp & 0x3F)); }
    else if (cp < 0x10000) {
      out += static_cast<char>(0xE0 | (cp >> 12)); out += static_cast<char>(0x80 | ((cp >> 6) & 0x3F));
      out += static_cast<char>(0x80 | (cp & 0x3F));
    } else {
      out += static_cast<char>(0xF0 | (cp >> 18)); out += static_cast<char>(0x80 | ((cp >> 12) & 0x3F));
      out += static_cast<char>(0x80 | ((cp >> 6) & 0x3F)); out += static_cast<char>(0x80 | (cp & 0x3F));
    }
  }
  unsigned Hex4() { unsigned v = std::stoul(s_.substr(p_, 4), nullptr, 16); p_ += 4; return v; }
  std::string String() {
    std::string out;
    ++p_;  // opening quote
    while (s_[p_] != '"') {
      char c = s_[p_++];
      if (c != '\\') { out += c; continue; }
      char e = s_[p_++];
      switch (e) {
        case 'n': out += '\n'; break;
        case 'r': out += '\r'; break;
        case 't': out += '\t'; break;
        case 'u': {
          unsigned cp = Hex4();
          if (cp >= 0xD800 && cp < 0xDC00 && s_[p_] == '\\' && s_[p_ + 1] == 'u') {
            p_ += 2;
            unsigned lo = Hex4();
            cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00);
          }
          AppendUtf8(out, cp);
          break;
        }
        default: out += e;
      }
    }
    ++p_;  // closing quote
    return out;
  }
  Json Value() {
    Skip();
    Json j;
    if (s_[p_] == '"') { j.kind = Json::Str; j.str = String(); }
    else if (s_[p_] == '[') {
      j.kind = Json::List; ++p_; Skip();
      while (s_[p_] != ']') { j.list.push_back(Value()); Skip(); if (s_[p_] == ',') ++p_; Skip(); }
      ++p_;
    } else if (s_[p_] == '{') {
      j.kind = Json::Obj; ++p_; Skip();
      while (s_[p_] != '}') {
        Skip(); std::string key = String(); Skip(); ++p_;  // ':'
        j.obj[key] = Value(); Skip(); if (s_[p_] == ',') ++p_; Skip();
      }
      ++p_;
    } else {
      j.kind = Json::Num; size_t used = 0; j.num = std::stod(s_.substr(p_), &used); p_ += used;
    }
    return j;
  }
  const std::string& s_;
  size_t p_ = 0;
};

std::string ReadAll(const std::string& path) {
  std::ifstream f(path, std::ios::binary);
  std::stringstream ss;
  ss << f.rdbuf();
  return ss.str();
}

std::vector<std::string> Strings(const Json& j) {
  std::vector<std::string> v;
  for (const auto& e : j.list) v.push_back(e.str);
  return v;
}

int WideViaWindows(const std::string& s) {
  const int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, nullptr, 0);
  return n > 0 ? n - 1 : 0;
}

Json LoadCases() {
  const std::string text = ReadAll(std::string(CMAKE_SOURCE_DIR) + "/tests/data/registro_reglas.json");
  static std::string keep;  // el Parser guarda una referencia
  keep = text;
  return Parser(keep).Parse();
}

}  // namespace

TEST(ExcelRegistrationText, GoldenCasesFile) {
  const Json root = LoadCases();
  const auto& cases = root.obj.at("casos").list;
  ASSERT_GE(cases.size(), 10u);
  for (const auto& c : cases) {
    const std::string id = c.obj.at("id").str;
    const std::string tipo = c.obj.at("tipo").str;
    SCOPED_TRACE(id);
    if (tipo == "ayuda_funcion") {
      EXPECT_EQ(rt::FunctionHelp(c.obj.at("entrada").str, c.obj.at("nombre").str), c.obj.at("esperado").str);
    } else if (tipo == "ayuda_argumento") {
      EXPECT_EQ(rt::ArgumentHelp(c.obj.at("entrada").str, c.obj.at("nombre").str), c.obj.at("esperado").str);
    } else if (tipo == "texto_argumentos") {
      EXPECT_EQ(rt::ArgumentText(Strings(c.obj.at("nombres"))), c.obj.at("esperado").str);
    } else if (tipo == "completo") {
      const auto texts = rt::BuildRegistrationTexts(c.obj.at("nombre").str, c.obj.at("descripcion").str,
                                                    Strings(c.obj.at("nombres")), Strings(c.obj.at("descripciones")));
      const auto& want = c.obj.at("esperado").obj;
      EXPECT_EQ(texts.argument_text, want.at("argumentos").str);
      EXPECT_EQ(texts.function_help, want.at("ayuda_funcion").str);
      EXPECT_EQ(texts.argument_help, Strings(want.at("ayuda_argumentos")));
      EXPECT_EQ(static_cast<double>(texts.dropped_arguments), want.at("omitidos").num);
    } else {
      ADD_FAILURE() << "tipo desconocido: " << tipo;
    }
  }
}

TEST(ExcelRegistrationText, LengthsMatchMultiByteToWideChar) {
  const Json root = LoadCases();
  for (const auto& c : root.obj.at("casos").list) {
    SCOPED_TRACE(c.obj.at("id").str);
    const Json& want = c.obj.at("esperado");
    std::vector<std::string> texts;
    if (want.kind == Json::Str) texts.push_back(want.str);
    else {
      texts.push_back(want.obj.at("argumentos").str);
      texts.push_back(want.obj.at("ayuda_funcion").str);
      for (const auto& h : want.obj.at("ayuda_argumentos").list) texts.push_back(h.str);
    }
    for (const auto& t : texts) {
      EXPECT_EQ(rt::WideLength(t), WideViaWindows(t));
      EXPECT_LE(rt::WideLength(t), rt::kMaxWideChars);
    }
  }
}

TEST(ExcelRegistrationText, AccentedTextIsCountedInWideChars) {
  // 300 letras acentuadas son 600 bytes UTF-8 pero 300 caracteres anchos.
  std::string s;
  for (int i = 0; i < 300; ++i) s += "\xC3\xA1";
  EXPECT_EQ(rt::WideLength(s), 300);
  const std::string help = rt::FunctionHelp(s, "R.X");
  EXPECT_EQ(rt::WideLength(help), 253);
  EXPECT_EQ(WideViaWindows(help), 253);
  EXPECT_EQ(help.substr(help.size() - 3), "...");
}

TEST(ExcelRegistrationText, LastArgumentIsPaddedAndStaysWithin255) {
  std::string big(400, 'x');
  const auto texts = rt::BuildRegistrationTexts("R.F", "ayuda", {"a", "b"}, {"uno", big});
  ASSERT_EQ(texts.argument_help.size(), 2u);
  EXPECT_EQ(texts.argument_help[0], "uno");
  EXPECT_EQ(rt::WideLength(texts.argument_help[1]), 255);
  EXPECT_EQ(texts.argument_help[1].substr(texts.argument_help[1].size() - 2), "  ");
}

TEST(ExcelRegistrationText, MoreThanSixteenArgumentsAreDropped) {
  std::vector<std::string> names;
  for (int i = 0; i < 20; ++i) names.push_back("p" + std::to_string(i));
  const auto texts = rt::BuildRegistrationTexts("R.F", "ayuda", names, {});
  EXPECT_EQ(texts.argument_help.size(), 16u);
  EXPECT_EQ(texts.dropped_arguments, 4u);
}

TEST(ExcelRegistrationText, AccentsSurviveUtf8ToXloperUtf16) {
  // Camino del XLL hacia xlfRegister: el texto llega en UTF-8 (protobuf) y Convert::StringToXLOPER lo pasa a UTF-16.
  // Cubre a, e, i, o, u con tilde, enie, u con dieresis, signos de apertura y mayusculas.
  const std::string utf8 = "\xC3\xA1 \xC3\xA9 \xC3\xAD \xC3\xB3 \xC3\xBA \xC3\xB1 \xC3\xBC \xC2\xBF \xC2\xA1 \xC3\x81 \xC3\x91";
  const std::wstring wide = L"\u00e1 \u00e9 \u00ed \u00f3 \u00fa \u00f1 \u00fc \u00bf \u00a1 \u00c1 \u00d1";
  const auto texts = rt::BuildRegistrationTexts("J.X", utf8, {"A"}, {utf8});
  EXPECT_EQ(texts.function_help, utf8);
  EXPECT_EQ(texts.argument_help[0], utf8 + "  ");  // el relleno del ultimo argumento no altera los acentos
  for (const std::string& t : {texts.function_help, texts.argument_help[0]}) {
    XLOPER12 x;
    Convert::StringToXLOPER(&x, t, false);
    ASSERT_EQ(x.xltype, static_cast<DWORD>(xltypeStr));
    const std::wstring got(x.val.str + 1, static_cast<size_t>(x.val.str[0]));
    EXPECT_EQ(got.substr(0, wide.size()), wide);
    EXPECT_EQ(static_cast<int>(x.val.str[0]), rt::WideLength(t));
    EXPECT_EQ(Convert::XLOPERToString(&x), t);
    delete[] x.val.str;
  }
}
