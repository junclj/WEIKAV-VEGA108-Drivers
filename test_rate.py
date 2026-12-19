"""Exercise VEGA108 report-rate writes without accessing hardware."""
from unittest.mock import patch
from vega_device import Keyboard, PRODUCTS, RATE_CODES, LinkError


class Sim(Keyboard):
    def __init__(self,pid,wireless=0):
        super().__init__()
        self.port=True
        self.size=64
        self.pid=pid
        self.info=bytes(48)
        self.block=bytearray(range(56))
        self.block[5]=6
        self.block[18:20]=wireless.to_bytes(2,"little")
        self.writes=0
        self.accept=True
        self.disconnect=False

    def transfer(self,cmd,size,data=None,**kwargs):
        assert self.port and size==56
        if cmd==17:
            return self.block.copy()
        assert cmd==33
        self.writes+=1
        if self.accept:
            self.block=data
        if self.disconnect:
            raise LinkError("lost acknowledgement")

    def close(self):
        self.port=None
        self.current_rate=None

    def open(self,config,timeout):
        assert not self.port and self.pid==config["productId"]
        self.port=True


with patch("vega_device.time.sleep"):
    for mode,wireless in [("USB",4000),("2.4G",0),("2.4G",8000)]:
        pid=PRODUCTS[mode]
        cfg=dict(productId=pid,settingsConfig=dict(reportRateList=list(RATE_CODES)))
        d=Sim(pid,wireless)
        d.read_settings()
        assert d.current_rate==8000
        d.set_rate(cfg,8000)
        assert d.writes==0
        for number,(hz,code) in enumerate([(1000,3),(4000,5),(8000,6)],1):
            expected=d.block.copy()
            if mode=="2.4G" and wireless:
                expected[18:20]=hz.to_bytes(2,"little")
            else:
                expected[5]=code
            d.disconnect=hz==4000
            d.set_rate(cfg,hz)
            assert d.current_rate==hz and d.block==expected and d.writes==number
        d.accept=False
        try:
            d.set_rate(cfg,1000)
        except ValueError as exc:
            assert "8000 Hz" in str(exc) and d.writes==4
        else:
            raise AssertionError("Missed rate mismatch")
        d.block[5]=255
        d.block[18:20]=bytes(2)
        try:
            d.set_rate(cfg,4000)
        except ValueError:
            assert d.writes==4
        else:
            raise AssertionError("Changed an unsupported rate")
print("Polling rate OK")
