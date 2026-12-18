require('./build.cjs')
const fs=require('fs'),path=require('path')
const target=path.join(__dirname,'test.html')
const checks=async()=>{
 try{
 const assert=(v,msg)=>{if(!v)throw Error(msg)}
 window.confirm=()=>true
 for(const i of [0,1]){
 $('mode').selectedIndex=i;loadMode()
 assert(board.children.length===108,'layout')
 for(const p of [...config.routesName,'test']){page=p;render();assert(editor.children.length,p)}
 page='customKeys';selected=49;render();$('choices').children[1].click()
 assert(profile.maps[0][49],'mapping')
 page='advancedKeys';render()
 for(const t of ['SOCD','MT','TGL','CB']){$('kind').value=t;$('kind').onchange();$('params').lastChild.click();validate(profile);page='advancedKeys';render()}
 page='test';render();window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyA'}));assert(tested.has(49),'test')
 const ev=[[4,1,300],[4,0,20]]
 assert(encodeMacro(ev).join(',')==='4,0,0,0,44,1,4,176,20,0,4,48','macro')
 for(const len of [32,64]){
 const mem={16:new Uint8Array(48),17:new Uint8Array(56),18:new Uint8Array(512),19:new Uint8Array(16),21:new Uint8Array(512),22:new Uint8Array(512)}
 mem[16][0]=1;mem[18][500]=55
 const d=new EventTarget()
 Object.assign(d,{productName:config.name,opened:true,collections:[{usagePage:0xff60,outputReports:[{reportId:0,items:[{reportSize:8,reportCount:len}]}]}],close:async()=>{},sendReport:async(id,out)=>{
 const [head,cmd,n,lo,hi]=out,pos=lo+hi*256
 assert(out.length===len&&head===170&&id===0,'header')
 const buf=out.slice();buf[0]=85
 if(cmd>=32)mem[cmd-16].set(out.slice(8,8+n),pos)
 else buf.set(mem[cmd].slice(pos,pos+n),8)
 d.dispatchEvent(Object.assign(new Event('inputreport'),{data:new DataView(buf.buffer)}))
 }})
 Object.defineProperty(navigator,'hid',{configurable:true,value:{requestDevice:async()=>[d]}})
 await connect();await verified(18,mem[18].slice());assert(liveMaps[0][500]===55,'matrix')
 page='macro';render();await upload({name:'test',events:ev});assert(mem[21][400]===4,'upload')
 await disconnect()
 }
 }
 document.body.textContent='STUDIO_TEST_OK'
 }catch(e){document.body.textContent='FAIL '+e.stack}
}
fs.writeFileSync(target,fs.readFileSync(path.join(__dirname,'../VEGA Studio.html'),'utf8').replace('vega-studio-v1-', 'vega-simulation-only-').replace('</script>',()=> '\n;('+checks+')()</script>'))


