"""把识别文本注入到当前光标位置。

策略（见 spec §5.4 剪贴板保护）：
  1. 读取原剪贴板内容
  2. 写入识别文本
  3. sleep paste_delay
  4. 模拟 ⌘V
  5. 后台延时 clipboard_restore_delay 后恢复原剪贴板（失败时打印原内容到 stderr）
"""
import sys
import threading
import time

import pyperclip
from pynput.keyboard import Controller, Key


class Injector:
    def __init__(self, paste_delay: float, clipboard_restore_delay: float):
        self._paste_delay = paste_delay
        self._clipboard_restore_delay = clipboard_restore_delay
        self._keyboard = Controller()

    def inject(self, text: str) -> None:
        """把文本贴入当前光标位置。

        失败时打印警告，不抛异常 —— 上层会捕获并继续运行。
        """
        if not text:
            return

        try:
            original = pyperclip.paste()
        except Exception as e:
            original = None
            print(
                f"⚠️  读取原剪贴板失败 ({e})，识别结果仍会写入剪贴板",
                file=sys.stderr,
                flush=True,
            )

        try:
            pyperclip.copy(text)
        except Exception as e:
            print(
                f"⚠️  剪贴板写入失败 ({e})，请手动复制以下文本:\n{text}",
                file=sys.stderr,
                flush=True,
            )
            return

        time.sleep(self._paste_delay)

        try:
            with self._keyboard.pressed(Key.cmd):
                self._keyboard.press("v")
                self._keyboard.release("v")
        except Exception as e:
            print(
                f"⚠️  模拟 ⌘V 失败 ({e})，请手动按 ⌘V 粘贴",
                file=sys.stderr,
                flush=True,
            )

        if original is not None:
            self._schedule_restore(original)

    def _schedule_restore(self, original: str) -> None:
        def restore():
            time.sleep(self._clipboard_restore_delay)
            try:
                pyperclip.copy(original)
            except Exception:
                print(
                    "⚠️  恢复原剪贴板失败。原内容如下（请手动恢复）:\n"
                    f"---\n{original}\n---",
                    file=sys.stderr,
                    flush=True,
                )

        threading.Thread(target=restore, daemon=True).start()
