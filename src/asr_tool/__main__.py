"""命令行入口。允许 `python -m asr_tool` 直接运行。"""
import sys

from asr_tool.ui.app import main

if __name__ == "__main__":
    sys.exit(main())
