const fs=require('fs')
const devices=['2.4G','USB'].map(mode=>require('../VEGA108-'+mode+'.json'))
const read=f=>fs.readFileSync(__dirname+'/'+f,'utf8')
fs.writeFileSync(__dirname+'/../VEGA Studio.html',read('index.html').replace('/*DATA*/',()=> 'const devices='+JSON.stringify(devices)).replace('/*APP*/',()=>read('hid.js')+'\n'+read('app.js')))
