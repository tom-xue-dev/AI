---
name: galgame-voice-production
description: 为 Ren’Py 剧情配音，从本地音色库按角色生成对白和旁白，接入脚本并检查音频。Use when generating chapter voice lines, configuring a character’s voice, or regenerating dialogue after a script edit.
---

# Galgame 角色配音

## 配置

1. 找到要配音的 `.rpy` 文件，确认对白使用的 Ren’Py 角色变量。配置的键是变量名，例如 `deepseek_maid` 或 `c`，无名旁白使用 `narrator`。项目默认音色在 [seniora-voices.json](assets/seniora-voices.json)，其他章节可以指定自己的 JSON。
2. 候选编号为 `v001` 至 `v100`。用户写作 `v0100` 时以库文件编号 `v100` 为准。候选参考位于 `tools/cosyvoice/claude-voice-100/audio`。当前候选来自项目的合成音色库，实际渲染使用 Qwen3-TTS Base。
3. 在每条要配音的对白或旁白之前加一条 `voice`，使用唯一、稳定的 OGG 路径。打算为整章配音时，逐条覆盖对白和旁白。保留原来的文字、立绘过渡和停顿。

```renpy
    voice "audio/voice/chapter/01_greeting.ogg"
    deepseek_maid "早上好。"
    voice "audio/voice/chapter/02_narration.ogg"
    "我推开了窗。"
```

## 生成

从仓库根目录使用现有的语音运行环境。一次命令读取章节的全部音色配置和 `voice` 语句。

```powershell
$voicePython = '.\tools\cosyvoice\.runtime\voice-design\venv\Scripts\python.exe'
& $voicePython .\tools\cosyvoice\render_renpy_voice.py .\game\scripts\sunny_city_prologue.rpy --voices .\skills\galgame-voice-production\assets\seniora-voices.json
```

已有文件默认跳过，可以续跑。改了原文或音色后，加 `--force --only 03_deepseek_water 04_deepseek_nickname 17_deepseek_flower_shop` 重录对应文件。只重录一句时，`--seed` 可更换生成版本。没有 CUDA 时可加 `--device cpu`。运行环境和候选库的说明见 [本地语音工具](../../tools/cosyvoice/README.md)。

## 验收

- 检查每条 `voice` 引用的 OGG 都存在，每个角色的生成日志都使用配置中的编号。
- 抽听每个角色及最长的旁白，检查英文角色名、尾句、重复词和停顿。有离线 Whisper 时，可用它抽查听写后重录失真的句子。
- 在 Ren’Py 里从章节入口试玩，检查对白与语音同步、音乐音量和回到标题后的声音状态。发布版收录生成的 OGG，参考音频和本地模型留在工具目录。
