# 游戏的脚本可置于此文件中。

# 声明此游戏使用的角色。颜色参数可使角色姓名着色。

define c = Character("Claude")

define gpt_dragon = Character("白龙")

define s = Character("fucker")

image bg classroom = Transform("images/classroom.png", xysize=(1920, 1080))
image claude school = "images/claude school.png"

# 游戏在此开始。

transform claude_school_portrait:
    zoom 0.67
    xalign 0.5
    # 立绘延伸到画面底部，避免半透明对话框露出截断边缘。
    yalign 1.0

label start:

    scene bg classroom


    show claude school at claude_school_portrait

    # 此处显示各行对话。

    c "你好我是Claude"
    c "当前让我先带领你参观校园吧"


    hide claude school
    call gpt_classroom_encounter
    return

label gpt_classroom_encounter:

    show expression gpt_full_body_sprite("wave", "smile") as gpt_dragon_sprite at gpt_full_body_sprite_fit
    gpt_dragon "这边！星象社今天在这间教室招新。"

    show expression gpt_full_body_sprite("idle", "neutral") as gpt_dragon_sprite at gpt_full_body_sprite_fit
    gpt_dragon "我刚画完今晚的星图。你看见桌上那张纸了吗？"

    "你指了指窗边。她的尾巴刚才扫过桌角，星图正挂在尾尖上。"

    show expression gpt_full_body_sprite("idle", "surprised") as gpt_dragon_sprite at gpt_full_body_sprite_fit
    gpt_dragon "咦？我说怎么翻遍了抽屉都找不到！"

    show expression gpt_full_body_sprite("clasped", "shy") as gpt_dragon_sprite at gpt_full_body_sprite_fit
    gpt_dragon "谢谢……今晚要不要一起去天台？我可以教你认那颗最亮的星。"

    hide gpt_dragon_sprite
    return
