const fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict')
const s=fs.readFileSync(process.argv[2],'utf8')
const dir=process.argv[3]||'.'
for(const [mode,pid,name] of [['USB',34818,'VEGA108'],['2.4G',65273,'VEGA108 2.4G']]){
 const start=s.indexOf('{vendorId:3141,productId:'+pid+',supplierName:`weikav`,name:`'+name+'`')
 assert(start>=0,'Missing '+name)
 let depth=0,end=start,quoted=false
 for(;end<s.length;end++){
 const c=s[end]
 if(quoted&&c==='\\'){end++;continue}
 if(quoted){if(c===quoted)quoted=false;continue} if(c==="`"||c==='"'){quoted=c;continue}
 if(!quoted&&(c==='{'?++depth:c==='}'?--depth:depth)===0)break
 }
 const raw=s.slice(start,end+1)
 const json=raw.replace(/"[^"]*"|`((?:[^`\\]|\\.)*)`|([,{])([a-zA-Z_$][\w$]*):|!([01])/g,(m,str,sep,key,bool)=>str!==undefined?JSON.stringify(str.replaceAll("\\\\","\\")):key?sep+JSON.stringify(key)+":":bool===undefined?m:bool==="0"?"true":"false")
 const d=JSON.parse(json),keys=d.keyList.flat()
 assert.equal(d.connectType,mode)
 assert.equal(keys.length,108)
 assert.equal(new Set(keys.map(k=>k.value)).size,108)
 console.log(mode,keys.length,new Set(keys.map(k=>k.value)).size,d.keyList.map(r=>r.length),crypto.createHash('sha256').update(s).digest('hex'))
 const path=dir+'/VEGA108-'+mode+'.json'
 fs.writeFileSync(path,JSON.stringify(d,null,2)+'\n')
 assert.deepEqual(JSON.parse(fs.readFileSync(path)),d)
}
