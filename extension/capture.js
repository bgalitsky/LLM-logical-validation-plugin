chrome.action.onClicked.addListener(async tab=>{
  let capture={question:'',answer:'',note:'This page restricts capture. Paste the answer below.'};
  try {
    const [{result}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:()=>{
      const selected=window.getSelection().toString().trim();
      const query=/^(www\.)?google\./.test(location.hostname)?new URL(location.href).searchParams.get('q'):'';
      const main=document.querySelector('main,[role=main],article')||document.body;
      const raw=selected||main.innerText;
      return {question:(query||'').slice(0,2500),answer:raw.slice(0,12000),
        note:(selected?'Selected text':'Page excerpt • trim to the answer before sending')+(raw.length>12000?' • truncated at 12,000 characters':'')};
    }});
    capture=result;
  } catch {}
  const id=crypto.randomUUID();
  await chrome.storage.session.set({[id]:capture});
  await chrome.tabs.create({url:chrome.runtime.getURL('audit.html')+'#'+id});
});
