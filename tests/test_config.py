"""配置加载与校验的单元测试。"""
from pathlib import Path

import pytest

from asr_tool.errors import ConfigError
from asr_tool.ui.config import (
    ALLOWED_HOTKEYS,
    ALLOWED_LANGUAGES,
    Config,
    load_config,
)


@pytest.fixture
def default_config_path(tmp_path: Path) -> Path:
    """写一份合法的默认配置到 tmp_path 并返回路径。"""
    content = """
[hotkey]
key = "right_option"

[recording]
sample_rate = 16000
channels = 1
min_duration = 0.3
max_duration = 60.0
input_device = ""

[asr]
model = "iic/SenseVoiceSmall"
model_dir = "./models/SenseVoiceSmall"
language = "zh"
itn = true
keep_emotion_tags = false

[injection]
paste_delay = 0.05
clipboard_restore_delay = 0.3

[feedback]
enable_sound = true
print_result = true
"""
    path = tmp_path / "default.toml"
    path.write_text(content)
    return path


class TestLoadConfig:
    def test_loads_defaults_when_no_user_file(self, default_config_path, tmp_path):
        user_path = tmp_path / "nonexistent.toml"
        cfg = load_config(default_path=default_config_path, user_path=user_path)
        assert cfg.hotkey.key == "right_option"
        assert cfg.recording.min_duration == 0.3
        assert cfg.recording.max_duration == 60.0
        assert cfg.asr.language == "zh"
        assert cfg.feedback.enable_sound is True

    def test_user_file_overrides_defaults(self, default_config_path, tmp_path):
        user_path = tmp_path / "user.toml"
        user_path.write_text("""
[hotkey]
key = "right_cmd"

[recording]
max_duration = 30.0
""")
        cfg = load_config(default_path=default_config_path, user_path=user_path)
        assert cfg.hotkey.key == "right_cmd"
        assert cfg.recording.max_duration == 30.0
        assert cfg.recording.min_duration == 0.3
        assert cfg.asr.language == "zh"

    def test_invalid_toml_syntax_raises_config_error(self, default_config_path, tmp_path):
        user_path = tmp_path / "broken.toml"
        user_path.write_text("this is not [valid toml")
        with pytest.raises(ConfigError, match="TOML"):
            load_config(default_path=default_config_path, user_path=user_path)

    def test_unknown_hotkey_raises(self, default_config_path, tmp_path):
        user_path = tmp_path / "user.toml"
        user_path.write_text('[hotkey]\nkey = "space_bar"\n')
        with pytest.raises(ConfigError, match="hotkey.key"):
            load_config(default_path=default_config_path, user_path=user_path)

    def test_negative_min_duration_raises(self, default_config_path, tmp_path):
        user_path = tmp_path / "user.toml"
        user_path.write_text('[recording]\nmin_duration = -0.5\n')
        with pytest.raises(ConfigError, match="min_duration"):
            load_config(default_path=default_config_path, user_path=user_path)

    def test_min_duration_greater_than_max_raises(self, default_config_path, tmp_path):
        user_path = tmp_path / "user.toml"
        user_path.write_text("""
[recording]
min_duration = 5.0
max_duration = 2.0
""")
        with pytest.raises(ConfigError, match="min_duration"):
            load_config(default_path=default_config_path, user_path=user_path)

    def test_max_duration_above_cap_raises(self, default_config_path, tmp_path):
        user_path = tmp_path / "user.toml"
        user_path.write_text('[recording]\nmax_duration = 500.0\n')
        with pytest.raises(ConfigError, match="max_duration"):
            load_config(default_path=default_config_path, user_path=user_path)

    def test_unknown_language_raises(self, default_config_path, tmp_path):
        user_path = tmp_path / "user.toml"
        user_path.write_text('[asr]\nlanguage = "fr"\n')
        with pytest.raises(ConfigError, match="language"):
            load_config(default_path=default_config_path, user_path=user_path)

    def test_all_allowed_hotkeys_accepted(self, default_config_path, tmp_path):
        for key in ALLOWED_HOTKEYS:
            user_path = tmp_path / f"{key}.toml"
            user_path.write_text(f'[hotkey]\nkey = "{key}"\n')
            cfg = load_config(default_path=default_config_path, user_path=user_path)
            assert cfg.hotkey.key == key

    def test_all_allowed_languages_accepted(self, default_config_path, tmp_path):
        for lang in ALLOWED_LANGUAGES:
            user_path = tmp_path / f"{lang}.toml"
            user_path.write_text(f'[asr]\nlanguage = "{lang}"\n')
            cfg = load_config(default_path=default_config_path, user_path=user_path)
            assert cfg.asr.language == lang
