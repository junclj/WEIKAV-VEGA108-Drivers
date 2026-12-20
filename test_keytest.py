"""Key test regression checks. --device reads the connected VEGA108 layers only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import sys
import struct
import tkinter as tk
from vega_studio import Studio
from vega_device import PRODUCTS,candidates

def press(vk,on=1,name=""):
    app.event(SimpleNamespace(keycode=vk,keysym=name),on)

def labels():
    c=app.board
    names=[c.itemcget(n,"text").replace("\n"," ") for n in c.find_all() if c.type(n)=="text"]
    return dict(zip(app.keys,names))

with TemporaryDirectory() as tmp,patch("vega_windows.enabled_at_login",return_value=False):
    home=Path(tmp)
    (home/"preferences.json").write_text('{"auto":false,"usb":false,"notify":false}')
    root=tk.Tk()
    root.withdraw()
    app=Studio(root,home)
    root.after_cancel(app.tick_timer)
    if "--device" in sys.argv:
        mode=next(m for m,p in PRODUCTS.items() if len(candidates(p))==1)
        app.load(mode)
        print(app.device.open(app.cfg))
    else:
        app.device.layers=[bytearray(512),bytearray(512)]
        for n,v in {13:234,14:233,15:226,96:404}.items():
            app.device.layers[0][n*4:n*4+4]=bytes([3,v%256,v//256,0])
        for n,v in {29:83,75:229,85:175,99:70}.items():
            app.device.layers[0][n*4:n*4+4]=bytes([2,0,v,0])
        app.device.layers[1][384:388]=bytes([3,146,1,0])
    app.render("Key mapping")
    mapping=labels()
    assert [mapping[i] for i in (13,14,15,96,29,85)]==["Vol −","Vol +","Mute","This PC","Num Lock","Fn"]
    app.render("Key test")
    assert labels()==mapping
    assert app.input_reader.active
    def enter(flags):
        # Simulate the ambiguous Tk event and its precise Windows counterpart.
        press(13,int(not flags&1),"Return")
        app.input_reader.keyboard_packet(struct.pack("<4HII",28,flags,0,13,0,0))
        app.drain_test()
    enter(2)
    assert app.down==app.tested=={95}
    enter(0)
    assert app.down==app.tested=={76,95}
    enter(3)
    assert app.down=={76}
    enter(1)
    assert not app.down
    app.tested=set(app.keys)-{95}
    enter(2)
    enter(3)
    assert not app.down and app.count["text"]=="108 / 108 keys detected"
    app.tested.clear()
    press(16,1,"Shift_R")
    assert app.down=={75}
    press(16,0,"Shift_L")
    assert not app.down
    press(44,0)
    assert 99 in app.tested and not app.down
    for vk,i in [(174,13),(175,14),(173,15),(182,96),(144,29)]:
        press(vk)
        assert app.down=={i}
        press(vk,0)
        assert not app.down
    assert 85 not in app.tested
    app.tested.clear()
    app.input_reader.events.append((None,{404}))
    app.blur(SimpleNamespace(widget=root))
    assert app.tested=={96} and not app.down
    origin=(app.cfg["vendorId"],app.cfg["productId"])
    assert app.fn_outputs[(3,402)]==96
    for src in [(0,0),origin]:
        app.input_reader.events.extend([(None,{402},src),(None,set(),src)])
        app.drain_test()
        assert (85 in app.tested)==(src==origin) and not app.down
    assert "Fn detected" in app.fn_hint["text"]
    app.tested.clear()
    press(161,1,"Shift_R")
    with patch("vega_keytest.user.GetAsyncKeyState",return_value=0),patch.object(root,"focus_displayof",return_value=root):
        root.after_cancel(app.input_timer)
        app.poll_test()
    assert not app.down and 75 in app.tested
    app.layer=1
    app.render("Key mapping")
    fn=labels()
    app.render("Key test")
    assert labels()==fn and fn[85]=="Fn"
    assert 85 not in app.tested
    app.input_reader.events.extend([(None,{402},origin),(None,set(),origin)])
    app.drain_test()
    assert app.tested=={85,96} and not app.down
    if "--device" in sys.argv:
        for vk,i in [(175,13),(174,14),(183,96)]:
            press(vk)
            assert app.down=={i}
            press(vk,0)
        app.device.close()
    app.layer=0
    app.maps[0]={49:(2,0,5,0),69:(2,0,4,0)}
    app.render("Key test")
    press(65)
    assert app.down=={69} and labels()[69]=="A"
    press(65,0)
    app.render("Settings")
    assert not app.input_reader and not app.down
    app.close()
    print("Layer labels, input, releases and cleanup OK")
