let undoLayers=[null,null]
let reportSize,info,liveMaps=[null,null]
function check(ok,reason='Invalid profile data'){if(!ok)throw Error(reason)}
function packet(d,out){
 return new Promise((resolve,reject)=>{
 const done=(result,error)=>{clearTimeout(timer);d.removeEventListener('inputreport',receive);error?reject(error):resolve(result)}
 function receive(e){
 const a=new Uint8Array(e.data.buffer,e.data.byteOffset,e.data.byteLength)
 if(a[0]===85&&a[1]===out[1]&&a[3]===out[3]&&a[4]===out[4])done(a.slice(8))
 }
 const timer=setTimeout(()=>done(null,Error('No matching response. Wake the keyboard and close other drivers.')),2500)
 d.addEventListener('inputreport',receive)
 d.sendReport(0,out).catch(e=>done(null,e))
 })
}
async function transfer(command,size,data,start=0,last=true,d=device,len=reportSize){
 const result=new Uint8Array(size)
 for(let i=0;i<size;i+=len-8){
 const count=Math.min(len-8,size-i),addr=start+i,out=new Uint8Array(len)
 out.set([170,command,count,addr&255,addr>>8,0,Number(last&&i+count===size)])
 if(data)out.set(data.slice(i,i+count),8)
 const response=await packet(d,out)
 if(!data){check(response.length>=count,'Incomplete report');result.set(response.slice(0,count),i)}
 }
 return result
}
function width(d,page){
 const r=d.collections.find(c=>c.usagePage===page)?.outputReports.find(r=>!r.reportId)
 const len=r?.items.reduce((n,i)=>n+i.reportCount*i.reportSize/8,0)
 check([32,64].includes(len),'Unsupported HID report format.');return len
}
async function run(fn){
 if(busy)return
 busy=true;document.body.inert=true;msg('Please wait…')
 try{await fn()}catch(e){msg(e.message+' If a write was interrupted, reconnect and check the device.')}
 finally{busy=false;document.body.inert=false}
}
async function disconnect(){
 const d=device;device=null;undoLayers=[null,null];info=null;liveMaps=[null,null]
 $('mode').disabled=false;$('status').textContent='Offline';$('status').className='';$('connect').textContent='Connect keyboard'
 render();if(d?.opened)await d.close()
}
async function connect(){
 if(device){await disconnect();msg('Disconnected.');return}
 check(navigator.hid,'Open this file in desktop Chrome or Edge to use WebHID.')
 const {vendorId,productId}=config
 const list=await navigator.hid.requestDevice({filters:[{vendorId,productId,usagePage:0xff60}]})
 if(!list.length){msg('No keyboard selected.');return}
 try{
 device=list.find(d=>d.collections.some(c=>c.usagePage===0xff60))
 check(device&&/VEGA\s*108/i.test(device.productName),'Device name does not match VEGA108.')
 reportSize=width(device,0xff60);if(!device.opened)await device.open()
 info=await transfer(16,48)
 check(info[32]!==1&&info.some(Boolean),'Keyboard is not ready.')
 liveMaps[0]=await transfer(18,512);liveMaps[1]=await transfer(22,512)
 $('mode').disabled=true;$('connect').textContent='Disconnect';$('status').className='live'
 $('status').textContent='Connected'+(config.connectType==='2.4G'&&info[17]<=100?' · '+info[17]+'%':'')
 render();msg('Keyboard read. Local edits take priority over device labels.')
 }catch(e){await disconnect();throw e}
}
async function verified(cmd,bytes){
 await transfer(cmd+16,bytes.length,bytes)
 const after=await transfer(cmd,bytes.length)
 check(after.every((x,i)=>x===bytes[i]),'Read-back differs from the requested data.')
 msg('Saved to keyboard and verified.')
}
function hardware(text,fn,disabled=false){
 const b=button(actions,text,()=>run(fn));b.disabled=!device||disabled
 if(!b.disabled)b.className='primary'
 return b
}
function current(id){
 const a=liveMaps[layer]?.slice(id*4,id*4+4)
 if(!a||!a[0])return
 return assignment(a.join(','))
}
function mapActions(){
 const edits=Object.entries(profile.maps[layer])
 hardware('Apply layer ('+edits.length+')',async()=>{
 const cmd=layer?22:18,bytes=await transfer(cmd,512)
 const before=bytes.slice()
 const slots=edits.filter(([,v])=>v.startsWith('6,'))
 if(slots.length){
 const table=new DataView((await transfer(21,400)).buffer)
 for(const [,v] of slots)check(table.getUint32(+v.split(',')[1]*4,true)>=400,'Upload to this macro slot first.')
 }
 for(const [id,code] of edits)bytes.set(code.split(',').map(Number),id*4)
 const lines=edits.map(([id,v])=>full(key(id))+' → '+details(v))
 if(!confirm('Write these '+(layer?'Fn':'standard')+' assignments?\n'+lines.join('\n'))){msg('Cancelled.');return}
 undoLayers[layer]={before,after:bytes};liveMaps[layer]=null;await verified(cmd,bytes);liveMaps[layer]=bytes;profile.maps[layer]={};save();render()
 },!edits.length)
 if(undoLayers[layer])hardware('Undo last write',async()=>{
 const cmd=layer?22:18,{before,after}=undoLayers[layer]
 const now=await transfer(cmd,512)
 check(now.every((v,i)=>v===after[i]),'Keyboard changed since last write. Undo stopped.')
 if(!confirm('Restore the previous layer from this session?')){msg('Cancelled.');return}
 await verified(cmd,before);liveMaps[layer]=before;undoLayers[layer]=null;render()
 })
}

function validMacroCode(t,a,b,c){return t===6&&integer(a,0,99)&&b===1&&c===1}
function macroActions(){
 const row=document.createElement('div');row.className='row';editor.append(row)
 row.innerHTML='<label>Device slot <select id="slot"></select></label><label>Key <select id="target"></select></label><select id="macroLayer" aria-label="Macro layer"><option>Standard</option><option>Fn</option></select>'
 options($('slot'),Array.from({length:100},(_,i)=>[i,'M'+(i+1)]),0);keyOptions($('target'),selected);$('macroLayer').selectedIndex=layer
 button(row,'Bind device slot',()=>{
 const i=$('macroLayer').selectedIndex,id=+$('target').value
 if(id===85||i&&config.customKeysConfig.fnDisabledKeyIds.includes(id))return msg('Reserved key.')
 stage(i,id,'6,'+$('slot').value+',1,1');selected=id;layer=i;save();page='customKeys';render();msg('Slot staged for one playback. Apply the layer to bind it.')
 })
 const note=document.createElement('p');note.textContent='Upload a recording to an empty slot first, then bind that slot to a key.';editor.append(note)
 ;[...$('library').children].forEach((el,i)=>{
 button(el,'Upload to empty slot',()=>run(()=>upload(profile.macros[i]))).disabled=!device
 })
}
function encodeMacro(events){
 check(balanced(events))
 const data=new Uint8Array(4+4*events.length)
 data[0]=events.length*2
 events.forEach(([code,on,ms],i)=>data.set([ms&255,ms>>8,code,on?176:48],4+i*4))
 return data
}
async function upload(m){
 const data=encodeMacro(m.events),table=await transfer(21,400),view=new DataView(table.buffer)
 const capacity=info[1]===1?(info[2]|info[3]<<8):512
 let end=400,slot=-1
 for(let i=0;i<100;i++){
 const pos=view.getUint32(i*4,true)
 if(!pos){if(slot<0)slot=i;continue}
 check(pos>=400&&pos+4<=capacity,'Unknown macro layout.')
 const head=await transfer(21,4,null,pos),size=head[0]+head[1]*256
 check(size>0&&size%2===0,'Unsupported macro format.')
 end=Math.max(end,pos+4+size*2)
 }
 check(slot>=0&&end+data.length<=capacity,'Insufficient confirmed macro space. Try a shorter recording.')
 if(!confirm('Append '+m.name+' to M'+(slot+1)+'? Keep the keyboard connected.')){msg('Cancelled.');return}
 const prior=end>400?await transfer(21,end-400,null,400):new Uint8Array()
 const all=new Uint8Array(prior.length+data.length);all.set(prior);all.set(data,prior.length)
 view.setUint32(slot*4,end,true)
 await transfer(37,400,table,0,false);await transfer(37,all.length,all,400)
 const checkTable=await transfer(21,400),checkData=await transfer(21,all.length,null,400)
 check(table.every((v,i)=>v===checkTable[i])&&all.every((v,i)=>v===checkData[i]),'Macro verification failed.')
 $('slot').value=slot;msg('M'+(slot+1)+' uploaded and verified. Select a key to bind it.')
}
function settingsActions(){
 $('settingNote').textContent='Polling rate is a local preference. Use the official driver to set it. Read before applying to load current locks and delay.'
 hardware('Read settings',async()=>{
 const a=await transfer(17,56)
 check(a[4]<=20,'Unsupported delay value.')
 profile.locks=a[1]&7;profile.delay=a[4];save();render();msg('Loaded locks and key delay.')
 })
 hardware('Apply locks & delay',async()=>{
 const a=await transfer(17,56)
 a[1]=(a[1]&248)|profile.locks;a[4]=profile.delay
 await verified(17,a)
 })
}
