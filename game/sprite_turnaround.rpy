define sprite_turnaround_characters = ("DeepSeek", "Claude", "GPT", "Gemini")
define sprite_turnaround_sides = (
    ("left30", _("朝左 30°")),
    ("right30", _("朝右 30°")),
    ("left90", _("朝左 90°")),
    ("right90", _("朝右 90°")),
)

init python:
    def sprite_turnaround(character, angle="front"):
        return "images/{}/turnaround/{}.png".format(character, angle)


transform sprite_turnaround_fit:
    zoom 0.67
    xalign 0.5
    yalign 1.0


label sprite_turnaround_gallery:
    $ renpy.dynamic(quick_menu=False)
    scene bg classroom
    call screen sprite_turnaround_picker
    return


screen sprite_turnaround_picker():
    modal True
    default character = "DeepSeek"
    default angle = "front"
    key "game_menu" action Return()

    add Solid("#121e3b44")

    fixed:
        xpos 580
        xysize (1340, 1080)
        add sprite_turnaround(character, angle) at sprite_turnaround_fit

    frame:
        xpos 65
        yalign 0.5
        padding (30, 28)
        background Solid("#19253beF")

        vbox:
            spacing 14

            label _("侧身立绘")
            text _("角色")
            grid 2 2:
                spacing 10
                for name in sprite_turnaround_characters:
                    textbutton name:
                        style "turnaround_button"
                        action SetScreenVariable("character", name)

            text _("朝向")
            textbutton _("正面"):
                style "turnaround_button"
                action SetScreenVariable("angle", "front")

            grid 2 2:
                spacing 10
                for side, title in sprite_turnaround_sides:
                    textbutton title:
                        style "turnaround_button"
                        action SetScreenVariable("angle", side)

            textbutton _("返回标题") action Return()


style turnaround_button is button:
    xsize 220
    ysize 56
    background Solid("#304660")
    hover_background Solid("#47678a")
    selected_background Solid("#75572f")
    selected_hover_background Solid("#8f6b37")

style turnaround_button_text is button_text:
    size 28
    align (0.5, 0.5)
    idle_color "#f6f5fb"
    hover_color "#ffffff"
    selected_color "#fff0d8"
