"""音频缓冲区的单元测试。"""
import threading

import numpy as np
import pytest

from asr_tool.core.audio_buffer import AudioBuffer


class TestAudioBuffer:
    def test_starts_empty(self):
        buf = AudioBuffer(sample_rate=16000)
        assert buf.duration_seconds() == 0.0
        assert buf.read_all().shape == (0,)
        assert buf.read_all().dtype == np.float32

    def test_append_single_chunk(self):
        buf = AudioBuffer(sample_rate=16000)
        chunk = np.array([0.1, 0.2, 0.3], dtype=np.float32)
        buf.append(chunk)
        np.testing.assert_array_equal(buf.read_all(), chunk)

    def test_append_multiple_chunks_concatenates(self):
        buf = AudioBuffer(sample_rate=16000)
        a = np.array([0.1, 0.2], dtype=np.float32)
        b = np.array([0.3, 0.4, 0.5], dtype=np.float32)
        buf.append(a)
        buf.append(b)
        np.testing.assert_array_equal(
            buf.read_all(),
            np.array([0.1, 0.2, 0.3, 0.4, 0.5], dtype=np.float32),
        )

    def test_duration_computed_from_sample_rate(self):
        buf = AudioBuffer(sample_rate=16000)
        buf.append(np.zeros(16000, dtype=np.float32))
        assert buf.duration_seconds() == pytest.approx(1.0)

        buf.append(np.zeros(8000, dtype=np.float32))
        assert buf.duration_seconds() == pytest.approx(1.5)

    def test_clear_resets_buffer(self):
        buf = AudioBuffer(sample_rate=16000)
        buf.append(np.ones(1000, dtype=np.float32))
        buf.clear()
        assert buf.duration_seconds() == 0.0
        assert buf.read_all().shape == (0,)

    def test_rejects_non_float32_input(self):
        buf = AudioBuffer(sample_rate=16000)
        with pytest.raises(ValueError, match="float32"):
            buf.append(np.array([1, 2, 3], dtype=np.int16))

    def test_rejects_multidim_input(self):
        buf = AudioBuffer(sample_rate=16000)
        with pytest.raises(ValueError, match="1.*dim|mono"):
            buf.append(np.zeros((100, 2), dtype=np.float32))

    def test_concurrent_appends_preserve_total_length(self):
        """模拟 sounddevice 回调线程并发写入。"""
        buf = AudioBuffer(sample_rate=16000)
        chunk = np.ones(100, dtype=np.float32)
        n_threads = 10
        appends_per_thread = 50

        def worker():
            for _ in range(appends_per_thread):
                buf.append(chunk)

        threads = [threading.Thread(target=worker) for _ in range(n_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert buf.read_all().shape == (n_threads * appends_per_thread * 100,)
