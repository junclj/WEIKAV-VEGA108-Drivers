from unittest.mock import patch
from vega_windows import WindowsFeatures
from vega_device import candidates
import hid

usb=0x8802
radio=0xfef9
def row(pid,page):
    return dict(usage_page=page,usage=97,product_string="VEGA108",path=(pid,page))
with patch.object(hid,"enumerate",return_value=[row(usb,0xff67),row(usb,0xff68)]):
    assert candidates(usb)==[row(usb,0xff68)]
with patch.object(hid,"enumerate",return_value=[row(radio,0xff60)]):
    assert candidates(radio)==[row(radio,0xff60)]

class Sim:
    def open(self,cfg,timeout):
        self.name=cfg["connectType"]
        self.path=self.name
        self.read_info()
    def read_info(self):
        if self.name not in live:
            raise ValueError("No reply")
    def close(self):
        pass

def paths(pid):
    if pid==usb and not wired:
        return []
    return [dict(path="USB" if pid==usb else "2.4G")]

with patch("vega_windows.Keyboard",Sim),patch("vega_windows.candidates",paths):
    active,device=None,None
    for wired, live,expected in [
        (False,["2.4G"],"2.4G"),(True,["USB"],"USB"),
        (True,["USB","2.4G"],"USB"),(True,["2.4G"],"2.4G"),
        (True,["USB"],"USB"),(False,["2.4G"],"2.4G"),
        (False,[],None),(True,["USB"],"USB")]:
        name,new=WindowsFeatures.probe(active,device,True)
        assert name==expected,(name,expected)
        active,device=name,new or device
print("USB / receiver switching OK")
