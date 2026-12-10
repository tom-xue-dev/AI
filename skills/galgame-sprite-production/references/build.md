# 配置与接入

## 构建输入

在一个独立工作目录保存已配准的 RGBA PNG。所有生成图与母版尺寸相同。把 [Claude 配置示例](../assets/claude.example.json) 复制到该工作目录，将相对路径指向本次生成图，并按角色重新测量坐标。示例复用了这次 Claude 制作的坐标，图像文件名表示生成阶段的输入，并非随技能重复附送的素材。

- `character` 用作 `game/images/` 下的目录名，`id` 和 `variant` 用作 Ren’Py 标识符。画布坐标原点为左上角，单位像素。
- `canvas` 是源画布宽与高，`display_height` 是游戏内逻辑像素高度。本项目半身画幅可先沿用示例的 970。
- `face.box` 是裁切框 `[left, top, right, bottom]`，右和下边不计入。所有表情叠加在其左上角。`face.shapes` 定义取样范围，支持 `polygon`（顶点清单）、`ellipse` 或 `rectangle`（`box`）。`face.blank` 提供无表情的肌肤。`neutral` 来自 `master`。
- `actions` 中的 `shapes` 是各动作可改范围，`face.box` 和 `protected` 会被自动排除。`protected` 可包括下巴、饰品等矩形。`feather` 是边缘羽化半径。预览中有接缝就重新取范围或配准源图。
- 表情与动作按 JSON 键顺序列出。每项可填写给玩家看的 `label`。可根据场景减少或增加差分。

## 构建

脚本需要 Python 3.10+、Pillow 和 NumPy。用新的输出目录构建，不会覆盖已有素材。

```powershell
python .\skills\galgame-sprite-production\scripts\build_sprite.py .\work\claude\sprite.json --out .\work\claude-build
```

输出 `game/images/<角色>/<版本>/body/idle.png`、`expression/*.png` 及 `action/*.png`。每个动作有一张 `*_keep.png` 和一张局部贴片。保留遮罩先处理原来的袖子或手，再将重绘区域贴回。脚本在打包时核对保护区和遮罩外的不变性，并输出 `preview.png`。也会在 `game/` 生成独立 Ren’Py 演示脚本。

## 进入项目

检查目标路径是否已有同名素材或脚本，再把构建输出中的 `game/` 合并到项目 `game/`。已有脚本兼容性以项目现有命名为准。为新角色添加标题入口时，在 `game/screens.rpy` 的 `screen navigation` 主菜单分支使用实际生成的标签名。例如本案例的默认命名：

```renpy
textbutton _("Claude 立绘演示") action Start("claude_half_body_sprite_demo")
```

现有 Claude 演示已经占用自己的入口与函数名。本案例若以相同 ID 重新打包，按需把素材接到现有演示，或者在配置里使用不同 `variant` 后添加新的入口。对白脚本可调用生成脚本中的 `<id>_<variant>_sprite(pose, expression)`，以 `show expression … as … at …` 切换。
