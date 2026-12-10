define prologue_player = Character("我")
define prologue_gpt = Character("GPT")
define prologue_gemini = Character("Gemini")

transform prologue_position(horizontal, scale):
    xcenter horizontal
    yalign 1.0
    zoom scale

transform prologue_window_closeup:
    xalign 0.32
    yalign 0.3
    zoom 1.12


label sunny_city_prologue:
    scene bg classroom with Fade(0.3, 0.15, 0.45)
    play music "audio/music/book_exchange.ogg" loop fadein 1.0 volume 0.19

    show expression deepseek_full_body_sprite("clasped", "neutral") as prologue_deepseek at prologue_position(0.32, 0.61)
    with Dissolve(0.23)
    voice "audio/voice/sunny_city_prologue/01_narrator_wakeup.ogg"
    "我第二次睁眼，脸颊贴着一张晒暖的课桌。花店的玻璃、打着卷的蓝尾巴，还有昏过去前脱口而出的那句「大肥鱼」，这会儿全想起来了。"

    # Same pose and framing while she processes the second nickname.
    voice "audio/voice/sunny_city_prologue/02_player_fish.ogg"
    prologue_player "……鱼小姐？"
    show expression deepseek_full_body_sprite("clasped", "surprised") as prologue_deepseek
    with Dissolve(0.13)
    pause 0.30
    voice "audio/voice/sunny_city_prologue/03_deepseek_water.ogg"
    deepseek_maid "是 DeepSeek。刚才你叫完「大肥鱼」就睡过去了。先喝水，慢一点。"

    show expression deepseek_full_body_sprite("idle", "shy") as prologue_deepseek
    voice "audio/voice/sunny_city_prologue/04_deepseek_nickname.ogg"
    deepseek_maid "叫鱼小姐也行。小声点，别让门口那两个听见。"

    show expression claude_full_body_sprite("wave", "smile") as prologue_claude at prologue_position(0.73, 0.62)
    with Dissolve(0.22)
    voice "audio/voice/sunny_city_prologue/05_claude_book_exchange.ogg"
    c "她在这里守了你一上午。我叫 Claude，这间教室平时用来换书。你可以待到想走为止。"

    show expression claude_full_body_sprite("offer_book", "neutral") as prologue_claude
    with Dissolve(0.17)
    voice "audio/voice/sunny_city_prologue/06_claude_map.ogg"
    c "给你。城里的地图夹在扉页。出口记不住的话，就沿街走到花店。"

    show expression claude_full_body_sprite("idle", "neutral") as prologue_claude
    voice "audio/voice/sunny_city_prologue/07_narrator_library_card.ogg"
    "我接过书，里面掉出一张借阅卡。上一个借书人用铅笔写了「明天归还」，日期那栏磨得起了毛。"
    voice "audio/voice/sunny_city_prologue/08_narrator_route.ogg"
    "卡的背面还有半条歪歪扭扭的路线，拐角画着一条鱼。我的手指顺着铅笔线走到尽头，忽然有点想念这个我连名字都不知道的地方。"

    # Cut to the doorway before the newcomers cross the room.
    hide prologue_deepseek
    hide prologue_claude
    show expression gpt_full_body_sprite("wave", "smile") as prologue_white_dragon at prologue_position(0.29, 0.62)
    show expression gemini_half_body_sprite("adjust_hair", "neutral") as prologue_gemini at prologue_position(0.72, 0.78)
    with Dissolve(0.24)
    voice "audio/voice/sunny_city_prologue/09_gpt_seat.ogg"
    prologue_gpt "早！我是 GPT，叫我白龙也行。窗边那把椅子归你，我拿尾巴占了半天。"

    voice "audio/voice/sunny_city_prologue/10_player_morning.ogg"
    prologue_player "现在还是早上吗？"
    show expression gpt_full_body_sprite("wave", "surprised") as prologue_white_dragon
    with Dissolve(0.13)
    voice "audio/voice/sunny_city_prologue/11_gpt_afternoon.ogg"
    prologue_gpt "我刚想说下午好来着。"

    show expression gpt_full_body_sprite("clasped", "shy") as prologue_white_dragon
    show expression gemini_half_body_sprite("clasped", "sad") as prologue_gemini
    with Dissolve(0.16)
    voice "audio/voice/sunny_city_prologue/12_gemini_date.ogg"
    prologue_gemini "我叫 Gemini。你想得起今天是几号吗？"
    voice "audio/voice/sunny_city_prologue/13_narrator_calendar.ogg"
    "我摇了摇头。比起日期，我先想起了水杯的温度。她顺着我的视线望过去，把翻到一半的日历轻轻合上。"

    show expression gemini_half_body_sprite("clasped", "determined") as prologue_gemini
    voice "audio/voice/sunny_city_prologue/14_gemini_today.ogg"
    prologue_gemini "那就从今天记。你醒了，我们四个都见到了。日历用不上。"

    voice "audio/voice/sunny_city_prologue/15_narrator_chair.ogg"
    "我把窗边的椅子拉出来。椅脚划过地板，四个人一起望了过来。我这才发现，她们一直站着等我先坐。"
    show expression deepseek_full_body_sprite("wave", "smile") as prologue_deepseek at prologue_position(0.18, 0.57)
    show expression claude_full_body_sprite("clasped", "smile") as prologue_claude at prologue_position(0.40, 0.57)
    show expression gpt_full_body_sprite("idle", "neutral") as prologue_white_dragon at prologue_position(0.62, 0.57)
    show expression gemini_half_body_sprite("wave", "smile") as prologue_gemini at prologue_position(0.84, 0.70)
    with Dissolve(0.25)
    voice "audio/voice/sunny_city_prologue/16_player_tomorrow.ogg"
    prologue_player "你们明天还来吗？地图上那家花店，我想再去看看。"

    camera at prologue_window_closeup
    show expression deepseek_full_body_sprite("clasped", "shy") as prologue_deepseek
    with Dissolve(0.19)
    pause 0.28
    voice "audio/voice/sunny_city_prologue/17_deepseek_flower_shop.ogg"
    deepseek_maid "来。你站在花店门口喊一声，我就听得见。"

    voice "audio/voice/sunny_city_prologue/18_narrator_reflection.ogg"
    "窗外，树叶被风吹翻了一面。玻璃里那片金黄的倒影，还停在原来的地方。"
    voice "audio/voice/sunny_city_prologue/19_narrator_tomorrow.ogg"
    "我拿起铅笔，在借阅卡上也写了一个「明天」。"

    stop music fadeout 0.8
    scene black
    camera
    with Fade(0.45, 0.15, 0.0)
    return
