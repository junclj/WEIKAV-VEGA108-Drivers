"""Read-only checks against the firmware catalog used by WEIKAV Hub."""
import json
import re
import struct
from decimal import Decimal
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINT = "https://cp.driveall.cn/api/device/firmware/index"
NO_MATCH = "No matching firmware was listed. Current version could not be verified."
MAX_RESPONSE = 512 * 1024


def version(info, offset=8):
    digits = info[offset:offset+2][::-1].hex()
    if len(digits) != 4 or not digits.isdecimal():
        return None
    return f"{int(digits[:2])}.{digits[2:]}"


def query_fields(mode, name, info):
    if mode not in ("USB", "2.4G") or len(info) != 48 or not name:
        raise ValueError("Missing hardware information.")
    # Wireless HID PID identifies the receiver. The API expects the keyboard PID.
    vid, pid = struct.unpack_from("<HH", info, 4)
    if vid != 3141 or pid not in (34818, 65273):
        raise ValueError("Unexpected hardware identity.")
    fields = dict(supplier_name="weikav", connect_type=mode, vid=vid, pid=pid, product_name=name)
    if mode == "2.4G":
        fields["manufacturer"], fields["product"] = struct.unpack_from("<HH", info, 12)
    return fields


def number(value):
    if not re.fullmatch(r"[0-9]{1,3}(?:[.][0-9]{1,4})?", str(value)):
        raise ValueError("Invalid firmware version.")
    return Decimal(str(value))


def compare(payload, fields, info):
    if not isinstance(payload, dict):
        raise ValueError("Invalid response.")
    data = payload.get("data")
    if payload.get("code") == 0 and payload.get("msg") == "数据为空":
        return NO_MATCH
    if payload.get("code") != 1:
        raise ValueError("Catalog request rejected.")
    if data is None:
        return NO_MATCH
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise ValueError("Invalid firmware list.")
    match = {"productId":fields["pid"], "productName":fields["product_name"]}
    if fields["connect_type"] == "2.4G":
        match.update(manufacturer=fields["manufacturer"], product=fields["product"])
    rows = [row for row in data if isinstance(row,dict) and
            all(str(row.get(k)) == str(v) for k,v in match.items())]
    if not rows:
        return NO_MATCH
    current = number(version(info))
    row = max(rows, key=lambda r:number(r.get("v")))
    latest = number(row["v"])
    updates = [f"Keyboard v{latest}"] if latest > current else []
    if info[30] == 1 and row.get("externalList"):
        external = version(info,36)
        newest = max(number(item["v"]) for item in row["externalList"])
        if external is None or newest > number(external):
            updates.append(f"External firmware v{newest}")
    if updates:
        return "Update available  ·  " + "  ·  ".join(updates) + "  ·  Open the official driver to install."
    if latest == current:
        return f"Up to date  ·  WEIKAV lists v{latest}."
    return f"Installed version is newer than the listed v{latest}. No downgrade needed."


def check_firmware(mode, name, info):
    try:
        fields = query_fields(mode, name, info)
        request = Request(ENDPOINT+"?"+urlencode(fields),headers={"Accept":"application/json"})
        with urlopen(request,timeout=15) as response:
            raw = response.read(MAX_RESPONSE+1)
        if len(raw)>MAX_RESPONSE:
            raise ValueError("Oversized response.")
        return compare(json.loads(raw),fields,info)
    except (OSError, TimeoutError):
        return "Could not reach WEIKAV. Check your connection and try again."
    except (ValueError, KeyError, TypeError):
        return "Could not verify this firmware version. Try the official driver."
