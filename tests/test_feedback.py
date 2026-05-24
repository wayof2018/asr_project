"""反馈层的纯逻辑测试（提示音合成数据）。"""
import numpy as np

from asr_tool.ui.feedback import synthesize_beep


class TestSynthesizeBeep:
    def test_returns_int16_array(self):
        data = synthesize_beep(frequency_hz=880, duration_s=0.1, sample_rate=16000)
        assert data.dtype == np.int16

    def test_correct_length(self):
        data = synthesize_beep(frequency_hz=880, duration_s=0.1, sample_rate=16000)
        assert data.shape == (1600,)

    def test_within_int16_range(self):
        data = synthesize_beep(frequency_hz=880, duration_s=0.1, sample_rate=16000)
        assert data.min() >= -32768
        assert data.max() <= 32767

    def test_zero_duration_returns_empty(self):
        data = synthesize_beep(frequency_hz=880, duration_s=0.0, sample_rate=16000)
        assert data.shape == (0,)
