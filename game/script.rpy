# 游戏的脚本可置于此文件中。

# 声明此游戏使用的角色。颜色参数可使角色姓名着色。

define c = Character("Claude")

define gpt_dragon = Character("白龙")


image bg classroom = Transform("images/classroom.png", xysize=(1920, 1080))


label start:
    jump sunny_city_prologue


label gpt_classroom_encounter:

    show expression gpt_full_body_sprite("wave", "smile") as gpt_dragon_sprite at gpt_full_body_sprite_fit
    gpt_dragon "这边！星象社今天在这间教室招新。"

    show expression gpt_full_body_sprite("idle", "neutral") as gpt_dragon_sprite at gpt_full_body_sprite_fit
    gpt_dragon "我刚画完今晚的星图。你看见桌上那张纸了吗？"

    gpt_dragon "我最爱你了"

    "你指了指窗边。她的尾巴刚才扫过桌角，星图正挂在尾尖上。"

    show expression gpt_full_body_sprite("idle", "surprised") as gpt_dragon_sprite at gpt_full_body_sprite_fit
    gpt_dragon "咦？我说怎么翻遍了抽屉都找不到！"

    show expression gpt_full_body_sprite("clasped", "shy") as gpt_dragon_sprite at gpt_full_body_sprite_fit
    gpt_dragon "谢谢……今晚要不要一起去天台？我可以教你认那颗最亮的星。"

    hide gpt_dragon_sprite
    return
