"""Dark ARGB controls for VEGA Studio."""
import colorsys
from vega_widgets import BG, PANEL, TILE, ACC, FG, SUB, btn, combo, tk, label
from vega_device import require


def slider(parent,title,low,high,initial,changed):
    box=tk.Frame(parent,bg=PANEL)
    box.pack(fill="both",expand=True)
    head=tk.Frame(box,bg=PANEL)
    if title:
        head.pack(fill="x")
    label(head,title).pack(side="left")
    number=label(head,str(initial),SUB)
    number.pack(side="right")
    bar=tk.Canvas(box,bg=PANEL,height=24,highlightthickness=0,cursor="hand2",takefocus=True)
    bar.pack(fill="x")
    def paint(event=None):
        w=max(21,bar.winfo_width())
        end=10+(w-20)*(int(number["text"])-low)/(high-low)
        bar.delete("all")
        bar.create_line(10,12,w-10,12,width=4,fill="#404955",capstyle="round")
        bar.create_line(10,12,end,12,width=4,fill=ACC,capstyle="round")
        bar.create_oval(end-6,6,end+6,18,width=3,fill=PANEL,outline=ACC)
    def move(n):
        n=max(low,min(high,n))
        if n!=int(number["text"]):
            number.configure(text=n)
            paint()
            changed(n)
    def drag(e):
        bar.focus_set()
        move(low+round((high-low)*(e.x-10)/max(1,bar.winfo_width()-20)))
    bar.bind("<Configure>",paint)
    bar.bind("<Button-1>",drag)
    bar.bind("<B1-Motion>",drag)
    for key,delta in (("Left",-1),("Right",1),("Up",1),("Down",-1)):
        bar.bind("<"+key+">",lambda e,d=delta:move(int(number["text"])+d))
    bar.bind("<Home>",lambda e:move(low))
    bar.bind("<End>",lambda e:move(high))


def lighting_page(app,effects):
    online=bool(app.device.port)
    main=app.panel
    label(main,"ARGB lighting",FG,20,True).pack(anchor="w",pady=(10,0))
    label(main,"Adjust color, motion and brightness for your VEGA108.",SUB).pack(anchor="w",pady=(1,10))
    connection=tk.Frame(main,bg=PANEL,padx=12,pady=8)
    connection.pack(fill="x",pady=(0,12))
    connection.columnconfigure(1,weight=1)
    for col,heading in enumerate(("CONNECTION","KEYBOARD")):
        label(connection,heading,SUB,9,True).grid(row=0,column=col,sticky="w",padx=6)
    mode=tk.Frame(connection,bg=PANEL)
    mode.grid(row=1,column=0)
    selector=combo(mode,["2.4G","USB"],app.mode,app.switch_mode,9)
    if online:
        selector.configure(state="disabled")
    model=label(connection,f"   WEIKAV VEGA108   ·   {app.mode}   ·   {app.cfg['vendorId']:04X}:{app.cfg['productId']:04X}",width=10)
    model.configure(bg=TILE,pady=6)
    model.grid(row=1,column=1,sticky="ew",padx=5)
    buttons=tk.Frame(connection,bg=PANEL)
    buttons.grid(row=1,column=2)
    btn(buttons,"Scan devices",app.scan)
    btn(buttons,"Connect",app.connect,not online,not online)
    btn(buttons,"Disconnect",app.connect,False,online)
    firmware="Keyboard firmware   ·   "+app.device.info[8:10][::-1].hex().upper() if online else app.scan_text
    label(connection,firmware,SUB,9).grid(row=2,column=0,columnspan=3,sticky="w",padx=6,pady=(3,0))
    card=tk.Frame(main,bg=PANEL,padx=18,pady=14)
    card.pack(fill="both",expand=True)
    bottom=tk.Frame(card,bg=PANEL)
    bottom.pack(side="bottom",fill="x",pady=(8,0))
    def read(data):
        require(data[0] in effects,"Unsupported lighting effect.")
        app.custom_color=data[8]==0
        app.light=[data[0],"#"+data[1:4].hex(),max(1,min(6,data[9])),max(1,min(6,data[10]))]
        app.save()
        return "Lighting loaded."
    def reset():
        app.light=[1,"#baf57b",4,3]
        app.custom_color=False
        app.save()
        app.render()
        app.note("Local defaults restored. Apply to update the keyboard.")
    btn(bottom,"Read lighting",lambda:app.run(lambda:app.device.transfer(19,16),read),False,online)
    btn(bottom,"Reset lighting",reset)
    apply=tk.Frame(bottom,bg=PANEL)
    apply.pack(side="right")
    btn(apply,"Apply & save lighting",lambda:app.run(lambda:app.device.apply_lighting(app.light,app.custom_color)),online,online)
    controls=tk.Frame(card,bg=PANEL)
    controls.pack(fill="both",expand=True,padx=4)
    label(controls,"Effect & color",FG,13,True).pack(anchor="w")
    label(controls,"22 built-in effects   ·   Changes stay local until applied.",SUB,9).pack(anchor="w",pady=(3,9))
    custom=tk.BooleanVar(value=app.custom_color)
    def toggle():
        app.custom_color=custom.get()
        app.save()
    def change(index,value):
        app.light[index]=value
        app.save()
    effectrow=tk.Frame(controls,bg=PANEL)
    effectrow.pack(fill="x",pady=(0,8))
    effect=combo(effectrow,effects.values(),effects[app.light[0]],lambda value:change(0,list(effects)[effect.current()]))
    effect.pack_configure(fill="x",expand=True,padx=0)
    hue,sat,value=colorsys.rgb_to_hsv(*(v/255 for v in bytes.fromhex(app.light[1][1:])))
    hs=[round(hue*255),round(sat*255)]
    def color_change(index,n):
        hs[index]=n
        rgb=colorsys.hsv_to_rgb(hs[0]/255,hs[1]/255,value or 1)
        custom.set(True)
        app.custom_color=True
        change(1,"#"+"".join(f"{round(x*255):02x}" for x in rgb))
    tk.Checkbutton(controls,text="Use custom color",variable=custom,command=toggle,bg=PANEL,fg=FG,
                   selectcolor=TILE,activeforeground=ACC,activebackground=PANEL).pack(side="bottom",anchor="w")
    slider(controls,"Brightness",1,6,app.light[2],lambda n:change(2,n))
    slider(controls,"Effect speed",1,6,app.light[3],lambda n:change(3,n))
    slider(controls,"Hue",0,255,hs[0],lambda n:color_change(0,n))
    slider(controls,"Saturation",0,255,hs[1],lambda n:color_change(1,n))

