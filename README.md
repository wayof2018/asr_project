# ASR Tool

本地中文语音转文字 CLI 工具。按住快捷键说话，松开自动把识别结果粘贴到当前光标位置。

- ✅ 离线、免费、不联网（首次需下载 ~1GB 模型）
- ✅ 中文 SOTA：SenseVoice-Small (FunASR)
- ✅ macOS Intel + Apple Silicon 都支持
- ✅ 任意应用：终端、浏览器、编辑器、IM 都能直接粘贴

## 系统要求

- macOS（Intel x86_64 或 Apple Silicon）
- Python 3.11（推荐 `uv` 管理）
- 麦克风 + 辅助功能权限（首次运行会弹窗）

## 安装

```bash
git clone <repo>
cd asr_project
uv venv --python 3.11
source .venv/bin/activate
uv pip install -e .
```

> Intel Mac 若装 `simpleaudio` 失败：`brew install portaudio` 后重装。

## 运行

```bash
python -m asr_tool
```

首次启动会：

1. 自动复制默认配置到 `~/.config/asr-tool/config.toml`
2. 下载 SenseVoice 模型到 `./models/SenseVoiceSmall/`（约 1GB）
3. 触发 macOS **麦克风**和**辅助功能**权限弹窗
4. 权限授权后**必须重启程序**（macOS 限制）

启动成功后会看到：

```
✅ Ready. 按住 right_option 说话，Ctrl+C 退出。
```

按住右 Option 说话，松开后识别结果会自动粘贴到当前光标所在位置，同时在终端打印。

## 配置

编辑 `~/.config/asr-tool/config.toml`。可改项包括：快捷键、最短/最长录音时长、是否开提示音、模型语言等。详见 `config/default.toml` 注释。

`--config <path>` 命令行参数可临时使用其他配置文件，方便调试。

## 跨 Mac 部署

模型存放在项目目录 `./models/`，只要把整个项目目录（含 `models/`）拷贝到目标机器，重装 Python 依赖即可运行，无需重新下载模型。

## 开发

跑单元测试：

```bash
pytest
```

跑集成测试（需要真实模型 + 自备 WAV 样本，详见 `tests/conftest.py`）：

```bash
pytest -m integration
```

## 手动验收清单

发版前请人工过一遍：

- [ ] 首次启动正确弹出**麦克风**和**辅助功能**权限对话框
- [ ] 按住右 Option 录音，松开识别并把文字插入光标位置
- [ ] 在 Chrome、VSCode、备忘录、微信（或至少 4 个应用）中验证粘贴正常
- [ ] 录音 < 0.3 秒被正确丢弃
- [ ] 录音 > 60 秒自动停止并识别
- [ ] 录音中拔掉麦克风能优雅恢复（终端打印警告，不崩溃）
- [ ] Ctrl+C 干净退出
- [ ] 识别完成后原剪贴板内容正确恢复

## 故障排除

| 现象 | 原因 / 处理 |
|---|---|
| 启动卡在 "加载 SenseVoice 模型" | 首次运行在下载 ~1GB 模型；ModelScope 国内访问稳定，但网络不佳时可能 5-10 分钟。失败请清空 `models/SenseVoiceSmall/` 重试 |
| 按右 Option 无响应 | 没授予"辅助功能"权限，或授权后未重启程序 |
| 提示 PortAudio / 麦克风错误 | 没授予"麦克风"权限，或被其他 App 占用 |
| 粘贴位置不正确 | 注入是模拟 ⌘V，焦点必须在能接受文本输入的位置上 |

## 架构

- `src/asr_tool/core/` —— ASR 核心，纯逻辑，与 OS 无关（音频缓冲、模型封装、后处理）
- `src/asr_tool/ui/` —— OS 交互层（录音、快捷键、剪贴板、终端反馈）
- 阶段 2（GUI / 菜单栏）将整层替换 `ui/`，`core/` 一行不动复用

## 下一步规划

按优先级从高到低：

### 短期（可用性增强）

- [ ] **菜单栏 GUI**：常驻 macOS 顶栏图标，显示当前状态（IDLE/录音/识别），右键菜单切换快捷键、查看历史
- [ ] **识别历史**：保留最近 N 条结果，支持快捷键重新粘贴上一条
- [ ] **热词 / 自定义词表**：通过配置文件指定专有名词（人名、术语）提升识别准确率
- [ ] **更友好的错误反馈**：把现在的 stderr 警告改成 macOS 原生通知（osascript / pync）

### 中期（体验升级）

- [ ] **流式识别**：边说边出字，无需等录音结束（需要换支持 streaming 的模型或自己实现 chunked decoding）
- [ ] **VAD 自动断点**：不用按住快捷键，检测到说话开始/停顿自动启停
- [ ] **多语言切换**：运行时用快捷键在 zh / en / ja 之间切换，不必改配置重启
- [ ] **标点和大小写后处理**：英文识别后自动加大小写和句末标点

### 长期（跨平台 / 分发）

- [ ] **打包成 .app**：用 py2app 或 briefcase 做成双击就能跑的 macOS 应用，无需用户装 Python
- [ ] **Windows / Linux 支持**：抽象掉 macOS 专有的剪贴板和快捷键 API
- [ ] **GPU 加速**：Apple Silicon 的 MPS / CUDA 后端，缩短长音频识别时间
- [ ] **模型瘦身**：尝试 ONNX 量化版 SenseVoice，把 1GB 压到 ~300MB

### 实验性

- [ ] **语义后处理**：用小型 LLM 修正口语化表达（"嗯那个" → 去除填充词）
- [ ] **声纹识别**：多用户共用时区分不同说话人

欢迎在 Issues 里提需求或讨论优先级。

## License

MIT
