"""自定义异常类型。所有启动期不可恢复错误统一从这里抛出。"""


class AsrToolError(Exception):
    """所有项目自定义异常的基类。"""


class ConfigError(AsrToolError):
    """配置文件加载或校验失败。"""


class ModelLoadError(AsrToolError):
    """ASR 模型加载失败（含下载失败）。"""


class AudioDeviceError(AsrToolError):
    """音频输入设备查找或打开失败。"""


class PermissionError_(AsrToolError):
    """macOS 权限未授予（麦克风或辅助功能）。

    名称带下划线避免与内置 PermissionError 冲突；
    需要时显式 import 这个类即可。
    """
