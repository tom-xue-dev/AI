# 表情图块的坐标以 1024 × 1536 的原始立绘为准。
define claude_sprite_canvas = (1024, 1536)
define claude_expression_origin = (431, 94)
define claude_half_body_canvas = (1254, 1254)
define claude_half_body_expression_origin = (514, 164)

# 与 script.rpy 的校服立绘一样，画面内高约 970 像素并贴底。
transform claude_hd_portrait:
    zoom (970.0 / claude_half_body_canvas[1])
    xalign 0.5
    yalign 1.0

define claude_sprite_poses = (
    ("idle", "默认站姿"),
    ("wave", "挥手"),
    ("clasped", "双手交叠"),
    ("adjust_hair", "整理头发"),
)

define claude_sprite_expressions = (
    ("neutral", "中性"),
    ("smile", "闭眼微笑"),
    ("surprised", "惊讶"),
    ("shy", "害羞"),
    ("sad", "难过"),
    ("determined", "坚定"),
)

init python:
    def claude_sprite(pose="idle", expression="neutral"):
        return Composite(
            claude_sprite_canvas,
            (0, 0), "images/Claude/body/{}.png".format(pose),
            claude_expression_origin, "images/Claude/expression/{}.png".format(expression),
        )

    def claude_half_body_sprite(pose="idle", expression="neutral"):
        master = "images/Claude/half_body/body/idle.png"
        layers = [(0, 0), master]

        if pose != "idle":
            action = "images/Claude/half_body/action/{}".format(pose)
            # 手臂移开时，先用保留遮罩裁去母版的旧像素，再叠上重画区域。
            layers = [(0, 0), AlphaMask(master, action + "_keep.png"), (0, 0), action + ".png"]

        return Composite(
            claude_half_body_canvas,
            *layers,
            claude_half_body_expression_origin, "images/Claude/half_body/expression/{}.png".format(expression),
        )


label claude_sprite_demo:
    scene bg classroom

    show expression claude_half_body_sprite("wave", "smile") as claude_demo at claude_hd_portrait
    c "你好，我是 Claude。欢迎来参观我们的校园。"

    show expression claude_half_body_sprite("clasped", "surprised") as claude_demo at claude_hd_portrait
    c "咦，你已经来过这里了吗？"

    show expression claude_half_body_sprite("adjust_hair", "shy") as claude_demo at claude_hd_portrait
    c "那……要不要一起去看看教室？"

    hide claude_demo
    call screen claude_sprite_picker
    return


screen claude_sprite_picker():
    modal True
    default pose = "idle"
    default expression = "neutral"

    add Solid("#15192355")

    fixed:
        xpos 720
        xsize 1200
        ysize config.screen_height
        add claude_half_body_sprite(pose, expression) at claude_hd_portrait

    frame:
        xpos 64
        yalign 0.5
        xsize 560
        padding (36, 30)
        background Solid("#1c202ded")

        vbox:
            spacing 16
            label "Claude 立绘差分"

            text "动作"
            grid 2 2:
                spacing 8
                for pose_id, title in claude_sprite_poses:
                    textbutton title:
                        style "claude_demo_button"
                        action SetScreenVariable("pose", pose_id)
                        selected pose == pose_id

            text "表情"
            grid 2 3:
                spacing 8
                for expression_id, title in claude_sprite_expressions:
                    textbutton title:
                        style "claude_demo_button"
                        action SetScreenVariable("expression", expression_id)
                        selected expression == expression_id

            textbutton "返回标题" action Return()


style claude_demo_button is button:
    xsize 230
    ysize 46
    background Solid("#343b4d")
    hover_background Solid("#535c70")
    selected_background Solid("#844928")

style claude_demo_button_text is button_text:
    size 24
    align (0.5, 0.5)
