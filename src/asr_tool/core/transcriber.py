"""ASR 模型封装层。

定义一个窄接口 Transcriber，SenseVoiceTranscriber 是当前唯一实现。
未来若要换 ONNX / Paraformer，直接新增实现类即可，不影响 UI 层。
"""
from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np

from asr_tool.core.postprocess import clean_sensevoice_output
from asr_tool.errors import ModelLoadError


class Transcriber(ABC):
    """ASR 引擎的最小接口。"""

    @abstractmethod
    def transcribe(self, audio: np.ndarray) -> str:
        """识别一段单声道 16kHz float32 音频，返回纯文本（无标签、无首尾空白）。"""


class SenseVoiceTranscriber(Transcriber):
    """FunASR 的 SenseVoice-Small 包装。"""

    def __init__(
        self,
        model_id: str,
        model_dir: Path,
        language: str,
        itn: bool,
        keep_emotion_tags: bool,
    ):
        """构造时立即加载模型到内存（可能耗时 10-20 秒）。

        Args:
            model_id: ModelScope 上的模型 ID，如 "iic/SenseVoiceSmall"
            model_dir: 本地缓存目录。若已包含模型文件直接加载；否则下载到此处。
            language: "zh" / "en" / "ja" / "ko" / "auto"
            itn: 是否开启反向文本规范化
            keep_emotion_tags: transcribe() 返回结果是否保留情感标签
        """
        self._language = language
        self._keep_emotion_tags = keep_emotion_tags

        model_dir = Path(model_dir).expanduser().resolve()
        model_dir.mkdir(parents=True, exist_ok=True)

        try:
            from funasr import AutoModel
        except ImportError as e:
            raise ModelLoadError(f"funasr 未安装: {e}") from e

        # 若本地目录已含模型文件，直接传本地路径给 FunASR，跳过 ModelScope ID 解析。
        # 否则按 ModelScope ID 走，FunASR 会下载到 cache_dir 下。
        local_has_model = (model_dir / "model.pt").exists() or (
            model_dir / "configuration.json"
        ).exists()
        model_arg = str(model_dir) if local_has_model else model_id

        try:
            self._model = AutoModel(
                model=model_arg,
                model_revision="master",
                cache_dir=str(model_dir.parent),
                disable_update=True,
                device="cpu",
            )
        except Exception as e:
            raise ModelLoadError(
                f"加载 SenseVoice 模型失败 (model={model_arg}, dir={model_dir}): {e}\n"
                f"若网络问题导致下载失败，可清空 {model_dir} 后重试。"
            ) from e

    def transcribe(self, audio: np.ndarray) -> str:
        if audio.dtype != np.float32:
            raise ValueError(f"transcribe 需要 float32 输入，得到 {audio.dtype}")
        if audio.ndim != 1:
            raise ValueError(f"transcribe 需要 1-dim 单声道输入，得到 shape {audio.shape}")
        if audio.size == 0:
            return ""

        result = self._model.generate(
            input=audio,
            cache={},
            language=self._language,
            use_itn=True,
            batch_size_s=60,
        )

        if not result:
            return ""

        raw_text = result[0].get("text", "") if isinstance(result, list) else ""
        return clean_sensevoice_output(raw_text, keep_emotion_tags=self._keep_emotion_tags)
