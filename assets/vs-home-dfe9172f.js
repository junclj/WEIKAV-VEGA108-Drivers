
const one=q=>document.querySelector(q), all=q=>Array.from(document.querySelectorAll(q));
const root=document.documentElement, nav=one('#nav'), menu=one('.hamb');
function navOpen(open){nav.classList.toggle('open',open);menu.setAttribute('aria-expanded',String(open))}
menu.onclick=()=>navOpen(!nav.classList.contains('open'));
document.addEventListener('click',e=>{if(!e.target.closest('.hamb'))navOpen(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){navOpen(false);menu.focus()}});
const anchors=all('#nav a'), targets=anchors.map(a=>one(a.hash));
function highlight(){
 let at=0;
 targets.forEach((sec,i)=>{if(sec.getBoundingClientRect().top<=window.innerHeight*.32)at=i});
 if(window.scrollY+innerHeight>=root.scrollHeight-3)at=anchors.length-1;
 anchors.forEach((a,i)=>a.classList.toggle('active',at===i))
}
addEventListener('scroll',highlight,{passive:true});addEventListener('resize',highlight);highlight();
const swatches=all('[data-tone]');
swatches.forEach(b=>b.onclick=()=>{
 swatches.forEach(t=>t.setAttribute('aria-pressed',String(t===b)));

 root.style.setProperty('--lit',b.style.getPropertyValue('--color'));
});
const picks=all('.pick'),shots=all('.shot'),viewer=one('#viewer'),big=one('#big'),zoom=one('#zoom');
let pos=0;
const products=all('[data-product]');
let deviceIndex=-1;
function openProduct(i){
 deviceIndex=i;
 viewer.classList.add('hardware');
 updateBig();
 if(!viewer.open){
  viewer.showModal();root.style.overflow='hidden';one('#close').focus()
 }
}
function stepImage(delta){
 if(deviceIndex<0)showPage(pos+delta)
}
products[0].onclick=()=>openProduct(0);
one('#reference').onclick=()=>openProduct(1);

function zoomReset(){
 big.classList.remove('zoomed');zoom.setAttribute('aria-pressed','false');big.scrollLeft=0;big.scrollTop=0
}
function updateBig(){
 zoomReset();
 if(deviceIndex>=0){
  const product=products[deviceIndex];
  big.replaceChildren(product.querySelector('img').cloneNode()); big.firstElementChild.loading='eager';
  const title=product.querySelector('.modelTitle').cloneNode(true);
  title.hidden=false;
  one('#viewerTitle').replaceChildren(title);
  return
 }
 big.replaceChildren(shots[pos].querySelector('img').cloneNode()); big.firstElementChild.loading='eager';
 one('#viewerTitle').replaceChildren(shots[pos].querySelector('h3').cloneNode(true));
}
function showPage(idx,scrollBar=true){
 pos=(idx+picks.length)%picks.length;
 picks.forEach((b,i)=>{b.setAttribute('aria-pressed',String(pos===i));shots[i].hidden=i!==pos});
 one('.counter').textContent=String(pos+1).padStart(2,'0')+' / '+String(picks.length).padStart(2,'0');
 if(scrollBar){
  const item=picks[pos], parent=item.parentElement;
  if(parent.scrollWidth>parent.clientWidth)parent.scrollLeft=item.offsetLeft-(parent.clientWidth-item.offsetWidth)/2
 }
 if(viewer.open)updateBig();
}
function expand(idx){
 showPage(idx);
 updateBig();
 if(typeof viewer.showModal==='function'){
  viewer.showModal();root.style.overflow='hidden';one('#close').focus()
 }else{one('#tour').scrollIntoView()}
}
one('.heroShot').onclick=()=>expand(0);
picks.forEach((b,i)=>{b.onclick=()=>showPage(i);shots[i].querySelector('button').onclick=()=>expand(i)});
all('[data-move]').forEach(b=>b.onclick=()=>stepImage(Number(b.dataset.move)));
one('#close').onclick=()=>viewer.close();
viewer.onclick=e=>{if(e.target===viewer)viewer.close()};
viewer.onclose=()=>{deviceIndex=-1;viewer.classList.remove('hardware');root.style.overflow='';zoomReset()};
zoom.onclick=()=>{const on=big.classList.toggle('zoomed');zoom.setAttribute('aria-pressed',String(on));if(on){big.scrollLeft=(big.scrollWidth-big.clientWidth)/2;big.scrollTop=(big.scrollHeight-big.clientHeight)/2}};
big.onclick=()=>zoom.click();
document.addEventListener('keydown',e=>{
 if(!viewer.open&&!e.target.closest('.picker'))return;
 if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
  e.preventDefault();stepImage(e.key==='ArrowRight'?1:-1);
  if(!viewer.open)picks[pos].focus({preventScroll:true})
 }
});
showPage(0,false);
function openGuide(){
 const target=document.getElementById(location.hash.slice(1));
 if(target?.matches('.faq details'))target.open=true;
}
window.addEventListener('hashchange',openGuide);
openGuide();

const tabs=all('[role=tab]');
function selectTab(n){
 tabs.forEach((t,i)=>{
  t.setAttribute('aria-selected',String(i===n));t.tabIndex=i===n?0:-1;
  document.getElementById(t.getAttribute('aria-controls')).hidden=i!==n;
 });
}
tabs.forEach((t,i)=>{
 t.onclick=()=>selectTab(i);
 t.onkeydown=e=>{
  const n={ArrowLeft:(i+tabs.length-1)%tabs.length,ArrowRight:(i+1)%tabs.length,Home:0,End:tabs.length-1}[e.key];
 if(n!==undefined){e.preventDefault();selectTab(n);tabs[n].focus()}
 };
});
selectTab(0);
let key=0;
one('#swap').onclick=()=>{key=(key+1)%4;one('#target').textContent=['Esc','Ctrl','Enter','Home'][key]};
const bright=one('#bright');
bright.oninput=()=>{one('output').textContent=bright.value+'%';one('.pad').style.filter='brightness('+(0.22+bright.value*.00975)+')'};
bright.oninput();
const play=one('#play'), combo=all('.combo .key');
play.onclick=()=>{
 if(play.getAttribute('aria-disabled')==='true')return;
 play.setAttribute('aria-disabled','true');
 combo.forEach((k,i)=>setTimeout(()=>k.classList.add('on'),i*310));
 setTimeout(()=>{combo.forEach(k=>k.classList.remove('on'));play.setAttribute('aria-disabled','false')},1300)
};
let clock;
one('#sync').onclick=()=>{
 const tick=()=>{one('.time').textContent=new Date().toTimeString().slice(0,8)};
 clearInterval(clock);tick();clock=setInterval(tick,1000)
};
const artwork=one('#artwork'),sample=artwork.src,gif=one('#gif'),error=one('#gifError');
let localURL;
function clearGif(){
 if(localURL)URL.revokeObjectURL(localURL);
 localURL=null;artwork.src=sample;gif.value='';error.hidden=true;
}
one('#chooseGif').onclick=()=>gif.click();
one('#resetGif').onclick=clearGif;
artwork.onerror=()=>{if(localURL){clearGif();error.hidden=false}};
gif.onchange=()=>{
 const file=gif.files[0];if(!file)return;
 clearGif();
 if(file.type!=='image/gif'||file.size>20*1024*1024){error.hidden=false;return}
 localURL=URL.createObjectURL(file);artwork.src=localURL
};
const examples=[
 ['F1','Open This PC in Windows','在 Windows 中打开此电脑'],
 ['R','Switch to 2.4 GHz','切换到 2.4G 无线'],
 ['T','Switch to wired USB','切换到 USB 有线'],
 ['Space','Check battery power with the cable unplugged','拔掉数据线后查看无线电量'],
 ['Num 2','Show the clock','显示时钟'],
 ['Num 3','Play the animation','播放动画'],
 ['Num 4','Turn the screen on or off','开关屏幕']
];
let example=0;
one('#fnNext').onclick=()=>{
 example=(example+1)%examples.length;
 const [key,en,zh]=examples[example];
 one('#fnKey').textContent=key;
 one('#fnText [lang=en]').textContent=en;
 one('#fnText [lang=zh-Hans]').textContent=zh
};

