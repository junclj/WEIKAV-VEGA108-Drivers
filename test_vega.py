import tempfile
from unittest.mock import patch
from vega_device import LinkError
from types import SimpleNamespace
from vega_studio import *
from vega_macro import parse,decode,script_text
from datetime import datetime

sample='TEXT "Hello from VEGA108!"\nTAP KC_ENT\nDOWN KC_LCTL\nTAP KC_C\nUP KC_LCTL\nDELAY 250'
events=parse(sample)
assert events==decode(macro_bytes(events))==parse(script_text(events))
assert events[-1]==[224,0,250]
for bad in ["UP KC_C","DOWN KC_A","DELAY 250","TAP KC_XXX"]:
    try:
        parse(bad)
    except ValueError:
        continue
    raise AssertionError(bad)

class Fake:
    def __init__(self,size):
        self.mem={n:bytearray(s) for n,s in ((16,48),(17,56),(18,512),(19,16),(21,512),(22,512))}
        self.mem[18][-1]=17
        self.size=size
    def write(self,data):
        self.last=data
        assert data[0:2]==b"\x00\xaa" and len(data)==self.size+1
        self.reply=bytearray(data[1:])
        self.reply[0]=85
        cmd,n,addr=data[2],data[3],int.from_bytes(data[4:6],"little")
        if cmd==52:
            pass
        elif cmd>=32:
            self.mem[cmd-16][addr:addr+n]=data[9:9+n]
        else:
            self.reply[8:8+n]=self.mem[cmd][addr:addr+n]
        return len(data)
    def read(self,*args):
        return self.reply
    def close(self):
        pass

class Receiver(Fake):
    def open_path(self,path):
        self.mem[16][0]=1
    def close(self):
        self.closed=True

stale,live=Receiver(64),Receiver(64)
stale.write=lambda packet:-1
with patch("vega_device.candidates",return_value=[dict(path=b"mock",usage_page=0xff60)]), \
     patch("vega_device.report_size",return_value=64),patch("hid.device",side_effect=[stale,live]):
    d=Keyboard()
    d.open(dict(productId=0xfef9,connectType="2.4G"))
    assert stale.closed and d.port is live and all(d.layers)
    for sent in (-1,0,10):
        with patch.object(live,"write",return_value=sent) as send:
            try:
                d.transfer(34,512,bytes(512))
            except LinkError as exc:
                assert "2.4G write" in str(exc) and send.call_count==1
            else:
                raise AssertionError("Failed write was accepted")
    d.close()

for size in (32,64):
    d=Keyboard()
    d.port=Fake(size)
    d.size=size
    d.info=bytearray(48)
    d.sync_clock(datetime(2026,12,18,22,29,20))
    assert d.port.last[2:4]==bytes([52,24])
    assert d.port.last[9:19]==bytes([90,1,90,26,12,18,22,29,20,5])
    d.sync_clock(datetime(2026,12,20))
    assert d.port.last[18]==0
    for layer in (0,1):
        d.apply(layer,{49:(2,0,5,0)})
        assert d.layers[layer][198]==5
        d.apply(layer)
        assert not d.layers[layer][198]
    assert d.layers[0][-1]==17
    shortcuts={49:(7,227,0,8),50:(7,227,0,7),51:(3,148,1,0)}
    d.apply(0,shortcuts)
    for key,value in shortcuts.items():
        assert d.layers[0][key*4:key*4+4]==bytes(value)
    d.apply(0)
    for i in (1,2):
        assert d.upload([[4,1,120],[4,0,10]])==i
    d.port.mem[21]=d.port.mem[21].ljust(912,b"\0")
    before=d.read_macros()
    after=d.save_slot(99,events,before)
    assert after[0]==before[0] and after[99]==macro_bytes(events)
    d.save_slot(0,parse("TAP KC_ENT"),after)
    assert d.read_macros()[99]==after[99]
    for cmd,count in ((17,56),(19,16)):
        d.verified(cmd,bytearray(range(count)))
    led=d.port.mem[19]
    led[:]=bytes([9,255,255,255,255,0,0,0,1,6,1,0,0,0,170,85])
    assert "No write" in d.apply_lighting([9,"#baf57b",6,1],False)
    d.apply_lighting([9,"#baf57b",5,1],False)
    assert led[1:4]==b"\xff"*3 and led[8:11]==bytes([1,5,1])
    d.apply_lighting([9,"#baf57b",5,1],True)
    assert led[1:4].hex()=="baf57b" and led[8]==0
    original=d.port.write
    def normalize(packet):
        result=original(packet)
        if packet[2]==35:
            led[1:4]=b"\xff"*3
            led[4]=led[14]=led[15]=0
        return result
    d.port.write=normalize
    led[8]=1
    d.apply_lighting([9,"#123456",4,1],False)
    try:
        d.apply_lighting([9,"#123456",4,1],True)
    except ValueError as e:
        assert "Red: requested 18, received 255" in str(e)
    else:
        raise AssertionError("Custom color mismatch was missed")
print("Protocol OK")
if "--gui" in sys.argv:
    with tempfile.TemporaryDirectory() as tmp:
        root=tk.Tk()
        root.withdraw()
        # Offline profile checks must never open physical HID devices.
        (Path(tmp)/"preferences.json").write_text('{"auto":false,"usb":false,"notify":false}')
        app=Studio(root,Path(tmp))
        root.update()
        for mode in ("2.4G","USB"):
            app.load(mode)
            app.group="Shortcuts"
            app.selected=49
            app.render(PAGES[0])
            for v in SHORTCUTS:
                app.validate(49,v,0)
                assert SHORTCUTS[v][1] in app.detail(v)
                try:
                    app.validate(49,v,1)
                except ValueError:
                    pass
                else:
                    raise AssertionError("Unexpected Fn shortcut")
            for caption,expected in [("File Explorer\nWin + E",(7,227,0,8)),
                                     ("Show desktop\nWin + D",(7,227,0,7)),("This PC",(3,148,1,0))]:
                button,=[w for row in app.panel.winfo_children() for w in row.winfo_children()
                         if isinstance(w,tk.Button) and w["text"]==caption]
                button.invoke()
                app.read_profile(app.file)
                assert app.assignment(49)==expected
            app.stage({49:None},0)
            for p in PAGES:
                app.render(p)
                root.update()
                assert len(app.rects)==108
                if p=="Macros":
                    app.put_text(sample)
                    assert app.editor_events()==events
                    app.render()
                    assert app.editor_events()==events
            assert PAGES[4:7]==["Clock & status","LCD Display","Lock notifications"]
            assert PAGES[9]=="Settings"
            from vega_lcd import Artwork,SIZE
            from PIL import Image
            app.art=Artwork("preview.gif",[Image.new("RGB",SIZE,c) for c in ("red","blue")],[50,100],2)
            app.render("LCD Display")
            root.update()
            app.render("User Manual")
            manual,=[w for frame in app.panel.winfo_children() for w in frame.winfo_children()
                     if isinstance(w,tk.Text)]
            assert "Fn + F1\tTap\tOpen This PC" in manual.get("1.0","end")
            assert "Fn + Num 2" in manual.get("1.0","end")
            assert manual["state"]=="disabled"
            app.manual_query.set("Fn + R")
            app.render("User Manual")
            manual,=[w for frame in app.panel.winfo_children() for w in frame.winfo_children()
                     if isinstance(w,tk.Text)]
            assert manual.get("1.0","end").count("Fn + R")==2
            app.manual_query.set("")
            app.render("Key test")
            for on in (1,0):
                app.event(SimpleNamespace(keycode=65,keysym="a"),on)
            assert 49 in app.tested
            for group in app.groups:
                app.group=group
                app.render(PAGES[0])
            app.stage({49:(11,3,4,7),51:(11,3,4,7)},0)
            app.read_profile(app.file)
            app.stage({49:(2,0,5,0)},0)
            assert 51 not in app.maps[0]
            app.custom_color=True
            app.save()
            app.load(mode)
            assert app.custom_color
            assert app.assignment(49)==(2,0,5,0)
        app.close()
    print("GUI OK")
