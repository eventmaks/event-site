(()=>{
  "use strict";
  const id=115092284, key="eventmaks_cookie_notice_v6";
  const journal=location.pathname.startsWith("/journal/");
  const service=["svadba","korporativ","yubiley","koordinaciya"].includes(location.pathname.split("/")[1]);
  const article=journal && !/\/journal\/(index\.html)?$/.test(location.pathname);
  const choice=()=>{try{return localStorage.getItem(key)}catch{return null}};
  let active=false;
  function goal(name, data={}){
    if(active && choice()==="accepted") window.ym(id,"reachGoal",name,data);
  }
  window.eventmaksSiteGoal=goal;
  function start(){
    if(active || choice()!=="accepted")return;
    active=true;
    if(!window.ym){
      window.ym=function(){(window.ym.a=window.ym.a||[]).push(arguments)};
      window.ym.l=Date.now();
      const tag=document.createElement("script");
      tag.async=true;
      tag.src="https://mc.yandex.ru/metrika/tag.js?id="+id;
      document.head.append(tag);
    }
    window.ym(id,"init",{ssr:true,clickmap:false,webvisor:false,trackLinks:false,accurateTrackBounce:true});
    if(service){
      document.addEventListener("click",e=>{
        const link=e.target.closest("a");
        if(!link)return;
        const source={source:location.pathname};
        if(link.protocol==="tel:")goal("contact_action",{...source,type:"phone"});
        if(link.hostname==="wa.me")goal("whatsapp_click",source);
      });
    }
    if(!journal)return;
    const source={journal_page:location.pathname};
    if(article){
      let seconds=0, bottom=false;
      const timer=setInterval(()=>{
        if(document.visibilityState!=="visible")return;
        seconds++;
        if(document.querySelector("main").getBoundingClientRect().bottom<=innerHeight+10)bottom=true;
        if(seconds>=30 && bottom){
          clearInterval(timer);
          goal("article_read",source);
        }
      },1000);
    }
    document.addEventListener("click",e=>{
      if(e.target.closest('a[href="/#calculator"]'))goal("journal_calculator",source);
    });
  }
  window.eventmaksStartAnalytics=start;
  if(!journal && !service)return;
  if(choice()==="accepted")return start();
  if(choice()==="declined")return;
  const notice=document.createElement("aside");
  notice.setAttribute("aria-label","Настройки аналитики");
  notice.style.cssText="position:fixed;bottom:12px;left:50%;transform:translateX(-50%);width:min(490px,92vw);box-sizing:border-box;padding:16px;background:#48222d;color:white;border-radius:16px;font:15px/1.45 system-ui;box-shadow:0 6px 24px #29132330;max-height:50vh;overflow:auto;z-index:10";
  notice.innerHTML='Разрешить cookie Яндекс Метрики? Они помогают понять, какие страницы смотрят и как переходят к расчёту стоимости. <a style="color:inherit" href="/privacy.html">Подробнее</a><div style="display:flex;gap:12px;margin-top:12px"><button type="button">Разрешить</button><button type="button">Отказаться</button></div>';
  notice.querySelectorAll("button").forEach((btn,i)=>{
    btn.style.cssText="flex:1;background:#faf5ec;color:#48222d;border:none;border-radius:9px;min-height:44px;font:inherit;cursor:pointer";
    btn.onclick=()=>{
      try{localStorage.setItem(key,i?"declined":"accepted")}catch{}
      notice.remove();
      if(!i)start();
    };
  });
  document.body.append(notice);
})();
