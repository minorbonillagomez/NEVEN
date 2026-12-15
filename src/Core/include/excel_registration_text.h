#pragma once
/**
 * @file excel_registration_text.h
 * @brief Pure rules for the texts passed to xlfRegister (function help, argument names and help).
 *
 * Excel limits every registration text to 255 wide characters (UTF-16 units). The rules live
 * here, free of Excel and Windows calls, so they can be tested without Excel. The golden
 * cases are in src/tests/data/registro_reglas.json (shared with the Python tests).
 */
#include <cstddef>
#include <string>
#include <vector>

namespace rj2xcl {
namespace registration_text {

/// Limit of xlfRegister for the argument-names text.
constexpr int kMaxWideChars = 255;
/// Limit used for the function help and for each argument help (255 minus 2 of padding).
constexpr int kMaxHelpWideChars = 253;
/// The registration type string ("U" + 16 "Q") admits at most this many arguments.
constexpr size_t kMaxArguments = 16;

/// Length of a UTF-8 string in UTF-16 units (what Excel counts as characters).
inline int WideLength(const std::string& utf8) {
  int n = 0;
  for (size_t i = 0; i < utf8.size(); ++i) {
    const unsigned char c = static_cast<unsigned char>(utf8[i]);
    if ((c & 0xC0) == 0x80) continue;  // continuation byte
    n += (c >= 0xF0) ? 2 : 1;          // 4-byte sequences need a surrogate pair
  }
  return n;
}

/// Cuts the text to max_wide UTF-16 units on a code point boundary, ending in "..." when cut.
inline std::string TruncateWide(const std::string& utf8, int max_wide) {
  if (WideLength(utf8) <= max_wide) return utf8;
  const int budget = max_wide - 3;
  int used = 0;
  size_t i = 0;
  size_t end = 0;
  while (i < utf8.size()) {
    size_t j = i + 1;
    while (j < utf8.size() && (static_cast<unsigned char>(utf8[j]) & 0xC0) == 0x80) ++j;
    const int w = (static_cast<unsigned char>(utf8[i]) >= 0xF0) ? 2 : 1;
    if (used + w > budget) break;
    used += w;
    end = j;
    i = j;
  }
  return utf8.substr(0, end) + "...";
}

/// Replaces line breaks by spaces and trims the ends (Excel does not accept line breaks).
inline std::string SingleLine(const std::string& text) {
  std::string out;
  out.reserve(text.size());
  for (char c : text) out.push_back((c == '\n' || c == '\r' || c == '\t') ? ' ' : c);
  const size_t first = out.find_first_not_of(' ');
  if (first == std::string::npos) return std::string();
  const size_t last = out.find_last_not_of(' ');
  return out.substr(first, last - first + 1);
}

/// Help of the function: one line, at most 253 wide characters, never empty (falls back to the name).
inline std::string FunctionHelp(const std::string& description, const std::string& display_name) {
  std::string s = SingleLine(description);
  if (s.empty()) s = display_name;
  return TruncateWide(s, kMaxHelpWideChars);
}

/// Help of one argument: one line, at most 253 wide characters, empty falls back to the argument name.
inline std::string ArgumentHelp(const std::string& description, const std::string& argument_name) {
  std::string s = SingleLine(description);
  if (s.empty()) s = argument_name;
  return TruncateWide(s, kMaxHelpWideChars);
}

/// Argument-names text "a, b, c": whole names only, at most 255 wide characters.
inline std::string ArgumentText(const std::vector<std::string>& names) {
  std::string out;
  for (const auto& name : names) {
    const std::string candidate = out.empty() ? name : out + ", " + name;
    if (WideLength(candidate) > kMaxWideChars) break;
    out = candidate;
  }
  return out;
}

/// Everything the registration loop sends to xlfRegister for one function.
struct RegistrationTexts {
  std::string argument_text;                ///< Position 4 of xlfRegister.
  std::string function_help;                ///< Position 10 of xlfRegister.
  std::vector<std::string> argument_help;   ///< Positions 11.. of xlfRegister; last one padded.
  size_t dropped_arguments = 0;             ///< Arguments beyond kMaxArguments that were not registered.
};

/**
 * Builds the registration texts. Arguments beyond kMaxArguments are dropped (the caller logs a
 * warning). The last argument help gets 2 trailing spaces: Excel cuts the last 2 characters of it.
 */
inline RegistrationTexts BuildRegistrationTexts(const std::string& display_name,
                                                const std::string& description,
                                                const std::vector<std::string>& argument_names,
                                                const std::vector<std::string>& argument_descriptions) {
  RegistrationTexts out;
  const size_t count = argument_names.size() < kMaxArguments ? argument_names.size() : kMaxArguments;
  out.dropped_arguments = argument_names.size() - count;
  std::vector<std::string> names(argument_names.begin(), argument_names.begin() + count);
  out.argument_text = ArgumentText(names);
  out.function_help = FunctionHelp(description, display_name);
  for (size_t i = 0; i < count; ++i) {
    const std::string desc = i < argument_descriptions.size() ? argument_descriptions[i] : std::string();
    out.argument_help.push_back(ArgumentHelp(desc, names[i]));
  }
  if (!out.argument_help.empty()) out.argument_help.back() += "  ";
  return out;
}

}  // namespace registration_text
}  // namespace rj2xcl
