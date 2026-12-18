const $=id=>document.getElementById(id);
const escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let tickets=[], articles=[], current=null;
const tag=s=>'<span class="tag '+escape(s.replaceAll(' ','-'))+'">'+escape(s)+'</span>';
const ticketLabel=t=>'SD-'+String(t.id).padStart(4,'0');
const date=s=>new Date(s).toLocaleDateString();
async function api(path,body){const r=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});const d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d}
function notice(message,error=false){$('notice').className=message?'notice'+(error?' error':''):'';$('notice').textContent=message}
function page(name){document.querySelectorAll('.page').forEach(p=>p.classList.toggle('hidden',p.id!==name));document.querySelectorAll('.nav').forEach(b=>b.classList.toggle('active',b.dataset.page===name));$('title').textContent=({employee:'Employee portal',queue:'Support queue',analytics:'Analytics',knowledge:'Knowledge base'})[name];notice('');render()}
document.querySelectorAll('.nav').forEach(b=>b.addEventListener('click',()=>page(b.dataset.page)));
document.querySelectorAll('[data-example]').forEach(b=>b.addEventListener('click',()=>{$('description').value=b.dataset.example;$('description').focus()}));
function dataset(items,value){return items.filter(t=>value==='all'||(value==='sample'?t.sample:!t.sample))}
function guidance(t){const a=articles.find(x=>x.id===t.source);return '<div class="tags">'+tag(t.category)+tag(t.priority)+tag(t.status)+'</div><p><strong>'+escape(ticketLabel(t))+'</strong> · '+escape(t.team)+'</p><div class="recommendation-body">'+escape(t.recommendation)+'</div><p class="data-note">Source: '+escape(a?a.id+' — '+a.title:'No matching article')+'<br>Mode: '+escape(t.mode)+'</p>'}
function renderResult(t){$('recommendation').className='';$('recommendation').innerHTML=guidance(t)+(t.status==='Open'&&t.source&&t.priority!=='High'?'<div class="detail-actions"><button class="primary" id="resolved">This resolved my issue</button><button class="secondary" id="escalate">Request a specialist</button></div>':'');if($('resolved'))$('resolved').onclick=()=>change(t.id,'Resolved','Self-service',true);if($('escalate'))$('escalate').onclick=()=>change(t.id,'Escalated',null,true)}
$('ticket-form').addEventListener('submit',async e=>{e.preventDefault();$('submit').disabled=true;$('submit').textContent='Finding guidance…';try{current=await api('/api/tickets',{description:$('description').value,cloud:$('cloud').checked});$('description').value='';await refresh();renderResult(current);notice('Request '+ticketLabel(current)+' submitted.')}catch(e){notice(e.message,true)}finally{$('submit').disabled=false;$('submit').textContent='Submit & find guidance →'}});
async function change(id,status,resolution,employee=false){try{const t=await api('/api/tickets/'+id+'/status',{status,resolution});await refresh();if(employee){current=t;renderResult(t)}else showDetail(t.id);notice(ticketLabel(t)+' updated to '+status+'.')}catch(e){notice(e.message,true)}}
function renderQueue(){let list=dataset(tickets,$('dataset').value).filter(t=>($('filter').value==='All statuses'||t.status===$('filter').value)&&[ticketLabel(t),t.description,t.category,t.team].join(' ').toLowerCase().includes($('search').value.toLowerCase()));$('queue-count').textContent=list.length+' TICKETS';$('ticket-rows').innerHTML=list.map(t=>'<tr><td><strong>'+ticketLabel(t)+'</strong> '+escape(t.description)+'<small>'+date(t.created)+(t.sample?' · synthetic':' · demo submission')+'</small></td><td>'+escape(t.category)+'</td><td>'+tag(t.priority)+'</td><td>'+escape(t.team)+'</td><td>'+tag(t.status)+'</td><td><button class="tablebutton" data-id="'+t.id+'">Review →</button></td></tr>').join('')||'<tr><td colspan="6">No matching tickets.</td></tr>';document.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>showDetail(Number(b.dataset.id)))}
function showDetail(id){const t=tickets.find(x=>x.id===id);if(!t)return;const detail=$('detail');detail.classList.remove('hidden');detail.innerHTML='<h3>'+escape(ticketLabel(t))+' · Ticket review</h3><p>'+escape(t.description)+'</p>'+guidance(t)+'<div class="detail-actions"><button class="secondary" id="open-ticket">Reopen</button><button class="secondary" id="progress-ticket">In progress</button><button class="secondary" id="escalate-ticket">Escalate</button><button class="primary" id="resolve-ticket">Resolve (agent assisted)</button></div>';$('open-ticket').onclick=()=>change(id,'Open');$('progress-ticket').onclick=()=>change(id,'In progress');$('escalate-ticket').onclick=()=>change(id,'Escalated');$('resolve-ticket').onclick=()=>change(id,'Resolved','Agent assisted');detail.scrollIntoView({behavior:'smooth',block:'nearest'})}
function bars(id,data,total){$(id).innerHTML=Object.entries(data).map(([key,n])=>'<div class="barrow"><div class="barlabel"><span>'+escape(key)+'</span><strong>'+n+'</strong></div><div class="track"><div class="fill" style="width:'+Math.round(total?n/total*100:0)+'%"></div></div></div>').join('')||'<p class="muted">No data in this selection.</p>'}
function metric(label,value,detail){return '<div class="metric"><small>'+label+'</small><strong>'+value+'</strong><small>'+detail+'</small></div>'}
function analytics(){let list=dataset(tickets,$('metrics-dataset').value),resolved=list.filter(t=>t.status==='Resolved'),self=resolved.filter(t=>t.resolution==='Self-service'),minutes=resolved.map(t=>(new Date(t.resolved)-new Date(t.created))/60000).filter(x=>x>=0);$('metrics').innerHTML=metric('Total requests',list.length,'Selected dataset')+metric('Resolved',resolved.length,list.length?Math.round(resolved.length/list.length*100)+'% of requests':'No requests')+metric('Self-service share',resolved.length?Math.round(self.length/resolved.length*100)+'%':'—','Among resolved tickets')+metric('Avg. resolution',minutes.length?Math.round(minutes.reduce((a,b)=>a+b,0)/minutes.length)+'m':'—','Recorded elapsed time');let cats={},statuses={};list.forEach(t=>{cats[t.category]=(cats[t.category]||0)+1;statuses[t.status]=(statuses[t.status]||0)+1});bars('category-bars',cats,list.length);bars('status-bars',statuses,list.length)}
function renderKB(){let q=$('kb-search').value.toLowerCase();$('articles').innerHTML=articles.filter(a=>[a.title,a.keywords,a.category].join(' ').toLowerCase().includes(q)).map(a=>'<article class="panel"><small>'+escape(a.id)+' · '+escape(a.category)+'</small><h3>'+escape(a.title)+'</h3><ol>'+a.steps.map(s=>'<li>'+escape(s)+'</li>').join('')+'</ol><small>Owner: '+escape(a.team)+'</small></article>').join('')||'<p>No matching articles.</p>'}
function render(){let recent=tickets.filter(t=>!t.sample).slice(0,5);$('recent').innerHTML=recent.map(t=>'<div class="recent-row"><div><strong>'+ticketLabel(t)+'</strong>'+escape(t.description)+'</div>'+tag(t.status)+'</div>').join('')||'<p class="muted">No requests submitted yet. Try the form above.</p>';renderQueue();analytics();renderKB()}
async function refresh(){tickets=await api('/api/tickets');render()}
for(const id of ['search','filter','dataset','metrics-dataset','kb-search'])$(id).addEventListener(id.includes('search')?'input':'change',render);
(async()=>{try{const config=await api('/api/config');$('cloud').disabled=!config.cloud;$('connection').textContent=config.cloud?'watsonx.ai available':'Local demo';articles=await api('/api/knowledge');await refresh()}catch(e){notice('Could not load the workspace: '+e.message,true)}})();

function calculateHours(){
  const inputs = Array.from($('scenario').querySelectorAll('input'));
  if(inputs.some(input => !input.validity.valid)){
    $('hours').textContent = '—';
    $('calculation').textContent = 'Enter valid values in all fields. The percentage must be between 0 and 100.';
    return;
  }
  const [volume, percent, minutes] = inputs.map(input => input.valueAsNumber);
  const count = volume * percent / 100;
  const format = n => n.toLocaleString(undefined,{maximumFractionDigits:2});
  $('hours').textContent = format(count * minutes / 60);
  $('calculation').textContent = `About ${format(count)} additional tickets resolved without an agent × ${minutes} minutes ÷ 60. Actual capacity depends on repeat contacts and review time.`;
}
$('scenario').addEventListener('input',calculateHours);
calculateHours();
api('/api/evaluation').then(({correct,total})=>{
  $('evaluation').textContent = `${correct} of ${total} requests matched the expected category.`;
}).catch(()=>{$('evaluation').textContent='Routing check unavailable. Run python3 evaluate.py locally.'});
