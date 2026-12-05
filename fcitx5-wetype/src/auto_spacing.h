#pragma once

#include <cstdint>
#include <string_view>
#include <fcitx-utils/utf8.h>

namespace wetype {

inline bool isAsciiLetter(uint32_t character) {
    return (character >= 'A' && character <= 'Z') || (character >= 'a' && character <= 'z');
}

inline bool needsChineseEnglishSpace(uint32_t left, uint32_t right) {
    // 微信输入法 Android 3.5.4 的中英间距判定使用这个汉字范围。
    const auto isHan = [](uint32_t character) { return character >= 0x4E00 && character <= 0x9FA5; };
    return (isHan(left) && isAsciiLetter(right)) || (isAsciiLetter(left) && isHan(right));
}

struct BoundarySpaces {
    bool before = false;
    bool after = false;
};

inline BoundarySpaces chineseEnglishSpaces(std::string_view before, std::string_view text,
                                           std::string_view after) {
    if (text.empty()) return {};
    namespace utf8 = fcitx::utf8;
    return {
        !before.empty() && needsChineseEnglishSpace(utf8::getLastChar(before), utf8::getChar(text)),
        !after.empty() && needsChineseEnglishSpace(utf8::getLastChar(text), utf8::getChar(after)),
    };
}

}  // namespace wetype
