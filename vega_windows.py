import calendar
import ctypes
from ctypes import wintypes
import json
import subprocess
import sys
import time
import winreg
from datetime import datetime
from pathlib import Path
from queue import SimpleQueue
from threading import Thread
from vega_logo import logo
from vega_widgets import *
from vega_device import Keyboard, PRODUCTS, candidates

RUN=r"Software\Microsoft\Windows\CurrentVersion\Run"
LOCKS={"Num Lock":144,"Caps Lock":20,"Scroll Lock":145}

class MonitorInfo(ctypes.Structure):
    _fields_=[("size",wintypes.DWORD),("bounds",wintypes.RECT),
              ("work",wintypes.RECT),("flags",wintypes.DWORD)]

def visible_geometry(rect):
    x,y,w,h=rect
    user=ctypes.windll.user32
    user.MonitorFromRect.restype=ctypes.c_void_p
    area=wintypes.RECT(x,y,x+w,y+h)
    monitor=user.MonitorFromRect(ctypes.byref(area),2)  # nearest attached monitor
    info=MonitorInfo(ctypes.sizeof(MonitorInfo))
    if not user.GetMonitorInfoW(ctypes.c_void_p(monitor),ctypes.byref(info)):
        return None
    work=info.work
    # Tk dimensions exclude the title bar and resize borders.
    border=user.GetSystemMetrics(92)
    dx=2*(user.GetSystemMetrics(32)+border)
    dy=2*(user.GetSystemMetrics(33)+border)+user.GetSystemMetrics(4)
    w=max(960,min(w,work.right-work.left-dx))
    h=max(645,min(h,work.bottom-work.top-dy))
    x=max(work.left,min(x,work.right-w-dx))
    y=max(work.top,min(y,work.bottom-h-dy))
    return f"{w}x{h}+{x}+{y}"

def first_instance():
    # An auto-reset event lets a second launch restore the tray window.
    win=ctypes.WinDLL("kernel32",use_last_error=True)
    win.CreateEventW.restype=ctypes.c_void_p
    ctypes.set_last_error(0)
    handle=win.CreateEventW(None,False,False,"Local\\VEGA108Studio.ShowWindow")
    exists=ctypes.get_last_error()==183
    if not handle:
        return True
    global wake
    wake=ctypes.c_void_p(handle)
    if exists and "--startup" not in sys.argv:
        win.SetEvent(wake)
    return not exists

wake=None

def startup_command():
    args=[sys.executable]
    if not getattr(sys,"frozen",False):
        args=[str(Path(sys.executable).with_name("pythonw.exe")),str(Path(__file__).with_name("vega_studio.py"))]
    return subprocess.list2cmdline(args+["--startup"])

def configure_start(enabled):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN) as key:
        if enabled:
            winreg.SetValueEx(key,"VEGA Studio",0,winreg.REG_SZ,startup_command())
        else:
            try:
                winreg.DeleteValue(key,"VEGA Studio")
            except FileNotFoundError:
                pass

def enabled_at_login():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN) as key:
            return winreg.QueryValueEx(key,"VEGA Studio")[0] in (startup_command(),startup_command().removesuffix(" --startup"))
    except OSError:
        return False

class WindowsFeatures:
    def init_windows(self):
        self.pref_file=self.home/"preferences.json"
        self.window_file=self.home/"window.json"
        self.normal_rect=None
        self.maximized=False
        self.last_page=None
        try:
            saved=json.loads(self.window_file.read_text("utf8"))
            rect=saved.get("rect")
            if isinstance(rect,list) and len(rect)==4 and all(type(i) is int and abs(i)<100000 for i in rect):
                if rect[2]>=960 and rect[3]>=645:
                    self.normal_rect=rect
            self.maximized=saved.get("maximized") is True
            self.last_page=saved.get("page")
        except (OSError,ValueError,AttributeError):
            pass
        self.prefs=dict(auto=True,minimized=False,tray=False,notify=True,hourly=False,usb=True,login_sync=True)
        self.prefs.update({key:True for key in LOCKS})
        self.prefs["transparency"]=0
        try:
            data=json.loads(self.pref_file.read_text("utf8"))
            for k in self.prefs:
                if k=="transparency":
                    if type(data.get(k)) is int:
                        self.prefs[k]=max(0,min(100,data[k]))
                elif type(data.get(k)) is bool:
                    self.prefs[k]=data[k]
        except (OSError,ValueError,AttributeError):
            pass
        self.prefs["login"]=enabled_at_login()
        self.login_pending="--startup" in sys.argv and self.prefs["login_sync"]
        self.login_retry=0
        self.lock_state={}
        self.tray=None
        self.tray_queue=SimpleQueue()
        self.paused=False
        self.last_sync="No acknowledgement yet"
        self.next_sync=time.monotonic()+3600
        self.next_scan=0
        self.misses=0
        self.next_wireless_check=0
        self.stopping=False
        self.drafts={}
        self.slot=0
        self.editor=None
        self.syntax="Action script"
        self.background=None
        self.scan_text="Scan to check available interfaces."
        self.target=49
        self.bind_layer=0

    def track_window(self,event=None):
        if event and event.widget!=self.root:
            return
        state=self.root.state()
        if state=="zoomed":
            self.maximized=True
        elif state=="normal" and self.root.winfo_ismapped():
            w,h=self.root.winfo_width(),self.root.winfo_height()
            if w>=960 and h>=645:
                self.normal_rect=[self.root.winfo_x(),self.root.winfo_y(),w,h]
                self.maximized=False

    def save_window(self):
        self.track_window()
        try:
            self.home.mkdir(parents=True,exist_ok=True)
            tmp=self.window_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(rect=self.normal_rect,maximized=self.maximized,page=self.page)),"utf8")
            tmp.replace(self.window_file)
        except OSError:
            self.note("Could not save the window position.")

    def restore_window(self):
        zoom=self.maximized
        if self.normal_rect:
            geometry=visible_geometry(self.normal_rect)
            if geometry:
                self.root.geometry(geometry)
        self.root.deiconify()
        if zoom:
            self.root.update_idletasks()
            self.root.state("zoomed")

    def start_windows(self):
        self.tick_timer=self.root.after(150,self.tick)
        if self.prefs["minimized"] and "--startup" in sys.argv:
            self.hide()
        elif self.show_on_launch:
            self.restore_window()
        self.root.bind("<Configure>",self.track_window,add="+")

    def stop_windows(self):
        self.save_window()
        self.root.after_cancel(self.tick_timer)
        self.stopping=True
        if self.tray:
            self.tray.stop()
        if self.background:
            self.background.add_done_callback(lambda f:self.dispose_probe(f))

    @staticmethod
    def dispose_probe(f):
        if not f.exception() and f.result()[1]:
            f.result()[1].close()

    def preference(self,parent,key,title):
        var=tk.BooleanVar(value=self.prefs[key])
        def toggle():
            value=var.get()
            if key=="login":
                try:
                    configure_start(value)
                except OSError:
                    var.set(not value)
                    raise
            if key=="auto":
                self.paused=False
                self.next_scan=0
            if key=="hourly":
                self.next_sync=time.monotonic()+3600
            if key=="login_sync" and not value:
                self.login_pending=False
            self.prefs[key]=value
            self.save_preferences()
            if (key in LOCKS or key=="notify") and not value:
                self.dismiss_popup()
            self.note("Preferences saved.")
        tk.Checkbutton(parent,text=title,variable=var,command=toggle,fg=FG,bg=PANEL,selectcolor=TILE,
            activebackground=PANEL,activeforeground=ACC).pack(side="left",padx=5,pady=4)

    def startup_panel(self):
        text(line(self.panel),"Startup & connection",FG,13,True)
        row=line(self.panel)
        self.preference(row,"auto","Automatically switch USB / 2.4G")
        self.preference(row,"login","Start with Windows")
        self.preference(row,"minimized","Hide at Windows sign-in")
        self.preference(row,"tray","Close to tray")
        text(line(self.panel),"USB has priority. Disconnect pauses automatic reconnect. Startup and tray options apply to this Windows account.",SUB)
        row=line(self.panel)
        btn(row,"Scan devices",self.scan)
        btn(row,"Hide to tray",self.hide)
        btn(row,"Exit",self.close)
        text(row,self.scan_text,SUB)
        text(line(self.panel),"Keyboard & profiles",FG,13,True)

    def on_close(self):
        if self.prefs["tray"]:
            self.hide()
        else:
            self.close()

    def hide(self):
        self.save_window()
        if self.recording:
            self.finish_recording()
        if not self.tray:
            import pystray
            image=logo(64)
            menu=pystray.Menu(pystray.MenuItem("Open VEGA Studio",lambda:self.tray_queue.put("open"),default=True),
                pystray.MenuItem(lambda item:self.lock_caption(),None,enabled=False),
                pystray.MenuItem("Exit",lambda:self.tray_queue.put("exit")))
            self.tray=pystray.Icon("VEGA Studio",image,"VEGA Studio · "+self.lock_caption(),menu)
            def task():
                try:
                    self.tray.run()
                finally:
                    self.tray_queue.put("ended")
            Thread(target=task,daemon=True).start()
        self.root.withdraw()

    def lock_caption(self):
        return "   ".join(k+" "+("ON" if v else "OFF") for k,v in self.lock_state.items())

    def save_preferences(self):
        self.home.mkdir(parents=True,exist_ok=True)
        temp=self.pref_file.with_suffix(".tmp")
        temp.write_text(json.dumps(self.prefs),"utf8")
        temp.replace(self.pref_file)

    def notification_panel(self):
        text(line(self.panel),"Lock notifications",FG,14,True)
        self.preference(line(self.panel),"notify","Show lock changes on screen for 2 seconds")
        row=line(self.panel)
        for name in ("Num Lock","Scroll Lock","Caps Lock"):
            self.preference(row,name,name)
        text(line(self.panel),"These switches only control popups. The clock and tray still show all three lock states.",SUB)
        row=line(self.panel)
        text(row,"Transparency",FG,11,True)
        percent=text(row,str(self.prefs["transparency"])+"%",ACC,11,True)
        def change(n):
            self.prefs["transparency"]=n
            percent.configure(text=f"{n}%")
            self.save_preferences()
            if n==100:
                self.dismiss_popup()
            elif getattr(self,"popup",None) and self.popup.winfo_exists():
                self.popup.attributes("-alpha",1-n/100)
        from vega_lighting import slider
        track=tk.Frame(self.panel,bg=PANEL,height=28)
        track.pack(fill="x",padx=4)
        track.pack_propagate(False)
        slider(track,"",0,100,self.prefs["transparency"],change)
        ends=line(self.panel)
        text(ends,"0% · Opaque",SUB,9)
        text(ends,"100% · Hidden",SUB,9).pack_configure(side="right")
        row=line(self.panel)
        def preview():
            if self.prefs["transparency"]==100:
                self.note("100% transparency hides the entire popup.")
                return
            self.show_popup("Num Lock ON")
            self.note("Preview only. Lock states have not changed.")
        btn(row,"Preview popup",preview,True)
        text(row,"Preview works even when notifications are turned off.",SUB)

    def notify_locks(self,states):
        if not self.lock_state or not self.prefs["notify"]:
            return
        messages=[k+(" ON" if v else " OFF") for k,v in states.items()
                  if self.prefs[k] and self.lock_state[k]!=v]
        if messages:
            self.show_popup("   ".join(messages))

    def dismiss_popup(self):
        if getattr(self,"popup",None) and self.popup.winfo_exists():
            self.popup.destroy()

    def show_popup(self,caption):
        self.dismiss_popup()
        if self.prefs["transparency"]==100:
            return
        pop=self.popup=tk.Toplevel(self.root)
        pop.withdraw()
        pop.overrideredirect(True)
        pop.attributes("-topmost",True)
        pop.attributes("-alpha",1-self.prefs["transparency"]/100)
        width=max(320,len(caption)*14)
        pop.geometry(f"{width}x64+{max(0,(self.root.winfo_screenwidth()-width)//2)}+{self.root.winfo_screenheight()-155}")
        tk.Label(pop,bg=BG,fg=ACC,text=caption,font=("Segoe UI",14,"bold")).pack(fill="both",expand=True)
        pop.update_idletasks()
        user=ctypes.windll.user32
        hwnd=user.GetParent(pop.winfo_id())
        user.SetWindowLongW(hwnd,-20,user.GetWindowLongW(hwnd,-20)|0x08000000|0x80)
        pop.deiconify()
        pop.after(2000,pop.destroy)

    def clock_page(self):
        row=line(self.panel)
        text(row,"Display connection",FG,13,True)
        text(row,"VEGA108  /  "+self.mode if self.device.port else "Offline preview · Windows local time",SUB)
        btn(row,"Scan devices",self.scan)
        text(row,self.scan_text,SUB)
        panel=tk.Frame(self.panel,bg="#0b1718",padx=28,pady=12,highlightthickness=2,highlightbackground="#2b4946")
        panel.pack(pady=10,fill="x",padx=40)
        self.day_label=tk.Label(panel,bg=panel["bg"],fg="#99c8c1",font=("Segoe UI",12))
        self.day_label.pack()
        self.time_label=tk.Label(panel,bg=panel["bg"],fg="#ebfff9",font=("Consolas",46,"bold"))
        self.time_label.pack()
        self.lock_label=tk.Label(panel,bg=panel["bg"],fg=ACC,font=("Segoe UI",12,"bold"))
        self.lock_label.pack()
        self.paint_clock()
        row=line(self.panel)
        self.preference(row,"notify","Show lock changes for 2 seconds")
        self.preference(row,"usb","Sync on USB connection")
        self.preference(row,"hourly","Sync hourly while connected")
        self.preference(line(self.panel),"login_sync","Sync LCD at Windows sign-in (USB / 2.4G)")
        self.hardware("Sync time to LCD",self.sync,not self.device.port or self.device.info[28]!=255)
        text(line(self.panel),"Last LCD sync   ·   "+self.last_sync,SUB)
        text(line(self.panel),"Clock and lock indicators follow Windows. Sync sends local date and time to the keyboard.",SUB)

    def paint_clock(self):
        now=datetime.now()
        self.day_label.config(text=f"{calendar.day_name[now.weekday()].upper()}       {now.day:02} {calendar.month_abbr[now.month].upper()} {now.year}")
        self.time_label.config(text=now.strftime("%H:%M:%S"))
        self.lock_label.config(text=self.lock_caption())

    def connected(self,message):
        self.slots=None
        self.misses=0
        self.next_wireless_check=time.monotonic()+20
        self.last_sync="No acknowledgement yet"
        self.next_sync=time.monotonic()+3600
        if not self.login_pending and self.mode=="USB" and self.prefs["usb"] and self.device.info[28]!=255:
            self.root.after(100,self.auto_sync)
        return message

    def auto_sync(self):
        if not self.stopping and self.device.port and self.mode=="USB" and self.prefs["usb"]:
            if self.busy:
                self.root.after(250,self.auto_sync)
                return
            self.sync(True)

    def sync(self,quiet=False):
        def done(result):
            self.login_pending=False
            self.last_sync=result+"  /  "+self.mode
            try:
                self.home.mkdir(parents=True,exist_ok=True)
                (self.home/"last-sync.txt").write_text(self.last_sync,encoding="utf8")
            except OSError:
                pass
            return "LCD sync acknowledged at "+result
        self.next_sync=time.monotonic()+3600
        self.run(self.device.sync_clock,done,quiet)

    @staticmethod
    def interfaces():
        return [mode for mode,pid in PRODUCTS.items() if candidates(pid)]

    def scan(self):
        self.next_scan=0
        found=self.interfaces()
        self.scan_text="Found: "+", ".join(found) if found else "No VEGA108 interface found."
        if not self.device.port and found and self.mode not in found:
            page=self.page
            self.load(found[0])
            self.render(page)
        else:
            self.render()

    @staticmethod
    def probe(active,device,check_wireless=False):
        # Do not treat an idle receiver or a stale USB path as a live keyboard.
        for name,pid in PRODUCTS.items():
            paths=candidates(pid)
            if len(paths)!=1:
                continue
            if name==active and device.path==paths[0]["path"]:
                if name=="2.4G" and not check_wireless:
                    return name,None
                try:
                    device.read_info()
                    return name,None
                except (OSError,ValueError):
                    # Do not open another handle alongside a failed receiver.
                    # Still allow the other connection mode to take over.
                    continue
            d=Keyboard()
            try:
                cfg=json.loads(Path(__file__).with_name("VEGA108-"+name+".json").read_text("utf8"))
                d.open(cfg,timeout=0.7)
                return name,d
            except (OSError,ValueError) as exc:
                d.close()
                if name=="2.4G" and not active and isinstance(exc,OSError):
                    raise
        return None,None

    def cancel_probe(self):
        future,self.background=self.background,None
        if future:
            future.add_done_callback(self.dispose_probe)

    def release_keyboard(self):
        # Close on the same worker as reads, even when disconnecting mid-probe.
        self.cancel_probe()
        old,self.device=self.device,Keyboard()
        self.pool.submit(old.close)

    def check_switch(self,now):
        scan=self.prefs["auto"] or (self.login_pending and not self.device.port)
        if self.background and self.background.done():
            future,self.background=self.background,None
            if not scan or self.paused or self.recording or self.busy:
                self.dispose_probe(future)
                return
            if future.exception():
                error=future.exception()
                self.note(str(error) if isinstance(error,OSError) else "Device scan failed. Retrying later.")
                self.next_scan=now+3
                return
            name,d=future.result()
            if name:
                self.misses=0
                if name=="2.4G" and now>=self.next_wireless_check:
                    self.next_wireless_check=now+20
            if d:
                self.device.close()
                page=self.page
                if name!=self.mode:
                    self.load(name)
                self.device=d
                self.note(self.connected("Connected via "+name))
                self.render(page)
            elif not name and self.device.port:
                self.misses+=1
                if self.misses<2 and self.mode!="2.4G":
                    self.next_scan=now+0.4
                    return
                self.device.close()
                self.slots=None
                self.render()
                self.note("Waiting for VEGA108.")
                self.next_scan=now+0.4
        if scan and not self.paused and not self.background and now>=self.next_scan:
            self.next_scan=now+1.5
            self.background=self.pool.submit(self.probe,self.mode if self.device.port else None,
                                             self.device,now>=self.next_wireless_check)

    def tick(self):
        if self.stopping:
            return
        self.tick_timer=self.root.after(250,self.tick)
        if wake and ctypes.windll.kernel32.WaitForSingleObject(wake,0)==0:
            self.tray_queue.put("open")
        while not self.tray_queue.empty():
            action=self.tray_queue.get()
            if action=="exit":
                if self.busy:
                    self.root.after(500,lambda:self.tray_queue.put("exit"))
                else:
                    self.close()
                return
            if action=="ended":
                self.tray=None
            if self.root.state()=="withdrawn":
                self.restore_window()
            else:
                self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        states={k:bool(ctypes.windll.user32.GetKeyState(v)&1) for k,v in LOCKS.items()}
        if states!=self.lock_state:
            self.notify_locks(states)
            self.lock_state=states
            if self.tray:
                self.tray.title="VEGA Studio · "+self.lock_caption()
                self.tray.update_menu()
        if self.page=="Clock & status":
            self.paint_clock()
        if self.busy or self.recording:
            return
        now=time.monotonic()
        self.check_switch(now)
        if self.busy:
            return
        if self.login_pending and not self.paused and self.device.port:
            if self.device.info[28]==255:
                self.login_pending=False
                self.note("This device reports no LCD clock.")
            elif now>=self.login_retry:
                # Keep the request pending until an acknowledgement arrives.
                self.login_retry=now+15
                self.sync(True)
            return
        if self.prefs["hourly"] and self.device.port and self.device.info[28]!=255 and now>=self.next_sync:
            self.sync(True)

