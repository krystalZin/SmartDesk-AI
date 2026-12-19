function route(description){
  const words = s => new Set((s.toLowerCase().match(/[a-z0-9]+/g)||[]).filter(w=>!ignored.includes(w)));
  const input=words(description);
  const has=s=>s.split(' ').some(w=>input.has(w));
  const security=has('phishing malware ransomware compromise hacked breach virus suspicious malicious compromised security');
  for(const w of 'update send receive sign code connection'.split(' '))input.delete(w);
  const score=s=>[...words(s)].filter(w=>input.has(w)).length;
  let best=1, doc;
  for(const item of kb){
    const n=2*score(item.keywords)+score(item.title);
    if(n>best){best=n;doc=item}
  }
  if(security)doc=kb.find(a=>a.id==='KB-105');
  const high=doc?.id==='KB-105'||has('outage urgent critical everyone');
  return {description,category:doc?.category||'Other',team:doc?.team||'Service Desk',
    priority:high?'High':['KB-102','KB-106'].includes(doc?.id)?'Low':'Medium',
    source:doc?.id,status:high||!doc?'Escalated':'Open',mode:'Browser keyword retrieval',
    recommendation:doc?doc.steps.map((step,i)=>(i+1)+'. '+step).join('\n'):'No matching article. A specialist should review this request.'};
}
async function api(path,body){
  if(path==='/api/config')return {cloud:false};
  if(path==='/api/knowledge')return kb;
  if(path==='/api/evaluation')return {total:cases.length,correct:cases.filter(([s,c])=>route(s).category===c).length};
  if(!body)return records;
  if(path==='/api/tickets'){
    const s=body.description.trim();
    if(s.length<5)throw Error('Enter at least five characters.');
    const t={...route(s),id:records.length+1,created:new Date().toISOString(),sample:0};
    records.unshift(t);
    return t;
  }
  const t=records.find(row=>row.id===Number(path.split('/')[3]));
  return Object.assign(t,body,{resolved:body.status==='Resolved'?new Date().toISOString():null});
}
