{
const D=/*DULIEU*/null, A=window.AmLich||AmLich;
const MIEN={B:'miền Bắc',T:'miền Trung',N:'miền Nam'};
const LOAI=[['dong','Ngoài đồng'],['kieng','Các cụ kiêng'],['an','Bữa ăn'],['le','Lễ lạt'],['troi','Nhìn trời']];
const $=id=>document.getElementById(id);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const pad=n=>(n<10?'0':'')+n;
const tenThang=(m,l)=>'tháng '+A.THANG[m-1].toLowerCase()+(l?' nhuận':'');
const SO=['','một','hai','ba','bốn','năm','sáu','bảy','tám','chín','mười'];
const tenNgay=d=>{if(d<=10)return'Mồng '+SO[d];const c=Math.floor(d/10),v=d%10;const dv=v===5?'lăm':(v===1&&c>1?'mốt':(v===4&&c>1?'tư':SO[v]));return(c===1?'Mười':SO[c][0].toUpperCase()+SO[c].slice(1)+' mươi')+(v?' '+dv:'')};
const gach=(a,b,o)=>a===b?o+a:o+a+' đến '+b;
const homnay=()=>{const n=new Date(Date.now()+7*3600e3);return A.jdFromDate(n.getUTCDate(),n.getUTCMonth()+1,n.getUTCFullYear())};
const ngayDuong=jd=>{const d=A.jdToDate(jd);return d[0]+'/'+d[1]+'/'+d[2]};
let jd=homnay(), vung='B', theoNay=true;
try{const v=localStorage.getItem('nha-nong-mien');if(MIEN[v])vung=v}catch(e){}

function am(j){const d=A.jdToDate(j);const l=A.solarToLunar(d[0],d[1],d[2]);l.dg=d[1];l.tk=A.tietKhiIndex(j);return l}
// Các cột tháng của năm âm y, kể cả tháng nhuận
function cot(y){const n=A.leapMonthOf(y),r=[];
  for(let m=1;m<=12;m++){r.push({m,l:false});if(m===n)r.push({m,l:true})}
  r.forEach(c=>{const s=A.lunarToSolar(1,c.m,y,c.l);c.bd=A.jdFromDate(s[0],s[1],s[2])});
  const t=A.lunarToSolar(1,1,y+1,false),het=A.jdFromDate(t[0],t[1],t[2]);
  r.forEach((c,i)=>{c.kt=i+1<r.length?r[i+1].bd:het;const doi=n===c.m;c.v0=c.m+(doi&&c.l?.5:0);c.w=doi?.5:1});return r}
// Mục có rơi vào ngày này không
function trung(m,l,j){
  if(m.th)return m.th.includes(l.month);
  if(m.dg)return m.dg.includes(l.dg);
  if(m.ng)return l.month===m.ng[0]&&l.day>=m.ng[1]&&l.day<=m.ng[2]&&!l.leap;
  if(m.mot)return l.day===1;
  if(m.tk!=null)return l.tk===m.tk;
  if(m.cuoi)return l.month===12&&am(j+1).month===1;
  return false}
function khi(m){
  if(m.qn)return'quanh năm';
  if(m.th){const a=m.th,lien=a.every((x,i)=>!i||x===a[i-1]+1);return'tháng '+(a.length>1&&lien?a[0]+' đến '+a[a.length-1]:a.join(', '))+' âm'}
  if(m.dg)return'tháng '+m.dg[0]+' đến '+m.dg[m.dg.length-1]+' dương';
  if(m.ng)return gach(m.ng[1],m.ng[2],'')+' tháng '+m.ng[0]+' âm';
  if(m.mot)return'mồng một hằng tháng';if(m.tk!=null)return'tiết '+A.TIET_KHI[m.tk];if(m.cuoi)return'đêm cuối năm';return''}
// Bảng mùa vụ miền Nam thành từng việc của tháng
function viecVu(thang){
  const trongKhoang=(k)=>k&&[thang,thang+12].some(x=>x>=k[0]&&x<=k[1]);
  const gom=(ten,loc)=>{const o={};D.vu.filter(loc).forEach(v=>(o[v.cay]=o[v.cay]||[]).push(v.noi));
    return Object.keys(o).map(c=>({l:'dong',t:ten(c),c:'Ở '+o[c].join('; ')+'.',n:'aub',tr:'295–302',khi:'tháng '+thang+' âm'}))};
  const lua=c=>/^Lúa/.test(c);
  return[...gom(c=>'Gặt '+c.toLowerCase(),v=>lua(v.cay)&&trongKhoang(v.h)),...gom(c=>'Cấy '+c.toLowerCase(),v=>trongKhoang(v.c)),
    ...gom(c=>'Gieo '+c.toLowerCase(),v=>lua(v.cay)&&trongKhoang(v.g)),
    ...gop('Thu hoạch',v=>!lua(v.cay)&&trongKhoang(v.h),thang),...gop('Trồng',v=>!lua(v.cay)&&trongKhoang(v.g),thang)]}
function gop(ten,loc,thang){const o={};D.vu.filter(loc).forEach(v=>(o[v.cay]=o[v.cay]||[]).push(v.noi));const k=Object.keys(o);
  if(!k.length)return[];return[{l:'dong',t:ten+' '+k.map(x=>x.toLowerCase()).join(', '),c:k.map(x=>x+': '+o[x].join('; ')).join('. ')+'.',n:'aub',tr:'295–302',khi:'tháng '+thang+' âm'}]}

function veMuc(m){const d=el('article','m');d.append(el('h4','',m.t),el('p','',m.c));
  const p=el('p','cn'),g=D.nguon[m.n],k=m.khi||khi(m);
  p.append([m.noi,k].filter(Boolean).map((x,i)=>i?x:x[0].toUpperCase()+x.slice(1)).join(', ')+(m.noi||k?'. ':''));
  const a=el('a','',g.ngan);a.href=g.url;p.append(a,', tr. '+m.tr.replace(/–/g,' đến '));d.append(p);return d}
function veNhom(cha,ds,trong){const rong=[];LOAI.forEach(([l,ten])=>{const x=ds.filter(m=>m.l===l);if(!x.length){rong.push(ten.toLowerCase());return}
  const s=el('section','nhom');s.append(el('h3','',ten));x.forEach(m=>s.append(veMuc(m)));cha.append(s)});
  if(trong&&rong.length){const s=el('section','nhom');s.append(el('h3','','Còn trống'),el('p','trong',trong+' về: '+rong.join(', ')+'.'));cha.append(s)}}

// Hình ruộng
const NS='http://www.w3.org/2000/svg';
const sv=(t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e};
function giaiDoan(r,v){for(const x of[v,v+12]){
    const dau=r.g?r.g[0]:r.c?r.c[0]:r.h[0],h2=r.h[1]+1;if(x<dau||x>=h2)continue;
    if(r.c&&x<r.c[0])return{k:'gieo',h:.2+.12*Math.min(1,(x-dau)/1)};
    if(r.c&&x<r.c[1]+1)return{k:'cay',h:.3+.12*(x-r.c[0])/(r.c[1]+1-r.c[0])};
    if(x<r.h[0]){const f=(x-(r.c[1]+1))/(r.h[0]-r.c[1]-1||1);return{k:'lon',h:.42+.5*f,f}}
    return{k:'gat',h:.95,f:(x-r.h[0])/(h2-r.h[0])}}return null}
function veRuong(cots){
  const cho=$('ruong');cho.textContent='';const W=Math.max(300,Math.round(cho.clientWidth||900)),n=cots.length,cw=W/n,H=W<600?66:82;
  const ds=D.ruong[vung];const x0=(()=>{const i=cots.findIndex(c=>jd>=c.bd&&jd<c.kt);return i<0?null:(i+(jd-cots[i].bd+.5)/(cots[i].kt-cots[i].bd))*cw})();
  ds.forEach((r,ri)=>{cho.append(el('p','ten',r.ten));
    const g=sv('svg',{viewBox:'0 0 '+W+' '+(H+24),role:'img','aria-label':moTa(r)});
    const day=H-12;
    const vtai=px=>{const i=Math.min(n-1,Math.floor(px/cw)),c=cots[i],f=px/cw-i;return{v:c.v0+f*c.w,j:c.bd+f*(c.kt-c.bd)}};
    if(r.nuoc||r.nuocDg){
      const cao=px=>{const q=vtai(px);let t;if(r.nuoc)t=(q.v-r.nuoc[0])/(r.nuoc[1]-r.nuoc[0]);else{const d=A.jdToDate(Math.floor(q.j)),y=d[2];const a=A.jdFromDate(1,r.nuocDg[0],y),b=A.jdFromDate(31,12,y);t=(q.j-a)/(b-a)}
        return t<0||t>1?0:Math.min(1,6*t,6*(1-t))*(day-22)};
      let p='M0 '+day;for(let x=0;x<=W;x+=3){const c=x<W?cao(Math.min(x,W-.01)):cao(W-.01);p+=' L'+x+' '+(day-(c?c+2*Math.sin(x/9):0)).toFixed(1)}
      g.append(sv('path',{d:p+' L'+W+' '+day+' Z',fill:'var(--nuoc)'}),sv('rect',{x:0,y:day,width:W,height:12,fill:'var(--dat)'}));
    }else{
      g.append(sv('rect',{x:0,y:day,width:W,height:12,fill:'var(--dat)'}));
      const b=W<600?5.4:8;let non='',xanh='',chin='',ra='';
      for(let i=0;(i+.5)*b<W;i++){const x=(i+.5)*b,s=giaiDoan(r,vtai(x).v);
        if(!s){if(r.thieu){ra+='M'+(x-3).toFixed(1)+' '+day+' l8 -14 '}else if(i%2)ra+='M'+x.toFixed(1)+' '+day+' v-4 ';continue}
        const h=s.h*(day-6)*(1+.06*Math.sin(i*2.3)),n1=(i%3-1)*b*.25;
        if(s.k==='gat'){ // đã gặt tới đâu thì còn gốc rạ tới đó
          if(s.f>.8){chin+='M'+x.toFixed(1)+' '+day+' v-7 ';continue}
          chin+='M'+x.toFixed(1)+' '+day+' q0 '+(-h*.7).toFixed(1)+' '+(b*.3).toFixed(1)+' '+(-h).toFixed(1)+' q'+(b*.5).toFixed(1)+' -3 '+(b*.75).toFixed(1)+' 6 '}
        else{const d='M'+x.toFixed(1)+' '+day+' q0 '+(-h*.6).toFixed(1)+' '+n1.toFixed(1)+' '+(-h).toFixed(1)+' M'+x.toFixed(1)+' '+day+' q0 '+(-h*.4).toFixed(1)+' '+(-b*.45).toFixed(1)+' '+(-h*.72).toFixed(1)+' M'+x.toFixed(1)+' '+day+' q0 '+(-h*.4).toFixed(1)+' '+(b*.45).toFixed(1)+' '+(-h*.72).toFixed(1)+' ';
          if(s.k==='lon'&&s.f>.25)xanh+=d;else non+=d}}
      const v=(d,m,w)=>d&&g.append(sv('path',{d,fill:'none',stroke:m,'stroke-width':w,'stroke-linecap':'round','stroke-linejoin':'round'}));
      v(ra,r.thieu?'var(--vach)':'var(--dat)',1.6);v(non,'var(--non)',1.8);v(xanh,'var(--xanh)',1.9);v(chin,'var(--chin)',2.2);
      // tên việc dưới chân ruộng
      const nhan=(k,ten)=>{if(!k)return;const o=cots.map((c,i)=>[c,i]).filter(([c])=>[c.m,c.m+12].some(q=>q>=k[0]&&q<=k[1]));if(!o.length)return;
        const day2=[[o[0][1]]];for(let i=1;i<o.length;i++){const z=day2[day2.length-1];if(o[i][1]===z[z.length-1]+1)z.push(o[i][1]);else day2.push([o[i][1]])}
        day2.forEach(z=>{const t=sv('text',{x:((z[0]+z[z.length-1]+1)/2*cw).toFixed(1),y:H+17,'text-anchor':'middle','font-size':14,fill:'var(--chu)'});t.textContent=ten;g.append(t)})};
      nhan(r.g,'gieo');nhan(r.c,'cấy');nhan(r.h,'gặt')}
    if(x0!=null)g.append(sv('line',{x1:x0,x2:x0,y1:0,y2:H,stroke:'var(--do)','stroke-width':2.5}));
    cho.append(g)});
}
function moTa(r){const t=(k,x)=>k?x+' tháng '+gach((k[0]-1)%12+1,(k[1]-1)%12+1,'')+'. ':'';
  if(r.nuoc)return r.ten+', từ cuối tháng 6 đến tháng 12 âm';if(r.nuocDg)return r.ten+', tháng 9 đến 12 dương lịch';
  return r.ten+'. '+t(r.g,'Gieo')+t(r.c,'Cấy')+t(r.h,'Gặt')}

function ve(){
  const l=am(jd),cots=cot(l.year),ten=tenThang(l.month,l.leap);
  $('am').textContent=tenNgay(l.day)+' '+ten;
  let a=jd,b=jd;while(am(a-1).tk===l.tk)a--;while(am(b+1).tk===l.tk)b++;
  $('duong').textContent=(theoNay?'Hôm nay là ':'')+A.THU[A.weekday(jd)].replace(/^./,c=>theoNay?c.toLowerCase():c)+', '+ngayDuong(jd)+' dương lịch, năm '+A.canChiYear(l.year)+'. Tiết '+A.TIET_KHI[l.tk]+', từ '+ngayDuong(a).replace(/\/\d+$/,'')+' đến '+ngayDuong(b).replace(/\/\d+$/,'')+'.';
  const d=A.jdToDate(jd);$('chon').value=d[2]+'-'+pad(d[1])+'-'+pad(d[0]);
  document.querySelectorAll('.vung button').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.v===vung)));
  $('tieuruong').textContent='Đồng ruộng '+MIEN[vung]+' trong năm '+A.canChiYear(l.year);
  const t=$('thang');t.textContent='';t.style.gridTemplateColumns='repeat('+cots.length+',minmax(0,1fr))';
  cots.forEach(c=>{const x=el('button','',c.m+(c.l?'n':''));x.type='button';x.setAttribute('aria-label','Sang '+tenThang(c.m,c.l)+' âm lịch');x.setAttribute('aria-pressed',String(jd>=c.bd&&jd<c.kt));
    x.onclick=()=>{jd=Math.min(c.bd+l.day-1,c.kt-1);theoNay=jd===homnay();ve();const y=[...$('thang').children][cots.indexOf(c)];if(y)y.focus()};t.append(x)});
  veRuong(cots);
  const cg=$('chugiai');cg.textContent='';const co=(m,x)=>{const li=el('li'),i=el('i');i.style.background=m;li.append(i,x);cg.append(li)};
  co('var(--do)',theoNay?'hôm nay':'ngày đang xem');if(vung!=='T'){co('var(--non)','mạ non, mới cấy');co('var(--xanh)','lúa đang lớn')}co('var(--chin)','lúa chín, gặt');if(vung!=='N')co('var(--nuoc)',vung==='B'?'nước ngập':'mùa mưa');
  $('churuong').textContent=D.chuRuong[vung]+(cots.length>12?' Cột có chữ n là tháng nhuận.':'');
  const cua=D.muc.filter(m=>m.v===vung),ds=cua.filter(m=>m.qn||trung(m,l,jd));if(vung==='N')ds.unshift(...viecVu(l.month));
  ds.sort((x,y)=>(x.ng||x.cuoi?0:1)-(y.ng||y.cuoi?0:1));
  $('tieuviec').textContent=(theoNay?'Hôm nay':'Ngày này')+' ở '+MIEN[vung];
  const v=$('viec');v.textContent='';veNhom(v,ds,'Mình chưa đọc được sách nào ghi cho '+MIEN[vung]+' vào ngày này');
  const co2=[];for(const c of cots)if(jd>=c.bd&&jd<c.kt)for(let j=c.bd;j<c.kt;j++){const q=am(j);cua.forEach(m=>{if(j!==jd&&(m.ng||m.cuoi||m.mot||m.tk!=null)&&!ds.includes(m)&&!co2.includes(m)&&trung(m,q,j))co2.push(m)})}
  if(co2.length){const s=el('section','nhom');s.append(el('h3','','Ngày khác trong '+ten));co2.forEach(m=>s.append(veMuc(m)));v.append(s)}
  const cd=$('cadao');cd.textContent='';D.cadao[l.month].forEach((x,i)=>{if(i)cd.append(el('br'));cd.append(x)});
  $('thangmot').textContent=l.month===11?' “Tháng một” ở đây là tháng mười một.':'';
  $('tieuko').textContent='Không rõ tháng, '+MIEN[vung];const k=$('ko');k.textContent='';veNhom(k,cua.filter(m=>m.kt));
  phu(cots)}
function phu(cots){const g=$('phu');g.textContent='';const b=el('div','phu12');
  Object.keys(MIEN).forEach(v=>{b.append(el('b','',MIEN[v][0].toUpperCase()+MIEN[v].slice(1)));
    for(let m=1;m<=12;m++){const s=new Set();cots.filter(c=>c.m===m).forEach(c=>{for(let j=c.bd;j<c.kt;j++){const q=am(j);D.muc.forEach(x=>{if(x.v===v&&!x.mot&&trung(x,q,j))s.add(x)})}});
      const so=s.size+(v==='N'?viecVu(m).length:0);const o=el('span',so?'o':'k0',so||'0');o.setAttribute('aria-label',MIEN[v]+', tháng '+m+': '+so+' mục');o.title='Tháng '+m;b.append(o)}});
  g.append(b)}
// phần tĩnh
D.vu.forEach(v=>{const r=el('tr'),k=x=>x?gach((x[0]-1)%12+1,(x[1]-1)%12+1,'')+(x[0]>12?' năm sau':''):'';
  [[v.cay+', '+v.noi,''],[k(v.g),'Gieo '],[k(v.c),v.c?'Cấy ':''],[k(v.h),'Thu ']].forEach(([x,n])=>{const c=el('td','',x);c.dataset.n=n;r.append(c)});$('vu').append(r)});
Object.keys(D.nguon).forEach(k=>{const g=D.nguon[k],li=el('li'),a=el('a','',g.ten);a.href=g.url;li.append(a,(g.nam?', '+g.nam:'')+'. Nói về '+g.vung.replace(/^không ghi vùng$/,'nhà nông nói chung')+'.',el('p','',g.ghi));$('sach').append(li)});
document.querySelectorAll('.vung button').forEach(b=>b.onclick=()=>{vung=b.dataset.v;try{localStorage.setItem('nha-nong-mien',vung)}catch(e){}ve()});
const di=n=>{jd+=n;theoNay=jd===homnay();ve()};
$('lui').onclick=()=>di(-1);$('toi').onclick=()=>di(1);$('nay').onclick=()=>{jd=homnay();theoNay=true;ve()};
$('chon').onchange=e=>{const p=e.target.value.split('-').map(Number);if(p.length===3&&p[0]>=1900&&p[0]<=2100){jd=A.jdFromDate(p[2],p[1],p[0]);theoNay=jd===homnay();ve()}};
let rong=0;addEventListener('resize',()=>{const w=$('ruong').clientWidth;if(w!==rong){rong=w;veRuong(cot(am(jd).year))}});
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&theoNay&&jd!==homnay()){jd=homnay();ve()}});
ve();
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>veRuong(cot(am(jd).year)));
}
