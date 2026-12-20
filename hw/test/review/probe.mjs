const B = 'http://127.0.0.1:3471';
const JPG = Buffer.from('/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=','base64');
async function login(u){const r=await fetch(B+'/api/auth/login',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({username:u,password:'Hw-test-pass'}),redirect:'manual'});return {u,c:(r.headers.get('set-cookie')||'').split(';')[0],sc:r.headers.get('set-cookie')};}
const s1=await login('staff1'),s2=await login('staff2'),rv=await login('reviewer1');
console.log('set-cookie:',s1.sc);
const tag='d3p'+Date.now()%100000;
const names=[`a9_f7_s5_poison_${tag}.jpg`,`a10_f5_s0_${tag}.jpg`,`a0_f12_s12_${tag}.jpg`,`a4_f3_s1_${tag}.jpg`,`a46_f0_s0_${tag}.jpg`];
const fd=new FormData();for(const n of names)fd.append('files',new Blob([JPG],{type:'image/jpeg'}),n);
let r=await fetch(B+'/api/submit',{method:'POST',headers:{cookie:s1.c},body:fd});console.log('submit',r.status);
let items;for(let i=0;i<60;i++){await new Promise(x=>setTimeout(x,500));const j=await (await fetch(B+'/api/items',{headers:{cookie:rv.c}})).json();items=(j.items||j).filter(x=>x.item_name.includes(tag));if(items.length===5&&items.every(x=>!['QUEUED','PROCESSING'].includes(x.status)))break;}
for(const x of items)console.log(x.id,x.item_name,x.status,x.attempts);
const err=items.find(x=>x.status==='ERROR'),ok=items.find(x=>x.status!=='ERROR');
for(const [m,p] of [['GET',`/api/items/${ok.id}`],['GET',`/api/items/${ok.id}/image`],['POST',`/api/items/${err.id}/resubmit`]]){const q=await fetch(B+p,{method:m,headers:{cookie:s2.c}});console.log('staff2',m,p,q.status);}
r=await fetch(B+`/api/items/${err.id}/override`,{method:'POST',headers:{cookie:rv.c,'content-type':'application/json'},body:JSON.stringify({status:'OK',reason:'ทดสอบแก้รายการ ERROR'})});console.log('reviewer override ERROR item',r.status,(await r.text()).slice(0,120));
const emo='ขวดถูกบั😀'; console.log('emoji reason codepoints',[...emo].length,'utf16',emo.length);
r=await fetch(B+`/api/items/${ok.id}/override`,{method:'POST',headers:{cookie:rv.c,'content-type':'application/json'},body:JSON.stringify({status:'OK',reason:emo})});console.log('override 9cp+emoji',r.status,(await r.text()).slice(0,100));
