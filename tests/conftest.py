"""集成测试用的共享 fixture。"""
from pathlib import Path

import pytest


@pytest.fixture
def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture
def fixtures_dir(project_root: Path) -> Path:
    """中文 WAV 样本目录。

    开发者需自行在 tests/fixtures/ 下放置 ≤10s 的单声道 16kHz WAV 文件:
      - hello.wav        含 "你好"
      - weather.wav      含 "今天天气"
      - browser.wav      含 "打开浏览器"

    集成测试会在该目录不存在或文件缺失时跳过。
    """
    return project_root / "tests" / "fixtures"
