const h2=v=>Math.round(v*255).toString(16).padStart(2,'0');
const hex = p => { if(!p||p===figma.mixed||!p.length) return 0; const f=p.find(x=>x.visible!==false&&x.type==='SOLID'); if(!f) return 0; const c=f.color; return h2(c.r)+h2(c.g)+h2(c.b)+(f.opacity!==undefined&&f.opacity<1?h2(f.opacity):''); };
const res={};
for (const fid of IDS){
  const root=await figma.getNodeByIdAsync(fid); if(!root){res[fid]=null;continue;}
  const ox=root.absoluteTransform[0][2], oy=root.absoluteTransform[1][2];
  const out=[];
  const walk=(n)=>{
    if(n.visible===false) return;
    const t=n.absoluteTransform; const x=Math.round(t[0][2]-ox), y=Math.round(t[1][2]-oy), w=Math.round(n.width), h=Math.round(n.height);
    const e=[n.type.slice(0,2),x,y,w,h]; const o={};
    if(n.reactions&&n.reactions.length){ const d=n.reactions.map(r=>(r.actions||[r.action]).filter(Boolean).map(a=>a.destinationId||a.url).filter(Boolean)).flat(); if(d.length) o.ln=d[0]; }
    if('fills' in n && n.type!=='TEXT'){ const f=hex(n.fills); if(f) o.f=f; }
    if('strokes' in n){ const s=hex(n.strokes); if(s){ o.s=s; o.sw=n.strokeWeight===figma.mixed?1:n.strokeWeight; if(n.dashPattern&&n.dashPattern.length) o.d=1; } }
    if('cornerRadius' in n && typeof n.cornerRadius==='number' && n.cornerRadius) o.r=n.cornerRadius;
    if(n.type==='TEXT'){ o.c=n.characters; o.fs=typeof n.fontSize==='number'?n.fontSize:0; o.b=n.fontName!==figma.mixed&&/Bold/.test(n.fontName.style)?1:0; o.i=n.fontName!==figma.mixed&&/Italic/.test(n.fontName.style)?1:0; o.col=hex(n.fills); if(n.textAlignHorizontal!=='LEFT') o.al=n.textAlignHorizontal[0]; if(n.textAlignVertical!=='TOP') o.va=n.textAlignVertical[0];
      if(n.textDecoration===figma.mixed||n.textDecoration==='UNDERLINE'||n.fontSize===figma.mixed||n.fontName===figma.mixed||n.fills===figma.mixed){ o.seg=n.getStyledTextSegments(['fontSize','fontName','textDecoration','fills']).map(s=>[s.characters,s.fontSize,/Bold/.test(s.fontName.style)?1:0,s.textDecoration==='UNDERLINE'?1:0,hex(s.fills)]); }
      if(n.rotation) o.rot=Math.round(n.rotation); }
    if(n.type==='INSTANCE'){ o.nm=n.name.replace('Standard Icons / ',''); const bg=n.findOne(c=>'fills' in c && hex(c.fills)); o.f=bg?hex(bg.fills):0; e.push(o); out.push(e); return; }
    if(n.type==='VECTOR'||n.type==='LINE'){ if(n.vectorNetwork) o.v=n.vectorNetwork.vertices.map(v=>[Math.round(v.x+x),Math.round(v.y+y)]); if(n.type==='LINE') o.rot=Math.round(n.rotation); }
    if(Object.keys(o).length) e.push(o);
    if((n.type!=='FRAME' && n.type!=='GROUP') || o.f || o.s || o.ln) out.push(e);
    if('children' in n) n.children.forEach(walk);
  };
  root.children.forEach(walk);
  res[fid]={name:root.name,w:root.width,h:root.height,f:hex(root.fills),n:out};
}
return res;
