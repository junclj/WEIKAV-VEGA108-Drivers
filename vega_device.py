"""VEGA108 HID transport. Addresses are bytes, matrix entries are four bytes."""
import ctypes as ct
import struct
import time

def require(ok, reason="Invalid profile data."):
    if not ok:
        raise ValueError(reason)

PRODUCTS={"USB":0x8802,"2.4G":0xfef9}
PAGES_BY_PID={0x8802:(0xff68,0xff60),0xfef9:(0xff60,)}

def candidates(pid):
    import hid
    devices=hid.enumerate(3141,pid)
    for page in PAGES_BY_PID[pid]:
        matches=[d for d in devices
                 if d["usage_page"]==page and d["usage"]==0x61 and
                 "VEGA108" in (d["product_string"] or "").upper().replace(" ","")]
        if matches:
            return matches
    return []

def report_size(path,page):
    kernel, hid = ct.WinDLL("kernel32"), ct.WinDLL("hid")
    kernel.CreateFileW.restype = ct.c_void_p
    handle = ct.c_void_p(kernel.CreateFileW(path.decode(), 0, 3, None, 3, 0, None))
    require(handle.value != ct.c_void_p(-1).value, "Cannot inspect the keyboard interface.")
    ptr = ct.c_void_p()
    try:
        require(hid.HidD_GetPreparsedData(handle, ct.byref(ptr)), "Missing HID descriptor.")
        caps = (ct.c_ushort * 32)()
        require(hid.HidP_GetCaps(ptr, caps) == 0x110000, "Cannot read HID capabilities.")
        require(caps[0]==0x61 and caps[1]==page and caps[3] in (33, 65), "Unsupported HID format.")
        return caps[3] - 1
    finally:
        if ptr:
            hid.HidD_FreePreparsedData(ptr)
        kernel.CloseHandle(handle)

def macro_bytes(events):
    held = set()
    require(2 <= len(events) <= 120, "Record 2 to 120 events.")
    data = bytearray(struct.pack("<HH", len(events)*2, 0))
    for code, on, delay in events:
        require(all(type(n) is int for n in (code,on,delay)) and
                (4 <= code <= 101 or 224 <= code <= 231) and on in (0,1)
                and 1 <= delay <= 60000 and bool(on) != (code in held), "Invalid macro event.")
        held.symmetric_difference_update([code])
        data.extend(struct.pack("<HBB", delay, code, 176 if on else 48))
    require(not held, "Release every key before stopping.")
    return data

class Keyboard:
    def __init__(self):
        self.path = None
        self.port = None
        self.layers = [None,None]
        self.undo = {}

    def open(self, config, timeout=2.5):
        import hid
        found = candidates(config["productId"])
        require(found,"No matching VEGA108 "+config["connectType"]+" interface. Check the keyboard switch and data cable.")
        require(len(found)==1,"Multiple VEGA108 keyboards found. Connect only one keyboard of this type.")
        path = found[0]["path"]
        self.path=path
        self.pid=config["productId"]
        self.size = report_size(path,found[0]["usage_page"])
        self.port = hid.device()
        try:
            self.port.open_path(path)
            self.info = self.read_info(timeout)
            self.layers = [self.transfer(cmd,512) for cmd in (18,22)]
        except Exception:
            self.close()
            raise
        return "Connected. Both layers loaded."

    def read_info(self,timeout=0.65):
        data=self.transfer(16,48,timeout=timeout)
        require(any(data) and data[32]!=1,"Keyboard is not ready.")
        if self.pid==0x8802:
            require(data[4:8]==struct.pack("<HH",3141,self.pid),"Unexpected USB keyboard identity.")
        return data

    def close(self):
        if self.port:
            self.port.close()
        self.__init__()

    def transfer(self, cmd, size, data=None, start=0, final=True, timeout=2.5):
        result = bytearray()
        for i in range(0,size,self.size-8):
            count = min(size-i,self.size-8)
            addr = start+i
            packet = bytearray(self.size)
            struct.pack_into("<BBBHBB",packet,0,170,cmd,count,addr,0,int(final and i+count==size))
            if data is not None:
                packet[8:8+count] = data[i:i+count]
            require(self.port.write(b"\0"+packet)>0,"HID write failed.")
            deadline = time.monotonic()+timeout
            while True:
                ms = int((deadline-time.monotonic())*1000)
                require(ms>0,"Keyboard timed out. Reconnect and check its settings.")
                reply = bytes(self.port.read(self.size,ms))
                if reply[:2]==bytes([85,cmd]) and reply[3:5]==packet[3:5]:
                    if data is None:
                        require(len(reply)>=8+count,"Incomplete reply.")
                        result.extend(reply[8:8+count])
                    break
        return result

    def verified(self,cmd,data):
        self.transfer(cmd+16,len(data),data)
        require(self.transfer(cmd,len(data))==data,"Read-back mismatch. Reconnect before continuing.")
        return "Saved to keyboard and verified."

    def apply_lighting(self, light, custom):
        effect, rgb, brightness, speed = light
        current = self.transfer(19, 16)
        target = current.copy()
        target[0] = effect
        target[9:11] = bytes((brightness, speed))
        fields = {0:"Effect", 8:"Color mode", 9:"Brightness", 10:"Speed"}
        # Device-managed effects may return a palette color instead of the preview RGB.
        if custom:
            target[8] = 0
            target[1:4] = bytes.fromhex(rgb[1:])
            fields.update({1:"Red", 2:"Green", 3:"Blue"})
        if current == target:
            return "Lighting already matches. No write needed."
        target[4] = 255
        target[14:16] = b"\xaa\x55"
        self.transfer(35, 16, target)
        for delay in (0, 0.12, 0.3):
            if delay:
                time.sleep(delay)
            actual = self.transfer(19, 16)
            differences = [f"{name}: requested {target[i]}, received {actual[i]}"
                           for i,name in fields.items() if actual[i] != target[i]]
            if not differences:
                return "Lighting saved and verified."
        raise ValueError("Lighting verification failed.\n" + "\n".join(differences) +
                         "\nReconnect and select Read lighting to check the current effect.")

    def apply(self,layer,edits=None):
        cmd = (18,22)[layer]
        before = self.transfer(cmd,512)
        if edits is None:
            after, expected = self.undo[layer]
            require(before==expected,"Layer changed on the keyboard. Undo cancelled.")
        else:
            after = before.copy()
            table = None
            for key,code in edits.items():
                if code[0]==6:
                    if table is None:
                        table = self.transfer(21,400)
                    require(struct.unpack_from("<I",table,code[1]*4)[0]>=400,"Upload to this macro slot first.")
                after[key*4:key*4+4]=bytes(code)
        message = self.verified(cmd,after)
        self.layers[layer]=after
        if edits is None:
            del self.undo[layer]
        else:
            self.undo[layer]=(before,after)
        return message

    def sync_clock(self,now=None):
        from datetime import datetime
        require(self.info[28]!=255,"The device reports no TFT clock.")
        t=now or datetime.now()
        payload=bytes([90,1,90,t.year%100,t.month,t.day,t.hour,t.minute,t.second,(t.weekday()+1)%7])
        # The manufacturer's temporary command uses a 24-byte padded payload.
        self.transfer(52,24,payload.ljust(24,b"\0"))
        return t.strftime("%Y-%m-%d   %H:%M:%S")

    def macro_capacity(self):
        size=int.from_bytes(self.info[2:4],"little")
        return min(size,65536-400) if self.info[1]==1 else 512

    def read_macros(self):
        index=self.transfer(21,400)
        limit=400+self.macro_capacity()
        slots={}
        end=400
        for pos,i in sorted((p,i) for i,(p,) in enumerate(struct.iter_unpack("<I",index)) if p):
            require(end<=pos<=limit-4,"Unknown macro layout. No changes made.")
            header=self.transfer(21,4,start=pos)
            n=int.from_bytes(header[:2],"little")
            end=pos+4+n*2
            require(n>0 and n%2==0 and end<=limit,"Unsupported macro size.")
            slots[i]=bytes(header+self.transfer(21,n*2,start=pos+4))
        return slots

    def save_slot(self,slot,events,expected):
        require(0<=slot<100,"Select slot 0–99.")
        slots=self.read_macros()
        require(slots==expected,"Device macros changed. Read device macros again.")
        slots[slot]=bytes(macro_bytes(events))
        table=bytearray(400)
        body=bytearray()
        for i,block in sorted(slots.items()):
            require(len(body)+len(block)<=self.macro_capacity(),"Insufficient macro space.")
            struct.pack_into("<I",table,i*4,400+len(body))
            body.extend(block)
        self.transfer(37,400,table,final=False)
        self.transfer(37,len(body),body,400)
        require(self.transfer(21,400)==table and self.transfer(21,len(body),start=400)==body,
                "Macro verification failed. Read device macros again.")
        return slots

    def upload(self,events):
        slots=self.read_macros()
        free=next((i for i in range(100) if i not in slots),None)
        require(free is not None,"No empty macro slot.")
        self.save_slot(free,events,slots)
        return free+1
