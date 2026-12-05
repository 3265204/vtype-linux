#!/usr/bin/env python3
"""使用 run_paging_e2e.sh 在隔离的 Fcitx 会话里运行。"""

import dbus
from dbus_test_client import BASE_CAPABILITIES, Client, controller, pump


URI = "fcitx://config/inputmethod/wetype-im"
SURROUNDING_TEXT = 1 << 6
SHIFT = 0xFFE1


def set_spacing(enabled):
    value, _ = controller.GetConfig(URI)
    value["AutoSpaceChineseEnglish"] = dbus.String("True" if enabled else "False", variant_level=1)
    controller.SetConfig(URI, dbus.Dictionary(value, signature="sv", variant_level=1))
    pump()


def tap_shift(client):
    client.press(SHIFT, delay=0)
    client.press(SHIFT, release=True)
    assert str(controller.CurrentInputMethod()) == "wetype-im"
    assert not client.candidates, "切换后候选窗应收起"


def test_without_surrounding():
    client = Client("wetype-auto-spacing-without-surrounding")
    client.focus()
    try:
        set_spacing(True)
        client.ic.SetCursorRect(10, 10, 1, 18)
        client.type("nihao")
        assert client.press("space")
        client.ic.SetCursorRect(42, 10, 1, 18)
        tap_shift(client)
        assert client.press("p"), "缺少上下文时可参考刚提交的中文"
        client.ic.SetCursorRect(58, 10, 1, 18)
        assert not client.press("h")
        client.ic.SetCursorRect(66, 10, 1, 18)
        assert not client.press("y")
        client.ic.SetCursorRect(74, 10, 1, 18)
        tap_shift(client)
        client.type("nihao")
        assert client.press("space")
        assert client.commits == ["你好", " p", " 你好"], client.commits
        client.ic.SetCursorRect(114, 10, 1, 18)
        client.ic.SetCursorRect(10, 10, 1, 18)
        tap_shift(client)
        assert not client.press("p"), "移动光标后清除回退记录"
        tap_shift(client)
        client.type("nihao")
        assert client.press("space")
        client.ic.SetCursorRect(42, 10, 1, 18)
        tap_shift(client)
        assert not client.press("backspace")
        assert not client.press("p"), "退格后清除回退记录"
    finally:
        client.ic.DestroyIC()


def main():
    options, schema = controller.GetConfig(URI)
    assert options["AutoSpaceChineseEnglish"] == "False"
    assert any(option[:3] == ("AutoSpaceChineseEnglish", "Boolean", "中文和英文间加空格")
               for _, fields in schema for option in fields)
    capabilities = BASE_CAPABILITIES | SURROUNDING_TEXT
    client = Client("wetype-auto-spacing", capabilities)
    client.focus()
    try:
        client.surrounding("我用")
        tap_shift(client)
        assert not client.press("P") and not client.commits, "默认英文直输"

        set_spacing(True)
        client.surrounding("我用")
        client.press(SHIFT, delay=0)
        assert client.press("P", states=1), "前置空格和字母应一起上屏"
        client.press(SHIFT, release=True)
        assert client.commits == [" P"]
        assert not client.press("y", delay=0), "快打时不得用旧上下文重复加空格"
        client.surrounding("我用 Py")
        for letter in "thon":
            assert not client.press(letter, delay=0)
        client.synchronize_ui()
        assert client.commits == [" P"] and not client.candidates

        client.surrounding("我用 Python")
        tap_shift(client)
        client.type("nihao")
        assert client.candidates
        assert client.press("space")
        assert client.commits == [" P", " 你好"], client.commits

        tap_shift(client)
        for text in ("你好 ", "你好，", "123", "Python", ""):
            client.surrounding(text)
            assert not client.press("x"), "只有汉字和英文字母的边界才补空格"
        client.surrounding("你好")
        assert not client.press("a", states=4), "Ctrl+A 交给应用处理"
        assert not client.press("x"), "等待应用确认编辑后的光标位置"

        client.ic.SetSurroundingText("你好", 2, 0)
        pump()
        assert not client.press("x"), "有选区时保留应用的替换行为"

        client.surrounding("你好写脚本", cursor=2)
        client.ic.SetCapability(dbus.UInt64(BASE_CAPABILITIES))
        assert client.press("x")
        assert client.commits[-1] == " x", "普通 D-Bus 前端只加前置空格，避免把光标挪出单词"
        client.ic.SetCapability(dbus.UInt64(capabilities))

        client.surrounding("你好 x写脚本", cursor=4)
        assert not client.press("left")
        assert not client.press("x"), "方向键透传后使用应用刷新过的光标位置"

        for flag in (1 << 3, 1 << 7, 1 << 12, 1 << 32, 1 << 36):
            client.ic.SetCapability(dbus.UInt64(capabilities | flag))
            client.surrounding("你好")
            assert not client.press("x"), "特殊输入框应直接放行"
        client.ic.SetCapability(dbus.UInt64(BASE_CAPABILITIES))
        client.surrounding("你好")
        assert not client.press("x"), "应用不支持光标上下文时应直接放行"

        client.ic.SetCapability(dbus.UInt64(capabilities))
        client.surrounding("你好")
        client.ic.FocusOut()
        client.ic.FocusIn()
        pump()
        assert not client.press("x"), "重新聚焦时不能沿用旧上下文"
        client.surrounding("你好")
        set_spacing(False)
        assert not client.press("x") and client.commits == [" P", " 你好", " x"]
    finally:
        client.ic.DestroyIC()
    test_without_surrounding()
    print("PASS 中英文自动空格、Shift、英文直输和客户端降级")


if __name__ == "__main__":
    main()
