define claude_full_body_sprite_poses = (('idle', '默认站姿'), ('wave', '挥手'), ('clasped', '双手交叠'), ('offer_book', '递书'))
define claude_full_body_sprite_expressions = (('neutral', '中性'), ('smile', '闭眼微笑'), ('surprised', '惊讶'), ('shy', '害羞'))

define claude_demo_zoom = 970.0 / 1536

transform claude_full_body_sprite_fit:
    zoom claude_demo_zoom
    xalign 0.5
    yalign 1.0

transform claude_demo_entrance:
    claude_full_body_sprite_fit
    xoffset 36
    alpha 0.0
    easeout 0.24 xoffset 0 alpha 1.0

transform claude_demo_invitation_camera:
    xalign 0.5
    yalign 0.36
    zoom 1.23

init python:
    def claude_full_body_sprite(pose="idle", expression="neutral"):
        root = "images/Claude/full_body"
        master = root + "/body/idle.png"
        layers = [(0, 0), master]
        if pose != "idle":
            action = root + "/action/" + pose
            layers = [(0, 0), AlphaMask(master, action + "_keep.png"), (0, 0), action + ".png"]
        return Composite(
            (1024, 1536),
            *layers,
            (450, 106), root + "/expression/" + expression + ".png",
        )

image claude_demo_backdrop = Solid("#302821")

label claude_sprite_demo:
    if renpy.loadable("images/classroom.png"):
        scene bg classroom
    else:
        scene claude_demo_backdrop

    play music "audio/music/book_exchange.ogg" loop fadein 1.0 volume 0.17
    show expression claude_full_body_sprite("wave", "smile") as claude_demo at claude_demo_entrance
    pause 0.24
    voice "audio/voice/claude/v100/01_saved_book.ogg"
    c "这边。旧书交换会快结束了，我给你留了一本故事集。"

    show expression claude_full_body_sprite("offer_book", "neutral") as claude_demo at claude_full_body_sprite_fit
    with Dissolve(0.16)
    voice "audio/voice/claude/v100/02_bookmark.ogg"
    c "你先翻到第七页吧。我把书签放在那里了。"

    show expression claude_full_body_sprite("idle", "neutral") as claude_demo at claude_full_body_sprite_fit
    with Dissolve(0.16)
    "你接过书，翻到第七页。夹着的是一片压平的菊花花瓣。你想，要是明天也能和她一起读就好了。"

    "一张借阅卡从书页间滑了出来。{nw=0.3}"
    show expression claude_full_body_sprite("idle", "surprised") as claude_demo at claude_full_body_sprite_fit
    with Dissolve(0.12)
    extend " Claude 看清卡上的字，忽然睁大了眼。"

    voice "audio/voice/claude/v100/03_new_entry.ogg"
    c "咦？借阅卡上怎么多了一行字？"

    "她把卡片转过来给你看。墨迹还没干，上面写着「明天下午，两人共读」。"

    show expression claude_full_body_sprite("idle", "neutral") as claude_demo at claude_full_body_sprite_fit
    voice "audio/voice/claude/v100/04_blank_time.ogg"
    c "我刚才只写了你的名字。约见的时间，我明明还没填。"

    camera at claude_demo_invitation_camera
    show expression claude_full_body_sprite("clasped", "shy") as claude_demo at claude_full_body_sprite_fit
    with Dissolve(0.18)
    pause 0.35
    show expression claude_full_body_sprite("clasped", "neutral") as claude_demo at claude_full_body_sprite_fit
    voice "audio/voice/claude/v100/05_invitation.ogg"
    c "不过，既然是明天下午，你愿意和我一起读吗？"

    stop music fadeout 0.75
    hide claude_demo
    camera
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
        add claude_full_body_sprite(pose, expression) at claude_full_body_sprite_fit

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
                for pose_id, title in claude_full_body_sprite_poses:
                    textbutton title:
                        style "claude_demo_button"
                        action SetScreenVariable("pose", pose_id)
                        selected pose == pose_id

            text "表情"
            grid 2 2:
                spacing 8
                for expression_id, title in claude_full_body_sprite_expressions:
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
