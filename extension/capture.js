chrome.action.onClicked.addListener(async tab=>{
  let capture={question:'',answer:'',note:'This page restricts capture. Paste the answer below.'};
  try {
    const [{result}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:()=>{
      const selected=window.getSelection().toString().trim();
      const query=/^(www\.)?google\./.test(location.hostname)?new URL(location.href).searchParams.get('q'):'';
      const main=document.querySelector('main,[role=main],article')||document.body;
      const raw=selected||main.innerText;
      const links=new Map();
      const selection=window.getSelection();
      const range=selection.rangeCount?selection.getRangeAt(0):null;
      const near=range?.startContainer.parentElement?.closest('article,section,[role=article]');
      for(const a of main.querySelectorAll('a[href]')){
        try{
          let url=new URL(a.href);
          if(url.hostname===location.hostname && url.pathname==='/url')
            url=new URL(url.searchParams.get('q')||url.searchParams.get('url'));
          if(url.protocol!=='https:'||url.hostname===location.hostname||url.username||url.password||
            /(^|\.)(google\.[a-z.]+|gstatic\.com|googleusercontent\.com)$/.test(url.hostname))continue;
          const clean=url.origin+url.pathname;
          if(clean.length>1500)continue;
          const rank=(range?.intersectsNode(a)?8:0)+(near?.contains(a)?4:0)+
            (/\.pdf$/i.test(url.pathname)?2:0)+(/\.hse\.ru$/.test(url.hostname)?1:0);
          links.set(clean,Math.max(rank,links.get(clean)||0));
        }catch{}
      }
      const candidates=[...links].sort((a,b)=>b[1]-a[1]).slice(0,8).map(x=>x[0]);
      return {links:candidates,question:(query||'').slice(0,2500),answer:raw.slice(0,12000),
        note:(selected?'Selected text':'Page excerpt • trim to the answer before sending')+(raw.length>12000?' • truncated at 12,000 characters':'')};
    }});
    capture=result;
  } catch {}
  const id=crypto.randomUUID();
  await chrome.storage.session.set({[id]:capture});
  await chrome.tabs.create({url:chrome.runtime.getURL('audit.html')+'#'+id});
});
