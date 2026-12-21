// Injected only by lan.py. The standalone HTML stays entirely offline.
(()=>{
 const display=location.hash.startsWith('#simulator=');
 const keyName='id6.lan.sender';
 let key=display?location.hash.slice(11):'', revision=-1, waiting=false;
 if(!display)try{key=sessionStorage.getItem(keyName)||''}catch{}
 const bar=document.createElement('div');
 bar.style.cssText='display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:10px 0 16px;padding:12px;border:1px solid #374455;border-radius:10px;background:#141b25';
 bar.innerHTML='<strong style="font-size:15px">局域网模拟</strong><output aria-live="polite"></output><form hidden><input aria-label="配对码" required pattern="[0-9]{8}" maxlength="8" inputmode="numeric" placeholder="8 位配对码" style="font-size:16px;padding:10px;border-radius:6px"> <button>连接电脑</button></form>';
 document.body.prepend(bar);
 const status=bar.querySelector('output'),form=bar.querySelector('form'),input=bar.querySelector('input');
 function note(s){if(status.textContent!==s)status.textContent=s}
 async function post(path,data){
  const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),2500);
  try{
   const response=await fetch('/'+path,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+key},body:JSON.stringify(data),signal:controller.signal});
   if(!response.ok)throw response.status;
   return await response.json();
  }finally{clearTimeout(timeout)}
 }
 form.onsubmit=async e=>{
  e.preventDefault();
  if(waiting)return;
  waiting=true;
  try{
   key=(await post('pair',{code:input.value})).key;
   try{sessionStorage.setItem(keyName,key)}catch{}
   form.hidden=true;input.value='';note('已配对，等待电脑确认');
  }catch(err){
   note(err===429?'尝试过多，请稍后重试':err===409?'已有手机配对，请在电脑上重启服务':err===403?'配对码错误':'连接失败，请检查网络');
  }finally{waiting=false}
 };
 if(display){
  globalThis.addEventListener?.("storage",e=>e.stopImmediatePropagation(),true);
  phoneMode(false);
  for(const selector of ['.switcher','nav','footer','#hint','#hint+p'])document.querySelector(selector).style.display='none';
  screenEl.style.pointerEvents='none';
  document.addEventListener('keydown',e=>{if(['Enter','Escape','ArrowDown','ArrowUp','ArrowRight','ArrowLeft'].includes(e.key))e.stopImmediatePropagation()},true);
 }else if(!key){form.hidden=false;note('请输入电脑显示的配对码')}
 async function poll(){
  try{
   if(!key||waiting)return;
   if(display){
    const r=await post('display',{revision});
    if(r.state&&r.revision!==revision){
     if(!restoreProfile(r.state))throw Error('profile');
     if(r.state.page<0)menu();else go(r.state.page);
     draw();revision=r.revision;
    }
    note(r.code?'手机打开 '+location.origin+'　配对码 '+r.code:r.online?'已连接手机 · 配置 '+revision:'等待手机重连 · 保留上次画面');
   }else{
    if(sliderStart)return;
    const r=await post('send',{...snapshot(),page});
    note(!r.online?'等待电脑显示端上线':r.ack===r.revision?'电脑已应用 · 配置 '+r.revision:'已发送，等待电脑确认');
   }
  }catch(err){
   if(err===403&&!display){
    key='';form.hidden=false;
    try{sessionStorage.removeItem(keyName)}catch{}
    note('会话已失效，请重新配对');
   }else note(err===403?'请打开本次启动的电脑专用链接':'连接中断，正在重试…');
  }finally{setTimeout(poll,400)}
 }
 poll();
})();
