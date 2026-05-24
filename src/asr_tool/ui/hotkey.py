"""全局快捷键监听封装。"""
from typing import Callable

from pynput.keyboard import Key, Listener

from asr_tool.errors import ConfigError, PermissionError_

_KEY_MAP = {
    "right_option": Key.alt_r,
    "left_option": Key.alt_l,
    "right_cmd": Key.cmd_r,
    "left_cmd": Key.cmd_l,
    "right_ctrl": Key.ctrl_r,
    "left_ctrl": Key.ctrl_l,
    "fn": Key.cmd,  # 注意: pynput 在 macOS 上对 Fn 键支持有限
    "f13": Key.f13,
    "f14": Key.f14,
    "f15": Key.f15,
    "f16": Key.f16,
    "f17": Key.f17,
    "f18": Key.f18,
    "f19": Key.f19,
}


def key_name_to_pynput(name: str) -> Key:
    """把配置里的字符串键名映射到 pynput 的 Key 枚举。"""
    if name not in _KEY_MAP:
        raise ConfigError(f"未知 hotkey 名: {name!r}")
    return _KEY_MAP[name]


class HotkeyListener:
    """全局快捷键监听。只对配置的目标键触发回调，其他键忽略。"""

    def __init__(
        self,
        key_name: str,
        on_press: Callable[[], None],
        on_release: Callable[[], None],
    ):
        self._target_key = key_name_to_pynput(key_name)
        self._on_press = on_press
        self._on_release = on_release
        self._listener: Listener | None = None

    def _handle_press(self, key):
        if key == self._target_key:
            try:
                self._on_press()
            except Exception as e:
                print(f"⚠️ hotkey on_press 回调异常: {e}")

    def _handle_release(self, key):
        if key == self._target_key:
            try:
                self._on_release()
            except Exception as e:
                print(f"⚠️ hotkey on_release 回调异常: {e}")

    def start(self) -> None:
        """启动监听。会触发 macOS"辅助功能"权限弹窗（首次）。"""
        self._listener = Listener(
            on_press=self._handle_press,
            on_release=self._handle_release,
        )
        try:
            self._listener.start()
        except Exception as e:
            raise PermissionError_(
                "无法启动全局键盘监听。请到 系统设置 → 隐私与安全性 → 辅助功能"
                f" 给当前终端授权后重启程序。原始错误: {e}"
            ) from e

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
