"""Foreground-only Windows input for the Key test page."""
import ctypes as ct
from ctypes import wintypes as wt
from collections import deque
import struct

# Consumer usage IDs are distinct from virtual keys and keyboard HID usages.
MEDIA_VK={172:547,173:226,174:234,175:233,176:181,177:182,178:183,
          179:205,180:394,181:387,182:404,183:402}
# In Windows mode the firmware translates these F keys after layer lookup.
# F4 and F10–F12 have no documented Windows media shortcut.
WINDOWS_FN={1:404,2:547,3:394,5:387,6:183,7:182,8:205,9:181}
MEDIA_NAMES={547:"Browser home",387:"Media player",183:"Stop playback"}
DEFAULT_MEDIA={13:234,14:233,15:226,96:404}
SHIFT_VK={225:160,229:161}

def output(action):
    t,a,b,c=action
    if t==2 and not a and not c:
        return (2,b)
    if t==3:
        return (3,a+256*b)
    if t==7:
        return (7,c,frozenset(x for x in (a,b) if x))
    if t==10:
        return (2,a)

class Device(ct.Structure):
    _fields_=[("page",wt.WORD),("usage",wt.WORD),("flags",wt.DWORD),("target",wt.HWND)]

class Header(ct.Structure):
    _fields_=[("kind",wt.DWORD),("size",wt.DWORD),("device",wt.HANDLE),("param",wt.WPARAM)]

user=ct.windll.user32
controls=ct.windll.comctl32
hid=ct.windll.hid
Callback=ct.WINFUNCTYPE(ct.c_ssize_t,wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM,ct.c_size_t,ct.c_size_t)
controls.DefSubclassProc.restype=ct.c_ssize_t
controls.DefSubclassProc.argtypes=Callback._argtypes_[:4]
user.GetAncestor.restype=wt.HWND

def source_ids(device):
    # RID_DEVICE_INFO_HID starts with VID and PID after cbSize and dwType.
    info=(wt.DWORD*8)()
    size=wt.UINT(ct.sizeof(info))
    info[0]=size.value
    if user.GetRawInputDeviceInfoW(wt.HANDLE(device),0x2000000b,info,ct.byref(size))>=16:
        return info[2],info[3]

def fn_bindings(layers,keys,fn_view):
    """Infer Fn from saved outputs, never from the order of key presses."""
    if not all(layers):
        return {},set()
    standard,fn=layers
    base={}
    for i,k in keys.items():
        signal=output(standard[4*i:4*i+4])
        if not standard[4*i]:
            signal=(3,DEFAULT_MEDIA[i]) if i in DEFAULT_MEDIA else (2,k["keyCode"])
        base[i]=signal
    ordinary=set(base.values())
    candidates={}
    shared=set()
    for i in keys:
        signal=output(fn[4*i:4*i+4])
        if i in WINDOWS_FN and signal==(2,57+i):
            signal=(3,WINDOWS_FN[i])
        if not signal or i==85 or signal==base[i] or signal[0] not in (2,3):
            continue
        if signal in ordinary:
            # Shared outputs are only attributed to Fn in explicit Fn view.
            if not fn_view:
                continue
            shared.add(signal)
        candidates.setdefault(signal,[]).append(i)
    return candidates,shared

def consumer_usages(device,packet):
    """Decode the actual report descriptor, including report IDs."""
    width,count=struct.unpack_from("<II",packet)
    if not width or width*count>len(packet)-8:
        return
    length=wt.UINT()
    get=user.GetRawInputDeviceInfoW
    handle=wt.HANDLE(device)
    if get(handle,0x20000005,None,ct.byref(length))!=0 or not length.value:
        return
    descriptor=ct.create_string_buffer(length.value)
    if get(handle,0x20000005,descriptor,ct.byref(length))<0:
        return
    for offset in range(8,8+width*count,width):
        report=packet[offset:offset+width]
        usages=(wt.USHORT*64)()
        n=wt.ULONG(len(usages))
        if hid.HidP_GetUsages(0,12,0,usages,ct.byref(n),descriptor,report,width)==0x110000:
            yield set(usages[:n.value])

class TestInput:
    """No background input, hooks or suppression of Windows shortcuts."""
    def __init__(self,root):
        self.hwnd=wt.HWND(user.GetAncestor(wt.HWND(root.winfo_id()),2))
        self.events=deque(maxlen=128)
        self.callback=Callback(self.dispatch)
        self.active=False
        if controls.SetWindowSubclass(self.hwnd,self.callback,1,0):
            self.active=bool(self.register(False))
            if not self.active:
                controls.RemoveWindowSubclass(self.hwnd,self.callback,1)

    def register(self,remove):
        # RIDEV_REMOVE requires a null target. No INPUTSINK registration.
        devices=(Device*2)(*(Device(page,usage,int(remove),None if remove else self.hwnd)
                             for page,usage in [(1,6),(12,1)]))
        return user.RegisterRawInputDevices(devices,2,ct.sizeof(Device))

    def close(self):
        if self.active:
            self.register(True)
            controls.RemoveWindowSubclass(self.hwnd,self.callback,1)
            self.active=False

    def dispatch(self,hwnd,msg,wparam,lparam,*_):
        if msg==0xff and wparam==0 and self.active:  # WM_INPUT, foreground only
            try:
                self.read(wt.HANDLE(lparam))
            except (OSError,ValueError,struct.error):
                pass
        return controls.DefSubclassProc(hwnd,msg,wparam,lparam)

    def read(self,handle):
        length=wt.UINT()
        header=ct.sizeof(Header)
        get=user.GetRawInputData
        if get(handle,0x10000003,None,ct.byref(length),header)!=0 or not header<=length.value<=65536:
            return
        data=ct.create_string_buffer(length.value)
        if get(handle,0x10000003,data,ct.byref(length),header)!=len(data):
            return
        info=Header.from_buffer(data)
        packet=data.raw[header:]
        if info.kind==1:
            self.keyboard_packet(packet)
        elif info.kind==2:
            for usages in consumer_usages(info.device,packet):
                self.events.append((None,usages,source_ids(info.device)))

    def keyboard_packet(self,packet):
        scan,flags,_,vk=struct.unpack_from("<4H",packet)
        if vk==13:
            # Both Enter keys use VK_RETURN. Only keypad Enter has RI_KEY_E0.
            usage=88 if flags&2 else 40
        elif vk==44:
            usage=70
        elif vk in (16,160,161) and scan in (42,54):
            usage=229 if scan==54 else 225
        else:
            return
        self.events.append(((2,usage),not flags&1))

class KeyTest:
    input_reader=None
    input_timer=None
    test_layout=None

    def stop_test(self):
        if self.input_timer is not None:
            self.root.after_cancel(self.input_timer)
            self.input_timer=None
        if self.input_reader:
            self.input_reader.close()
            self.input_reader=None
            self.down.clear()

    def test_action(self,i):
        if i==85:
            return (2,0,175,0)
        action=self.assignment(i)
        if action and action[0]:
            return action
        if i in DEFAULT_MEDIA:
            usage=DEFAULT_MEDIA[i]
            return (3,usage%256,usage//256,0)
        return (2,0,self.keys[i]["keyCode"],0)

    def prepare_test(self):
        layout={i:self.test_action(i) for i in self.keys}
        self.fn_outputs,self.fn_shared=fn_bindings(self.device.layers,self.keys,self.layer==1)
        signature=(self.mode,self.layer,layout,self.fn_outputs,self.fn_shared)
        if self.test_layout is not None and signature!=self.test_layout:
            self.tested.clear()
        self.test_layout=signature
        self.targets={}
        for i,action in layout.items():
            signal=output(action)
            if signal:
                self.targets.setdefault(signal,[]).append(i)
        self.held={}
        self.down.clear()
        self.input_reader=TestInput(self.root)
        self.input_timer=self.root.after(16,self.poll_test)

    def poll_test(self):
        reader=self.input_reader
        if not reader:
            return
        self.input_timer=self.root.after(16,self.poll_test)
        if self.busy:
            reader.events.clear()
            return
        self.drain_test()
        if self.root.focus_displayof() is None:
            if self.held:
                self.held.clear()
                self.down.clear()
                self.draw()
            return
        for code,vk in SHIFT_VK.items():
            signal=(2,code)
            pressed=bool(user.GetAsyncKeyState(vk)&0x8000)
            if pressed!=(signal in self.held):
                self.test_signal(signal,pressed)
        # Print Screen may be consumed by Windows before a Tk KeyPress.
        if user.GetAsyncKeyState(44)&0x8000:
            self.test_signal((2,70),True)
        elif (2,70) in self.held:
            self.test_signal((2,70),False)

    def drain_test(self):
        # Process foreground reports before This PC or Calculator takes focus.
        events=self.input_reader.events
        while events:
            signal,state,*source=events.popleft()
            if signal:
                self.test_signal(signal,state)
            else:
                for key in list(self.held):
                    if key[0]==3 and key[1] not in state:
                        self.test_signal(key,False)
                for usage in state:
                    key=(3,usage)
                    from_keyboard=source==[(self.cfg["vendorId"],self.cfg["productId"])]
                    if key in self.fn_outputs:
                        if from_keyboard:
                            self.test_fn(key)
                    else:
                        self.test_signal(key,True)

    def test_count(self):
        return f"{len(self.tested)} / 108 keys detected"

    def fn_hint_text(self):
        if not self.device.port:
            return "Connect your VEGA108 to test Fn shortcuts."
        choices=sorted({i for group in self.fn_outputs.values() for i in group if 1<=i<=12})
        if choices:
            return "Test Fn   ·   Hold Fn and tap any of these keys:   "+"   ".join(f"F{i}" for i in choices)
        if self.fn_outputs:
            return "Test Fn   ·   Hold Fn and tap a key with a distinct Fn assignment."
        return "Choose the Fn layer to test shortcuts that share a standard output."

    def test_fn(self,signal):
        if signal in self.held:
            return
        partners=self.fn_outputs[signal]
        self.tested.add(85)
        prefix="Fn layer" if signal in self.fn_shared else "Fn detected"
        if len(partners)==1:
            partner=partners[0]
            self.tested.add(partner)
            self.held[signal]=partner
            self.down.add(partner)
            if signal[0]==3:
                usage=signal[1]
                name=self.lookup.get((3,usage%256,usage//256,0),MEDIA_NAMES.get(usage,f"Media {usage}"))
            else:
                name=self.codes.get(signal[1],"Keyboard key")
            detail=f"Fn + F{partner}   →   {name}" if 1<=partner<=12 else name
        else:
            # A distinct layer may still have multiple keys with the same output.
            detail="Multiple Fn shortcuts share this output."
        self.count.configure(text=self.test_count())
        self.note(f"{prefix}   ·   {detail}")
        self.draw()

    def test_signal(self,signal,on):
        if not on:
            if signal in self.held:
                self.held.pop(signal)
                self.down=set(self.held.values())
                self.draw()
                return
            if signal!=(2,70):  # Print Screen may arrive as key-up only.
                return
        elif signal in self.held:
            return
        if on and signal[0]==2 and signal in self.fn_outputs:
            self.test_fn(signal)
            return
        targets=self.targets.get(signal,[])
        if signal[0]==2 and signal[1]<224:
            mods=frozenset(k[1] for k in self.held if k[0]==2 and k[1]>=224)
            targets=self.targets.get((7,signal[1],mods),targets)
        if len(targets)>1:
            self.note("Shared output. Cannot distinguish these keys: "+", ".join(self.names[i] for i in targets))
            return
        if not targets:
            return
        i=targets[0]
        if on:
            self.held[signal]=i
            self.down.add(i)
        self.tested.add(i)
        self.count.configure(text=self.test_count())
        self.draw()
