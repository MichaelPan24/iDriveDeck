const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/iDriveDeck-Simulator.html','utf8');
const nodes={};
function element(){return {children:[],selectedIndex:0,value:45,events:{},addEventListener(type,fn){(this.events[type]??=[]).push(fn)},append(x){this.children.push(x)},setAttribute(){}}}
const listeners={};
const context=vm.createContext({addEventListener(type,fn){listeners[type]=fn},document:{body:{style:{setProperty(){}}},createElement:element,addEventListener(){},getElementById:id=>nodes[id]??=element()},setInterval(){}});
const run=src=>vm.runInContext(src,context);
run(html.split('<script>')[1].split('</script>')[0]);
for(let i=0;i<7;i++){
 const svg=run('go('+i+');view()');
 assert(!/undefined|NaN/.test(svg));
 if(process.argv[2]) fs.writeFileSync(process.argv[2]+'/'+i+'.svg','<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="480">'+svg+'</svg>');
}
assert.equal(run('go(0);menu();turn(1);enter();page'),1);
assert.equal(run('enter();turn(1);enter();slots[0]'),1);
assert.equal(run('enter();pick=9;enter();slots[1]'),1);
assert.equal(run('enter();turn(1);back();pick'),-1);
assert.equal(run('go(3);turn(1);target'),6600);
assert.equal(run('go(4);enter();t=4;state().speed'),100);
assert.equal(run('enter();state().run'),null);
assert.equal(run('go(6);turn(1);enter();theme'),1);
assert.equal(run('mode=1;state().rpm'),980);
assert.equal(run('signals.length'),32);
assert.equal(run('codes.length'),3);
run("go(1);pos=0;enter();pick=0");
const click=i=>nodes.screen.onclick({target:{closest:()=>({dataset:{hit:i}})}});
click(-3);click(-3);click(-3);assert.equal(run('pick'),30);
click(31);assert.equal(run('slots[0]'),31);
console.log('PASS: seven screens, selectors, controls, 32 signals');
for(let color=0;color<4;color++){
  run('go(6);pos='+color+';enter()');
  for(let page=0;page<7;page++){
    for(const load of [0,.35,.85,1]){
      const frame=run('go('+page+');load='+load+';view()');
      assert(!/undefined|NaN|Infinity/.test(frame));
      assert(frame.includes(run('accent')));
    }
  }
}
run('go(1);enter()');
for(let i=0;i<32;i++){
  const svg=run('pick='+i+';view()');
  assert(svg.includes(run('signals[pick]')));
}
console.log('PASS: 112 theme/load frames and 32 picker states');
run('go(3);target=6500');
click(100);assert.equal(run('target'),6400);
click(101);assert.equal(run('target'),6500);
assert.equal(run('shiftColor(6500)'),'#ff3548');
assert.equal(run('shiftColor(6200)'),'#ffad35');
assert.equal(run('shiftColor(5400)'),'#fae064');
assert.equal(run('mode=4;load=1;state().rpm'),8000);
run('frameTime=0;smooth("test",0)');
const step=run('frameTime=92;smooth("test",1)');
assert(step>.63&&step<.64);
context.requestAnimationFrame=()=>{};
run('go(0);mode=0;t=0;frame(100);frame(350)');
assert.equal(run('t'),.25);
run('toggle();frame(450);toggle();frame(2000)');
assert.equal(run('t'),.25);
run('touching=true;frame(2100);touching=false;frame(2600)');
assert.equal(run('t'),.25);
console.log('PASS: time, pause, touch guard, shift thresholds and damping');
run('slots.splice(0,9,0,9,6,7,3,4,5,10,11);mode=0;load=.48;theme=0;accent=colors[0];target=6500;go(0);menu()');
for(let i=0;i<7;i++){
 const svg=run('view()');
 assert(svg.includes(run('titles[pos]')));
 assert(!/undefined|NaN|Infinity/.test(svg));
 if(process.argv[2])fs.writeFileSync(process.argv[2]+'/home'+i+'.svg','<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="480">'+svg+'</svg>');
 assert.equal(run('enter();page'),i);
 assert.equal(run('back();pos'),i);
 run('turn(1)');
}
assert.equal(run('pos'),0);
click(-4);assert.equal(run('pos'),6);
click(-5);assert.equal(run('pos'),0);
for(const fn of nodes.screen.events.pointerdown)fn({clientX:200,clientY:10});
for(const fn of nodes.screen.events.pointerup)fn({clientX:50,clientY:14});
click(0);
assert.equal(run('page'),-1);
assert.equal(run('pos'),1);
let profile;
context.localStorage={setItem:(_,s)=>profile=s};
run('go(6);turn(1);enter();go(3);turn(1)');
assert.equal(JSON.parse(profile).theme,1);
assert.equal(JSON.parse(profile).target,6600);
assert.equal(run('restoreProfile({slots:Array(9).fill(1),theme:2,target:6600})'),false);
assert.equal(run('restoreProfile('+profile+')'),true);
console.log('PASS: carousel, swipe guard, return focus and profile validation');
nodes.phoneMode.onclick();
assert.equal(nodes.phone.hidden,false);
assert.equal(nodes.metric.children.length,32);
assert.equal(nodes.cells.children.length,9);
nodes.resetProfile.onclick();
nodes.presets.children[1].onclick();
assert.equal(run('target'),7400);
assert.equal(run('theme'),2);
nodes.cells.children[0].onclick();
nodes.metric.onchange({target:{value:'11'}});
assert.equal(run('slots[0]'),11);
assert.equal(run('slots[1]'),0);
assert.equal(run('new Set(slots).size'),9);
nodes.undo.onclick();
assert.equal(run('slots[0]'),0);
nodes.swatches.children[3].onclick();
assert.equal(run('page'),0);
assert.equal(run('theme'),3);
nodes.rpmInput.oninput({target:{value:'6300'}});
nodes.rpmInput.oninput({target:{value:'6000'}});
nodes.rpmInput.onchange();
assert.equal(run('page'),3);
assert.equal(nodes.rpmDown.disabled,true);
nodes.undo.onclick();
assert.equal(run('target'),7400);
const exported=run('exportData()');
for(const patch of [{target:6550},{theme:9},{slots:[1,1,1,1,1,1,1,1,1]},{version:99},{format:'other'}]){
 context.raw=JSON.stringify({...JSON.parse(exported),...patch});
 assert.equal(run('importData(raw)'),false);
 assert.equal(run('exportData()'),exported);
}
nodes.resetProfile.onclick();
context.raw=exported;
assert.equal(run('importData(raw)'),true);
assert.equal(run('exportData()'),exported);
listeners.storage({key:run('profileKey'),newValue:JSON.stringify({...JSON.parse(exported),theme:1})});
assert.equal(run('theme'),1);
assert.equal(nodes.undo.disabled,true);
context.localStorage=null;
nodes.rpmUp.onclick();
assert.match(nodes.saveState.textContent,/仅本次/);
assert.equal(run('target'),7500);
nodes.simMode.onclick();
assert.equal(run('page'),-1);
console.log('PASS: phone controls, swap, undo, JSON validation, local sync, storage denied');
