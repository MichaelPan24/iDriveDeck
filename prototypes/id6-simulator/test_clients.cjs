// Exercise the delivered page scripts against a real loopback bridge, without a browser.
const vm=require('node:vm'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const child=spawn(process.env.PYTHON||'python3',['-u','lan.py','--host','127.0.0.1','--port','0','--no-browser'],{cwd:__dirname});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let output='';
child.stdout.on('data',v=>output+=v);
child.stderr.pipe(process.stderr);
async function until(fn){
 for(let i=0;i<100;i++){if(fn())return;await sleep(50)}
 throw Error('timed out');
}
async function main(){
 await until(()=>output.includes('配对码'));
 const url=new URL(output.match(/http:\/\/\S+/)[0]);
 const html=await (await fetch(url.origin)).text();
 const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
 assert.equal(scripts.length,2);
 let offline=false;
 function client(hash){
  const nodes={};
  function node(){
   const nested={};
   return {style:{setProperty(){}},children:[],selectedIndex:0,append(v){this.children.push(v)},
    addEventListener(){},setAttribute(){},querySelector(s){return nested[s]??=node()}};
  }
  const get=s=>nodes[s]??=node();
  const context=vm.createContext({location:{hash,origin:url.origin},AbortController,clearTimeout,setTimeout,
   fetch:(p,opt)=>{
    if(offline)throw Error('offline');
    opt.headers.Origin=url.origin;
    return fetch(url.origin+p,opt);
   },
   document:{body:{style:{setProperty(){}},prepend(el){nodes.bar=el}},createElement:node,
    getElementById:get,querySelector:get,addEventListener(){}}});
  const run=s=>vm.runInContext(s,context);
  scripts.forEach(run);
  return {run,bar:nodes.bar,status:()=>nodes.bar.querySelector('output').textContent};
 }
 const display=client(url.hash),phone=client('');
 await until(()=>display.status()?.includes('配对码'));
 phone.bar.querySelector('input').value=display.status().slice(-8);
 await phone.bar.querySelector('form').onsubmit({preventDefault(){}});
 phone.run("applyEdit(presets[1][1],3)");
 await until(()=>phone.status().includes('电脑已应用'));
 assert.equal(display.run('page'),3);
 assert.equal(display.run('target'),7400);
 assert.equal(display.run('theme'),2);
 offline=true;
 await until(()=>phone.status().includes('中断'));
 phone.run('focusCell(2);chooseMetric(23)');
 offline=false;
 await until(()=>display.run('slots[2]')===23);
 assert.equal(display.run('page'),1);
 console.log('PASS: simulated phone and display JS over HTTP, acknowledgements and reconnection');
}
main().then(()=>{child.kill();process.exit(0)},e=>{console.error(e);child.kill();process.exit(1)});
