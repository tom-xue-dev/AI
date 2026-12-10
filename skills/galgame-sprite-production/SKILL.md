---
name: galgame-sprite-production
description: 从角色参考图制作 Galgame / Ren’Py 透明立绘、表情层、动作差分和游戏内演示。Use when the user asks to turn an example or character reference into a game sprite or to add expressions or poses to an existing layered sprite.
---

# Galgame 立绘制作

把用户给的角色参考图转成一张可用于对话的母版，配上独立的表情层、局部动作层和 Ren’Py 调用脚本。优先沿用用户已经确认的角色设计、服装和构图。制作前读 [制作与验收](references/production.md)，打包时读 [配置与接入](references/build.md)。

已有素材，需要安排出场、听者反应、换姿势与配音时，使用 [立绘演出技能](../galgame-sprite-direction/SKILL.md)。

## 从参考图开始

1. 确定角色名、版本和目标构图。当前项目的对话演示通常使用半身，显示大小以 `game/script.rpy` 为准。用户要求全身时直接生成全身。选定一张清晰、透明、正面的中性姿势作为唯一母版。
2. 使用内置图像生成工具。参考图只用于保留角色设计或构图。按目标画幅原生绘制清晰素材，源图有效高度应不小于游戏内显示高度。母版获选后，其余生成都以这张为编辑目标。
3. 对同一母版生成一张擦掉眉眼和嘴的参考，以及所需表情和动作。表情图用来提取脸部内侧，动作图用来提取手臂与遮挡变化范围。提示词与核查示例见 [制作与验收](references/production.md)。
4. 检查各图的透明通道、画布和锚点，配准后按当前角色量取表情范围及动作遮罩。以 [Claude 配置示例](assets/claude.example.json) 为结构参考，调用 [打包脚本](scripts/build_sprite.py) 输出 PNG、动作遮罩、预览图和 Ren’Py 脚本。
5. 查看预览并抽查原尺寸的眼睛、嘴、下巴、袖口和手指。固定表情交替查看各动作，确认变化局限于手臂及其遮挡范围。在已知 SDK 下运行 lint，再打开演示检查实际构图。
6. 将成品接入用户指定的 `game/images/<角色>/<版本>`。沿用项目现有演示入口，或在请求包含演示时加一个独立入口。交付素材目录、可打开的对比图和实际演示路径。

## 已有母版时

新增表情或动作时复用现有画布、透明边缘、发饰、缩放和配准坐标。从现有生产目录和游戏脚本读取参数，按同样规则生成新增局部；仅在用户要求重做时替换已确认的母版。Claude 的已完成案例在 `game/images/Claude/half_body`，运行示例在 `game/claude_sprite_demo.rpy`。
