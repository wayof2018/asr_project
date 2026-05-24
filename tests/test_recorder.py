"""录音模块中可纯逻辑测试的部分（设备解析）。"""
import pytest

from asr_tool.errors import AudioDeviceError
from asr_tool.ui.recorder import resolve_device_index


FAKE_DEVICES = [
    {"name": "Built-in Microphone", "max_input_channels": 1, "index": 0},
    {"name": "AirPods Pro", "max_input_channels": 1, "index": 1},
    {"name": "Display Audio", "max_input_channels": 0, "index": 2},
    {"name": "AirPods Pro (2)", "max_input_channels": 1, "index": 3},
]


class TestResolveDeviceIndex:
    def test_empty_pattern_returns_none(self):
        assert resolve_device_index("", FAKE_DEVICES) is None

    def test_substring_match_case_insensitive(self):
        assert resolve_device_index("built-in", FAKE_DEVICES) == 0
        assert resolve_device_index("BUILT-IN", FAKE_DEVICES) == 0

    def test_skips_devices_without_input_channels(self):
        with pytest.raises(AudioDeviceError, match="找不到"):
            resolve_device_index("display", FAKE_DEVICES)

    def test_ambiguous_match_raises_with_candidates(self):
        with pytest.raises(AudioDeviceError, match="AirPods"):
            resolve_device_index("airpods", FAKE_DEVICES)

    def test_no_match_raises_with_device_list(self):
        with pytest.raises(AudioDeviceError, match="找不到"):
            resolve_device_index("nonexistent", FAKE_DEVICES)
