from tkinter import messagebox, simpledialog, filedialog
from pathlib import Path
import time
from vega_widgets import *
from vega_device import macro_bytes, require
from vega_macro import parse, decode, script_text, NAMES

class Editor:
    def action_list(self):
        require(not self.recording,"Stop recording first.")
        events=self.editor_events() if self.editor.get("1.0","end").strip() else []
        win=tk.Toplevel(self.root,bg=PANEL,padx=16,pady=14)
        win.title("Macro actions")
        dark_title_bar(win)
        win.transient(self.root)
        win.grab_set()
        text(line(win),"Key                 Action              Delay (ms)",SUB,11,True)
        table=scroll_area(win,tk.Listbox,bg=BG,fg=FG,selectbackground=TILE,selectforeground=ACC,
                         font=("Consolas",11),height=12,exportselection=False)
        def refresh(pos):
            table.delete(0,"end")
            for n,on,ms in events:
                table.insert("end",f"  KC_{NAMES[n]:<12}  {'Down' if on else 'Up':<16} {ms}")
            if events:
                pos=min(pos,len(events)-1)
                table.selection_set(pos)
                table.see(pos)
                select()
        def index():
            return table.curselection()[0] if table.curselection() else len(events)
        def select(*_):
            if index()<len(events):
                n,on,ms=events[index()]
                key.set(NAMES[n])
                action.current(on)
                delay.set(str(ms))
        table.bind("<<ListboxSelect>>",select)
        row=line(win)
        key=combo(row,NAMES.values(),width=10)
        action=combo(row,["Up","Down","Tap"],"Tap",width=8)
        delay=tk.StringVar(value="20")
        tk.Entry(row,textvariable=delay,width=7,bg=TILE,fg=FG,insertbackground=FG).pack(side="left",ipady=5)
        text(row,"ms",SUB)
        def edit(op):
            i=index()
            if op in ("Insert","Append","Replace"):
                ms=int(delay.get())
                require(1<=ms<=60000,"Delay must be between 1 and 60000 ms.")
                if op=="Append":
                    i=len(events)
                n=list(NAMES)[key.current()]
                values=[[n,1,20],[n,0,ms]] if action.current()==2 else [[n,action.current(),ms]]
                events[i:i+int(op=="Replace")]=values
            elif i<len(events):
                if op=="Delete":
                    events.pop(i)
                else:
                    j=i+(1 if op=="Down" else -1)
                    if 0<=j<len(events):
                        events[i],events[j]=events[j],events[i]
                        i=j
            refresh(i)
        row=line(win)
        for op in ("Insert","Append","Replace","Delete","Up","Down"):
            btn(row,op,lambda op=op:edit(op))
        def commit():
            if events:
                macro_bytes(events)
            self.put_text(script_text(events))
            win.destroy()
        row=line(win)
        btn(row,"Update script",commit,True)
        btn(row,"Cancel",win.destroy)
        refresh(0)

    def stash_editor(self):
        if self.editor is not None and self.editor.winfo_exists():
            if self.recording:
                self.finish_recording()
            self.drafts[self.editor_key]=(self.syntax,self.editor.get("1.0","end-1c"))
        self.editor=None

    def editor_events(self):
        value=self.editor.get("1.0","end-1c")
        if self.syntax=="Raw hex":
            return decode(bytes.fromhex(value))
        return parse(value)

    def put_text(self,value,syntax="Action script"):
        self.syntax=syntax
        self.format_box.set(syntax)
        self.editor.delete("1.0","end")
        self.editor.insert("1.0",value)
        self.editor.edit_reset()

    def load_slot(self):
        key=self.editor_key=(self.mode,self.slot)
        if key in self.drafts:
            syntax,value=self.drafts[key]
            self.put_text(value,syntax)
        elif self.slots and self.slot in self.slots:
            data=self.slots[self.slot]
            try:
                self.put_text(script_text(decode(data)))
            except ValueError:
                self.put_text(data.hex(" ").upper(),"Raw hex")
        else:
            self.put_text("")

    def finish_recording(self):
        self.recording=False
        self.down.clear()
        if self.editor is not None and self.editor.winfo_exists():
            self.editor.configure(state="normal")
            self.put_text(script_text(self.events))
            self.note("Recording stopped. Edit the script or save it locally.")

    def record_progress(self):
        self.note(f"Recording · {len(self.events)} / 120 events. Release keys before clicking Stop.")

    def macro(self):
        def switch(value):
            self.stash_editor()
            self.slot=int(value)
            self.render()
        def convert(value):
            try:
                events=self.editor_events()
                self.put_text(script_text(events) if value=="Action script" else macro_bytes(events).hex(" ").upper(),value)
            except ValueError:
                self.format_box.set(self.syntax)
                if self.editor.get("1.0","end-1c").strip():
                    raise
                self.put_text("",value)
        def read():
            def loaded(slots):
                self.slots=slots
                self.stash_editor()
                for key in list(self.drafts):
                    if key[0]==self.mode:
                        del self.drafts[key]
                return f"Read {len(slots)} occupied slots."
            if messagebox.askyesno("Read device macros","Reload all slots for this connection? Unsaved editor drafts will be replaced. Local library entries are kept."):
                self.run(self.device.read_macros,loaded)
        def save_slot():
            events=self.editor_events()
            slot=self.slot
            total=sum(len(v) for k,v in self.slots.items() if k!=slot)+len(macro_bytes(events))
            require(total<=self.device.macro_capacity(),"Not enough device macro space.")
            verb="Replace the existing macro in" if slot in self.slots else "Write to"
            if messagebox.askyesno("Save macro",f"{verb} slot {slot} (M{slot+1})?\nThe device macro table will be rewritten. Keep the keyboard connected."):
                def done(slots):
                    self.slots=slots
                    return f"Slot {slot} saved and verified. Bind it to a key below."
                self.run(lambda:self.device.save_slot(slot,events,self.slots),done)
        def record():
            fixed={"As typed":None,"Minimum":1,"Fixed":self.fixed_ms}[self.timing]
            self.record_ms=fixed
            if self.editor.get("1.0","end-1c").strip() and not messagebox.askyesno("Record","Replace the current editor text with a new recording?"):
                return
            self.put_text("")
            self.editor.configure(state="disabled")
            self.down.clear()
            self.events=[]
            self.last=time.monotonic()
            self.recording=True
            self.root.focus_set()
            self.record_progress()
        def local():
            events=self.editor_events()
            require(len(self.macros)<100,"Local library full.")
            name=simpledialog.askstring("Local library","Macro name",initialvalue=f"Macro {len(self.macros)+1}")
            if name and name.strip():
                self.macros.append(dict(name=name.strip()[:32],events=events))
                self.save()
                self.render()
        row=line(self.panel)
        text(row,"Macro editor",FG,13,True)
        text(row,"Slot",SUB)
        combo(row,range(100),self.slot,switch,5)
        text(row,f"M{self.slot+1}",ACC)
        self.format_box=combo(row,["Action script","Raw hex"],self.syntax,convert,14)
        btn(row,"Record",record)
        btn(row,"Stop",lambda:self.finish_recording() if self.recording else None)
        btn(row,"Validate",lambda:self.note(f"Valid · {len(macro_bytes(self.editor_events()))} bytes"))
        btn(row,"Action list",self.action_list)
        self.fixed_ms=getattr(self,"fixed_ms",10)
        self.timing=getattr(self,"timing","As typed")
        def timing(value):
            if value=="Fixed":
                self.fixed_ms=simpledialog.askinteger("Fixed interval","Delay in milliseconds",initialvalue=self.fixed_ms,minvalue=1,maxvalue=60000) or self.fixed_ms
            self.timing=value
            self.note(f"Recording interval: {self.fixed_ms} ms" if value=="Fixed" else "Recording interval: "+value)
        combo(row,["As typed","Minimum","Fixed"],self.timing,timing,10)
        self.hardware("Read device macros",read)
        self.hardware("Save macro",save_slot,self.slots is not None)
        self.editor=scroll_area(self.panel,tk.Text,height=5,wrap="none",undo=True,insertbackground=ACC,selectbackground="#34566e",
            bg="#0e1622",fg="#e3edf9",padx=16,pady=5,font=("Consolas",12),relief="flat")
        self.load_slot()
        row=line(self.panel)
        if self.slots is None:
            text(row,"Read device macros to see capacity and enable saving.",SUB)
        else:
            used=sum(map(len,self.slots.values()))
            cap=self.device.macro_capacity()
            text(row,f"{len(self.slots)} / 100 slots   ·   {used} / {cap} bytes   ·   {cap-used} free",ACC)
            text(row,"Occupied: "+(", ".join(map(str,sorted(self.slots))) or "None")[:55],SUB)
        row=line(self.panel)
        def load_script():
            path=filedialog.askopenfilename(filetypes=[("Action script","*.txt")])
            if path:
                value=Path(path).read_text("utf-8-sig")
                parse(value)
                self.put_text(value)
        def export_script():
            value=script_text(self.editor_events())
            path=filedialog.asksaveasfilename(defaultextension=".txt",filetypes=[("Action script","*.txt")])
            if path:
                Path(path).write_text(value,encoding="utf8")
        btn(row,"Import",load_script)
        btn(row,"Export",export_script)
        btn(row,"Save locally",local)
        if self.macros:
            library=combo(row,[f"{i+1} · {m['name']}" for i,m in enumerate(self.macros)],width=22)
            library.current(len(self.macros)-1)
            def delete():
                if messagebox.askyesno("Local library","Delete this local copy?"):
                    self.macros.pop(library.current())
                    self.save()
                    self.render()
            btn(row,"Load copy",lambda:self.put_text(script_text(self.macros[library.current()]["events"])))
            btn(row,"Delete copy",delete)
            def rename():
                item=self.macros[library.current()]
                name=simpledialog.askstring("Rename macro","Name",initialvalue=item["name"])
                if name and name.strip():
                    item["name"]=name.strip()[:32]
                    self.save()
                    self.render()
            btn(row,"Rename",rename)
        row=line(self.panel)
        text(row,f"Bind slot {self.slot} to",SUB)
        targets={i:f"{name}  ·  #{i}" for i,name in self.names.items() if i!=85}
        target=combo(row,targets.values(),targets[self.target],width=17)
        layer=combo(row,["Standard","Fn"],["Standard","Fn"][self.bind_layer],width=11)
        def bind():
            self.target=list(targets)[target.current()]
            self.bind_layer=layer.current()
            self.selected=self.target
            self.stage({self.target:(6,self.slot,1,1)},self.bind_layer)
        btn(row,"Bind slot",bind)
        text(row,"Review in Key mapping, then Apply layer.",SUB)
        text(line(self.panel),'Quick reference     TEXT "Hello"     ·     TAP KC_ENT     ·     DOWN KC_LCTL     ·     TAP KC_C     ·     UP KC_LCTL     ·     DELAY 250',ACC)
        text(line(self.panel),"One action per line. DELAY sets the preceding event’s pause in ms. Release every held key. TEXT uses a US layout.",SUB)

