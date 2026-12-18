"""A small data-only macro language. TEXT assumes the US keyboard layout."""
import json
import struct
from vega_device import macro_bytes, require

NAMES = dict(enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890",4))
NAMES.update(enumerate("ENT ESC BSPC TAB SPC MINS EQL LBRC RBRC BSLS NUHS SCLN QUOT GRV COMM DOT SLSH CAPS".split(),40))
NAMES.update({58+i:f"F{i+1}" for i in range(12)})
NAMES.update(enumerate("PSCR SCRL PAUS INS HOME PGUP DEL END PGDN RGHT LEFT DOWN UP NUM PSLS PAST PMNS PPLS PENT P1 P2 P3 P4 P5 P6 P7 P8 P9 P0 PDOT NUBS APP".split(),70))
NAMES.update(enumerate("LCTL LSFT LALT LGUI RCTL RSFT RALT RGUI".split(),224))
CODES={v:k for k,v in NAMES.items()}
CODES.update(ENTER=40,SPACE=44,RIGHT=79,LCTRL=224,RCTRL=228,LSHIFT=225,RSHIFT=229)
plain="abcdefghijklmnopqrstuvwxyz1234567890-=[]\\;'`,./"
shifted='ABCDEFGHIJKLMNOPQRSTUVWXYZ!@#$%^&*()_+{}|:"~<>?'
keys=[*range(4,40),45,46,47,48,49,51,52,53,54,55,56]
chars={ch:(key,shift) for shift,row in enumerate((plain,shifted)) for ch,key in zip(row,keys)}
chars.update({" ":(44,0),"\n":(40,0),"\t":(43,0)})

def parse(script):
    events=[]
    held=set()
    def emit(code,on):
        require(bool(on)!=(code in held),"Key already held or not pressed.")
        require(len(events)<120,"A macro can have up to 120 events.")
        events.append([code,on,20])
        held.symmetric_difference_update([code])
    for number,line in enumerate(script.splitlines(),1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            op,arg=line.strip().split(None,1)
            op=op.upper()
            if op=="TEXT":
                value=json.loads(arg)
                require(isinstance(value,str) and not held,"Use quoted text with all keys released.")
                for ch in value:
                    require(ch in chars,"TEXT supports US keyboard characters only.")
                    code,shift=chars[ch]
                    if shift:
                        emit(225,1)
                    emit(code,1)
                    emit(code,0)
                    if shift:
                        emit(225,0)
            elif op=="DELAY":
                require(events and 1<=int(arg)<=60000,"Delay follows an event and must be 1–60000 ms.")
                events[-1][2]=int(arg)
            else:
                key=arg.upper().removeprefix("KC_")
                require(op in ("TAP","DOWN","UP") and key in CODES,"Unknown action or key.")
                if op!="UP":
                    emit(CODES[key],1)
                if op!="DOWN":
                    emit(CODES[key],0)
        except ValueError as exc:
            raise ValueError(f"Line {number}: {exc}") from exc
    macro_bytes(events)
    return events

def decode(raw):
    require(len(raw)>=4 and len(raw)==4+int.from_bytes(raw[:2],"little")*2 and raw[2:4]==b"\0\0",
            "Expected a complete VEGA macro including the four-byte header.")
    events=[]
    for ms,key,action in struct.iter_unpack("<HBB",raw[4:]):
        require(key in NAMES and action in (48,176),"Unsupported event. Inspect the original bytes in Raw hex.")
        events.append([key,int(action==176),ms])
    require(macro_bytes(events)==raw,"Cannot safely convert this macro.")
    return events

def script_text(events):
    lines=[]
    for key,on,delay in events:
        lines.append(("DOWN" if on else "UP")+" KC_"+NAMES[key])
        if delay!=20:
            lines.append(f"DELAY {delay}")
    return "\n".join(lines)

