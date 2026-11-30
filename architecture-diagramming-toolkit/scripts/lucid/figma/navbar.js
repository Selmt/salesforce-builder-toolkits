// Add "◀ Contents · ◀ Previous · Next ▶" above the header of every diagram page.
// Page p0 is the Contents page. Optional: prepend `const START=0, END=25;` to do a slice per call (25 s limit).
// Run after the pages are in their final order (skills.pages.setPageOrder takes a plain array of every page id).
const P=skills.pages, C=skills.basecanvasediting, T=skills.text;
const pages=JSON.parse(JSON.stringify(P.getPagesDetailed())).filter(p=>p.id!=='p0');
const FROM=typeof START==='number'?START:0, TO=typeof END==='number'?END:pages.length;
const out=[];
for (let i=FROM;i<Math.min(TO,pages.length);i++) {
  const p=pages[i], prev=pages[i-1], next=pages[i+1];
  C.navigateToPage(p.id);
  const parts=['◀ Contents']; if(prev) parts.push('◀ '+prev.title); if(next) parts.push(next.title+' ▶');
  const text=parts.join('     ·     ');
  const r=await C.createBlock({className:'DefaultTextBlockNew',x:20,y:-26,width:1400,height:24,label:text});
  try{ C.editBlockStyle({itemId:r.id,fillColor:'#FFFFFF00',lineColor:'#FFFFFF00',lineWidth:0}); }catch(e){}  // throws when nothing changes
  await T.setItemTextStyle({itemId:r.id,styles:[{style:'fontSize',value:'5.85'},{style:'textColor',value:'#022AC0'}]});
  await T.setTextAlignment({itemId:r.id,textAlign:'left'});
  await T.setLinkOnText({itemId:r.id,textAreaName:'Text',substring:'◀ Contents',link:'page://p0'});
  if(prev) await T.setLinkOnText({itemId:r.id,textAreaName:'Text',substring:'◀ '+prev.title,link:'page://'+prev.id});
  if(next) await T.setLinkOnText({itemId:r.id,textAreaName:'Text',substring:next.title+' ▶',link:'page://'+next.id});
  out.push(p.title);
}
C.navigateToPage('p0');
return out;
