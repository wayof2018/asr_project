"""麦克风采集封装。

负责:
  - 解析配置中的设备名（子串匹配）
  - 用 sounddevice.InputStream 异步采集音频
  - 把每个 chunk 写入 AudioBuffer
"""
import threading
from typing import Callable

import numpy as np

from asr_tool.core.audio_buffer import AudioBuffer
from asr_tool.errors import AudioDeviceError


def resolve_device_index(
    pattern: str,
    devices: list[dict],
) -> int | None:
    """根据 pattern 在 devices 列表中查找输入设备。

    Args:
        pattern: 子串（不区分大小写）。空字符串表示使用系统默认设备。
        devices: sounddevice.query_devices() 风格的设备列表

    Returns:
        设备 index；若 pattern 为空则返回 None（=系统默认）

    Raises:
        AudioDeviceError: 无匹配或多匹配
    """
    if not pattern:
        return None

    pattern_lower = pattern.lower()
    input_devices = [d for d in devices if d.get("max_input_channels", 0) > 0]
    matches = [d for d in input_devices if pattern_lower in d["name"].lower()]

    if not matches:
        names = ", ".join(d["name"] for d in input_devices) or "(无可用输入设备)"
        raise AudioDeviceError(
            f"找不到名字含 {pattern!r} 的输入设备。当前可用: {names}"
        )

    if len(matches) > 1:
        names = ", ".join(d["name"] for d in matches)
        raise AudioDeviceError(
            f"{pattern!r} 匹配多个设备: {names}。请用更具体的名称。"
        )

    return matches[0]["index"]


class Recorder:
    """sounddevice 输入流的薄封装。"""

    def __init__(
        self,
        sample_rate: int,
        device: int | None,
        block_size: int = 1024,
        on_overflow: Callable[[], None] | None = None,
    ):
        self._sample_rate = sample_rate
        self._device = device
        self._block_size = block_size
        self._on_overflow = on_overflow

        self._buffer = AudioBuffer(sample_rate=sample_rate)
        self._stream = None
        self._lock = threading.Lock()

    def _callback(self, indata: np.ndarray, frames: int, time_info, status):
        if status:
            if self._on_overflow is not None:
                try:
                    self._on_overflow()
                except Exception:
                    pass
        mono = indata[:, 0].astype(np.float32, copy=False)
        self._buffer.append(mono)

    def start(self) -> None:
        """开始采集。若已在录音，抛 RuntimeError。"""
        import sounddevice as sd

        with self._lock:
            if self._stream is not None:
                raise RuntimeError("Recorder 已经在录音中")
            self._buffer.clear()
            try:
                self._stream = sd.InputStream(
                    samplerate=self._sample_rate,
                    channels=1,
                    dtype="float32",
                    blocksize=self._block_size,
                    device=self._device,
                    callback=self._callback,
                )
                self._stream.start()
            except Exception as e:
                self._stream = None
                raise AudioDeviceError(f"无法打开麦克风: {e}") from e

    def stop(self) -> np.ndarray:
        """停止采集，返回完整的 float32 mono numpy 数组。"""
        with self._lock:
            if self._stream is None:
                return np.zeros(0, dtype=np.float32)
            try:
                self._stream.stop()
                self._stream.close()
            finally:
                self._stream = None
            return self._buffer.read_all()

    def duration_seconds(self) -> float:
        return self._buffer.duration_seconds()
