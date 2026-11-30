// Wrap long identifiers inside their cards. Lucid ignores zero-width spaces (U+200B) and text blocks
// grow to the longest word, so this inserts "\n" at the Figma break points instead.
// Prepend: const SPEC={pageId:[[label, labelWithU+200B, linkTargetPageId|null, maxWidth], ...]};
// maxWidth = figmaWidth + 4 + 0.04*figmaWidth (Lucid renders text a little wider than Figma).
// Measures each candidate line in Lucid (setText + resize to width 5 + inspect), restores x/y/w/h,
// re-applies the page link, and returns {fixed, skip, miss, over}; `over` lists texts still too big.
// Use \u200b escapes in the pasted SPEC; about 25 texts fit in one 25 s call.

const C=skills.basecanvasediting, T=skills.text;
const r=JSON.parse(JSON.stringify(await C.read({})));
const out={fixed:0,skip:0,miss:[],over:[]};
for (const pg of r.pages){ const L=SPEC[pg.id]; if(!L) continue;
  const blocks=[]; const walk=o=>{ if(Array.isArray(o)) o.forEach(walk); else if(o&&typeof o==='object'){ if(o.id&&typeof o.label==='string') blocks.push([o.id,o.label.replace(/​/g,'')]); for(const k in o) walk(o[k]); } }; walk(pg.data);
  C.navigateToPage(pg.id); const used=new Set();
  for (const [lab,z,tgt,W] of L){
    const b=blocks.find(b=>(b[1]===lab||b[1].replace(/\n/g,"")===lab)&&!used.has(b[0])); if(!b){out.miss.push(lab);continue;} used.add(b[0]); const id=b[0];
    const g=JSON.parse(JSON.stringify(await C.inspect([id])))[0].boundingBox;
    const meas=async s=>{ await C.setText({itemId:id,text:s.replace(/ /g,' ')}); await C.resizeBlock({itemId:id,width:5,height:g.h}); return JSON.parse(JSON.stringify(await C.inspect([id])))[0].boundingBox.w; };
    const segs=z.split('​'); const lines=[]; let cur='';
    let need=false; for (const w of lab.split(/\s+/)) if (await meas(w)>W) need=true;
    if(!need){ await C.setText({itemId:id,text:lab}); if(tgt) await T.setLinkOnText({itemId:id,textAreaName:'Text',substring:lab,link:'page://'+tgt,occurrences:[1]}).catch(e=>out.miss.push('link:'+lab)); out.skip++; }
    else {
      for (const s of segs){ const cand=cur+s; if(cur && !/\s$/.test(cur) && await meas(cand.split(/\s+/).pop())>W){ lines.push(cur); cur=s; } else cur=cand; }
      lines.push(cur);
      const txt=lines.join('\n');
      await C.setText({itemId:id,text:txt}); out.fixed++;
      if(tgt) await T.setLinkOnText({itemId:id,textAreaName:'Text',substring:txt,link:'page://'+tgt,occurrences:[1]}).catch(e=>out.miss.push('link:'+lab));
    }
    await C.resizeBlock({itemId:id,width:Math.min(W,g.w),height:g.h}); await C.moveBlock({itemId:id,x:g.x,y:g.y});
    const a=JSON.parse(JSON.stringify(await C.inspect([id])))[0].boundingBox; if(a.w>Math.min(W,g.w)+1||a.h>g.h+1) out.over.push([lab,Math.round(a.w),Math.round(a.h),Math.round(g.h)]);
  }
}
C.navigateToPage('p0');
return out;