from unittest.mock import patch
from vega_updates import query_fields, version, compare, check_firmware, NO_MATCH

info=bytearray(48)
info[4:10]=bytes.fromhex("450c02882901")
info[12:16]=bytes.fromhex("20000500")
assert version(info)=="1.29"
for mode,name in (("USB","VEGA108"),("2.4G","VEGA108 2.4G")):
    fields=query_fields(mode,name,info)
    assert fields["pid"]==34818 and fields["vid"]==3141
    assert ("manufacturer" in fields)==(mode=="2.4G")
    row=dict(productName=name,productId=34818,v="1.29",manufacturer="32",product=5)
    def check(data):
        return compare(dict(code=1,data=data),fields,info)
    assert check(row).startswith("Up to date")
    assert check([dict(row,v="1.30")]).startswith("Update available")
    assert "newer than" in check(dict(row,v="1.28"))
    assert check([dict(row,productName="NUT108")])==NO_MATCH
    if mode=="2.4G":
        assert check(dict(row,manufacturer=33))==NO_MATCH
    assert compare(dict(code=0,msg="数据为空",data=None),fields,info)==NO_MATCH
    with patch("vega_updates.urlopen",side_effect=TimeoutError):
        assert "Could not reach" in check_firmware(mode,name,info)
    with patch("vega_updates.urlopen") as url:
        url.return_value.__enter__.return_value.read.return_value=b"not JSON"
        assert "Could not verify" in check_firmware(mode,name,info)
info[30]=1
info[36:38]=bytes.fromhex("1001")
assert "External firmware" in check(dict(row,externalList=[{"v":"1.11"}]))
print("Firmware catalog checks OK")
