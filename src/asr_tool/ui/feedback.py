"""终端打印 + 合成提示音。所有播放失败一律静默。"""
import sys

import numpy as np

_START_FREQ_HZ = 880.0   # A5
_STOP_FREQ_HZ = 440.0    # A4
_BEEP_DURATION_S = 0.08
_BEEP_SAMPLE_RATE = 16000


def synthesize_beep(
    frequency_hz: float,
    duration_s: float,
    sample_rate: int,
    amplitude: float = 0.3,
) -> np.ndarray:
    """合成一段单声道 int16 PCM 正弦波，可直接送给 simpleaudio.play_buffer。"""
    n_samples = int(sample_rate * duration_s)
    if n_samples <= 0:
        return np.zeros(0, dtype=np.int16)
    t = np.arange(n_samples) / sample_rate
    wave = np.sin(2 * np.pi * frequency_hz * t) * amplitude
    fade_n = int(sample_rate * 0.005)
    if fade_n > 0 and n_samples > 2 * fade_n:
        ramp = np.linspace(0.0, 1.0, fade_n)
        wave[:fade_n] *= ramp
        wave[-fade_n:] *= ramp[::-1]
    return (wave * 32767).astype(np.int16)


class Feedback:
    """终端打印 + 提示音的统一入口。"""

    def __init__(self, enable_sound: bool, print_result: bool):
        self._enable_sound = enable_sound
        self._print_result = print_result
        self._start_pcm = synthesize_beep(_START_FREQ_HZ, _BEEP_DURATION_S, _BEEP_SAMPLE_RATE)
        self._stop_pcm = synthesize_beep(_STOP_FREQ_HZ, _BEEP_DURATION_S, _BEEP_SAMPLE_RATE)

    def print(self, msg: str) -> None:
        print(msg, flush=True)

    def print_recognized(self, text: str) -> None:
        if self._print_result:
            print(f"📝 {text}", flush=True)

    def print_warn(self, msg: str) -> None:
        print(f"⚠️  {msg}", file=sys.stderr, flush=True)

    def play_start(self) -> None:
        self._play(self._start_pcm)

    def play_stop(self) -> None:
        self._play(self._stop_pcm)

    def _play(self, pcm: np.ndarray) -> None:
        if not self._enable_sound or pcm.size == 0:
            return
        try:
            import simpleaudio as sa
            sa.play_buffer(
                pcm.tobytes(),
                num_channels=1,
                bytes_per_sample=2,
                sample_rate=_BEEP_SAMPLE_RATE,
            )
        except Exception:
            pass
