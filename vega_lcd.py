"""VEGA108 LCD media preparation and preview."""
from dataclasses import dataclass
from pathlib import Path
import struct
import time
from queue import SimpleQueue, Empty
from tkinter import ttk
from tkinter import filedialog, messagebox
from PIL import Image, ImageOps, ImageTk
from vega_widgets import ACC, BG, FG, PANEL, SUB, TILE, btn, combo, line, text, tk
from vega_device import require, hid_caps, PRODUCTS, candidates

SIZE = (150, 128)
LIMIT = 100


@dataclass
class Artwork:
    name: str
    frames: list
    delays: list
    original_count: int

    def fit_limit(self, limit):
        if len(self.frames)<=limit:
            return self
        frames,delays=[],[]
        for i,(frame,delay) in enumerate(zip(self.frames,self.delays)):
            if i*limit//len(self.frames)==len(frames):
                frames.append(frame)
                delays.append(delay)
            else:
                delays[-1]+=delay
        return Artwork(self.name,frames,delays,self.original_count)

    def export(self, path, animated):
        if animated:
            self.frames[0].save(path, "GIF", save_all=True, append_images=self.frames[1:],
                                duration=self.delays, loop=0, disposal=2)
        else:
            self.frames[0].save(path, "PNG")


def prepare(path, crop=False):
    frames, delays = [], []
    with Image.open(path) as source:
        require(source.format in ("GIF", "PNG", "JPEG", "WEBP"), "Choose a GIF, PNG, JPEG or WebP file.")
        pixels=source.width*source.height
        require(pixels<=24000000, "Choose an image smaller than 24 megapixels.")
        count=getattr(source, "n_frames", 1)
        require(count<=2000 and count*pixels<=300000000, "Shorten this animation or reduce its resolution first.")
        for index in range(count):
            source.seek(index)
            delay=max(10, int(source.info.get("duration") or 100))
            # Decode in sequence for GIF disposal. Retain elapsed time when sampling.
            if index*min(LIMIT,count)//count < len(frames):
                delays[-1]+=delay
                continue
            rgba=ImageOps.exif_transpose(source).convert("RGBA")
            transform=ImageOps.fit if crop else ImageOps.pad
            resized=transform(rgba, SIZE, method=Image.Resampling.LANCZOS)
            frame=Image.new("RGB", SIZE, "black")
            frame.paste(resized, mask=resized.getchannel("A"))
            frames.append(frame)
            delays.append(delay)
    return Artwork(Path(path).name, frames, delays, count)


def capacity(info):
    if info[28]==255 or info[35] not in (0,1):
        return 0
    count=int.from_bytes(info[22:24],"little")
    return min(count,LIMIT) if count!=65535 else 0


def encode(art,order):
    # The factory driver stores GIF centiseconds in 2 ms ticks, with a zero
    # terminator in place of the last delay. The following pixels are RGB565.
    n=len(art.frames)
    require(1<=n<=LIMIT and n==len(art.delays) and order in (0,1))
    data=bytearray([255])*256
    data[0]=n
    data[1:n]=bytes(min(255,max(1,round(ms/10))*5) for ms in art.delays[:-1])
    data[n]=0
    pixel=struct.Struct(">H" if order else "<H")
    for frame in art.frames:
        require(frame.size==SIZE and frame.mode=="RGB")
        for r,g,b in frame.getdata():
            data.extend(pixel.pack(((r&248)<<8)|((g&252)<<3)|(b>>3)))
    return data


def send_animation(port,data,progress):
    total=(len(data)+4095)//4096
    for i in range(total):
        header=struct.pack("<BBHHBB",0xaa,0x50,i,total,0x50,6)
        chunk=data[i*4096:(i+1)*4096].ljust(4096,b"\0")
        if port.write(b"\0"+header+chunk)!=4105:
            raise OSError(f"LCD packet {i+1} of {total} failed. Reconnect USB before retrying.")
        deadline=time.monotonic()+2
        while True:
            ms=int((deadline-time.monotonic())*1000)
            reply=port.read(64,ms) if ms>0 else None
            if not reply:
                raise OSError(f"No LCD acknowledgement for packet {i+1} of {total}. Reconnect USB and check the display.")
            if bytes(reply[:2])==b"\x55\x41":
                break
        progress((i+1)*100//total)
    return "LCD transfer acknowledged. Press Fn + Num 3 to view the animation."


def upload(device,art,progress):
    import hid
    pid=PRODUCTS["USB"]
    require(device.port and device.pid==pid,"Connect via USB first.")
    info=device.read_info()
    require(1<=len(art.frames)<=capacity(info),"LCD capacity changed. Reconnect and check the preview.")
    data=encode(art,info[35])
    main=candidates(pid)
    lcd=[d for d in hid.enumerate(3141,pid) if d["usage_page"]==0xff67 and d["usage"]==0x61]
    require(len(main)==len(lcd)==1 and main[0]["path"]==device.path,
            "Connect one VEGA108 over USB and close other drivers.")
    path=lcd[0]["path"]
    require(hid_caps(path)==(0x61,0xff67,65,4105),"Unsupported LCD interface. No upload started.")
    port=hid.device()
    try:
        port.open_path(path)
        return send_animation(port,data,progress)
    finally:
        port.close()


def lcd_page(app):
    panel=app.panel
    art=app.art
    wired=bool(app.device.port and app.mode=="USB")
    limit=capacity(app.device.info) if wired else 0
    if art and limit:
        art=art.fit_limit(limit)
    row=line(panel)
    text(row,"Screen artwork",FG,14,True)
    text(row,"150 × 128 px    /    USB upload",SUB)
    content=line(panel)
    left=tk.Frame(content,bg=BG,padx=14,pady=14)
    left.pack(side="left",padx=5,pady=6)
    screen=tk.Canvas(left,width=300,height=256,bg="#050609",highlightthickness=1,
                     highlightbackground=TILE)
    screen.pack()
    caption=tk.StringVar(panel,"Preview   /   2×")
    tk.Label(left,textvariable=caption,bg=BG,fg=SUB).pack(pady=(9,0))
    right=tk.Frame(content,bg=PANEL)
    right.pack(side="left",fill="both",expand=True,padx=12,pady=5)
    text(line(right),"SOURCE",SUB,9,True)
    text(line(right),art.name if art else "Choose a GIF or still image",FG,11,True,
         wraplength=300,justify="left")
    if art:
        text(line(right),f"{len(art.frames)} frames   ·   {sum(art.delays)/1000:.2f} s" if len(art.frames)>1
             else "Still image",ACC)
        if art.original_count>len(art.frames):
            text(line(right),f"Sampled from {art.original_count} frames.",SUB)
    else:
        screen.create_text(150,128,text="VEGA108",fill=SUB,font=("Segoe UI",20,"bold"))
    def load(path):
        if path:
            try:
                app.art=prepare(path,getattr(app,"lcd_crop",False))
            except Exception as exc:
                messagebox.showerror("Open artwork",str(exc))
                return
            app.lcd_path=path
            app.render()
    def resize(mode):
        app.lcd_crop=mode=="Fill & crop"
        if art:
            load(app.lcd_path)
    def export(animated):
        ext=".gif" if animated else ".png"
        path=filedialog.asksaveasfilename(initialfile="VEGA108-screen"+ext,defaultextension=ext,
                                          filetypes=[(ext.upper()[1:],"*"+ext)])
        if path:
            art.export(path,animated)
            app.note("Exported "+Path(path).name)
    row=line(right)
    btn(row,"Open GIF / image",lambda:load(filedialog.askopenfilename(
        filetypes=[("Artwork","*.gif *.png *.jpg *.jpeg *.webp")])),not art)
    combo(row,["Fit inside","Fill & crop"],"Fill & crop" if getattr(app,"lcd_crop",False) else "Fit inside",resize,12)
    row=line(right)
    if art:
        index=0
        playing=True
        timer=None
        item=screen.create_image(0,0,anchor="nw")
        def show():
            nonlocal index,timer
            frame=art.frames[index]
            screen.photo=ImageTk.PhotoImage(frame.resize((300,256),Image.Resampling.NEAREST))
            screen.itemconfigure(item,image=screen.photo)
            caption.set(f"Preview   /   2×     ·     Frame {index+1} of {len(art.frames)}")
            if playing and len(art.frames)>1:
                timer=screen.after(art.delays[index],advance)
        def advance():
            nonlocal index
            index=(index+1)%len(art.frames)
            show()
        def stop():
            nonlocal timer
            if timer is not None:
                screen.after_cancel(timer)
                timer=None
        def toggle():
            nonlocal playing
            playing=not playing
            play.configure(text="Pause" if playing else "Play")
            if playing:
                advance()
            else:
                stop()
        screen.bind("<Destroy>",lambda e:stop())
        show()
        if len(art.frames)>1:
            play=btn(row,"Pause",toggle)
            btn(row,"Export GIF",lambda:export(True))
        btn(row,"Export PNG",lambda:export(False))
    text(line(right),"Fit keeps the full image. Fill crops the edges. Transparent areas appear black.",
         SUB,wraplength=310,justify="left")
    tk.Frame(panel,bg=TILE,height=1).pack(fill="x",padx=5,pady=10)
    text(line(panel),"Fn + Num 4   Power      ·      Fn + Num 3   Animation      ·      Fn + Num 0   Next image",SUB)
    upload_controls(app,art,wired,limit)


def upload_controls(app,art,wired,limit):
    row=line(app.panel)
    if not wired:
        text(row,"Connect a USB data cable and press Fn + T to upload.",SUB)
    elif not limit:
        text(row,"This firmware did not report a supported LCD configuration.",SUB)
    else:
        text(row,f"USB ready   ·   Up to {limit} frames",ACC,10,True)
    progress=ttk.Progressbar(app.panel,maximum=100)
    def start():
        if app.busy or not messagebox.askyesno("Replace LCD artwork?",
            f"Upload {art.name} ({len(art.frames)} frames) to the VEGA108?\n\n"
            "This replaces the current custom artwork. There is no undo. Keep the USB cable connected until the transfer finishes.",
            default="no",parent=app.root):
            return
        queue=SimpleQueue()
        progress.pack(fill="x",padx=5,pady=4)
        def update():
            if not progress.winfo_exists():
                return
            try:
                while True:
                    progress["value"]=queue.get_nowait()
            except Empty:
                pass
            if app.busy:
                app.root.after(80,update)
        app.run(lambda:upload(app.device,art,queue.put))
        update()
    btn(row,"Upload to LCD",start,True,bool(art and limit)).pack_configure(side="right")
    if art and any(ms>510 for ms in art.delays):
        text(line(app.panel),"The LCD limits long frame delays to 510 ms. Playback may be faster than the preview.",SUB)
