# CosyVoice 本地配音

在 Windows PowerShell 中，从项目根目录运行。需要 Python 3.12（`python`）和 Git。默认安装 CUDA 12.6 版 PyTorch，纯 CPU 环境可给安装和生成命令分别加上 `-Cpu` 和 `--cpu`。

```powershell
& .\tools\cosyvoice\setup.ps1
& .\tools\cosyvoice\.runtime\venv\Scripts\python.exe .\tools\cosyvoice\synthesize.py '你好' --speed 0.85 --output .\tools\cosyvoice\hello.ogg
```

首次安装会下载模型和依赖。之后生成时可离线运行。默认音色是 CosyVoice-300M-SFT 的内置「中文女」。用 `--list-speakers` 查看其他音色，用 `--speaker 中文男` 切换。输出是单声道 Ogg Vorbis。

模型、依赖和第三方源码都放在 `.runtime/`，游戏发布时只需收录生成的 OGG 文件。

为便于离线生成，此配置使用 CosyVoice 自带的基础文本预处理。数字、缩写和特殊读音可以先写成角色实际要念的文字。

## Claude 角色音色候选（100 个，每个含中 / 日 / 英）

输出在 `claude-voice-100/`：用浏览器打开 `index.html` 试听（可按风格和音高筛选、收藏、复制收藏编号）；`audio/vNNN_{zh,ja,en}.ogg` 是单声道 Ogg Vorbis；`manifest.json` 记录每条的描述、种子和生成方式；`qc.json` 是自动质检结果。100 个声线的文字描述在 `voice_bank.py`。

做法：先用 Qwen3-TTS VoiceDesign 按文字描述生成中文参考，再用 Qwen3-TTS Base 取该参考的说话人嵌入（x-vector）生成日文和英文，所以同一编号的三条是同一个说话人（相似度约 0.8，不是逐字克隆）。模型放在 `.runtime/voice-design/` 和 `.runtime/voice-clone/`（Base 来自 `Qwen/Qwen3-TTS-12Hz-1.7B-Base`，下载脚本是 `.runtime/voice-clone/get_base.py`，已固定提交）。生成用 `voice-design` 的 venv，质检和页面用主 venv。

```powershell
$design = '.\tools\cosyvoice\.runtime\voice-design\venv\Scripts\python.exe'
$main = '.\tools\cosyvoice\.runtime\venv\Scripts\python.exe'
& $design .\tools\cosyvoice\design_voices_100.py zh      # 100 条中文
& $design .\tools\cosyvoice\clone_voices_100.py ja en    # 以中文为参考生成日文、英文
& $main .\tools\cosyvoice\voice_qc.py                    # 识别核对、音高、说话人相似度
& $main .\tools\cosyvoice\build_audition_page.py         # 重建 index.html
```

`--only v012 v040 --force` 只重做指定编号，`--seed-shift N` 换一次抽样。8 GB 显卡还要给桌面程序留显存，批大小别调大（中文默认 8，克隆默认 4）：一批音频总时长太长会占满显存，表现是卡住不动而不是报错。

## 从 Ren’Py 台词生成角色配音

Claude 立绘演示使用 v100 的中文参考音频。台词和音频路径以 `game/claude_sprite_demo.rpy` 为准，生成工具读取紧跟在每条 `voice` 语句之后的角色对白，旁白无需加 `voice`。使用候选库生成时所用的 Qwen3-TTS Base 和本地参考 WAV：

```powershell
$python = '.\tools\cosyvoice\.runtime\voice-design\venv\Scripts\python.exe'
& $python .\tools\cosyvoice\render_renpy_voice.py .\game\claude_sprite_demo.rpy --voice-id v100
```

默认跳过已有音频。修改台词后，可加 `--force --only 05_invitation` 重录对应的一条，用 `--seed` 换一个生成版本。游戏只需要脚本里引用的 OGG 文件。

一章里有多个角色或需要给旁白配音时，用 `--voices` 指定角色音色配置。配置和整章生成命令见 [Galgame 角色配音技能](../../skills/galgame-voice-production/SKILL.md)。
