"""清洗 SenseVoice 模型的原始输出。

SenseVoice 输出形如:
    <|zh|><|HAPPY|><|Speech|><|woitn|>今天天气真好。

我们用一个简单的正则剥离所有 <|...|> 形式的尖括号标签。
若 keep_emotion_tags=True，则单独保留情感标签。
"""
import re

_TAG_RE = re.compile(r"<\|[^|>]+\|>")

# SenseVoice 当前已知的情感标签集合
_EMOTION_TAGS = {
    "<|HAPPY|>",
    "<|SAD|>",
    "<|ANGRY|>",
    "<|NEUTRAL|>",
    "<|FEARFUL|>",
    "<|DISGUSTED|>",
    "<|SURPRISED|>",
    "<|EMO_UNKNOWN|>",
}


def clean_sensevoice_output(raw: str, keep_emotion_tags: bool = False) -> str:
    """剥离 SenseVoice 输出中的 <|...|> 标签，返回纯文本。

    Args:
        raw: SenseVoice 直接返回的字符串
        keep_emotion_tags: 若为 True，保留 <|HAPPY|> 等情感标签

    Returns:
        清洗后的字符串，首尾空白已 strip
    """
    if not raw:
        return ""

    if keep_emotion_tags:
        def _replace(match: re.Match) -> str:
            tag = match.group(0)
            return tag if tag in _EMOTION_TAGS else ""

        cleaned = _TAG_RE.sub(_replace, raw)
    else:
        cleaned = _TAG_RE.sub("", raw)

    return cleaned.strip()
