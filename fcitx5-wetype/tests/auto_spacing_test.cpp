#include "auto_spacing.h"

#include <iostream>

int main() {
    using wetype::BoundarySpaces;
    struct Case {
        std::string_view before, text, after;
        BoundarySpaces expected;
    };
    const Case cases[] = {
        {"我用", "Python", "", {true, false}},
        {"Python", "写脚本", "", {true, false}},
        {"我用", "Python", "写脚本", {true, true}},
        {"Python", "和", "Rust", {true, true}},
        {"", "Python", "写脚本", {false, true}},
        {"你好 ", "Python", " 写脚本", {}},
        {"你好，", "Python", "。", {}},
        {"你好", "123", "字符", {}},
        {"你好", "é", "字符", {}},
        {"かな", "ABC", "한글", {}},
        {"𠀀", "ABC", "龦", {}},
        {"龥", "Z", "一", {true, true}},
        {"你好", "", "Python", {}},
        {"\xE4\xBD", "X", "\x80", {}},
    };
    for (const auto &test : cases) {
        const auto spaces = wetype::chineseEnglishSpaces(test.before, test.text, test.after);
        if (spaces.before != test.expected.before || spaces.after != test.expected.after) {
            std::cerr << "FAIL 自动空格：" << test.before << '|' << test.text << '|' << test.after << '\n';
            return 1;
        }
    }
}
