define deepseek_full_body_sprite_poses = (('idle', '默认站姿'), ('wave', '挥手'), ('clasped', '双手交叠'))
define deepseek_full_body_sprite_expressions = (('neutral', '中性'), ('smile', '闭眼微笑'), ('surprised', '惊讶'), ('shy', '害羞'))

transform deepseek_full_body_sprite_fit:
    zoom 0.5801435406698564
    xalign 0.5
    yalign 1.0

init python:
    def deepseek_full_body_sprite(pose="idle", expression="neutral"):
        root = "images/DeepSeek/full_body"
        master = root + "/body/idle.png"
        layers = [(0, 0), master]
        if pose != "idle":
            action = root + "/action/" + pose
            layers = [(0, 0), AlphaMask(master, action + "_keep.png"), (0, 0), action + ".png"]
        return Composite(
            (941, 1672),
            *layers,
            (382, 190), root + "/expression/" + expression + ".png",
        )

define deepseek_maid = Character("DeepSeek")
image deepseek_demo_backdrop = Solid("#202b42")

label deepseek_classroom_encounter:

    show expression deepseek_full_body_sprite("wave", "smile") as deepseek_demo at deepseek_full_body_sprite_fit
    deepseek_maid "这边！海洋社的展览快开始了，来看看我们做的鲸鸣播放机吧。"

    show expression deepseek_full_body_sprite("idle", "neutral") as deepseek_demo at deepseek_full_body_sprite_fit
    deepseek_maid "按下蓝色按钮，就能听见我们昨晚录到的鲸鸣。"

    "你按下按钮。扬声器里传出来的，是她自己模仿鲸鱼的声音。"

    show expression deepseek_full_body_sprite("idle", "surprised") as deepseek_demo at deepseek_full_body_sprite_fit
    deepseek_maid "欸？我把试音和正式录音的标签贴反了！"

    show expression deepseek_full_body_sprite("clasped", "shy") as deepseek_demo at deepseek_full_body_sprite_fit
    deepseek_maid "那段也可以留着吧……其实我练了好久。"

    hide deepseek_demo
    return

label deepseek_full_body_sprite_demo:
    if renpy.loadable("images/classroom.png"):
        scene bg classroom
    else:
        scene deepseek_demo_backdrop

    call deepseek_classroom_encounter
    call screen deepseek_full_body_sprite_picker
    return

screen deepseek_full_body_sprite_picker():
    modal True
    default pose = "idle"
    default expression = "neutral"

    add Solid("#15192355")

    fixed:
        xpos 720
        xsize 1200
        ysize config.screen_height
        add deepseek_full_body_sprite(pose, expression) at deepseek_full_body_sprite_fit

    frame:
        xpos 64
        yalign 0.5
        xsize 560
        padding (36, 30)
        background Solid("#1c202ded")

        vbox:
            spacing 16
            label "DeepSeek 立绘差分"

            text "动作"
            grid 2 2:
                allow_underfull True
                spacing 8
                for pose_id, title in deepseek_full_body_sprite_poses:
                    textbutton title:
                        style "claude_demo_button"
                        action SetScreenVariable("pose", pose_id)
                        selected pose == pose_id

            text "表情"
            grid 2 2:
                spacing 8
                for expression_id, title in deepseek_full_body_sprite_expressions:
                    textbutton title:
                        style "claude_demo_button"
                        action SetScreenVariable("expression", expression_id)
                        selected expression == expression_id

            textbutton "返回标题" action Return()
