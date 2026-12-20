// หา a/b (b ≤ 300) ที่วิธีทศนิยม (Math.round(a/b*1000)/10) ต่างจากจำนวนเต็มปัดครึ่งขึ้น
const intHalfUp=(a,b)=>Math.floor((2000*a+b)/(2*b)); // tenths
let diff=[];for(let b=1;b<=300;b++)for(let a=0;a<=b;a++){const f=Math.round(a/b*100*10);if(f!==intHalfUp(a,b))diff.push(`${a}/${b} int=${intHalfUp(a,b)} float=${f}`);}
console.log('float≠int (b≤300):',diff.slice(0,8),diff.length);
// ratio ที่ปัดแล้วได้ 60.0 แต่ค่าจริง < 60
let near=[];for(let b=1;b<=2000&&near.length<5;b++)for(let a=0;a<=b;a++){if(100*a<60*b && intHalfUp(a,b)===600)near.push(`${a}/${b}=${(100*a/b).toFixed(4)}`);}
console.log('จริง<60 แต่ปัดได้ 60.0:',near);
