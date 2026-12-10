define gemini_half_body_sprite_poses = (('idle', '默认站姿'), ('wave', '挥手'), ('clasped', '双手交叠'), ('adjust_hair', '整理头发'))
define gemini_half_body_sprite_expressions = (('neutral', '中性'), ('smile', '闭眼微笑'), ('surprised', '惊讶'), ('shy', '害羞'), ('sad', '难过'), ('determined', '坚定'))

transform gemini_half_body_sprite_fit:
    zoom 0.773524720893142
    xalign 0.5
    yalign 1.0

init python:
    def gemini_half_body_sprite(pose="idle", expression="neutral"):
        root = "images/Gemini/half_body"
        master = root + "/body/idle.png"
        layers = [(0, 0), master]
        if pose != "idle":
            action = root + "/action/" + pose
            layers = [(0, 0), AlphaMask(master, action + "_keep.png"), (0, 0), action + ".png"]
        return Composite(
            (1254, 1254),
            *layers,
            (521, 247), root + "/expression/" + expression + ".png",
        )

label gemini_half_body_sprite_demo:
    $ renpy.dynamic(quick_menu=False)
    scene bg classroom
    call screen gemini_half_body_sprite_picker
    return

screen gemini_half_body_sprite_picker():
    modal True
    default pose = "idle"
    default expression = "neutral"

    add Solid("#181a2633")
    fixed:
        xpos int(config.screen_width * 0.36)
        xsize int(config.screen_width * 0.64)
        ysize config.screen_height
        add gemini_half_body_sprite(pose, expression) at gemini_half_body_sprite_fit

    frame:
        xalign 0.03
        yalign 0.5
        xsize int(config.screen_width * 0.30)
        ysize int(config.screen_height * 0.84)
        padding (24, 24)
        background Solid("#202433ed")
        viewport:
            mousewheel True
            draggable True
            vbox:
                spacing 7
                label 'Gemini 立绘演示'
                text "动作"
                for pose_id, title in gemini_half_body_sprite_poses:
                    textbutton title:
                        action SetScreenVariable("pose", pose_id)
                        selected pose == pose_id
                text "表情"
                for face_id, title in gemini_half_body_sprite_expressions:
                    textbutton title:
                        action SetScreenVariable("expression", face_id)
                        selected expression == face_id
                textbutton "返回标题" action Return()
