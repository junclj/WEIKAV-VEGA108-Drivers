"""Offline LCD checks. No physical device access."""
import tempfile
from pathlib import Path
from PIL import Image
from vega_lcd import SIZE, prepare


with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/"test.gif"
    frames=[Image.new("RGB",(30,10),(i,0,255-i)) for i in range(105)]
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=70,loop=0)
    art=prepare(path)
    assert len(art.frames)==100 and sum(art.delays)==7350
    assert art.frames[0].size==SIZE and art.frames[0].getpixel((0,0))==(0,0,0)
    assert prepare(path,True).frames[0].getpixel((0,0))==(0,0,255)
    art.export(path, True)
    assert prepare(path).delays==art.delays
    art.export(path.with_suffix(".png"),False)
    assert len(prepare(path.with_suffix(".png")).frames)==1

from unittest.mock import patch,Mock
from vega_lcd import upload,encode,capacity

art=art.fit_limit(28)
assert len(art.frames)==28 and sum(art.delays)==7350
art.frames[0].putpixel((0,0),(255,0,0))
data=encode(art,0)
assert art.delays[:2]==[350,280]
assert data[:3]==bytes([28,175,140]) and data[28:30]==bytes([0,255])
assert data[256:258]==bytes([0,248]) and encode(art,1)[256:258]==bytes([248,0])
device=Mock(pid=0x8802,path=b"usb")
info=bytearray(48)
info[22]=28
device.read_info.return_value=info
assert capacity(info)==28
with patch("vega_lcd.candidates",return_value=[dict(path=b"usb")]), \
     patch("hid.enumerate",return_value=[dict(path=b"lcd",usage_page=0xff67,usage=97)]), \
     patch("vega_lcd.hid_caps",return_value=(97,0xff67,65,4105)),patch("hid.device") as factory:
    port=factory.return_value
    port.write.return_value=4105
    port.read.return_value=[85,65]+[0]*62
    progress=[]
    upload(device,art,progress.append)
    packets=[c.args[0] for c in port.write.call_args_list]
    assert len(packets)==263 and progress[-1]==100
    assert all(int.from_bytes(p[3:5],"little")==i for i,p in enumerate(packets))
    assert packets[-1][:9]==bytes([0,170,80,6,1,7,1,80,6])
    assert b"".join(p[9:] for p in packets)==data.ljust(263*4096,bytes(1))
    port.close.assert_called_once()
    port.reset_mock()
    port.read.return_value=[]
    try:
        upload(device,art,progress.append)
    except OSError:
        assert port.write.call_count==1
        port.close.assert_called_once()
    else:
        raise AssertionError("Missing acknowledgement accepted")
print("LCD OK")
