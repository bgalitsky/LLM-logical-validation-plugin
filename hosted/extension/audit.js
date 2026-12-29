const el=id=>document.getElementById(id);
let audit;
(async()=>{
 const id=location.hash.slice(1);
 const data=await chrome.storage.session.get(['token',id]);
 el('token').value=data.token||'';
 if(data[id] && id!=='token'){
   for(const k of ['question','answer']) el(k).value=data[id][k];
   el('links').value=(data[id].links||[]).join('\n');
   el('note').textContent=data[id].note;
   await chrome.storage.session.remove(id);
 }
})();
function render(r){
 audit=r;
 el("load").hidden=r.mode!=="offline fixture";
 el('decision').textContent={correct:'Correction needed',supported:'Extracted claims supported',review:'Further review needed'}[r.decision];
 el('hint').textContent=(r.mode==='offline fixture'?'Server demo':r.mode)+' • Conditional on the extracted claims and premises. '+(r.mode==='offline fixture'?'This test ignores the editor. Claim 1 checks the answer. Claims 2 and 3 are scope controls.':'');
 const box=el('research'), info=r.research;
 if(!info)box.textContent='The server did not return retrieval details.';
 else{
   const title=document.createElement('p');
   title.textContent=({verified_hse:'HSE notice and PDF matched the reviewed version. Rule text is a paraphrase.',
     web_search:'Web search summary • verify against the linked sources.',
     manual:'Manual evidence only',offline:'Offline assumptions only',unavailable:'No automatic evidence'})[info.kind]+' '+(info.warning||'');
   box.append(title);
   for(const link of info.sources){
     if(!link.startsWith('https://'))continue;
     const a=document.createElement('a');a.href=link;a.rel='noopener noreferrer';a.target='_blank';
     a.textContent=link;a.style.overflowWrap='anywhere';box.append(a,document.createElement('br'));
   }
   if(info.text){
     const d=document.createElement('details'),s=document.createElement('summary'),p=document.createElement('pre');
     s.textContent='Retrieved evidence';p.textContent=info.text;d.append(s,p);box.append(d);
   }
 }
 for(const row of r.proofs){
   const c=r.plan.claims[row.id-1], d=document.createElement('details'), s=document.createElement('summary'), p=document.createElement('pre');
   s.className=row.status;
   s.textContent=row.id+' · '+row.status.toUpperCase()+' · '+c.meaning;
   p.textContent=c.fragment+'\n\n'+c.scope+' / '+c.day+' / '+c.target.sign+' '+c.target.key+'\n\nSupport: '+(row.support||'none')+'\nOpposition: '+(row.opposition||'none');
   d.append(s,p);el('rows').append(d);
 }
 el('review').textContent=r.review.answer;
 el('why').textContent=r.review.explanation;
 el('sources').textContent=r.plan.clauses.map((c,i)=>'s'+(i+1)+' · '+c.quote+'\n'+JSON.stringify(c,null,2)).join('\n\n')||'No evidence clauses.';
 el('result').hidden=false;
}
async function run(demo){
 const token=el('token').value.trim();
 if(!token){el('status').textContent='Enter your Knowledge Trail access token.';return;}
 el('research').replaceChildren();el('rows').replaceChildren();el('result').hidden=true;
 el('forget').disabled=el('live').disabled=el('demo').disabled=true;
 el('decision').textContent='Proof & review';
 el('hint').textContent='';
 el('status').textContent=demo?'Running SWI-Prolog…':'Retrieving evidence if enabled, formalizing, running SWI-Prolog and reviewing…';
 try{
   const data=demo?{demo:true}:Object.fromEntries(['question','answer','evidence'].map(k=>[k,el(k).value]));
   if(!demo){
     data.auto=el('auto').checked;
     data.links=data.auto?el('links').value.split(/\r?\n/).slice(0,8):[];
   }
   const response=await fetch('https://app.knowledge-trail.com/validllp/api/validate',{method:'POST',credentials:'omit',redirect:'error',cache:'no-store',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(420000),headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify(data)});
   if(!response.headers.get('content-type')?.includes('application/json'))throw Error('Unexpected response from the validation server (HTTP '+response.status+'). Check the /validllp/ route.');
   const r=await response.json();
   if(!response.ok)throw Error(r.error);
   await chrome.storage.session.set({token});
   render(r);el('status').textContent='Finished. Results refer to the submitted snapshot.';
 }catch(e){el('status').textContent=e.message==='Failed to fetch'?'Cannot reach Knowledge Trail. Check your connection and the hosted endpoint.':e.message;}
 finally{el('forget').disabled=el('live').disabled=el('demo').disabled=false;}
}
function save(ext,content){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([content],{type:'text/plain'}));
 a.download='validation.'+ext;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
}
el('live').onclick=()=>run(false);
el('demo').onclick=()=>run(true);
el('pl').onclick=()=>save('pl',audit.prolog);
el('json').onclick=()=>save('json',JSON.stringify(audit,null,2));
el('load').onclick=()=>{
 if(['answer','question','evidence'].some(k=>el(k).value) && !confirm('Replace the three editor fields with the HSE example?'))return;
 for(const k of ['answer','question','evidence'])el(k).value=audit.inputs[k];
 el('links').value='';
 el('note').textContent='HSE case assumptions • Validate runs both OpenAI calls. Generated clauses can vary.';
};

el('forget').onclick=async()=>{
  await chrome.storage.session.remove('token');
  el('token').value='';
  el('status').textContent='Session token removed. Close other open audit tabs.';
};

el('swap').onclick=()=>{
 const q=el('question'),a=el('answer');
 if(a.value.length>2500){el('note').textContent='The question field accepts up to 2,500 characters.';return;}
 [q.value,a.value]=[a.value,q.value];
 el('note').textContent='Fields swapped. Check the question and final answer before validating.';
};
