"""主应用：装配组件、实现状态机、处理生命周期。"""
import argparse
import shutil
import signal
import sys
import threading
import traceback
from enum import Enum, auto
from pathlib import Path

import sounddevice as sd

from asr_tool.core.transcriber import SenseVoiceTranscriber
from asr_tool.errors import (
    AsrToolError,
    AudioDeviceError,
    ConfigError,
    ModelLoadError,
    PermissionError_,
)
from asr_tool.ui.config import Config, load_config
from asr_tool.ui.duration_policy import should_discard
from asr_tool.ui.feedback import Feedback
from asr_tool.ui.hotkey import HotkeyListener
from asr_tool.ui.injector import Injector
from asr_tool.ui.recorder import Recorder, resolve_device_index


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "default.toml"
USER_CONFIG_DIR = Path.home() / ".config" / "asr-tool"
USER_CONFIG_PATH = USER_CONFIG_DIR / "config.toml"


class State(Enum):
    IDLE = auto()
    RECORDING = auto()
    TRANSCRIBING = auto()


class App:
    def __init__(self, config: Config):
        self._config = config
        self._feedback = Feedback(
            enable_sound=config.feedback.enable_sound,
            print_result=config.feedback.print_result,
        )
        self._injector = Injector(
            paste_delay=config.injection.paste_delay,
            clipboard_restore_delay=config.injection.clipboard_restore_delay,
        )

        device_index = resolve_device_index(
            config.recording.input_device,
            sd.query_devices(),
        )
        self._recorder = Recorder(
            sample_rate=config.recording.sample_rate,
            device=device_index,
        )

        self._feedback.print("⏳ 加载 SenseVoice 模型（首次可能下载约 1GB，请耐心）...")
        model_dir = (PROJECT_ROOT / config.asr.model_dir).resolve() \
            if not Path(config.asr.model_dir).is_absolute() \
            else Path(config.asr.model_dir)
        self._transcriber = SenseVoiceTranscriber(
            model_id=config.asr.model,
            model_dir=model_dir,
            language=config.asr.language,
            itn=config.asr.itn,
            keep_emotion_tags=config.asr.keep_emotion_tags,
        )

        self._state = State.IDLE
        self._state_lock = threading.Lock()
        self._max_duration_timer: threading.Timer | None = None
        self._transcribe_thread: threading.Thread | None = None
        self._shutdown = threading.Event()

        self._hotkey = HotkeyListener(
            key_name=config.hotkey.key,
            on_press=self._on_press,
            on_release=self._on_release,
        )

    # ---- 状态机入口 ----

    def _on_press(self) -> None:
        with self._state_lock:
            if self._state != State.IDLE:
                return
            self._state = State.RECORDING

        self._feedback.play_start()
        try:
            self._recorder.start()
        except AudioDeviceError as e:
            self._feedback.print_warn(f"无法开始录音: {e}")
            with self._state_lock:
                self._state = State.IDLE
            return
        self._feedback.print("🎙️  录音中...")

        self._max_duration_timer = threading.Timer(
            self._config.recording.max_duration,
            self._on_max_duration,
        )
        self._max_duration_timer.daemon = True
        self._max_duration_timer.start()

    def _on_release(self) -> None:
        if self._max_duration_timer is not None:
            self._max_duration_timer.cancel()
            self._max_duration_timer = None

        with self._state_lock:
            if self._state != State.RECORDING:
                return
            self._state = State.TRANSCRIBING

        self._stop_and_transcribe()

    def _on_max_duration(self) -> None:
        """录音超过 max_duration 时定时器线程触发。"""
        with self._state_lock:
            if self._state != State.RECORDING:
                return
            self._state = State.TRANSCRIBING

        self._feedback.print(f"⏱️  已达最长录音时长 {self._config.recording.max_duration}s，自动停止")
        self._stop_and_transcribe()

    def _stop_and_transcribe(self) -> None:
        """停止录音并在 worker 线程中跑识别。"""
        audio = self._recorder.stop()
        duration = audio.shape[0] / self._config.recording.sample_rate

        if should_discard(duration, self._config.recording.min_duration):
            self._feedback.print(f"⏭️  太短 ({duration:.2f}s)，已忽略")
            with self._state_lock:
                self._state = State.IDLE
            return

        self._feedback.play_stop()
        self._feedback.print("🧠 识别中...")

        self._transcribe_thread = threading.Thread(
            target=self._do_transcribe,
            args=(audio,),
            daemon=True,
        )
        self._transcribe_thread.start()

    def _do_transcribe(self, audio) -> None:
        try:
            text = self._transcriber.transcribe(audio)
        except Exception as e:
            self._feedback.print_warn(f"识别失败: {e.__class__.__name__}: {e}")
            with self._state_lock:
                self._state = State.IDLE
            return

        if not text:
            self._feedback.print("❓ 没听清")
            with self._state_lock:
                self._state = State.IDLE
            return

        self._feedback.print_recognized(text)

        try:
            self._injector.inject(text)
        except Exception as e:
            self._feedback.print_warn(f"注入失败: {e}")

        with self._state_lock:
            self._state = State.IDLE

    # ---- 生命周期 ----

    def run(self) -> int:
        try:
            self._hotkey.start()
        except PermissionError_ as e:
            self._feedback.print_warn(str(e))
            return 1

        self._feedback.print(
            f"✅ Ready. 按住 {self._config.hotkey.key} 说话，Ctrl+C 退出。"
        )

        signal.signal(signal.SIGINT, self._handle_sigint)
        signal.signal(signal.SIGTERM, self._handle_sigint)

        try:
            while not self._shutdown.is_set():
                self._shutdown.wait(timeout=1.0)
        except KeyboardInterrupt:
            pass

        return self._shutdown_sequence()

    def _handle_sigint(self, signum, frame) -> None:
        self._shutdown.set()

    def _shutdown_sequence(self) -> int:
        self._feedback.print("\n👋 正在退出...")
        self._hotkey.stop()

        if self._transcribe_thread is not None and self._transcribe_thread.is_alive():
            self._transcribe_thread.join(timeout=5.0)

        try:
            self._recorder.stop()
        except Exception:
            pass

        return 0


def _ensure_user_config(default_path: Path) -> Path:
    """首次运行时把默认配置复制到 ~/.config/asr-tool/config.toml。"""
    if USER_CONFIG_PATH.exists():
        return USER_CONFIG_PATH
    USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(default_path, USER_CONFIG_PATH)
    print(f"📋 已生成用户配置: {USER_CONFIG_PATH}")
    print("   可编辑此文件覆盖默认设置。")
    return USER_CONFIG_PATH


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="asr-tool", description="本地中文语音转文字 CLI")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="指定用户配置文件路径，覆盖默认的 ~/.config/asr-tool/config.toml",
    )
    args = parser.parse_args(argv)

    try:
        if args.config is not None:
            user_path = args.config
        else:
            user_path = _ensure_user_config(DEFAULT_CONFIG_PATH)

        config = load_config(default_path=DEFAULT_CONFIG_PATH, user_path=user_path)
    except ConfigError as e:
        print(f"❌ 配置错误: {e}", file=sys.stderr)
        return 1

    try:
        app = App(config)
    except ModelLoadError as e:
        print(f"❌ 模型加载失败: {e}", file=sys.stderr)
        return 1
    except AudioDeviceError as e:
        print(f"❌ 音频设备错误: {e}", file=sys.stderr)
        return 1
    except AsrToolError as e:
        print(f"❌ {e}", file=sys.stderr)
        return 1
    except Exception:
        traceback.print_exc()
        return 1

    try:
        return app.run()
    except Exception:
        traceback.print_exc()
        return 1
