"""Offline reference from the WEIKAV VEGA108 Start Guide, sections 02–05."""
import re
import webbrowser
from vega_widgets import tk, BG, PANEL, TILE, FG, SUB, ACC, line, text, btn, scroll_area

GUIDE = "https://drive.google.com/file/d/15POVAhHq-tJCQ47hqxBXMJt1wp3Ew3Rd/view"
HOLD = "Hold 3 s"
TAP = "Tap"
SECTIONS = {
    "Connection": [
        ("R", TAP, "Switch to 2.4G wireless. A slow green flash indicates connection in progress."),
        ("R", HOLD, "Pair the 2.4G receiver. When green flashes rapidly, plug in the receiver."),
        ("T", TAP, "Switch to wired USB. Connect a data cable and look for a slow white flash."),
        *[(key, action, detail) for number, key in enumerate("QWE", 1)
          for action, detail in [
              (TAP, f"Select Bluetooth channel {number} (VEGA108 BT{number}). Blue flashes slowly."),
              (HOLD, f"Pair Bluetooth channel {number}. When blue flashes rapidly, select VEGA108 BT{number} on your device.")]],
    ],
    "System": [
        ("Space", TAP, "Check battery level on the 1–0 number row in wireless mode with the cable unplugged."),
        ("Win", TAP, "Toggle Windows key lock. Steady white means locked. Unavailable in Mac mode."),
        ("M", HOLD, "Switch operating system mode. Three blue flashes indicate Windows and three white flashes indicate Mac."),
        ("D", HOLD, "Switch latency modes. Red indicates ultra-low latency and white indicates standard latency (default)."),
        ("S", TAP, "Enter low-power mode."),
        ("P", TAP, "Open the web driver. Switch to English input or enable Caps Lock if the address is typed incorrectly."),
        ("Esc", HOLD, "Factory reset. Restores defaults and may erase custom settings. Use with care."),
    ],
    "Display": [
        ("Num 4", TAP, "Turn the LCD on or off. Use the numeric keypad on the right for all display shortcuts."),
        ("Num 2", TAP, "Show the clock."),
        ("Num 1", TAP, "Show typed characters. An animation appears when idle."),
        ("Num 3", TAP, "Show the animated image or GIF."),
        ("Num 0", TAP, "Cycle through the preset images."),
    ],
    "Lighting": [
        ("\\", TAP, "Cycle the main backlight effect (backslash key)."),
        ("Enter", TAP, "Change the main backlight color for supported effects."),
        ("↑ / ↓", TAP, "Increase / decrease main brightness (Up / Down)."),
        ("← / →", TAP, "Increase / decrease effect speed (Left / Right)."),
        ("Pause", TAP, "Cycle side lighting near the USB port."),
        ("PgUp / PgDn", TAP, "Brighten / dim the USB side lights. The lowest setting turns them off."),
        ("Print", TAP, "Cycle front light bar effects (Print Screen)."),
        ("Scroll", TAP, "Cycle front dot matrix effects (Scroll Lock)."),
        ("Ins / Del", TAP, "Brighten / dim one front zone (Insert / Delete). The guide swaps the two zone labels."),
        ("Home / End", TAP, "Brighten / dim the other front zone. Check which zone responds on your keyboard."),
    ],
    "Windows": [
        (f"F{i}", TAP, action) for i,action in enumerate((
            "Open This PC (My Computer).", "Open the browser home page.", "Open Mail.",
            "No Windows shortcut listed.", "Launch the media player.", "Stop playback.",
            "Previous track.", "Play or pause.", "Next track."), 1)
    ] + [("F10–F12", TAP, "No Windows shortcut listed for F10, F11 or F12.")],
    "Mac": [
        ("F1–F12", TAP, "Send the regular function key. In Mac mode, the following actions use the F keys alone."),
        ("F1 / F2", "No Fn", "Decrease / increase screen brightness."),
        ("F3–F6", "No Fn", "No special action listed for F3, F4, F5 or F6."),
        ("F7", "No Fn", "Previous track."),
        ("F8", "No Fn", "Play or pause."),
        ("F9", "No Fn", "Next track."),
        ("F10", "No Fn", "Mute sound."),
        ("F11 / F12", "No Fn", "Decrease / increase volume."),
    ],
}


def matches(query, section, key, gesture, detail):
    words = re.sub(r"^fn\s*\+?\s*", "", query.strip().lower()).split()
    haystack = f"{section} {key} {gesture} {detail}".lower()
    if key.startswith("Num "):
        haystack += " numpad keypad lcd"
    if len(words)==1 and re.fullmatch(r"[a-z0-9]|f\d{1,2}", words[0]):
        return words[0] in re.findall(r"f\d+|\b[a-z0-9]\b", key.lower()) or (
            section=="Mac" and key=="F1–F12" and words[0] in {f"f{i}" for i in range(1,13)})
    return all(word in haystack for word in words if word != "+")


def manual_page(app):
    if not hasattr(app, "manual_query"):
        app.manual_query = tk.StringVar(app.root)
        app.manual_section = "All"
    row = line(app.panel)
    text(row, "Fn shortcuts", FG, 15, True)
    text(row, "VEGA108   /   Factory defaults", SUB)
    btn(row, "Official guide ↗", lambda: webbrowser.open(GUIDE)).pack_configure(side="right")
    text(line(app.panel), "Hold Fn and tap the key, or hold both keys for 3 seconds where marked. Custom mappings may differ.", SUB)
    row = line(app.panel)
    text(row, "Search", SUB, 10, True)
    search = tk.Entry(row, textvariable=app.manual_query, bg=BG, fg=FG, insertbackground=ACC,
                      selectbackground=TILE, relief="flat", width=24)
    search.pack(side="left", fill="x", expand=True, ipady=7, padx=6)
    count = text(row, "", ACC)
    filters = line(app.panel)
    buttons = {}
    view = scroll_area(app.panel, tk.Text, pady=6, bg=BG, fg=FG, relief="flat", width=1, height=4,
                       wrap="word", padx=15, cursor="arrow", font=("Segoe UI",10))
    view.configure(tabs=(155,245), state="disabled")
    view.tag_configure("section", foreground=SUB, font=("Segoe UI",10,"bold"), spacing1=15, spacing3=8)
    view.tag_configure("key", foreground=ACC, font=("Segoe UI",10,"bold"))
    view.tag_configure("gesture", foreground=SUB)
    view.tag_configure("hold", foreground="#ffcf82")
    view.tag_configure("warning", foreground="#ff928e")
    view.tag_configure("row", lmargin2=245, spacing1=7, spacing3=7)
    view.tag_configure("shade", background=PANEL)

    def refresh(event=None):
        view.configure(state="normal")
        view.delete("1.0","end")
        total=0
        for name,button in buttons.items():
            selected=name==app.manual_section
            button.configure(bg=ACC if selected else TILE, fg=BG if selected else FG)
        for section,rows in SECTIONS.items():
            if app.manual_section not in ("All",section):
                continue
            found=[row for row in rows if matches(app.manual_query.get(),section,*row)]
            if not found:
                continue
            view.insert("end",section.upper()+"\n","section")
            for i,(key,gesture,detail) in enumerate(found):
                tags=("row","shade") if i%2==0 else ("row",)
                prefix="" if gesture=="No Fn" else "Fn + "
                view.insert("end",prefix+key+"\t",tags+("key",))
                view.insert("end",gesture+"\t",tags+("hold" if gesture==HOLD else "gesture",))
                view.insert("end",detail+"\n",tags+("warning",) if key=="Esc" else tags)
                total+=1
        if not total:
            view.insert("end","No matches. Try a key or action, or clear the filters.","section")
        count.configure(text=f"{total} results" if total!=1 else "1 result")
        view.configure(state="disabled")
        view.yview_moveto(0)

    def select(name,reset=False):
        app.manual_section=name
        if reset:
            app.manual_query.set("")
        refresh()

    for name in ("All",*SECTIONS):
        buttons[name]=btn(filters,name,lambda n=name:select(n))
        buttons[name].configure(padx=8)
    btn(row,"Clear",lambda:select("All",True))
    search.bind("<KeyRelease>",refresh)
    search.bind("<<Paste>>",lambda e:search.after_idle(refresh))
    refresh()
