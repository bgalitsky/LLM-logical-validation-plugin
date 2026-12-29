// Injected on demand into the active page. Keep all dependencies inside the function.
function captureTurn(){
  const host=location.hostname, domain=d=>host===d||host.endsWith('.'+d);
  const google=/^(www\.)?google\.[a-z.]+$/.test(host);
  const deep=domain('deepseek.com');
  const site=google?'Google Search':deep?'DeepSeek':domain('chatgpt.com')||domain('chat.openai.com')?'ChatGPT':
    domain('qwen.ai')||domain('qwenlm.ai')||domain('tongyi.aliyun.com')?'Qwen':
    domain('gemini.google.com')||domain('bard.google.com')?'Gemini':
    domain('gigachat.ru')||domain('giga.chat')||domain('gigachat.sber.ru')||domain('gigachat.devices.sberbank.ru')?'GigaChat':
    domain('claude.ai')?'Claude':domain('copilot.microsoft.com')?'Copilot':domain('perplexity.ai')?'Perplexity':
    domain('grok.com')?'Grok':domain('alice.yandex.ru')||domain('alice.yandex.com')?'Alice':'';
  const selection=window.getSelection(), selected=selection?.toString().trim()||'';
  const range=selected && selection.rangeCount?selection.getRangeAt(0):null;
  const start=range?.startContainer;
  const anchor=start?.nodeType===1?start:start?.parentElement;
  const main=document.querySelector('main,[role="main"]')||document.body;
  const skip=['nav','aside','button','textarea','input','script','style','noscript','[hidden]','[aria-hidden=true]',
    '[contenteditable=true]','[role=toolbar]','[role=navigation]','[data-role=thinking]','[data-role=search]',
    '.ds-think-content','.ds-think-header','.ds-thinking','.ds-search-result','model-thoughts','thinking-panel',
    '[class*="think-content"]','[class*="thinking-block" i]','[class*="reasoning" i]','[data-testid*="thinking" i]',
    '[data-testid*="reasoning" i]','[data-testid*="tool-call"]','.qwen-thinking','.thoughts-container','.sr-only'].join(',');
  const visible=e=>e&&!e.closest(skip)&&getComputedStyle(e).visibility!=='hidden'&&
    (e.getClientRects().length||getComputedStyle(e).display==='contents');
  const norm=s=>s.replace(/\s+/g,' ').trim();
  function clean(root){
    const lines=[];
    function walk(e){
      if(e.nodeType===3){lines.push(e.nodeValue);return;}
      if(e.nodeType!==1||e.matches(skip))return;
      const css=getComputedStyle(e);
      if(css.display==='none'||css.visibility==='hidden')return;
      const block=/^(block|flex|grid|list-item|table-row|flow-root)$/.test(css.display)||e.tagName==='BR';
      if(block)lines.push('\n');
      for(const n of e.childNodes)walk(n);
      if(block)lines.push('\n');
      if(e.matches('td,th'))lines.push(' ');
    }
    walk(root);
    return lines.join('').replace(/[ \t]+\n/g,'\n').replace(/\n{3,}/g,'\n\n').trim();
  }
  const role=(values)=>values.flatMap(v=>['data-message-author-role','data-role','data-message-role','data-author','data-sender','data-message-type'].map(k=>'['+k+'="'+v+'" i]')).join(',');
  let user=role(['user','human'])+',[data-testid="user-message"],[data-testid="message-user"],[data-testid="user-query"]';
  let bot=role(['assistant','bot','model'])+',[data-testid="assistant-message"],[data-testid="message-assistant"],[data-testid="bot-message"]';
  const extra={
    ChatGPT:['[data-turn="user"]','[data-turn="assistant"]'],
    Qwen:['.qwen-chat-message-user,.qwen-chat-message.user,.qwen-chat-message.user-message,.qwen-chat-message-user-content,.chat-user-message,.user-message',
      '.qwen-chat-message-assistant,.qwen-chat-message-ai,.qwen-chat-message.assistant,.qwen-chat-message.assistant-message,.assistant-message,.ai-message'],
    Gemini:['user-query,.user-query-container,user-query-content','model-response,.model-response,.response-container-content'],
    GigaChat:['[data-testid*="userMessage" i],[data-testid*="user-message" i],[class*="UserMessage" i],[class*="user-message" i],.message_user,.message--user,[class*="messageFromUser" i],[class*="message_user" i],[class*="outgoingMessage" i],[data-role="client"]',
      '[data-testid*="assistantMessage" i],[data-testid*="bot-message" i],[class*="AssistantMessage" i],[class*="BotMessage" i],[class*="bot-message" i],[class*="assistant-message" i],[class*="message_bot" i],[class*="incomingMessage" i],.message--bot,giga-message-answer'],
    Claude:['.font-user-message','[data-is-streaming],.font-claude-response'],
    Copilot:['[data-content="user-message"]','[data-content="ai-message"],[data-testid="ai-message"]'],
    Perplexity:['[data-testid="query"],[data-testid="query-title"]','[data-testid="answer"],.prose'],
    Grok:['.message-bubble.user,.items-end>.message-bubble','.message-bubble.assistant,.items-start>.message-bubble'],
    Alice:['.Message_user,.message_user','.Message_assistant,.message_assistant'],
    'Google Search':['[data-query-text],[data-testid="query-text"],[data-user-query]','[data-attrid="AIOverview"],[data-attrid="ai_overview"],[data-attrid="wa:/description"],[data-testid="ai-overview"],[data-subtree="aimc"],.AIOverview,.YzCcne,.wDYxhc[data-attrid="wa:/description"]']
  };
  if(extra[site]){user+=','+extra[site][0];bot+=','+extra[site][1];}
  if(site&&!google){
    user+=',.user-message,.message-user,[data-testid="send-message-text"],[aria-label="You said"],[aria-label="Вы сказали"]';
    bot+=',.assistant-message,.message-assistant,.bot-message,[data-testid="receive-message-text"]';
  }
  const md='.ds-markdown,.markdown,.markdown-body,.qwen-markdown,.qwen-markdown-content,.qwen-chat-message-content-markdown,.markdown-main-panel,.model-response-text,.font-claude-response,.prose,[data-message-content],[data-testid="message-content"]';
  const markers=user+','+bot+(deep?',.ds-message':site==='Qwen'?',.qwen-chat-message':'');
  const turns=[];
  const before=(x,y)=>!!(x.compareDocumentPosition(y)&Node.DOCUMENT_POSITION_FOLLOWING);
  const looksQ=s=>s.length<=2500&&(/[?？]$/.test(s)||/^(?:who|what|which|where|when|why|how|can|could|is|are|did|tell me|explain|кто|что|какая|какой|какие|где|почему|сколько|как|когда)\s/i.test(s));
  function push(e,kind,parts=[e]){
    const value=parts.map(clean).filter(Boolean).join('\n\n');
    turns.push({e,kind,parts,value});
  }
  function parts(e,selector){
    const items=[...e.querySelectorAll(selector)].filter(visible);
    return items.filter(x=>!items.some(y=>x!==y&&y.contains(x)));
  }
  for(const e of main.querySelectorAll(markers)){
    if(!visible(e)||e.parentElement?.closest(markers))continue;
    const q=e.matches(user)||(!e.matches(bot)&&e.querySelector(user));
    const body=parts(e,md);
    const thinking=e.querySelector('.ds-think-content,.ds-think-header,[data-role="thinking"],[class*="reasoning" i]');
    const plain=(deep||site==='Qwen')&&!thinking&&!body.length&&!e.matches(bot+','+md)&&!e.querySelector(bot);
    if(q||plain){
      const question=parts(e,'.query-text,.query-text-line,.whitespace-pre-wrap,.fbb737a4,.ds-user-message,.qwen-chat-message-user-content,[data-testid="user-message"]');
      push(e,'user',question.length?question:[e]);
    }else{
      push(e,'bot',body.length?body:thinking&&deep?[]:[e]);
    }
  }
  if(deep||site==='Qwen'||site==='GigaChat'){
    const bubbles='.fbb737a4,.ds-user-message,.question-content,.user-query,.message-out';
    const answers='.ds-markdown,.qwen-markdown,.qwen-markdown-content,.markdown-body,.message-in,.markdown';
    for(const e of main.querySelectorAll(bubbles+','+answers+',p,span,div')){
      if(e.closest(markers)||e.parentElement?.closest(bubbles+','+answers)||!visible(e))continue;
      if(e.matches(answers+','+bubbles)){
        if(!e.querySelector(markers))push(e,e.matches(answers)?'bot':'user');
      }else if(!e.childElementCount&&looksQ(e.innerText.trim()))push(e,'user');
    }
    turns.sort((a,b)=>before(a.e,b.e)?-1:1);
    for(let i=0;i<turns.length-1;i++){
      const t=turns[i];
      if(t.kind==='bot'&&!t.e.matches(bot)&&looksQ(t.value)&&turns[i+1].kind==='bot'&&turns[i-1]?.kind!=='user')t.kind='user';
    }
  }
  let q=google?new URL(location.href).searchParams.get('q')||document.querySelector('textarea[name=q],input[name=q]')?.value||'':'';
  let a='',sources=[],hint='';
  const usable=selected&&!anchor?.closest(skip);
  const i=range?turns.findIndex(t=>t.e.contains(anchor)||range.intersectsNode(t.e)):turns.length-1;
  const hit=turns[i];
  if(hit){
    const question=hit.kind==='user'?hit:turns.slice(0,i).reverse().find(t=>t.kind==='user');
    const reply=hit.kind==='bot'?hit:turns[i+1]?.kind==='bot'?turns[i+1]:null;
    q=question?.value||q;
    const excerpt=usable&&reply===hit&&norm(reply.value).includes(norm(selected));
    a=excerpt?selected:reply?.value||'';
    sources=reply?[reply.e]:[];
    hint=excerpt?'Selected answer excerpt':a?'Reply detected':'No completed reply detected';
  }else if(usable){
    if(!google&&site&&looksQ(selected)){
      q=selected;
      const next=turns.find(t=>before(anchor,t.e));
      if(next?.kind==='bot'){a=next.value;sources=[next.e];}
    }else a=selected;
    hint='Selected text';
    if(!sources.length)sources=[anchor?.closest('article,section,[role=article]')||anchor].filter(Boolean);
  }else if(google){
    const heading=[...main.querySelectorAll('h1,h2,h3,[role=heading]')].find(e=>visible(e)&&/^(AI Overview|Обзор от ИИ|Обзор на основе ИИ|Ответ от ИИ|AI 概览)$/i.test(e.innerText.trim()));
    const box=heading?.closest('section,[role=region],[data-attrid]')||heading?.parentElement?.parentElement;
    if(box&&box!==main&&main.contains(box)&&!box.querySelector('#search,#rso')){
      a=clean(box).replace(heading.innerText.trim(),'').trim();sources=[box];hint='Check AI Overview excerpt';
    }
  }
  if(google&&selected&&norm(q)===norm(selected))a='';
  if(!a&&!site&&!turns.length&&!selected){
    const article=main.querySelector('article');
    if(article){a=clean(article);sources=[article];hint='Article excerpt';}
  }
  const links=new Map();
  for(const root of sources)for(const link of root.querySelectorAll('a[href]')){
    if(!visible(link))continue;
    try{
      let url=new URL(link.href);
      if(url.hostname===host && url.pathname==='/url')url=new URL(url.searchParams.get('q')||url.searchParams.get('url'));
      if(url.protocol!=='https:'||url.hostname===host||url.username||url.password||/(^|\.)(google\.[a-z.]+|gstatic\.com|googleusercontent\.com)$/.test(url.hostname))continue;
      const cleanURL=url.origin+url.pathname;
      if(cleanURL.length<=1500)links.set(cleanURL,(range?.intersectsNode(link)?4:0)+(/\.pdf$/i.test(url.pathname)?2:0));
    }catch{}
  }
  const notes=[site||'Web page',hint,!q?'Question missing':null,!a?'Select or paste a final answer':null,
    q.length>2500?'Question truncated to 2,500 characters':null,a.length>12000?'Answer truncated to 12,000 characters':null];
  return {question:q.slice(0,2500),answer:a.slice(0,12000),note:notes.filter(Boolean).join(' · '),
          links:[...links].sort((x,y)=>y[1]-x[1]).slice(0,8).map(x=>x[0])};
}

chrome.action.onClicked.addListener(tab=>openAudit(tab));
chrome.runtime.onInstalled.addListener(()=>{
  chrome.contextMenus.removeAll(()=>{
    for(const [id,title] of [['saveQ','1. Remember selected question'],['checkA','2. Check selected answer']])
      chrome.contextMenus.create({id,title,contexts:['selection']});
  });
});
const pendingKey=id=>'pending:'+id;
chrome.tabs.onRemoved.addListener(id=>chrome.storage.session.remove(pendingKey(id)));
chrome.contextMenus.onClicked.addListener(async (info,tab)=>{
  const text=info.selectionText?.trim();
  if(!text||!tab)return;
  const key=pendingKey(tab.id);
  if(info.menuItemId==='saveQ'){
    await chrome.storage.session.set({[key]:{text:text.slice(0,2500),long:text.length>2500,url:info.pageUrl,expires:Date.now()+600000}});
    await chrome.action.setBadgeText({tabId:tab.id,text:'Q'});
  }else if(info.menuItemId==='checkA'){
    const saved=(await chrome.storage.session.get(key))[key];
    await chrome.storage.session.remove(key);
    await chrome.action.setBadgeText({tabId:tab.id,text:''});
    const match=saved&&saved.expires>Date.now()&&saved.url===info.pageUrl;
    await openAudit(tab,{answer:text,question:match?saved.text:'',long:match&&saved.long});
  }
});
async function openAudit(tab,manual){
  let capture={question:'',answer:'',links:[],note:'Page unavailable. Paste your question and answer.'};
  try{
    const [{result}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:captureTurn});
    if(result)capture=result;
  }catch{}
  if(manual){
    capture.question=manual.question||capture.question;
    capture.answer=manual.answer.slice(0,12000);
    if(!manual.question&&capture.question===capture.answer)capture.question='';
    capture.note=(manual.question?'Saved question':'Check or paste question')+' · Selected answer'+
      (manual.long?' · Question truncated':'')+(manual.answer.length>12000?' · Answer truncated':'');
  }
  const id=crypto.randomUUID();
  await chrome.storage.session.set({[id]:capture});
  await chrome.tabs.create({url:chrome.runtime.getURL('audit.html')+'#'+id});
}
