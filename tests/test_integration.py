"""集成测试：需要真实模型和 WAV 样本。

跑法:
    pytest -m integration -v

样本准备:
    在 tests/fixtures/ 下放置三个文件（详见 conftest.py）。
"""
from pathlib import Path

import numpy as np
import pytest


@pytest.mark.integration
class TestSenseVoiceTranscriber:
    @pytest.fixture(scope="class")
    def transcriber(self, project_root):
        from asr_tool.core.transcriber import SenseVoiceTranscriber
        model_dir = project_root / "models" / "SenseVoiceSmall"
        return SenseVoiceTranscriber(
            model_id="iic/SenseVoiceSmall",
            model_dir=model_dir,
            language="zh",
            itn=True,
            keep_emotion_tags=False,
        )

    def _load_wav(self, path: Path) -> np.ndarray:
        try:
            import soundfile as sf
        except ImportError:
            pytest.skip("soundfile 未安装；运行集成测试请 `uv pip install soundfile`")
        data, sr = sf.read(str(path), dtype="float32")
        if sr != 16000:
            pytest.skip(f"{path.name}: 采样率必须是 16000，实际 {sr}")
        if data.ndim == 2:
            data = data.mean(axis=1).astype(np.float32)
        return data

    @pytest.mark.parametrize("filename,keyword", [
        ("hello.wav", "你好"),
        ("weather.wav", "天气"),
        ("browser.wav", "浏览器"),
    ])
    def test_recognizes_chinese_keywords(self, transcriber, fixtures_dir, filename, keyword):
        wav_path = fixtures_dir / filename
        if not wav_path.exists():
            pytest.skip(f"样本 {wav_path} 不存在 —— 见 conftest.py 准备说明")
        audio = self._load_wav(wav_path)
        result = transcriber.transcribe(audio)
        assert keyword in result, f"识别结果 {result!r} 不含关键词 {keyword!r}"
