// node thu/lich.test.js : ngày âm và tiết khí so với các ngày đã biết
const A=require('../ma/amlich.js'),assert=require('assert');let n=0;const eq=(a,b,t)=>{assert.deepStrictEqual(a,b,t);n++};
const TET={1985:[21,1],2007:[17,2],2020:[25,1],2021:[12,2],2022:[1,2],2023:[22,1],2024:[10,2],2025:[29,1],2026:[17,2],2027:[6,2],2028:[26,1],2030:[2,2]};
for(const y in TET)eq(A.lunarToSolar(1,1,+y,false),[...TET[y],+y],'Tết '+y);
eq(A.lunarToSolar(1,2,2023,true),[22,3,2023]);eq(A.lunarToSolar(1,6,2025,true),[25,7,2025]);eq(A.leapMonthOf(2026),0);
const l=A.solarToLunar(28,12,2026);eq([l.day,l.month,l.year,!!l.leap],[20,11,2026,false]);
const TK=[['Lập xuân',4,2,2024],['Thanh minh',4,4,2024],['Hạ chí',21,6,2024],['Đông chí',21,12,2024],['Lập xuân',3,2,2025],['Thu phân',23,9,2023],['Đông chí',22,12,2023],['Đông chí',22,12,2026],['Thanh minh',5,4,2026],['Lập xuân',4,2,2027]];
for(const[t,d,m,y]of TK){const j=A.jdFromDate(d,m,y);eq([A.TIET_KHI[A.tietKhiIndex(j)],A.tietKhiStarts(j)],[t,true],t+' '+y)}
for(let j=A.jdFromDate(1,1,2000);j<=A.jdFromDate(31,12,2040);j++){const d=A.jdToDate(j),q=A.solarToLunar(...d);assert.deepStrictEqual(A.lunarToSolar(q.day,q.month,q.year,q.leap),d)}
console.log(n+' phép so đúng, đổi qua lại 2000 đến 2040 đúng');
