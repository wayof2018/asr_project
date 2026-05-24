"""时长边界判断纯函数。"""


def should_discard(duration: float, min_duration: float) -> bool:
    """录音时长是否短到应被丢弃（误触保护）。"""
    return duration < min_duration


def should_truncate(elapsed: float, max_duration: float) -> bool:
    """录音时长是否达到强制截断阈值。"""
    return elapsed >= max_duration
