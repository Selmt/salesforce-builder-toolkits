// Recreate Figma hyperlinks as Lucid page links.
// Prepend: const SPEC={lucidPageId:[[substring, targetLucidPageId], ...]};
// Build SPEC from use_figma getStyledTextSegments(['hyperlink']) (NODE links give the target frame id)
// and the frame -> Lucid page id map. Matches the first unused block whose label contains the
// substring (exact label preferred, link bars skipped); for substrings >= 40 chars links the first line.
const C=skills.basecanvasediting, T=skills.text;
const r=JSON.parse(JSON.stringify(await C.read({})));
const out={ok:0,miss:[],err:[]};
for (const pg of r.pages){ const L=SPEC[pg.id]; if(!L) continue;
  const blocks=[]; const walk=o=>{ if(Array.isArray(o)) o.forEach(walk); else if(o&&typeof o==='object'){ if(o.id&&typeof o.label==='string') blocks.push([o.id,o.label.replace(/​/g,'')]); for(const k in o) walk(o[k]); } }; walk(pg.data);
  C.navigateToPage(pg.id); const used=new Set();
  for (const [s,t] of L){
    const c=blocks.filter(b=>b[1].includes(s)&&!b[1].startsWith('◀ Contents')&&!used.has(b[0]+'|'+s));
    const b=c.find(b=>b[1].trim()===s)||c[0];
    if(!b){out.miss.push(pg.id+':'+s);continue;}
    used.add(b[0]+'|'+s);
    const sub=(s.length>=40&&b[1].startsWith(s))?b[1].split('\n')[0]:s;
    try{ await T.setLinkOnText({itemId:b[0],textAreaName:'Text',substring:sub,link:'page://'+t,occurrences:[1]}); out.ok++; }catch(e){ out.err.push(s+':'+e.message.slice(0,80)); }
  }
}
C.navigateToPage('p0');
return out;