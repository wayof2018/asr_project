from asr_tool.ui.duration_policy import should_discard, should_truncate


class TestShouldDiscard:
    def test_below_min_discarded(self):
        assert should_discard(duration=0.2, min_duration=0.3) is True

    def test_exactly_min_kept(self):
        assert should_discard(duration=0.3, min_duration=0.3) is False

    def test_above_min_kept(self):
        assert should_discard(duration=1.0, min_duration=0.3) is False

    def test_zero_duration_discarded(self):
        assert should_discard(duration=0.0, min_duration=0.3) is True


class TestShouldTruncate:
    def test_below_max_not_truncated(self):
        assert should_truncate(elapsed=10.0, max_duration=60.0) is False

    def test_exactly_max_triggers_truncate(self):
        assert should_truncate(elapsed=60.0, max_duration=60.0) is True

    def test_above_max_truncates(self):
        assert should_truncate(elapsed=61.0, max_duration=60.0) is True
