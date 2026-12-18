const $=id=>document.getElementById(id),board=$('board'),editor=$('editor'),actions=$('actions')
const names={customKeys:'Key mapping',lighting:'Lighting',macro:'Macros',advancedKeys:'Advanced keys',tft:'Display',settings:'Settings',test:'Key test'}
let device,config,keys,profile,page='customKeys',layer=0,selected=0,category='Letters',recording=false,pressed=new Set(),tested=new Set(),busy=false
const fresh=()=>({maps:[{},{}],light:{effect:1,color:'#b9f77a',brightness:4,speed:3},macros:[],locks:0,rate:1000,delay:5})
const label=k=>({13:'Vol +',14:'Vol −',15:'Mute',96:'Calc',27:'-',86:'Menu',83:'Space',29:'Num',95:'Enter'}[k.value]||k.name.replace(/^Num /,'').split(' ')[0])
const key=id=>keys.find(k=>k.value===+id)
const msg=t=>$('message').textContent=t
const storage=()=> 'vega-studio-v1-'+config.connectType
function save(){try{localStorage.setItem(storage(),JSON.stringify(profile))}catch{msg('Local storage unavailable. Export your profile before closing.')}}
function loadMode(){
 config=devices[$('mode').selectedIndex];keys=config.keyList.flat();profile=fresh()
 try{let p=JSON.parse(localStorage.getItem(storage()));if(p)profile=validate(p)}catch{msg('Saved profile could not be opened.')}
 lookup.clear();for(let [v,n] of Object.values(groups()).flat())lookup.set(v,n)
 events=[];tested.clear();layer=0;page='customKeys';selected=0;render()
}
function button(parent,text,fn,active=false){
 const b=document.createElement('button');b.textContent=text;b.onclick=fn;if(active)b.className='active';parent.append(b);return b
}
function options(el,list,value){list.forEach(([id,name])=>el.add(new Option(name,id)));el.value=value}
function keyOptions(el,value){options(el,keys.map(k=>[k.value,full(k)]),value)}
function full(k){return k.name.startsWith('Num ')?k.name:label(k)}
const widths={92:2,32:1.5,60:1.5,48:1.75,76:2.25,64:2.25,75:2.75,80:1.25,81:1.25,82:1.25,83:6.25,84:1.25,85:1.25,86:1.25,87:1.25,93:2}
function draw(){
 board.replaceChildren()
 config.keyList.forEach((row,i)=>{
 let x=0
 for(const k of row){
 const id=k.value,w=widths[id]||1,h=[95,110].includes(id)?2:1
 if(i===0&&[1,5,9].includes(id))x+=2/3
 if([99,103,106,88].includes(id))x=15.5
 if(id===90)x=16.5
 if([13,29,45,61,77,93].includes(id))x=19
 const mapped=profile.maps[layer][id],isMap=page==='customKeys',test=page==='test'
 let b=button(board,isMap?(mapped!==undefined?assignment(mapped):current(id)||label(k)):label(k),()=>{
 if(test)return
 selected=id;draw();if(isMap)mapping();if(page==='advancedKeys')$('source').value=id
 })
 b.id='key'+id;b.title=full(k)+' · #'+id
 b.className='key'+(i===0||w>1||h>1?' dim':'')+(isMap&&(mapped!==undefined||current(id))||test&&tested.has(id)?' mapped':'')+((isMap||page==='advancedKeys')&&selected===id?' selected':'')+(test&&pressed.has(id)?' down':'')
 b.style.cssText='left:'+x/23*100+'%;top:'+(i+(i?.5:0))/6.6*100+'%;width:'+(w-.08)/23*100+'%;height:'+(h-.09)/6.6*100+'%'
 x+=w
 }
 })
 if(page==='lighting')preview()
}
function render(){
 recording=false;pressed.clear();$('tabs').replaceChildren();actions.replaceChildren();editor.replaceChildren()
 for(let p of [...config.routesName,'test'])button($('tabs'),names[p],()=>{page=p;msg('');render()},page===p)
 $('title').textContent=names[page];$('hint').textContent='VEGA108  /  '+config.connectType+'   ·   '+keys.length+' keys   ·   Profiles stored in this browser'
 draw();({customKeys:mapping,lighting,macro,advancedKeys:advanced,tft:display,settings,test})[page]()
}
function mapping(){
 actions.replaceChildren()
 ;['Standard','Fn'].forEach((s,i)=>button(actions,s,()=>{layer=i;render()},layer===i))
 editor.innerHTML='<div class="split"><div class="side"><small>SELECTED KEY</small><div class="big" id="current"></div><p id="description"></p><div id="reset"></div></div><div><div class="row" id="groups"></div><div class="choices" id="choices"></div></div></div>'
 const v=profile.maps[layer][selected]
 $('current').textContent=full(key(selected))+' → '+(v===undefined?(current(selected)||'Default'):details(v))
 const locked=selected===85||layer&&config.customKeysConfig.fnDisabledKeyIds.includes(selected)
 $('description').textContent=locked?'This key is reserved on this layer.':'Choose an action to remap this key.'
 if(!locked)button($('reset'),'Clear edit',()=>{stage(layer,selected);save();render()})
 for(let [name,items] of Object.entries(groups())){
 button($('groups'),name,()=>{category=name;mapping()},name===category)
 if(name===category)for(const [code,name] of items){
 let b=button($('choices'),name,()=>{stage(layer,selected,code);save();render()},code===v)
 b.disabled=!!locked
 }
 }
 mapActions()
}
function test(){
 editor.innerHTML='<h2 id="count"></h2><p>Press keys while this window has focus. Green labels mark tested keys. Fn, media keys and system shortcuts may be handled by the keyboard or Windows.</p>'
 button(actions,'Clear test',()=>{tested.clear();render()});count()
}
function count(){$('count').textContent=tested.size+' / 108 keys detected'}
function handle(e){
 if(page!=='test'&&!recording)return
 if(e.code==='Tab'&&page==='test'&&e.shiftKey)return
 e.preventDefault()
 if(e.repeat)return
 let k=keys.find(k=>k.key&&k.key.toLowerCase()===e.code.toLowerCase())||key(({AudioVolumeUp:13,AudioVolumeDown:14,AudioVolumeMute:15,LaunchApp2:96})[e.code])
 if(!k)return
 if(recording){record(e,k);return}
 if(e.type==='keydown'){pressed.add(k.value);tested.add(k.value)}else pressed.delete(k.value)
 draw();count()
}
window.addEventListener('keydown',handle);window.addEventListener('keyup',handle)
window.onblur=()=>{pressed.clear();if(page==='test')draw();if(recording)stopRecord()}

const kb=k=>'2,0,'+k.keyCode+',0'
function groups(){
 const pick=f=>keys.filter(k=>k.keyCode&&k.value!==85&&f(k.keyCode)).map(k=>[kb(k),full(k)])
 return {Letters:pick(n=>n>=4&&n<=29),Symbols:pick(n=>n>=30&&n<=39||n>=45&&n<=56),
 Controls:pick(n=>n>=40&&n<=44||n===57||n>=101),Function:pick(n=>n>=58&&n<=82),Numpad:pick(n=>n>=83&&n<=99),
 Media:[[233,'Vol +'],[234,'Vol −'],[226,'Mute'],[205,'Play / Pause'],[181,'Next'],[182,'Previous'],[183,'Stop'],[402,'Calc'],[394,'Mail'],[404,'Computer']].map(([n,t])=>['3,'+(n&255)+','+(n>>8)+',0',t]),
 Mouse:[[1,'Left click'],[2,'Right click'],[4,'Middle'],[8,'Back'],[16,'Forward'],[1,'Scroll up',3],[255,'Scroll down',3]].map(([n,t,p=1])=>['1,'+p+','+n+',0',t]),
 Reset:[['0,0,0,0','Factory key']]}
}
const lookup=new Map()
function assignment(code){
 const item=lookup.get(code)
 if(item)return item
 const [p,a,b,c]=code.split(',').map(Number)
 return ({6:'M'+(a+1),7:'CB',9:'MT',10:'TGL',11:'SOCD',13:'Func'})[p]||'Custom'
}
function download(name,blob){
 const a=document.createElement('a');a.download=name;a.href=URL.createObjectURL(blob);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function settings(){
 editor.innerHTML='<div class="stack"><h2>Keyboard settings</h2><div class="row"><label>Polling rate <select id="rate"></select></label><label>Key delay <select id="delay"></select></label></div><div class="row" id="locks"></div><p id="settingNote"></p><h2>Local profile</h2><div class="row" id="files"><label class="file">Import JSON<input hidden type="file" accept=".json" id="import"></label></div><small>Includes pending edits, recorded macros and preferences for this connection. Import replaces local edits only.</small></div>'
 options($('rate'),config.settingsConfig.reportRateList.map(n=>[n,n+' Hz']),profile.rate)
 options($('delay'),Array.from({length:21},(_,i)=>[i,i+' ms']),profile.delay)
 for(let id of ['rate','delay'])$(id).onchange=()=>{profile[id]=+$(id).value;save()}
 for(let [i,s] of ['Win','Alt + Tab','Alt + F4'].entries()){
 const l=document.createElement('label');l.innerHTML='<input type="checkbox"> Disable '+s
 l.firstChild.checked=!!(profile.locks&1<<i)
 l.firstChild.onchange=()=>{profile.locks^=1<<i;save()};$('locks').append(l)
 }
 settingsActions()
 button($('files'),'Export JSON',()=>download('VEGA108-'+config.connectType+'-profile.json',new Blob([JSON.stringify({mode:config.connectType,version:1,profile},null,2)],{type:'application/json'})))
 button($('files'),'Reset local profile',()=>{if(confirm('Delete this local profile?')){profile=fresh();save();render();msg('Local profile cleared.')}})
 $('import').onchange=async e=>{
 try{const f=e.target.files[0];if(!f)return;check(f.size<1000000);const p=JSON.parse(await f.text())
 check(p.version===1&&p.mode===config.connectType,'Select a Studio profile for '+config.connectType)
 const next=validate(p.profile);if(confirm('Replace this local profile?')){profile=next;save();render();msg('Imported locally.')}}catch(err){msg(err.message)}
 }
}
function display(){
 editor.innerHTML='<div class="row"><canvas width="150" height="128" id="screen"></canvas><div><h2>150 × 128 · USB display</h2><p>Crop an image to the display size. Use the official driver to upload the PNG.</p><div class="row" id="imageTools"><input type="file" accept="image/png,image/jpeg,image/webp" id="art"></div></div></div>'
 const canvas=$('screen'),ctx=canvas.getContext('2d')
 const out=button($('imageTools'),'Export PNG',()=>canvas.toBlob(blob=>download('VEGA108-screen.png',blob)));out.disabled=true
 $('art').onchange=async e=>{
 try{const image=await createImageBitmap(e.target.files[0]),r=Math.max(150/image.width,128/image.height),w=image.width*r,h=image.height*r
 ctx.clearRect(0,0,150,128);ctx.drawImage(image,(150-w)/2,(128-h)/2,w,h);image.close();out.disabled=false}catch{msg('Select a valid image.')}
 }
}

const effects=['Off','Static','Reactive','Fade out','Starlight','Snow','Blossom','Breathing','Spectrum','Fountain','Cross','Wave','Spiral','Burst','Double wave','Ripple','Stream','Peaks','Rain','Shuttle',null,null,null,'Rainbow wheel','Converge','Neon']
function preview(){
 const l=profile.light
 for(const b of board.children){
 b.style.borderColor=l.effect?l.color:''
 b.style.boxShadow=l.effect?'inset 0 -3px 8px '+l.color+Math.round(24*l.brightness).toString(16):''
 if(l.effect>1&&b.animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches)b.animate([{opacity:1},{opacity:.45},{opacity:1}],{iterations:Infinity,duration:3600-l.speed*450,delay:l.effect===7?0:-b.offsetLeft*2})
 }
}
function lighting(){
 const l=profile.light
 editor.innerHTML='<div class="row"><select id="effect" aria-label="Effect"></select><input id="color" type="color" aria-label="Color"><label>Brightness <input id="brightness" type="range" min="1" max="6"><b id="bv"></b></label><label>Speed <input id="speed" type="range" min="1" max="6"><b id="sv"></b></label></div><p>Preview shows color and tempo. The keyboard renders the selected pattern. Some effects control their own colors.</p>'
 options($('effect'),effects.map((v,i)=>[i,v]).filter(x=>x[1]),l.effect)
 for(let name of Object.keys(l)){
 $(name).value=l[name];$(name).oninput=()=>{l[name]=name==='color'?$(name).value:+$(name).value;save();update();draw()}
 }
 function update(){$('bv').textContent=l.brightness;$('sv').textContent=l.speed}
 update()
 hardware('Read lighting',async()=>{
 const a=await transfer(19,16);check(effects[a[0]],'Unsupported effect '+a[0])
 profile.light={effect:a[0],color:'#'+Array.from(a.slice(1,4),x=>x.toString(16).padStart(2,'0')).join(''),brightness:Math.max(1,Math.min(6,a[9])),speed:Math.max(1,Math.min(6,a[10]))};save();render();msg('Lighting loaded.')
 })
 hardware('Apply lighting',async()=>{
 const a=await transfer(19,16)
 a.set([l.effect,...l.color.slice(1).match(/../g).map(s=>parseInt(s,16)),255]);a[8]=0;a[9]=l.brightness;a[10]=l.speed;a.set([170,85],14)
 await verified(19,a)
 })
}
const validKeys=()=>keys.filter(k=>k.keyCode&&k.value!==85)
function advanced(){
 editor.innerHTML='<div class="stack"><div class="row"><label>Source <select id="source"></select></label><select id="kind" aria-label="Behavior"></select><div class="row" id="params"></div></div><small>These edits go to the standard layer. Review and apply them in Key mapping.</small></div>'
 keyOptions($('source'),selected);$('source').onchange=()=>{selected=+$('source').value;draw()}
 options($('kind'),[['SOCD','SOCD · Opposing keys'],['MT','MT · Tap / hold'],['TGL','TGL · Toggle'],['CB','CB · Shortcut']],'SOCD')
 function fields(){
 const p=$('params');p.replaceChildren()
 const list=validKeys().map(k=>[k.keyCode,full(k)]),mods=list.filter(([n])=>n>=224)
 function add(name,items,value){let l=document.createElement('label'),el=document.createElement('select');l.append(name+' ',el);p.append(l);options(el,items,value);return el}
 const type=$('kind').value
 let encode
 if(type==='SOCD'){
 const other=add('Pair',validKeys().map(k=>[k.value,full(k)]),selected===52?49:52),mode=add('Mode',[3,1,2,4].map(i=>[i,'Mode '+i]),3)
 encode=()=>{let a=key(selected),b=key(other.value);check(a!==b&&a.keyCode,'Select two distinct keyboard keys.');return [[selected,b.value],[11,+mode.value,a.keyCode,b.keyCode]]}
 }else if(type==='MT'){
 const tap=add('Tap',list,41),hold=add('Hold',list,224),time=add('Threshold',[100,150,200,250,300,400,500].map(v=>[v/10,v+' ms']),40)
 encode=()=>[[selected],[9,+tap.value,+hold.value,+time.value]]
 }else if(type==='CB'){
 const a=add('Modifier',mods,224),b=add('Second',[[0,'None'],...mods],0),c=add('Key',list.filter(([n])=>n<224),6)
 encode=()=>[[selected],[7,+a.value,+b.value,+c.value]]
 }else{
 const a=add('Toggle',list,4);encode=()=>[[selected],[10,+a.value,0,0]]
 }
 button(p,'Add to mapping',()=>{
 try{check(selected!==85,'Fn is reserved.');const [ids,bytes]=encode();for(let id of ids)stage(0,id,bytes.join(','));save();layer=0;page='customKeys';render();msg(type+' staged. Review before applying.')}catch(e){msg(e.message)}
 })
 }
 $('kind').onchange=fields;fields()
}
function details(v){
 if(!v)return 'Default'
 const [p,a,b,c]=v.split(',').map(Number)
 const name=n=>lookup.get('2,0,'+n+',0')||'#'+n
 if(p===7)return [a,b,c].filter(Boolean).map(name).join(' + ')
 if(p===9)return 'Tap '+name(a)+' / hold '+name(b)+' ('+c*10+' ms)'
 if(p===10)return 'Toggle '+name(a)
 if(p===11)return 'SOCD '+name(b)+' + '+name(c)+' · mode '+a
 return assignment(v)
}
function stage(i,id,code){
 const m=profile.maps[i],v=m[id]
 if(v?.startsWith('11,')&&v!==code)for(let k in m)if(m[k]===v)delete m[k]
 if(code===undefined)delete m[id];else m[id]=code
}
let events=[],lastTime=0
function macro(){
 editor.innerHTML='<div class="stack"><div class="row" id="rec"><input placeholder="Macro name" id="macroName" maxlength="32"><small id="recStatus"></small></div><div class="choices" id="steps"></div><div id="library" class="stack"></div></div>'
 button($('rec'),'Record',()=>{events=[];lastTime=0;document.activeElement.blur();recording=true;showEvents()})
 button($('rec'),'Stop',stopRecord)
 button($('rec'),'Save locally',()=>{
 stopRecord()
 if(!balanced(events))return msg('Record at least one complete press and release. Release every key before stopping.')
 if(profile.macros.length>=100)return msg('Macro library full.')
 profile.macros.push({name:$('macroName').value.trim()||'Macro '+(profile.macros.length+1),events});events=[];save();render()
 })
 showEvents()
 profile.macros.forEach((m,i)=>{
 let row=document.createElement('div');row.className='row';$('library').append(row)
 const title=document.createElement('b');title.textContent=m.name+' · '+m.events.length+' events';row.append(title)
 button(row,'Edit copy',()=>{recording=false;events=structuredClone(m.events);$('macroName').value=m.name;showEvents()})
 button(row,'Delete',()=>{profile.macros.splice(i,1);save();render()})
 })
 macroActions()
}
function record(e,k){
 if(!k.keyCode||k.value===85)return
 if(events.length>=120){stopRecord();return}
 const now=performance.now()
 if(lastTime)events.at(-1)[2]=Math.min(60000,Math.max(1,Math.round(now-lastTime)))
 events.push([k.keyCode,Number(e.type==='keydown'),20]);lastTime=now;showEvents()
}
function stopRecord(){recording=false;if(page==='macro')showEvents()}
function showEvents(){
 $('recStatus').textContent=recording?'Recording · click Stop to finish':'Only records keyboard events in this window. Click an event to change its delay.'
 $('steps').replaceChildren()
 for(let ev of events)button($('steps'),full(keys.find(k=>k.keyCode===ev[0]))+(ev[1]?' ↓ ':' ↑ ')+ev[2]+' ms',()=>{
 if(recording)return
 const n=Number(prompt('Delay in ms (1–60000)',ev[2]));if(integer(n,1,60000)){ev[2]=n;showEvents()}
 })
}
const integer=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max
const usage=n=>validKeys().some(k=>k.keyCode===n)
function balanced(list){
 let held=new Set()
 if(!Array.isArray(list)||!integer(list.length,2,120))return false
 for(const item of list){
 if(!Array.isArray(item)||item.length!==3)return false
 let [n,on,t]=item
 if(!usage(n)||!integer(on,0,1)||!integer(t,1,60000)||held.has(n)===!!on)return false
 if(on)held.add(n);else held.delete(n)
 }
 return !held.size
}
function validate(p){
 check(Array.isArray(p.maps)&&p.maps.length===2)
 const allowed=Object.values(groups()).flat().map(a=>a[0])
 for(let [i,m] of p.maps.entries()){
 check(m&&typeof m==='object'&&!Array.isArray(m))
 for(const [id,v] of Object.entries(m)){
 check(key(id)&&String(+id)===id&&+id!==85&&!(i&&config.customKeysConfig.fnDisabledKeyIds.includes(+id)))
 if(allowed.includes(v))continue
 check(typeof v==='string')
 const [t,a,b,c]=v.split(',').map(Number)
 check([t,a,b,c].join(',')===v&&[t,a,b,c].every(x=>integer(x,0,255)))
 check(validMacroCode(t,a,b,c)||!i&&(t===10&&usage(a)&&!b&&!c||t===9&&usage(a)&&usage(b)&&integer(c,10,50)||t===7&&usage(a)&&a>=224&&(!b||usage(b)&&b>=224)&&usage(c)&&c<224||t===11&&integer(a,1,4)&&usage(b)&&usage(c)&&b!==c&&[b,c].every(n=>m[keys.find(k=>k.keyCode===n).value]===v)&&[b,c].includes(key(id).keyCode)))
 }
 }
 const l=p.light
 check(integer(l.effect,0,25)&&effects[l.effect]&&/^#[0-9a-f]{6}$/i.test(l.color)&&integer(l.brightness,1,6)&&integer(l.speed,1,6))
 check(config.settingsConfig.reportRateList.includes(p.rate)&&integer(p.delay,0,20)&&integer(p.locks??0,0,7))
 check(Array.isArray(p.macros)&&p.macros.length<=100&&p.macros.every(m=>typeof m.name==='string'&&m.name.length<=32&&balanced(m.events)))
 return {maps:p.maps,rate:p.rate,delay:p.delay,locks:p.locks??0,light:{effect:l.effect,color:l.color,speed:l.speed,brightness:l.brightness},macros:p.macros}
}
$('mode').onchange=()=>{msg('');loadMode()}
$('connect').onclick=()=>run(connect)
navigator.hid?.addEventListener('disconnect',e=>{if(device===e.device){disconnect();msg('Keyboard disconnected.')}})
loadMode()
