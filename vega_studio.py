"""VEGA Studio for Windows. Requires Pillow, hidapi and pystray."""
import json
import os
import sys
import time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, Future
from threading import Thread
from pathlib import Path
from tkinter import ttk, colorchooser, filedialog, messagebox, simpledialog
from PIL import ImageTk
from vega_lcd import lcd_page
from vega_logo import ICON, logo
from vega_device import Keyboard, macro_bytes, require, RATE_CODES

HERE=Path(__file__).resolve().parent
HOME=Path(os.getenv("LOCALAPPDATA",Path.home()))/"VEGA Studio"
from vega_widgets import *
from vega_windows import WindowsFeatures, first_instance
from vega_editor import Editor
from vega_lighting import lighting_page
from vega_keytest import KeyTest, MEDIA_VK
from vega_manual import manual_page
from vega_updates import check_firmware, version
PAGES=["Key mapping","Macros","Lighting","Advanced keys","Clock & status","LCD Display","Lock notifications","Key test","User Manual","Settings"]
EFFECTS=dict(enumerate(["Off","Static","Reactive","Fade out","Starlight","Snow","Blossom","Breathing",
    "Spectrum","Fountain","Cross","Wave","Spiral","Burst","Double wave","Ripple","Stream","Peaks",
    "Rain","Shuttle"]))
EFFECTS.update({23:"Rainbow wheel",24:"Converge",25:"Neon"})
WIDTH={92:2,32:1.5,60:1.5,48:1.75,76:2.25,64:2.25,75:2.75,83:6.25,93:2,
       **dict.fromkeys([80,81,82,84,85,86,87],1.25)}
# Standard-layer CB format: type, modifier, optional second modifier, HID key.
SHORTCUTS={
    (7,227,0,8):("File Explorer","Win + E"),
    (7,227,0,7):("Show desktop","Win + D"),
    (7,227,0,21):("Run","Win + R"),
    (7,227,0,12):("Settings","Win + I"),
    (7,227,0,15):("Lock PC","Win + L"),
    (7,227,0,43):("Task view","Win + Tab"),
    (7,227,0,25):("Clipboard history","Win + V"),
    (7,227,225,22):("Screen snip","Win + Shift + S"),
    (7,226,0,43):("Switch apps","Alt + Tab"),
    (7,226,0,61):("Close window","Alt + F4"),
    (7,224,225,41):("Task Manager","Ctrl + Shift + Esc"),
    (7,227,0,19):("Project display","Win + P"),
    (7,224,0,6):("Copy","Ctrl + C"),
    (7,224,0,25):("Paste","Ctrl + V"),
    (7,224,0,27):("Cut","Ctrl + X"),
    (7,224,0,29):("Undo","Ctrl + Z"),
}

def label(k):
    return {13:"Vol −",14:"Vol +",15:"Mute",96:"This PC",27:"-",86:"Menu",83:"Space",29:"Num Lock",
            95:"Enter"}.get(k["value"],k["name"].removeprefix("Num ").split()[0])

class Studio(WindowsFeatures,Editor,KeyTest):
    def __init__(self,root,home=HOME):
        self.root,self.home=root,home
        self.show_on_launch=root.state()!="withdrawn"
        root.withdraw()
        root.iconbitmap(default=str(ICON))
        root.iconbitmap(str(ICON))
        self.brand_icon=ImageTk.PhotoImage(logo(32),master=root)
        root.title("VEGA Studio / WEIKAV VEGA108")
        dark_title_bar(root)
        root.configure(bg=BG)
        root.geometry(f"{min(1320,root.winfo_screenwidth()-40)}x{min(860,root.winfo_screenheight()-85)}")
        root.minsize(960,645)
        root.tk.call("tk","scaling",min(1.4,float(root.tk.call("tk","scaling"))))
        root.option_add("*Font","{Segoe UI} 10")
        style=ttk.Style()
        style.theme_use("clam")
        install_scrollbars(root,style)
        style.configure("TCombobox",background=TILE,fieldbackground=TILE,foreground=FG,arrowcolor=FG,
                        bordercolor=TILE,lightcolor=TILE,darkcolor=TILE)
        style.map("TCombobox",fieldbackground=[("readonly",TILE)],foreground=[("readonly",FG)])
        self.device=Keyboard()
        self.pool=ThreadPoolExecutor(1)
        self.busy=False
        self.recording=False
        self.art=None
        self.group="Shortcuts"
        self.sidebar=tk.Frame(root,bg=PANEL,width=182)
        self.sidebar.pack(side="left",fill="y")
        self.sidebar.pack_propagate(False)
        self.status_message=tk.StringVar()
        self.status=tk.Label(root,textvariable=self.status_message,bg=BG,fg=SUB,anchor="w",padx=20,pady=8)
        self.status.pack(side="bottom",fill="x")
        self.connection=tk.Frame(root,bg=BG)
        self.header=tk.Frame(root,bg=BG)
        self.board=tk.Canvas(root,bg=PANEL,highlightthickness=0,height=310)
        self.board.pack(fill="x",padx=18,pady=7)
        self.board.bind("<Configure>",self.draw)
        root.bind("<Configure>",lambda e:self.draw() if e.widget==root and hasattr(self,"cfg") else None)
        self.board.bind("<Button-1>",self.select)
        self.area=tk.Frame(root,bg=BG)
        self.area.pack(fill="both",expand=True,padx=18,pady=5)
        self.area.rowconfigure(0,weight=1)
        self.area.columnconfigure(0,weight=1)
        self.viewport=tk.Canvas(self.area,bg=BG,highlightthickness=0,width=1,height=1)
        self.viewport.grid(row=0,column=0,sticky="nsew")
        self.panel=tk.Frame(self.viewport,bg=PANEL,padx=14,pady=8)
        self.window=self.viewport.create_window(0,0,window=self.panel,anchor="nw")
        self.hscroll=ttk.Scrollbar(self.area,orient="horizontal",command=self.viewport.xview)
        self.vscroll=ttk.Scrollbar(self.area,command=self.viewport.yview)
        self.viewport.configure(xscrollcommand=self.hscroll.set,yscrollcommand=self.vscroll.set)
        self.viewport.bind("<Configure>",self.size_panel)
        self.panel.bind("<Configure>",self.size_panel)
        root.bind("<KeyPress>",lambda e:self.event(e,1))
        root.bind("<KeyRelease>",lambda e:self.event(e,0))
        root.bind("<FocusOut>",self.blur)
        root.protocol("WM_DELETE_WINDOW",self.on_close)
        root.report_callback_exception=lambda t,v,tb:messagebox.showerror("VEGA Studio",str(v))
        self.init_windows()
        self.load("2.4G")
        if self.last_page in PAGES and self.last_page!=self.page:
            self.render(self.last_page)
        self.start_windows()

    def load(self,mode):
        self.stash_editor()
        self.slots=None
        self.mode=mode
        self.sleep_minutes=None
        self.custom_color=False
        self.cfg=json.loads((HERE/f"VEGA108-{mode}.json").read_text("utf8"))
        self.keys={k["value"]:k for row in self.cfg["keyList"] for k in row}
        self.names={i:(k["name"] if k["name"].startswith("Num ") else label(k)) for i,k in self.keys.items()}
        self.codes={k["keyCode"]:self.names[i] for i,k in self.keys.items() if k["keyCode"] and i!=85}
        self.groups={}
        for n,name in self.codes.items():
            group=("Letters" if n<=29 else "Symbols" if n<=39 or 45<=n<=56 else
                   "Function" if 58<=n<=82 else "Numpad" if 83<=n<=99 else "Controls")
            self.groups.setdefault(group,{})[name]=(2,0,n,0)
        self.groups["Media"]={s:(3,n%256,n//256,0) for n,s in [(233,"Vol +"),(234,"Vol −"),(226,"Mute"),
            (205,"Play / Pause"),(181,"Next"),(182,"Previous"),(183,"Stop"),(402,"Calc"),(394,"Mail"),
            (404,"This PC")]}
        self.groups["Mouse"]={s:(1,p,n,0) for s,p,n in [("Left click",1,1),("Right click",1,2),
            ("Middle",1,4),("Back",1,8),("Forward",1,16),("Scroll up",3,1),("Scroll down",3,255)]}
        self.groups["Reset"]={"Factory key":(0,0,0,0)}
        self.lookup={v:k for group in self.groups.values() for k,v in group.items()}
        # Keep CB presets out of lookup so they pass the normal advanced-key validation.
        self.groups={"Shortcuts":{title:v for v,(title,_) in SHORTCUTS.items()},**self.groups}
        self.layer=self.selected=0
        self.page=PAGES[0]
        self.tested,self.down=set(),set()
        self.events=[]
        self.file=self.home/(mode+".json")
        self.maps,self.macros,self.light,self.settings=[{},{}],[],[1,"#baf57b",4,3],[0,5,1000]
        self.note("Local profile   /   "+mode+"    •    Connect to read your keyboard.")
        if self.file.exists():
            try:
                self.read_profile(self.file)
            except Exception:
                self.note("Local profile could not be loaded.")
        self.render()

    def switch_mode(self,mode):
        page=self.page
        self.load(mode)
        self.render(page)

    def read_profile(self,path):
        require(path.stat().st_size<1500000)
        p=json.loads(path.read_text("utf-8-sig"))
        require(p["mode"]==self.mode and p["version"]==1,"Select a profile for "+self.mode)
        d=p["profile"]
        maps=[{int(i):tuple(map(int,v.split(","))) for i,v in m.items()} for m in d["maps"]]
        require(len(maps)==2)
        for j,m in enumerate(maps):
            for i,value in m.items():
                self.validate(i,value,j)
                if value[0]==11:
                    pair={k for k,v in m.items() if v==value}
                    require(len(pair)==2 and {self.keys[k]["keyCode"] for k in pair}==set(value[2:]))
        require(len(d["macros"])<=100)
        for item in d["macros"]:
            require(isinstance(item["name"],str) and len(item["name"])<=40)
            macro_bytes(item["events"])
        l=d["light"]
        require(l["effect"] in EFFECTS and l["brightness"] in range(1,7) and l["speed"] in range(1,7))
        require(len(l["color"])==7 and l["color"][0]=="#" and all(c in "abcdefABCDEF0123456789" for c in l["color"][1:]))
        require(d["locks"] in range(8) and d["delay"] in range(21) and d["rate"] in (1000,4000,8000))
        self.maps,self.macros=maps,d["macros"]
        self.light=[l[k] for k in ("effect","color","brightness","speed")]
        self.custom_color=l.get("customColor") is True
        self.settings=[d[k] for k in ("locks","delay","rate")]

    def save(self,path=None):
        path=path or self.file
        data=dict(maps=[{k:",".join(map(str,v)) for k,v in m.items()} for m in self.maps],
            macros=self.macros,light=dict(zip(("effect","color","brightness","speed"),self.light),customColor=self.custom_color),
            locks=self.settings[0],delay=self.settings[1],rate=self.settings[2])
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(dict(mode=self.mode,version=1,profile=data),indent=2),"utf8")
        tmp.replace(path)

    def validate(self,i,v,layer):
        require(i in self.keys and i!=85 and not(layer and i in self.cfg["customKeysConfig"]["fnDisabledKeyIds"]),
                "This key is reserved on this layer.")
        t,a,b,c=v
        good=self.codes
        require(v in self.lookup or t==6 and 0<=a<100 and b==c==1 or not layer and (
            t==10 and a in good and b==c==0 or t==7 and a in good and a>=224 and
            (not b or b in good and b>=224) and c in good and c<224 or
            t==9 and a in good and b in good and 10<=c<=50 or
            t==11 and 1<=a<=4 and b in good and c in good and b!=c),"Invalid assignment.")

    def note(self,s):
        self.status_message.set(s)

    def run(self,job,done=None,quiet=False):
        if self.busy:
            return
        self.cancel_probe()
        self.busy=True
        was_connected=bool(self.device.port)
        self.root.attributes("-disabled",True)
        self.note("Communicating with keyboard…")
        future=self.pool.submit(job)
        def poll():
            if not future.done():
                self.root.after(40,poll)
                return
            self.root.attributes("-disabled",False)
            self.busy=False
            try:
                result=future.result()
                self.note(done(result) if done else result)
            except Exception as e:
                if not isinstance(e,ValueError) or "timed out" in str(e):
                    self.device.close()
                    self.slots=None
                    self.next_scan=time.monotonic()+0.5
                    self.next_wireless_check=0
                self.note(str(e))
                if not quiet:
                    messagebox.showerror("Keyboard communication",str(e))
            self.render(self.page if not was_connected and self.device.port else None)
        self.root.after(40,poll)

    def close(self):
        if not self.busy:
            self.release_keyboard()
            self.stop_test()
            self.stop_windows()
            self.pool.shutdown(wait=False)
            self.root.destroy()

    def connect(self):
        if self.device.port:
            self.release_keyboard()
            self.paused=True
            self.slots=None
            self.note("Disconnected. Toggle automatic switching to resume.")
            self.render()
        else:
            self.paused=False
            self.run(lambda:self.device.open(self.cfg),self.connected)

    def render(self,page=None):
        self.stop_test()
        self.stash_editor()
        self.recording=False
        if page:
            self.page=page
        # Navigation and connection changes trigger reads. A redraw after a
        # completed job, a local reset or a profile import must not trigger one.
        refresh=page is not None or not self.device.port
        if refresh:
            self.page_loaded=False
        if self.page=="Key test":
            self.prepare_test()
        sidebar_menu(self,PAGES)
        for area in (self.connection,self.header,self.panel):
            clear(area)
        for area in (self.connection,self.header,self.board):
            area.pack_forget()
        self.viewport.xview_moveto(0)
        self.viewport.yview_moveto(0)
        lighting=self.page=="Lighting"
        self.panel.configure(bg=BG if lighting else PANEL,padx=0 if lighting else 14,pady=0 if lighting else 8)
        if not lighting:
            self.connection.pack(before=self.area,fill="x",padx=18,pady=(12,4))
            text(self.connection,self.page,FG,18,True)
            buttons=tk.Frame(self.connection,bg=BG)
            buttons.pack(side="right")
            if self.device.port:
                text(buttons,self.mode+"   ·   FW "+self.device.info[8:10][::-1].hex().upper(),SUB)
                btn(buttons,"Disconnect",self.connect)
            else:
                combo(buttons,["2.4G","USB"],self.mode,self.switch_mode,7)
                btn(buttons,"Connect keyboard",self.connect,True)
            self.actions=tk.Frame(self.header,bg=BG)
            self.actions.pack(side="right")
            if self.page in ("Key mapping","Advanced keys","Key test"):
                self.board.pack(before=self.area,fill="x",padx=18,pady=7)
                self.draw()
        views={"Key mapping":self.mapping,"Lighting":self.lighting,"Macros":self.macro,
               "Advanced keys":self.advanced,"LCD Display":lambda:lcd_page(self),"Clock & status":self.clock_page,
               "Settings":self.options,"Lock notifications":self.notification_panel,"Key test":self.test,
               "User Manual":lambda:manual_page(self)}
        views[self.page]()
        if refresh and self.device.port and self.page in ("Settings","Lighting"):
            self.read_page(quiet=True)
        if not lighting and self.actions.winfo_children():
            before=self.board if self.board.winfo_manager() else self.area
            self.header.pack(before=before,fill="x",padx=18,pady=3)
        self.root.after_idle(self.size_panel)

    def size_panel(self,event=None):
        # Keep navigation fixed while making long rows reachable on small displays.
        width,height=self.area.winfo_width(),self.area.winfo_height()
        if width<2 or height<2:
            return
        need_w=self.panel.winfo_reqwidth()
        need_h=self.panel.winfo_reqheight() if self.page!="Lighting" else 560
        for _ in range(2):
            horiz=need_w>width
            vert=need_h>height
            width=self.area.winfo_width()-(self.vscroll.winfo_reqwidth() if vert else 0)
            height=self.area.winfo_height()-(self.hscroll.winfo_reqheight() if horiz else 0)
        if horiz:
            self.hscroll.grid(row=1,column=0,sticky="ew")
        else:
            self.hscroll.grid_remove()
        if vert:
            self.vscroll.grid(row=0,column=1,sticky="ns")
        else:
            self.vscroll.grid_remove()
        w,h=max(need_w,width),max(need_h,height)
        self.viewport.itemconfigure(self.window,width=w,height=h)
        self.viewport.configure(scrollregion=(0,0,w,h))

    def draw(self,event=None):
        if self.page=="Lighting":
            return
        cv=self.board
        cv.delete("all")
        w=cv.winfo_width()
        unit=min((w-30)/23,max(29,(self.root.winfo_height()-431)/6.6))
        if int(cv["height"])!=int(unit*6.6+18):
            cv.configure(height=int(unit*6.6+18))
        left=(w-23*unit)/2
        self.rects=[]
        for row,items in enumerate(self.cfg["keyList"]):
            x=0
            for k in items:
                i=k["value"]
                if not row and i in (1,5,9):
                    x+=2/3
                if i in (99,103,106,88):
                    x=15.5
                if i==90:
                    x=16.5
                if i in (13,29,45,61,77,93):
                    x=19
                width=WIDTH.get(i,1)
                height=2 if i in (95,110) else 1
                a,b=left+x*unit,10+(row+(.5 if row else 0))*unit
                c,d=a+unit*width-4,b+unit*height-4
                x+=width
                self.rects.append((a,b,c,d,i))
                name=label(k)
                fill="#323945" if width==1 and row else "#262c36"
                fg,edge=FG,"#424b59"
                if self.page in (PAGES[0],"Key test"):
                    v=self.assignment(i)
                    if v is not None:
                        if self.page==PAGES[0]:
                            fg=ACC
                        name=self.describe(v)
                if name in ("Num Lock","Num Enter"):
                    name=name.replace(" ","\n")
                elif len(name)>7:
                    name=name[:6]+"…"
                if self.page=="Key test" and i in self.tested:
                    fg=ACC
                if (self.page in (PAGES[0],"Advanced keys","Macros") and i==self.selected or
                    self.page=="Key test" and i in self.down):
                    fg,edge,fill=BG,ACC,ACC
                cv.create_rectangle(a,b+3,c,d+3,fill="#0c0e11",outline="")
                cv.create_rectangle(a,b,c,d,fill=fill,outline=edge)
                chars=max(map(len,name.splitlines()),default=1)
                size=max(9,int(min(unit*.25,(c-a)*1.55/chars)))
                cv.create_text((a+c)/2,(b+d)/2,text=name,justify="center",fill=fg,font=("Segoe UI",-size,"bold"))

    def select(self,e):
        for a,b,c,d,i in self.rects:
            if a<=e.x<=c and b<=e.y<=d and self.page in (PAGES[0],"Advanced keys","Macros") and not self.recording:
                self.selected=i
                self.render()
                break

    def assignment(self,i):
        if i==85:
            return (2,0,175,0)
        if i in self.maps[self.layer]:
            return self.maps[self.layer][i]
        current=self.device.layers[self.layer]
        if current and current[i*4]:
            return tuple(current[i*4:i*4+4])

    def describe(self,v):
        if v is None:
            return "Default"
        if v==(2,0,175,0):
            return "Fn"
        if v in SHORTCUTS:
            return SHORTCUTS[v][1].replace(" ","")
        t,a,b,c=v
        return self.lookup.get(v,{6:f"M{a+1}",7:"CB",9:"MT",10:"TGL",11:"SOCD",13:"Fn"}.get(t,"Custom"))

    def hardware(self,name,cmd,enabled=True):
        on=bool(self.device.port) and enabled
        btn(self.actions,name,cmd,on,on)

    def advanced_bindings(self,edits):
        bindings={}
        for layer in (0,1):
            data=self.device.layers[layer]
            for i in self.keys:
                v=edits[layer].get(i,tuple(data[i*4:i*4+4]) if data else None)
                if v and v[0] in (7,9,10,11):
                    bindings[layer,i]=v
        return bindings

    def stage(self,changes,layer):
        for i,v in changes.items():
            if v is not None:
                self.validate(i,v,layer)
        m=self.maps[layer].copy()
        for i in changes:
            old=m.get(i)
            if old and old[0]==11:
                for key in list(m):
                    if m[key]==old:
                        del m[key]
            m.pop(i,None)
        m.update({i:v for i,v in changes.items() if v is not None})
        proposed=self.maps.copy()
        proposed[layer]=m
        if any(v and v[0] in (7,9,10,11) for v in changes.values()):
            require(len(self.advanced_bindings(proposed))<=40,"Limit of 40 advanced keys reached.")
        self.maps[layer]=m
        self.layer=layer
        self.save()
        self.note("Local changes saved. Choose Apply layer to write them.")
        self.render(PAGES[0])

    def mapping(self):
        def switch(i):
            self.layer=i
            self.render()
        for i,s in enumerate(("Standard","Fn")):
            btn(self.actions,s,lambda i=i:switch(i),self.layer==i)
        changes=self.maps[self.layer]
        def apply():
            lines=[self.names[i]+"  →  "+self.detail(v) for i,v in changes.items()]
            summary="\n".join(lines[:16])+("  …" if len(lines)>16 else "")
            if messagebox.askyesno("Write layer",f"Apply {len(lines)} changes to the keyboard?\n\n"+summary):
                def done(result):
                    changes.clear()
                    self.save()
                    return result
                self.run(lambda:self.device.apply(self.layer,changes),done)
        self.hardware(f"Apply layer ({len(changes)})",apply,bool(changes))
        if self.layer in self.device.undo:
            self.hardware("Undo last write",lambda:self.run(lambda:self.device.apply(self.layer))
                if messagebox.askyesno("Restore layer","Restore the previous layer?") else None)
        row=line(self.panel)
        text(row,"SELECTED",SUB,9,True)
        text(row,self.names[self.selected]+"   →   "+self.detail(self.assignment(self.selected)),ACC,12,True)
        btn(row,"Clear edit",lambda:self.stage({self.selected:None},self.layer),enabled=self.selected in changes)
        row=line(self.panel)
        def group(g):
            self.group=g
            self.render()
        for g in self.groups:
            btn(row,g,lambda g=g:group(g),self.group==g)
        locked=self.selected==85 or self.layer and self.selected in self.cfg["customKeysConfig"]["fnDisabledKeyIds"]
        if locked:
            text(line(self.panel),"Reserved key on this layer.",SUB)
            return
        if self.group=="Shortcuts":
            if self.layer:
                text(line(self.panel),"Switch to Standard for shortcuts. For This PC, select Media on this layer.",SUB)
                return
            grid=line(self.panel)
            grid.columnconfigure((0,1,2,3),weight=1,uniform="shortcut")
            current=self.assignment(self.selected)
            for index,(v,(title,chord)) in enumerate(SHORTCUTS.items()):
                active=current==v
                tk.Button(grid,text=title+"\n"+chord,command=lambda v=v:self.stage({self.selected:v},self.layer),
                    font=("Segoe UI",10),bg=ACC if active else TILE,fg=BG if active else FG,
                    activebackground=ACC,activeforeground=BG,relief="flat",bd=0,pady=5,cursor="hand2"
                    ).grid(row=index//4,column=index%4,sticky="ew",padx=3,pady=3)
            row=line(self.panel)
            pc=self.groups["Media"]["This PC"]
            btn(row,"This PC",lambda:self.stage({self.selected:pc},self.layer),current==pc)
            text(row,"Win + E opens your default Explorer location. This PC uses the dedicated media key.",SUB,9)
            return
        for index,(s,v) in enumerate(self.groups[self.group].items()):
            if index%13==0:
                row=line(self.panel)
            btn(row,s,lambda v=v:self.stage({self.selected:v},self.layer),changes.get(self.selected)==v)

    def detail(self,v):
        if v is None:
            return "Default"
        if v in SHORTCUTS:
            title,chord=SHORTCUTS[v]
            return f"{title} ({chord})"
        t,a,b,c=v
        name=lambda x:self.codes.get(x,"?")
        return {7:" + ".join(name(n) for n in (a,b,c) if n),9:f"Tap {name(a)} / Hold {name(b)} · {c*10} ms",
                10:"Toggle "+name(a),11:f"SOCD {name(b)} + {name(c)} · Mode {a}"}.get(t,self.describe(v))

    def advanced(self):
        row=line(self.panel)
        text(row,"Source   "+self.names[self.selected],ACC,12,True)
        kind=combo(row,["SOCD · Opposing keys","MT · Tap / hold","TGL · Toggle","CB · Shortcut"],change=lambda _:fields(),width=23)
        fieldsrow=line(self.panel)
        def fields():
            clear(fieldsrow)
            def choice(title,items,initial):
                text(fieldsrow,title,SUB)
                box=combo(fieldsrow,items.values(),items[initial],width=10)
                return lambda:list(items)[box.current()]
            codes=self.codes
            match kind.current():
                case 0:
                    other=choice("Pair with",{i:self.names[i] for i,k in self.keys.items() if k["keyCode"] in codes},49 if self.selected!=49 else 52)
                    mode=choice("Mode",{i:str(i) for i in range(1,5)},3)
                    def build():
                        v=(11,mode(),self.keys[self.selected]["keyCode"],self.keys[other()]["keyCode"])
                        return {self.selected:v,other():v}
                case 1:
                    a=choice("Tap",codes,41)
                    b=choice("Hold",codes,224)
                    c=choice("Threshold",{n:f"{n*10} ms" for n in (10,15,20,25,30,40,50)},40)
                    build=lambda:{self.selected:(9,a(),b(),c())}
                case 2:
                    a=choice("Toggle",codes,4)
                    build=lambda:{self.selected:(10,a(),0,0)}
                case 3:
                    mods={n:s for n,s in codes.items() if n>=224}
                    a=choice("Modifier",mods,224)
                    b=choice("Second",{0:"None",**mods},0)
                    c=choice("Key",{n:s for n,s in codes.items() if n<224},6)
                    build=lambda:{self.selected:(7,a(),b(),c())}
            btn(fieldsrow,"Add to mapping",lambda:self.stage(build(),0),True)
        fields()
        row=line(self.panel)
        bindings=self.advanced_bindings(self.maps)
        text(row,f"Current bindings   {len(bindings)} / 40",ACC,10,True)
        if bindings:
            combo(row,[("Fn " if j else "")+self.names[i]+"  →  "+self.detail(v) for (j,i),v in bindings.items()],width=32)
        text(row,"Test input",SUB)
        test=tk.Entry(row,bg=BG,fg=FG,insertbackground=ACC,relief="flat",width=22)
        test.pack(side="left",ipady=6)
        btn(row,"Clear",lambda:test.delete(0,"end"))
        text(line(self.panel),"The count includes pending edits. Test input shows actual keyboard output after applying the layer.",SUB)

    def lighting(self):
        lighting_page(self,EFFECTS)

    def firmware_panel(self):
        device=self.device
        mode=self.mode
        row=line(self.panel)
        text(row,"Firmware",FG,13,True)
        fw=version(device.info) if device.port else None
        text(row,f"VEGA108 {mode}   ·   v{fw}" if fw else "Connect to read firmware",SUB)
        status=text(line(self.panel),"Check WEIKAV for keyboard firmware. Installation uses the official driver.",
                    SUB,wraplength=690,justify="left")

        def refresh():
            if not status.winfo_exists() or device is not self.device:
                return
            task=device.update_status
            if task is None:
                return
            if not task.done():
                check.configure(state="disabled")
                status.configure(text="Checking WEIKAV for firmware updates…")
                status.after(150,refresh)
                return
            check.configure(state="normal")
            status.configure(text=task.result())

        def start():
            if not device.port or device is not self.device:
                return
            name,info=device.product_name,bytes(device.info)
            task=Future()
            device.update_status=task
            def query():
                try:
                    task.set_result(check_firmware(mode,name,info))
                except Exception:
                    task.set_result("Update check failed. Try again or open the official driver.")
            # Leave the HID worker free for automatic switching during network I/O.
            Thread(target=query,daemon=True).start()
            refresh()
        check=btn(row,"Check for updates",start,bool(fw),bool(fw))
        btn(row,"Official driver",lambda:os.startfile("https://weikav.driveall.cn/custom-keys"))
        refresh()

    def read_page(self,quiet=False):
        self.page_loaded=False
        if self.page=="Lighting":
            def loaded(data):
                require(data[0] in EFFECTS,"Unsupported lighting effect.")
                self.custom_color=data[8]==0
                self.light=[data[0],"#"+data[1:4].hex(),max(1,min(6,data[9])),max(1,min(6,data[10]))]
                self.page_loaded=True
                self.save()
                return "Lighting loaded."
            self.run(lambda:self.device.transfer(19,16),loaded,quiet)
        else:
            def loaded(data):
                require(data[4]<=20,"Unsupported delay.")
                self.settings[:2]=[data[1]&7,data[4]]
                self.sleep_minutes=data[3]
                if self.device.current_rate:
                    self.settings[2]=self.device.current_rate
                self.page_loaded=True
                self.save()
                return ("Device settings and polling rate loaded." if self.device.current_rate
                        else "Settings loaded. Unknown polling rate. Rate changes are disabled.")
            self.run(self.device.read_settings,loaded,quiet)

    def options(self):
        self.startup_panel()
        row=line(self.panel)
        def update(*_):
            self.settings[:2]=[sum(v.get()<<i for i,v in enumerate(locks)),int(delay.get())]
            self.save()
        locks=[]
        for i,name in enumerate(["Win","Alt + Tab","Alt + F4"]):
            var=tk.IntVar(value=(self.settings[0]>>i)&1)
            locks.append(var)
            tk.Checkbutton(row,text="Disable "+name,variable=var,command=update,fg=FG,bg=PANEL,
                selectcolor=TILE,activebackground=PANEL,activeforeground=ACC).pack(side="left",padx=4)
        text(row,"Delay (ms)",SUB)
        delay=combo(row,range(21),self.settings[1],update,5)
        row=line(self.panel)
        text(row,"Light sleep timer",SUB)
        timer=combo(row,["Keep current"]+[f"{n} min" for n in range(1,31)],width=13)
        text(row,"Higher key delay can reduce repeated input.",SUB)
        if self.sleep_minutes in range(1,31):
            timer.current(self.sleep_minutes)
        timer.bind("<<ComboboxSelected>>",lambda e:setattr(self,"sleep_minutes",timer.current() or None))
        self.hardware("Read settings",self.read_page)
        row=line(self.panel)
        text(row,"Polling rate",FG,13,True)
        current=self.device.current_rate if self.page_loaded else None
        text(row,f"{self.mode}   ·   {current} Hz" if current else "Rate unavailable",ACC if current else SUB)
        text(row,"Target (Hz)",SUB)
        def select_rate(value):
            self.settings[2]=int(value)
            self.save()
        rate=combo(row,list(RATE_CODES),self.settings[2] if current else "",select_rate,8)
        if not current:
            rate.configure(state="disabled")
        def apply_device():
            hz=int(rate.get()) if current else None
            device,config=self.device,self.cfg
            values=(*self.settings[:2],self.sleep_minutes)
            if hz!=current:
                if not messagebox.askyesno("Apply device settings",
                        f"Apply settings and change {self.mode} from {current} Hz to {hz} Hz?\n\n"
                        "Keep the keyboard connected. Studio will reconnect and verify the settings.",
                        default="no",parent=self.root):
                    return
                if device is not self.device or config is not self.cfg or not device.port:
                    self.note("Connection changed. Select Read settings.")
                    return
                self.slots=None
            self.run(lambda:device.apply_settings(config,values,hz))
        self.hardware("Apply device settings",apply_device,self.page_loaded)
        text(line(self.panel),"Settings load automatically. Changing the rate reconnects the keyboard to verify the saved setting.",SUB)
        self.firmware_panel()
        def export():
            name=filedialog.asksaveasfilename(defaultextension=".json",initialfile=f"VEGA108-{self.mode}-profile.json")
            if name:
                self.save(Path(name))
                self.note("Profile exported.")
        def load():
            name=filedialog.askopenfilename(filetypes=[("Studio profile","*.json")])
            if name and messagebox.askyesno("Import profile","Replace current local edits and macros?"):
                self.read_profile(Path(name))
                if self.device.current_rate:
                    self.settings[2]=self.device.current_rate
                self.save()
                self.render()
                self.note("Profile imported locally.")
        row=line(self.panel)
        btn(row,"Import profile",load)
        btn(row,"Export profile",export)
        text(line(self.panel),"Profiles include pending edits, preferences and local macros. Importing a profile never changes the device rate.",SUB)

    def test(self):
        def reset():
            self.tested.clear()
            self.down.clear()
            self.render()
        def switch(layer):
            self.layer=layer
            self.render()
        for layer,name in enumerate(("Standard","Fn")):
            btn(self.actions,name,lambda layer=layer:switch(layer),layer==self.layer)
        btn(self.actions,"Clear test",reset)
        self.count=text(line(self.panel),f"{len(self.tested)} / 108 keys detected",ACC,14,True)
        text(line(self.panel),"Solid green = held    ·    Green text = detected    ·    Press keys while this window is active.",SUB)
        hint="Connect the keyboard to check Fn combinations."
        if self.fn_outputs:
            hint=("Fn detected via combination" if 85 in self.tested else "Test Fn on either layer")
            hint+="   ·   "+self.fn_description(next(iter(self.fn_outputs)))
        elif self.device.port:
            hint="No unique Fn media shortcut found in the saved layers."
        self.fn_hint=text(line(self.panel),hint,ACC,11,True)
        text(line(self.panel),"Fn alone may send no signal. A matching shortcut marks Fn in green. Windows may open the assigned app.",SUB)
        if self.maps[self.layer]:
            text(line(self.panel),"Pending edits are shown. Apply the layer in Key mapping before testing.",ACC)
        if not self.input_reader.active:
            text(line(self.panel),"Windows input unavailable. Some media keys may not be detected.",SUB)
        self.root.focus_set()

    def blur(self,e):
        if e.widget==self.root:
            if self.input_reader:
                self.drain_test()
                self.held.clear()
            self.down.clear()
            if self.recording:
                self.finish_recording()
                self.note("Recording stopped because this window lost focus.")
            if self.page=="Key test":
                self.draw()

    def event(self,e,on):
        if self.busy or not (self.recording or self.page=="Key test"):
            return
        vk=e.keycode
        special={27:41,8:42,9:43,13:40,20:57,32:44,44:70,145:71,19:72,45:73,36:74,33:75,46:76,35:77,
            34:78,39:79,37:80,40:81,38:82,144:83,111:84,106:85,109:86,107:87,110:99,93:101,
            160:225,161:229,162:224,163:228,164:226,165:230,16:225,17:224,18:226,91:227,92:231,189:45,187:46,219:47,221:48,220:49,186:51,222:52,
            192:53,188:54,190:55,191:56,48:39,96:98}
        code={"Shift_R":229,"Control_R":228,"Alt_R":230,"KP_Enter":88}.get(e.keysym,special.get(vk))
        for start,end,base in [(65,90,4),(49,57,30),(112,123,58),(97,105,89)]:
            if start<=vk<=end:
                code=base+vk-start
        if self.page=="Key test":
            if vk==13 and self.input_reader and self.input_reader.active:
                # Tk may label both keys Return. Only process the raw event.
                return "break"
            if vk in MEDIA_VK:
                self.test_signal((3,MEDIA_VK[vk]),on)
            elif code is not None:
                if not on and vk==16 and (2,code) not in self.held:
                    other=229 if code==225 else 225
                    if (2,other) in self.held:
                        code=other
                self.test_signal((2,code),on)
            return "break"
        i=next((i for i,k in self.keys.items() if k["keyCode"]==code),None)
        if i is None or bool(on)==(i in self.down):
            return "break"
        self.down.symmetric_difference_update([i])
        if self.recording and code in self.codes:
            now=time.monotonic()
            if self.events:
                self.events[-1][2]=self.record_ms or min(60000,max(1,round((now-self.last)*1000)))
            self.last=now
            self.events.append([code,on,self.record_ms or 20])
            self.record_progress()
            if len(self.events)>=120:
                self.finish_recording()
                self.note("Recording stopped at 120 events.")
        return "break"

if __name__=="__main__" and first_instance():
    root=tk.Tk()
    Studio(root)
    root.mainloop()
