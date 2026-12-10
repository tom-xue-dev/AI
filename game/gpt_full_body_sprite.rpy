define gpt_full_body_sprite_poses = (('idle', '默认站姿'), ('wave', '挥手'), ('clasped', '双手交叠'))
define gpt_full_body_sprite_expressions = (('neutral', '中性'), ('smile', '闭眼微笑'), ('surprised', '惊讶'), ('shy', '害羞'))

transform gpt_full_body_sprite_fit:
    zoom 0.6315104166666666
    xalign 0.5
    yalign 1.0

init python:
    def gpt_full_body_sprite(pose="idle", expression="neutral"):
        root = "images/GPT/full_body"
        master = root + "/body/idle.png"
        layers = [(0, 0), master]
        if pose != "idle":
            action = root + "/action/" + pose
            layers = [(0, 0), AlphaMask(master, action + "_keep.png"), (0, 0), action + ".png"]
        return Composite(
            (1024, 1536),
            *layers,
            (440, 156), root + "/expression/" + expression + ".png",
        )

label gpt_full_body_sprite_demo:
    scene bg classroom

    call gpt_classroom_encounter
    call screen gpt_full_body_sprite_picker
    return

screen gpt_full_body_sprite_picker():
    modal True
    default pose = "idle"
    default expression = "neutral"

    add Solid("#15192355")

    fixed:
        xpos 720
        xsize 1200
        ysize config.screen_height
        add gpt_full_body_sprite(pose, expression) at gpt_full_body_sprite_fit

    frame:
        xpos 64
        yalign 0.5
        xsize 560
        padding (36, 30)
        background Solid("#1c202ded")

        vbox:
            spacing 16
            label "GPT 立绘差分"

            text "动作"
            grid 2 2:
                allow_underfull True
                spacing 8
                for pose_id, title in gpt_full_body_sprite_poses:
                    textbutton title:
                        style "claude_demo_button"
                        action SetScreenVariable("pose", pose_id)
                        selected pose == pose_id

            text "表情"
            grid 2 2:
                spacing 8
                for expression_id, title in gpt_full_body_sprite_expressions:
                    textbutton title:
                        style "claude_demo_button"
                        action SetScreenVariable("expression", expression_id)
                        selected expression == expression_id

            textbutton "返回标题" action Return()
