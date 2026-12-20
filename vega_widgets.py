import tkinter as tk
from tkinter import ttk
BG, PANEL, TILE, FG, SUB, ACC = "#101318","#1a1e25","#2a303a","#eef1f6","#a8b3c2","#baf57b"

def dark_title_bar(window):
    """Style the native Windows frame, including after a tray restore."""
    import ctypes
    from ctypes import wintypes
    if window.tk.call("tk","windowingsystem")!="win32":
        return
    def apply(event):
        if event.widget is not window:
            return
        try:
            ancestor=ctypes.windll.user32.GetAncestor
            ancestor.restype=wintypes.HWND
            hwnd=wintypes.HWND(ancestor(wintypes.HWND(window.winfo_id()),2))
            attribute=ctypes.windll.dwmapi.DwmSetWindowAttribute
            def set_value(key,value):
                data=wintypes.DWORD(value)
                return attribute(hwnd,key,ctypes.byref(data),ctypes.sizeof(data))
            if set_value(20,1)!=0:  # immersive dark mode on older Windows 10
                set_value(19,1)
            for key,color in ((35,BG),(36,FG)):  # Windows 11 caption and text
                set_value(key,int.from_bytes(bytes.fromhex(color[1:]),"little"))
        except (AttributeError,OSError):
            pass  # Keep the system frame if DWM is unavailable.
    window.bind("<Map>",apply,add="+")

def line(parent):
    f=tk.Frame(parent,bg=parent["bg"])
    f.pack(fill="x",pady=4)
    return f

def text(parent,s,color=FG,size=10,bold=False,**kw):
    w=tk.Label(parent,text=s,fg=color,bg=parent["bg"],font=("Segoe UI",size,"bold" if bold else "normal"),**kw)
    w.pack(side="left",padx=5)
    return w

def btn(parent,s,cmd,active=False,enabled=True):
    b=tk.Button(parent,text=s,command=cmd,bg=ACC if active else TILE,fg=BG if active else FG,
        activebackground="#87ceab",activeforeground=BG,relief="flat",bd=0,padx=12,pady=7,
        cursor="hand2",state="normal" if enabled else "disabled",disabledforeground="#737d8a")
    b.pack(side="left",padx=3,pady=2)
    return b

def combo(parent,values,initial=None,change=None,width=13):
    values=list(values)
    w=ttk.Combobox(parent,values=values,state="readonly",width=width)
    w.set(values[0] if initial is None else initial)
    w.pack(side="left",padx=6,ipady=4)
    if change:
        w.bind("<<ComboboxSelected>>",lambda e:change(w.get()))
    return w

def clear(parent):
    for child in parent.winfo_children():
        child.destroy()


def install_scrollbars(root,style):
    """Keep a full hit area while changing only the painted width."""
    from PIL import Image, ImageDraw, ImageTk
    images=root.scroll_images=[]
    def artwork(part,expanded):
        scale=4
        art=Image.new("RGB",(16*scale,18*scale),"#191919")
        ink=ImageDraw.Draw(art)
        if part=="thumb":
            width=6 if expanded else 2
            x=(16-width)*scale//2
            ink.rounded_rectangle((x,0,64-x-1,71),radius=width*2,fill="#969696")
        elif expanded and part in ("uparrow","downarrow"):
            ink.polygon([(16,46),(32,23),(48,46)],fill="#a0a0a0")
            if part=="downarrow":
                art=art.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        im=ImageTk.PhotoImage(art.resize((16,18),Image.Resampling.LANCZOS),master=root)
        images.append(im)
        return im
    for part in ("trough","thumb","uparrow","downarrow"):
        idle=artwork(part,False)
        hot=artwork(part,True)
        style.element_create("Vega."+part,"image",idle,("alternate",hot),("selected",hot),
                             border=(0,5,0,5) if part=="thumb" else 0,sticky="nswe")
    style.layout("Vertical.TScrollbar",[("Vega.trough",{"sticky":"nswe","children":[
        ("Vega.uparrow",{"side":"top","sticky":"we"}),
        ("Vega.downarrow",{"side":"bottom","sticky":"we"}),
        ("Vega.thumb",{"expand":True,"sticky":"nswe"})]})])
    # Class bindings include the Tcl scrollbars in ttk combobox popdowns.
    for sequence,state in (("<Enter>","alternate"),("<Leave>","!alternate"),
                           ("<ButtonPress-1>","selected"),("<ButtonRelease-1>","!selected"),
                           ("<Unmap>","!alternate !selected")):
        root.tk.call("bind","TScrollbar",sequence,"+%W state {"+state+"}")
    root.option_add("*TCombobox*Listbox.background",TILE)
    root.option_add("*TCombobox*Listbox.foreground",FG)
    root.option_add("*TCombobox*Listbox.selectBackground",ACC)
    root.option_add("*TCombobox*Listbox.selectForeground",BG)


def scroll_area(parent,widget,pady=0,**options):
    frame=tk.Frame(parent,bg=options.get("bg",BG))
    frame.pack(fill="both",expand=True,pady=pady)
    view=widget(frame,**options)
    bar=ttk.Scrollbar(frame,orient="vertical",command=view.yview)
    bar.pack(side="right",fill="y")
    view.pack(side="left",fill="both",expand=True)
    def update(first,last):
        bar.set(first,last)
        if float(first)<=0 and float(last)>=1:
            bar.pack_forget()
        elif not bar.winfo_manager():
            bar.pack(side="right",fill="y",before=view)
    view.configure(yscrollcommand=update)
    return view



def label(parent,title,fg=FG,size=10,bold=False,**kw):
    return tk.Label(parent,text=title,bg=parent["bg"],fg=fg,anchor="w",
                    font=("Segoe UI",size,"bold" if bold else "normal"),**kw)


def sidebar_menu(app,pages):
    sidebar=app.sidebar
    clear(sidebar)
    online=bool(app.device.port)
    label(sidebar,"  VEGA108",ACC,15,True,image=app.brand_icon,compound="left").pack(anchor="w",padx=14,pady=(24,3))
    label(sidebar,"KEYBOARD STUDIO",SUB,9).pack(anchor="w",padx=18)
    tk.Frame(sidebar,bg=TILE,height=1).pack(fill="x",padx=16,pady=20)
    label(sidebar,"CUSTOMIZE",SUB,9).pack(anchor="w",padx=18,pady=(0,10))
    label(sidebar,app.mode+" connection",SUB,9).pack(side="bottom",anchor="w",padx=17,pady=(0,20))
    state="Connected" if online else "Disconnected"
    if online and app.mode=="2.4G" and app.device.info[17]<=100:
        state+=f"   {app.device.info[17]}%"
    label(sidebar,"●  "+state,ACC if online else SUB).pack(side="bottom",anchor="w",padx=17)
    for i,name in enumerate(pages,1):
        active=name==app.page
        caption="ARGB lighting" if name=="Lighting" else name
        tk.Button(sidebar,text=f"{i:02}    {caption}",anchor="w",command=lambda p=name:app.render(p),
                  bg=TILE if active else PANEL,fg=ACC if active else FG,activebackground=TILE,
                  activeforeground=ACC,bd=0,padx=12,pady=6,cursor="hand2",
                  font=("Segoe UI",10,"bold" if active else "normal")).pack(fill="x",padx=8,pady=2)

