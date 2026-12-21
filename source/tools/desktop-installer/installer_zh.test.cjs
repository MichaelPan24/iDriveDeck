// Run with node --test installer_zh.test.cjs. No network or vehicle required.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const html = require('node:fs').readFileSync(__dirname+'/index.html','utf8');
function element() {
  return {children:[],style:{},value:'',dataset:{},append(...items){this.children.push(...items)},
    replaceChildren(...items){this.children=items},addEventListener(type,fn){this[type]=fn},
    showModal(){this.open=true},querySelectorAll(){return []}};
}
function app(){
  const nodes = {};
  const get = id => nodes[id] ??= element();
  const op = get('operation');
  op.options = ['fullscreen','install','uninstall','remove-fullscreen','projection'].map(value=>({value}));
  Object.defineProperty(op,'selectedOptions',{get:()=>op.options.filter(o=>o.value===op.value)});
  op.value='fullscreen';
  get('platform').value='nbt';
  let apps=['BoostDeck'];
  const context=vm.createContext({
    document:{getElementById:get,createElement:element,querySelector:()=>({value:'carplay-hud'})},
    FormData:class {getAll(){return apps} get(){return 'carplay-hud'}},
    fetch:async (url,req)=>{context.request=JSON.parse(req.body);return {ok:true,json:async()=>context.reply}}
  });
  vm.runInContext(html.split('<script>')[1].split('</script>')[0],context);
  return {get,context,op,clear(){apps=[]},submit(id){return get('installer').submit({preventDefault(){},submitter:get(id)})}};
}
test('catalog and selection warnings',()=>{
  assert.match(html,/lang="zh-CN"/);
  const {get,op,context,clear,submit}=app();
  const rows=vm.runInContext('catalog.flatMap(group=>group[1])',context);
  assert.equal(new Set(rows.map(row=>row[0])).size,19);
  for(const row of rows) assert.match(row[2],/\p{Script=Han}/u);
  assert.match(get('selection-note').textContent,/备份并移除/);
  op.value='remove-fullscreen';op.change();
  assert.match(get('selection-note').textContent,/备份目录/);
  assert.equal(get('check').disabled,true);
  clear();submit('install');
  assert.match(get('status').textContent,/至少选择/);
  assert.equal(context.request,undefined);
  get('platform').value='entry';get('platform').change();
  assert.equal(op.value,'install');
  assert.equal(get('adapter').value,'enet');
});
test('trust prompt, result details and unknown errors',async()=>{
  const {context:c,get,submit}=app();
  c.reply={State:'trust',Head:'example',Fingerprint:'SHA256:test'};
  submit('check');
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(c.request.CheckOnly,true);
  assert.deepEqual(c.request.Apps,['BoostDeck']);
  assert.equal(get('trust').open,true);
  assert.equal(get('fingerprint').textContent,'SHA256:test');
  c.reply={State:'checked',Message:'firmware-X'};
  get('trust').returnValue='trust';get('trust').close();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(c.request.Fingerprint,'SHA256:test');
  assert.equal(get('status').textContent,'检查完成\nfirmware-X');
  c.reportOutcome({Message:'The install lock already exists.\n/backup/test'});
  assert.match(get('status').textContent,/安装锁.*\n\/backup\/test/);
  assert.equal(get('status').dataset.error,true);
  for(const [State,name] of [['installed','安装完成'],['uninstalled','卸载完成']]){
    c.reportOutcome({State,Message:'/backup/test'});
    assert.equal(get('status').textContent,name+'\n/backup/test');
  }
});
