"""线程安全的 float32 单声道音频缓冲区。

sounddevice 的回调线程会持续往里 append；
主线程在录音结束后 read_all() 取出完整 numpy 数组。
"""
import threading

import numpy as np


class AudioBuffer:
    """Append-only 的 float32 单声道音频缓冲区。"""

    def __init__(self, sample_rate: int):
        if sample_rate <= 0:
            raise ValueError(f"sample_rate must be positive, got {sample_rate}")
        self._sample_rate = sample_rate
        self._chunks: list[np.ndarray] = []
        self._lock = threading.Lock()
        self._total_samples = 0

    def append(self, chunk: np.ndarray) -> None:
        """追加一段音频数据。要求 dtype=float32, ndim=1。"""
        if chunk.dtype != np.float32:
            raise ValueError(
                f"AudioBuffer requires float32 input, got {chunk.dtype}"
            )
        if chunk.ndim != 1:
            raise ValueError(
                f"AudioBuffer requires 1-dim (mono) input, got shape {chunk.shape}"
            )

        with self._lock:
            self._chunks.append(chunk.copy())
            self._total_samples += chunk.shape[0]

    def read_all(self) -> np.ndarray:
        """返回完整音频，dtype=float32。空缓冲返回 shape (0,) 的数组。"""
        with self._lock:
            if not self._chunks:
                return np.zeros(0, dtype=np.float32)
            return np.concatenate(self._chunks)

    def duration_seconds(self) -> float:
        """当前已采样的时长（秒）。"""
        with self._lock:
            return self._total_samples / self._sample_rate

    def clear(self) -> None:
        """清空缓冲。"""
        with self._lock:
            self._chunks.clear()
            self._total_samples = 0
