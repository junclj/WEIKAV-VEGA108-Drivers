"""Offline integration checks for automatic reads and combined settings writes."""
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
import tkinter as tk
from test_rate import Sim
from vega_device import PRODUCTS
from vega_studio import Studio

def widgets(parent):
    for child in parent.winfo_children():
        yield child
        yield from widgets(child)

def buttons():
    return {w["text"]:w for w in widgets(root) if isinstance(w,tk.Button)}

def settle():
    end=time.monotonic()+5
    while app.busy:
        root.update()
        assert time.monotonic()<end
    assert app.page_loaded

with tempfile.TemporaryDirectory() as tmp, patch("vega_windows.enabled_at_login",return_value=False):
    home=Path(tmp)
    (home/"preferences.json").write_text('{"auto":false,"usb":false,"notify":false}')
    root=tk.Tk()
    root.withdraw()
    app=Studio(root,home)
    root.after_cancel(app.tick_timer)
    for mode,wireless in [("USB",0),("2.4G",8000)]:
        app.device.close()
        app.load(mode)
        d=app.device=Sim(PRODUCTS[mode],wireless)
        d.info=bytes(8)+bytes([41,1])+bytes(38)
        with patch.object(d,"transfer",wraps=d.transfer) as transfer:
            app.render("Settings")
            settle()
            assert transfer.call_count==1 and app.settings==[1,4,8000] and app.sleep_minutes==3
            assert not {"Read rate","Apply rate"} & buttons().keys()
            buttons()["Read settings"].invoke()
            settle()
            assert transfer.call_count==2
            app.settings=[2,9,4000]
            app.sleep_minutes=12
            app.render()
            with patch("vega_studio.messagebox.askyesno",return_value=False):
                buttons()["Apply device settings"].invoke()
                assert not app.busy and d.writes==0
            with patch("vega_studio.messagebox.askyesno",return_value=True):
                buttons()["Apply device settings"].invoke()
                settle()
            assert d.writes==1 and d.current_rate==4000 and list(d.block[1:5])==[2,2,12,9]
            app.sleep_minutes=7
            buttons()["Apply device settings"].invoke()
            settle()
            assert d.writes==2 and d.block[3]==7 and d.current_rate==4000
        with patch.object(d,"transfer",return_value=bytearray(range(16))) as transfer:
            app.render("Lighting")
            settle()
            assert "Read lighting" not in buttons() and app.light[1]=="#010203"
            buttons()["Reset lighting"].invoke()
            assert app.light[0]==1 and transfer.call_count==1
            app.render("Lighting")
            settle()
            assert transfer.call_count==2 and app.light[0]==0
    app.close()
print("Automatic reads and combined writes OK")
