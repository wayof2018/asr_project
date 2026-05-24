"""SenseVoice 输出清洗的单元测试。"""
import pytest

from asr_tool.core.postprocess import clean_sensevoice_output


class TestCleanSensevoiceOutput:
    def test_strips_all_special_tags_by_default(self):
        raw = "<|zh|><|HAPPY|><|Speech|><|woitn|>今天天气真好。"
        assert clean_sensevoice_output(raw) == "今天天气真好。"

    def test_strips_language_and_event_tags(self):
        raw = "<|en|><|NEUTRAL|><|Speech|><|withitn|>Hello world."
        assert clean_sensevoice_output(raw) == "Hello world."

    def test_keep_emotion_tags_preserves_emotion_only(self):
        raw = "<|zh|><|HAPPY|><|Speech|><|woitn|>太好了！"
        result = clean_sensevoice_output(raw, keep_emotion_tags=True)
        assert "<|HAPPY|>" in result
        assert "<|zh|>" not in result
        assert "<|Speech|>" not in result
        assert "<|woitn|>" not in result
        assert "太好了！" in result

    def test_empty_input_returns_empty(self):
        assert clean_sensevoice_output("") == ""

    def test_only_tags_returns_empty(self):
        assert clean_sensevoice_output("<|zh|><|NEUTRAL|><|Speech|>") == ""

    def test_no_tags_passthrough(self):
        assert clean_sensevoice_output("普通文本") == "普通文本"

    def test_whitespace_stripped(self):
        raw = "<|zh|><|NEUTRAL|><|Speech|><|woitn|>   你好   "
        assert clean_sensevoice_output(raw) == "你好"

    def test_unknown_tag_is_also_stripped(self):
        raw = "<|some_future_tag|>内容"
        assert clean_sensevoice_output(raw) == "内容"
