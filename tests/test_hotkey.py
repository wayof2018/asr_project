"""快捷键名到 pynput Key 的映射的纯逻辑测试。"""
import pytest

from asr_tool.errors import ConfigError
from asr_tool.ui.hotkey import key_name_to_pynput


class TestKeyNameToPynput:
    def test_right_option(self):
        from pynput.keyboard import Key
        assert key_name_to_pynput("right_option") == Key.alt_r

    def test_left_option(self):
        from pynput.keyboard import Key
        assert key_name_to_pynput("left_option") == Key.alt_l

    def test_right_cmd(self):
        from pynput.keyboard import Key
        assert key_name_to_pynput("right_cmd") == Key.cmd_r

    def test_f13(self):
        from pynput.keyboard import Key
        assert key_name_to_pynput("f13") == Key.f13

    def test_unknown_key_raises(self):
        with pytest.raises(ConfigError, match="未知 hotkey"):
            key_name_to_pynput("space_bar")
