"""TOML 配置加载、合并、校验。

加载顺序：
  1. 读取默认配置（packaged，必须存在且合法）
  2. 若用户配置存在，浅合并覆盖默认
  3. 校验所有字段
"""
import tomllib
from dataclasses import dataclass
from pathlib import Path

from asr_tool.errors import ConfigError

ALLOWED_HOTKEYS = frozenset({
    "right_option", "left_option",
    "right_cmd", "left_cmd",
    "right_ctrl", "left_ctrl",
    "fn",
    "f13", "f14", "f15", "f16", "f17", "f18", "f19",
})

ALLOWED_LANGUAGES = frozenset({"zh", "en", "ja", "ko", "auto"})

ALLOWED_SAMPLE_RATES = frozenset({8000, 16000, 22050, 44100, 48000})

MAX_DURATION_CAP = 300.0  # 内存安全上限


@dataclass(frozen=True)
class HotkeyConfig:
    key: str


@dataclass(frozen=True)
class RecordingConfig:
    sample_rate: int
    channels: int
    min_duration: float
    max_duration: float
    input_device: str


@dataclass(frozen=True)
class AsrConfig:
    model: str
    model_dir: str
    language: str
    itn: bool
    keep_emotion_tags: bool


@dataclass(frozen=True)
class InjectionConfig:
    paste_delay: float
    clipboard_restore_delay: float


@dataclass(frozen=True)
class FeedbackConfig:
    enable_sound: bool
    print_result: bool


@dataclass(frozen=True)
class Config:
    hotkey: HotkeyConfig
    recording: RecordingConfig
    asr: AsrConfig
    injection: InjectionConfig
    feedback: FeedbackConfig


def _load_toml(path: Path) -> dict:
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"TOML 解析失败 {path}: {e}") from e
    except OSError as e:
        raise ConfigError(f"无法读取配置 {path}: {e}") from e


def _shallow_merge(base: dict, override: dict) -> dict:
    """按 section 浅合并：override 的每个 section 内字段覆盖 base 同字段。"""
    merged = {k: dict(v) for k, v in base.items()}
    for section, fields in override.items():
        if section not in merged:
            raise ConfigError(f"配置含未知 section: [{section}]")
        if not isinstance(fields, dict):
            raise ConfigError(f"[{section}] 必须是表（table），不是 {type(fields).__name__}")
        for key, value in fields.items():
            if key not in merged[section]:
                raise ConfigError(f"配置含未知字段: [{section}].{key}")
            merged[section][key] = value
    return merged


def _validate(d: dict) -> Config:
    """从合并后的 dict 校验并构造 Config。所有错误抛 ConfigError。"""

    def need(section: str, field: str):
        if section not in d or field not in d[section]:
            raise ConfigError(f"缺少配置字段: [{section}].{field}")
        return d[section][field]

    hotkey_key = need("hotkey", "key")
    if hotkey_key not in ALLOWED_HOTKEYS:
        raise ConfigError(
            f"hotkey.key={hotkey_key!r} 不在允许列表内。"
            f"可选: {sorted(ALLOWED_HOTKEYS)}"
        )

    sample_rate = need("recording", "sample_rate")
    if not isinstance(sample_rate, int) or sample_rate not in ALLOWED_SAMPLE_RATES:
        raise ConfigError(
            f"recording.sample_rate={sample_rate!r} 非法。可选: {sorted(ALLOWED_SAMPLE_RATES)}"
        )

    channels = need("recording", "channels")
    if channels != 1:
        raise ConfigError(f"recording.channels 当前只支持 1，得到 {channels!r}")

    min_duration = float(need("recording", "min_duration"))
    max_duration = float(need("recording", "max_duration"))
    if min_duration < 0.1:
        raise ConfigError(f"recording.min_duration={min_duration} 必须 ≥ 0.1")
    if max_duration > MAX_DURATION_CAP:
        raise ConfigError(
            f"recording.max_duration={max_duration} 超过上限 {MAX_DURATION_CAP}"
        )
    if min_duration > max_duration:
        raise ConfigError(
            f"recording.min_duration={min_duration} 不能大于 max_duration={max_duration}"
        )

    input_device = need("recording", "input_device")
    if not isinstance(input_device, str):
        raise ConfigError(f"recording.input_device 必须是字符串，得到 {type(input_device).__name__}")

    language = need("asr", "language")
    if language not in ALLOWED_LANGUAGES:
        raise ConfigError(
            f"asr.language={language!r} 不在允许列表内。"
            f"可选: {sorted(ALLOWED_LANGUAGES)}"
        )

    return Config(
        hotkey=HotkeyConfig(key=hotkey_key),
        recording=RecordingConfig(
            sample_rate=sample_rate,
            channels=channels,
            min_duration=min_duration,
            max_duration=max_duration,
            input_device=input_device,
        ),
        asr=AsrConfig(
            model=need("asr", "model"),
            model_dir=need("asr", "model_dir"),
            language=language,
            itn=bool(need("asr", "itn")),
            keep_emotion_tags=bool(need("asr", "keep_emotion_tags")),
        ),
        injection=InjectionConfig(
            paste_delay=float(need("injection", "paste_delay")),
            clipboard_restore_delay=float(need("injection", "clipboard_restore_delay")),
        ),
        feedback=FeedbackConfig(
            enable_sound=bool(need("feedback", "enable_sound")),
            print_result=bool(need("feedback", "print_result")),
        ),
    )


def load_config(default_path: Path, user_path: Path | None) -> Config:
    """加载并合并默认 + 用户配置，校验后返回不可变 Config。

    Args:
        default_path: 内置默认配置 TOML 的路径，必须存在
        user_path: 用户配置 TOML 路径；若 None 或文件不存在，则只用默认

    Raises:
        ConfigError: 解析或校验失败
    """
    default = _load_toml(default_path)

    if user_path is not None and Path(user_path).exists():
        override = _load_toml(user_path)
        merged = _shallow_merge(default, override)
    else:
        merged = default

    return _validate(merged)
