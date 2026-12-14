/* Reference formulas are for evaluation only. Never pass them to a ranker. */
window.elementTables = function(rows, models, esc, onChange) {
  const box=document.createElement('details');
  box.id='elementen';
  box.style.cssText='padding:12px 16px;margin:12px 0;border:1px solid #9dbdbb;border-radius:10px;background:#f6faf9;color:#203e44';
  box.innerHTML='<summary style="cursor:pointer;font-weight:700">Elementanalyse · rangverschuivingen en MRR@25</summary><p>Elk molecuul telt één keer per aanwezig element. De groepen overlappen. Alleen open referentieformules met een score voor beide modellen tellen mee. Deze analyse is achteraf gemaakt en stuurt de voorspelling niet.</p><div class="bar"><label>Element <select id="elPick"></select></label><label>Casussen onder de tabellen <select id="elMove"><option value="">Alle</option><option value="lost">Rang 1 verloren</option><option value="won">Rang 1 gewonnen</option><option value="second">Nu rang 2</option><option value="miss">Nu buiten top 25</option></select></label><button type="button" class="btn" id="elCSV">CSV · alle elementen × modellen</button></div><div id="elData"></div>';
  document.getElementById('tabs').closest('nav').before(box);
  const names={H:'waterstof',C:'koolstof',N:'stikstof',O:'zuurstof',F:'fluor',S:'zwavel',Cl:'chloor',Br:'broom',I:'jodium'};
  const elements=new Set(), formulas=new Map();
  for(const r of rows){
    if(r.lvl===4||!r.f||!('V39cp' in r.rk))continue;
    const tokens=[...r.f.matchAll(/([A-Z][a-z]?)([0-9]*)/g)];
    if(tokens.map(t=>t[0]).join('')!==r.f)continue;
    const counts=new Map();
    for(const [,e,n] of tokens){counts.set(e,(counts.get(e)||0)+Number(n||1));elements.add(e)}
    formulas.set(r,counts);
  }
  const pick=box.querySelector('select'),all=['',...[...elements].sort()];
  const label=e=>e?e+(names[e]?' · '+names[e]:''):'Alle elementen';
  for(const e of all)pick.add(new Option(label(e),e));
  const init=new URLSearchParams(location.hash.slice(1)).get('element');
  box.open=init!==null;
  if(elements.has(init))pick.value=init;
  const move=box.querySelector('#elMove');
  move.value=new URLSearchParams(location.hash.slice(1)).get('beweging')||'';
  if(move.selectedIndex<0)move.selectedIndex=0;
  pick.onchange=move.onchange=()=>{box.open=true;onChange(pick.value,move.value)};
  const includes=r=>!pick.value||formulas.get(r)?.has(pick.value);
  const headers=['Groep','N','MRR cp','MRR nieuw','Δ MRR','Rang 1','Rang 2','3–5','6–25','Buiten 25','Naar 1','Van 1','Netto 1'];
  const rank=x=>x==null||x>25?26:x,rr=x=>x===26?0:1/x;
  function stats(list,k){
    let a=0,b=0,w=0,l=0,n=0;
    const bins=[0,0,0,0,0];
    for(const r of list){
      if(!(k in r.rk)||r.rk[k]===undefined)continue;
      const x=rank(r.rk.V39cp),y=rank(r.rk[k]);
      n++;a+=rr(x);b+=rr(y);w+=x!==1&&y===1;l+=x===1&&y!==1;
      bins[y===1?0:y===2?1:y<=5?2:y<=25?3:4]++;
    }
    const fmt=x=>n?(x/n).toFixed(6).replace('.',','):'–';
    return [n,fmt(a),fmt(b),fmt(b-a),...bins,w,l,w-l];
  }
  function table(title,items){
    return '<div style="overflow:auto"><table style="white-space:nowrap"><thead><tr>'+[title,...headers.slice(1)].map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+items.map(([name,v])=>'<tr><th>'+esc(name)+(v[0]<20?' †':'')+'</th>'+v.map(x=>'<td class="num">'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
  }
  const target=box.querySelector('#elData');
  let draw=()=>{};
  box.ontoggle=()=>{if(box.open)draw()};
  function update(base,k){
    const visible=base.filter(r=>formulas.has(r));
    const groups=all.map(e=>[e,e?visible.filter(r=>formulas.get(r).has(e)):visible]);
    draw=()=>{
      const sel=visible.filter(includes);
      const counts=[...new Set(sel.map(r=>formulas.get(r).get(pick.value)))].sort((a,b)=>a-b);
      target.innerHTML='<p><b>'+esc(models.get(k)||k)+'</b> tegenover V39cp · alle rangklassen samen, met de overige filters. † Minder dan 20 cases, alleen beschrijvend.</p>'+
        table('Element',groups.map(([e,list])=>[label(e),stats(list,k)]))+
        '<h4>'+esc(label(pick.value))+' · per model</h4>'+table('Model',[...models].map(([key,title])=>[title,stats(sel,key)]))+
        (pick.value?'<h4>Per aantal atomen · '+esc(pick.value)+'</h4>'+table('Atomen',counts.map(n=>[n,stats(sel.filter(r=>formulas.get(r).get(pick.value)===n),k)])):'');
    };
    if(box.open)draw();
    box.querySelector('#elCSV').onclick=()=>{
      const data=[['Element','Model',...headers.slice(1)]];
      for(const [e,list] of groups)for(const [key,title] of models)data.push([e||'Alle',title,...stats(list,key)]);
      const csv=data.map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(';')).join('\r\n');
      const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download='CASMI26-elementen.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
    };
    box.querySelector('summary').textContent='Elementanalyse · '+label(pick.value)+' · rangverschuivingen en MRR@25';
    if(!move.value)return pick.value?base.filter(includes):base;
    const cases=visible.filter(r=>{
      if(!includes(r)||r.rk[k]===undefined)return false;
      const x=rank(r.rk.V39cp),y=rank(r.rk[k]);
      return {lost:x===1&&y!==1,won:x!==1&&y===1,second:y===2,miss:y===26}[move.value];
    });
    box.querySelector('summary').textContent+=' · '+move.selectedOptions[0].textContent+' ('+cases.length+')';
    return cases;
  }
  return update;
};
