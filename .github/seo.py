import os,json,re,hashlib,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path
from html import escape as h
def post(url,key,data):
    scheme='Api-Key '
    req=urllib.request.Request(url,json.dumps(data).encode(),{'Authorization':scheme+os.environ[key].strip(),'Content-Type':'application/json','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=80) as r:
        return json.load(r)
def banner(topic, card=False, lazy=False):
    cover=topic.get('cover')
    if not cover:
        return '<a href="'+h(topic['slug'])+'">'+h(topic['title'])+'</a>' if card else ''
    name=cover['file']
    if not re.fullmatch('[a-z0-9-]+[.]webp',name): raise ValueError('Имя обложки')
    pos=cover.get('position')
    if pos not in (None,0,50,100): raise ValueError('Позиция иллюстрации')
    cls='poster' if pos is None else 'poster strip p'+str(pos)
    image='<img '+('loading="lazy" ' if lazy else '')+'src="covers/'+name+'" alt="'+h(cover['alt'])+'">'
    art=f'<span class="{cls}">{image}</span>'
    if not card: return '<a href="#article" class="jump" aria-label="Читать статью">'+art+'</a>'
    return '<a class="story" href="'+h(topic['slug'])+'">'+art+'<span class="caption">'+h(topic['title'])+'</span></a>'
def related_service(q):
    if 'координат' in q: return '<a href="/koordinaciya/">Координация мероприятия →</a>'
    if 'свад' in q: return '<a href="/svadba/">Организация свадьбы →</a>'
    if 'корпоратив' in q: return '<a href="/korporativ/">Организация корпоратива →</a>'
    if 'юбиле' in q: return '<a href="/yubiley/">Организация юбилея →</a>'
    return ''
def cards(topics):
    return '<div class="stories">'+''.join(banner(t,True,i>0) for i,t in enumerate(reversed(topics)))+'</div>'
def run(mode):
    base='https://eventmaks.ru/'
    home=Path('index.html').read_text()
    if base not in home or 'id="calculator"' not in home: raise ValueError('Проверьте главную страницу')
    hist=Path('.github/topics.json')
    old=json.loads(hist.read_text()) if hist.exists() else []
    folder=Path('journal')
    if not old and folder.exists(): raise ValueError('Папка journal уже занята')
    seeds=['координатор свадьбы','организация корпоратива','организация юбилея','организация свадьбы','организация дня рождения']
    if mode=='collect':
        import datetime
        folder_id=os.environ['YC_FOLDER_ID'].strip()
        if not folder_id or not os.environ['WORDSTAT_API_KEY'].strip():
            raise ValueError('Укажите YC_FOLDER_ID и WORDSTAT_API_KEY в GitHub Actions')
        queries={}
        groups={}
        for seed in seeds:
            group={}
            rows=post('https://searchapi.api.cloud.yandex.net/v2/wordstat/topRequests',
                      'WORDSTAT_API_KEY',{'phrase':seed,'regions':['213'],'numPhrases':'50',
                                        'folderId':folder_id})['results']
            for row in rows:
                q=row['phrase'].lower().strip()
                if int(row['count'])>0 and re.fullmatch('[а-яё 0-9-]{8,90}',q) and not re.search('ваканс|резюме|обучен|курс|работа|скачать|бесплат|своими руками|зарплат|реферат',q) and q not in [x['query'] for x in old]:
                    group[q]=int(row['count'])
            groups[seed]=sorted(group,key=group.get,reverse=True)[:12]
            queries.update({q:group[q] for q in groups[seed]})
        if not queries: raise ValueError('Нужны новые направления')
        report=dict(date=datetime.datetime.now(datetime.timezone.utc).isoformat(),region=213,groups=groups,
                    queries=dict(sorted(queries.items(),key=lambda x:-x[1])))
        Path('/tmp/wordstat.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
        print('Wordstat Moscow:',len(report['queries']),'queries')
        return
    if mode!='render': raise ValueError('Use collect or render')
    report=json.loads(Path('wordstat.json').read_text())
    queries=report['queries']
    pool=list(queries)
    a=json.loads(Path('draft.json').read_text())
    if not a or a['query'] not in pool or a['title'].casefold() in [x['title'].casefold() for x in old]: raise ValueError('Нет новой темы')
    if len(a['sections'])<3 or len(a['checklist'])<3 or not isinstance(a['checklist'],list): raise ValueError('Неполный материал')
    def clean(s):
        if not isinstance(s,str) or not s.strip() or re.search(r'https?://|₽|<|>|www\.',s,re.I): raise ValueError('Проверьте текст')
        return h(s.strip())
    if re.search(r'в современном мире|в этой статье|в данной статье|давайте разбер[её]мся|незабываемые эмоции|секрет идеального|важный этап|представьте себе',json.dumps(a,ensure_ascii=False),re.I):
        raise ValueError('Штампы в статье, требуется переработка')
    if any(a['intro'].casefold()[:55]==x.get('intro','').casefold()[:55] for x in old):
        raise ValueError('Повтор вступления')
    title,intro=clean(a['title']),clean(a['intro'])
    body='<p>'+intro+'</p>'
    for s in a['sections']:
        if not isinstance(s['paragraphs'],list) or not s['paragraphs']: raise ValueError('Нет абзацев')
        body+='<h2>'+clean(s['heading'])+'</h2>'+''.join('<p>'+clean(p)+'</p>' for p in s['paragraphs'])
    if len(body.split())<240: raise ValueError('Слишком короткий текст')
    body+='<h2>Что проверить</h2><ul>'+''.join('<li>'+clean(p)+'</li>' for p in a['checklist'])+'</ul>'
    q=a['query']
    slug=hashlib.sha256(q.encode()).hexdigest()[:12]+'.html'
    cover=a['cover']
    if not (folder/'covers'/(slug[:-5]+'.webp')).is_file() or cover['file']!=slug[:-5]+'.webp' or 'position' in cover:
        raise ValueError('Нужна отдельная обложка journal/covers/'+slug[:-5]+'.webp')
    old.append(dict(query=q,title=a['title'],intro=a['intro'],slug=slug,cover=cover))
    folder.mkdir(exist_ok=True)
    def render(path,name,desc,content):
        url=base+'journal/'+('' if path=='index.html' else path)
        (folder/path).write_text(f"""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} — EVENT MAKS</title><link rel="canonical" href="{url}"><meta name="description" content="{desc}">
<style>body{{margin:0 auto;padding:32px 6vw 80px;max-width:740px;background:#faf5ec;color:#48222d;font:18px/1.65 system-ui}}a{{color:inherit;text-underline-offset:4px}}h1,h2{{line-height:1.13;font-family:Georgia,serif;margin-top:1.5em}}h1{{font-size:clamp(34px,6vw,58px)}}li{{padding:8px 0}}footer{{border-top:1px solid;padding-top:24px;margin-top:48px}}</style><link rel="stylesheet" href="banners.css">
<nav><a href="/">EVENT MAKS</a>　/　<a href="/journal/">Журнал</a></nav>
<main>{banner(old[-1]) if path!='index.html' else ''}<h1 id="article">{name}</h1>{content}</main><footer>{related_service(q) if path!='index.html' else ''}<p>Максим Череповский · Москва</p><p><a href="/#calculator">Рассчитать стоимость мероприятия →</a></p></footer><script src="/analytics.js?v=1"></script></html>""")
    render(slug,title,intro,body)
    render('index.html','Подготовка к мероприятию','Практические советы по организации свадеб, юбилеев и корпоративов в Москве.',cards(old))
    anchor='<a href="privacy.html">Политика обработки персональных данных</a>'
    if 'href="/journal/"' not in home:
        if home.count(anchor)!=1: raise ValueError('Проверьте подвал')
        Path('index.html').write_text(home.replace(anchor,'<a href="/journal/">Журнал</a>\n        '+anchor))
    sm=Path('sitemap.xml')
    xml=sm.read_text()
    if xml.count('</urlset>')!=1: raise ValueError('Проверьте sitemap')
    for url in [base+'journal/',base+'journal/'+slug]:
        if '<loc>'+url+'</loc>' not in xml: xml=xml.replace('</urlset>',f'  <url><loc>{url}</loc></url>\n</urlset>')
    ET.fromstring(xml)
    sm.write_text(xml)
    hist.write_text(json.dumps(old,ensure_ascii=False,indent=2))
    source=f"Вордстат, Москва за 30 дней по данным API — {q} ({queries[q]} запросов с фразой)."
    Path('/tmp/seo-review.md').write_text(source+" Проверьте факты и соответствие услугам. После слияния в main материал попадёт на сайт.\n\n"+re.sub('<[^>]+>','\n',title+'\n'+body))
if __name__=='__main__':
    import sys
    run(sys.argv[1])
