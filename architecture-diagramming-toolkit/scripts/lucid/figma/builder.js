const KM={r:'rectangle',t:'text',c:'circle'};
const D={title:Z.t,pid:Z.p,B:Z.B.map(r=>{const b={k:KM[r[0]],g:r.slice(1,5)};if(r[5])b.f=r[5];if(r[6]>=0)b.s=Z.K[r[6]];if(r[7]!=null)b.x={t:r[7],b:Z.S[r[8]],sp:r[9]||[]};return b;}),
L:Z.L.map(l=>({st:Z.K2[l[0]],sh:'diagonal',a:[l[1],l[2]],z:[l[3],l[4]]}))};
const C=skills.basecanvasediting, T=skills.text;
const ES=(s)=>{try{C.editBlockStyle(s);}catch(e){}};
const pageId = D.pid || await skills.pages.addPage({title: D.title});
C.navigateToPage(pageId);
const ids=[], groups={}, aligns=[], spans=[];
const sty = (b)=>{const r=[]; if(b.fs) r.push({style:'fontSize',value:String(b.fs)});
  if(b.c) r.push({style:'textColor',value:b.c}); if(b.b) r.push({style:'bold',value:'true'});
  if(b.i) r.push({style:'italic',value:'true'}); if(b.u) r.push({style:'underline',value:'true'}); return r;};
const want = (id, x, isLine)=>{ if(!x) return; const k=JSON.stringify(sty(x.b)); (groups[k]=groups[k]||[]).push(id);
  if(!isLine && x.b.al && x.b.al!=='center') aligns.push([id,x.b.al]); for(const sp of x.sp) spans.push([id,sp]); };
const CLS={rectangle:'DefaultSquareBlock',text:'DefaultTextBlockNew',circle:'ShapeCircleBlock'};
for (const b of D.B) {
  const [x,y,w,h]=b.g, lab=b.x?b.x.t:'';
  const r=await C.createBlock({className:CLS[b.k]||'DefaultSquareBlock',x,y,width:w,height:h,label:lab}); const id=r.id;
  const es={itemId:id};
  if (b.f) es.fillColor=b.f;
  if (b.s) { es.lineColor=b.s[0]; es.lineWidth=b.s[1]; es.strokeStyle=b.s[2]; }
  else if (b.k==='text') { es.fillColor='#FFFFFF00'; es.lineColor='#FFFFFF00'; es.lineWidth=0; }
  if (Object.keys(es).length>1) ES(es);
  want(id,b.x,false); ids.push(id);
}
const lids=[];
for (const l of D.L) {
  const [col,w,ds,s1,s2]=l.st;
  const r=C.createLine({from:{kind:'position',x:l.a[0],y:l.a[1],style:s1},to:{kind:'position',x:l.z[0],y:l.z[1],style:s2},shape:l.sh,
    style:{lineColor:col,lineWidth:w,strokeStyle:ds,endpoint1:s1,endpoint2:s2}});
  lids.push(r.lineId);
}
const errs=[];
for (const k in groups) { const st=JSON.parse(k); if(st.length) await T.setItemsTextStyle({itemIds:groups[k],styles:st}).catch(e=>errs.push('g:'+e.message)); }
for (const [id,al] of aligns) await T.setTextAlignment({itemId:id,textAlign:al}).catch(e=>errs.push('a:'+e.message));
for (const [id,sp] of spans) await T.setPartialTextStyle({itemId:id,textAreaName:'Text',substring:sp[0],occurrences:[sp[1]],styles:sty(sp[2])}).catch(e=>errs.push('p:'+e.message));
const want_g={}; D.B.forEach((b,i)=>{ want_g[ids[i]]=b.g; });
const now=JSON.parse(JSON.stringify(await C.inspect(Object.keys(want_g))));
let regrown=0;
for (const it of now) { const g=want_g[it.id], bb=it.boundingBox; if(!g||!bb) continue;
  if (Math.abs(bb.h-g[3])>0.5||Math.abs(bb.w-g[2])>0.5||Math.abs(bb.y-g[1])>0.5) {
    await C.resizeBlock({itemId:it.id,width:g[2],height:g[3]}); await C.moveBlock({itemId:it.id,x:g[0],y:g[1]}); regrown++; } }
return {pageId, blocks:ids.length, lines:lids.length, errs:errs.slice(0,8), nerr:errs.length, regrown};
