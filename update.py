import re, json, sys, time, datetime as dt, urllib.request, urllib.robotparser
from urllib.parse import urljoin
from bs4 import BeautifulSoup
BASE="https://broshuri.net"; UA="promocii-personal/1.0"
STORES={"lidl":"Lidl","kaufland":"Kaufland","billa":"Billa","fantastiko":"Фантастико","tmarket":"T Market","metro":"METRO"}
ALC=re.compile(r"\b(бира|вино|уиски|водка|ракия|джин|ром|ликьор|мастика|узо|текила|коняк|бренди|вермут|шампанско)\b|гроздова|пенливо",re.I)
EUR=re.compile(r"(\d+(?:[.,]\d{1,2})?)\s*€")
rp=urllib.robotparser.RobotFileParser(BASE+"/robots.txt"); rp.read()

def get(url):
    if not rp.can_fetch(UA,url): raise RuntimeError("robots.txt забранява "+url)
    time.sleep(3)
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA}),timeout=30) as r:
        return r.read().decode("utf-8","replace")

def current(html,slug,today):
    out={}
    for a in BeautifulSoup(html,"html.parser").find_all("a",href=True):
        m=re.search(r"/%s/broshura-(\d\d)-(\d\d)-(\d\d)-(\d\d)(?:-(\d{4}))?/?$"%slug,a["href"])
        if not m: continue
        d1,m1,d2,m2,y=m.groups(); y=int(y or today.year)
        end=dt.date(y,int(m2),int(d2)); start=dt.date(y-(int(m1)>int(m2)),int(m1),int(d1))
        if start<=today<=end: out[urljoin(BASE,a["href"])]=f"{d1}.{m1}–{d2}.{m2}"
    return out

def products(html,store):
    res=[]
    for img in BeautifulSoup(html,"html.parser").find_all("img"):
        src=img.get("data-src") or img.get("src") or ""
        if "/uploads/products/" not in src: continue
        card=img.parent
        while card and not EUR.search(card.get_text(" ")): card=card.parent
        if not card or len([i for i in card.find_all("img") if "/uploads/products/" in str(i)])>1: continue
        prices=sorted({float(p.replace(",",".")) for p in EUR.findall(card.get_text(" "))})
        name=(img.get("alt") or "").strip()
        if len(prices)<2 or not name: continue
        res.append([name,"Алкохол" if ALC.search(name) else "Храни",store,prices[-1],prices[0],urljoin(BASE,src)])
    return res

def main():
    today=dt.datetime.now(dt.timezone(dt.timedelta(hours=2))).date()
    items,dates,seen=[],{},set()
    for slug,store in STORES.items():
        try:
            page=get(f"{BASE}/{slug}")
            found=current(page,slug,today); n=len(items)
            for url,period in found.items():
                for p in products(get(url),store):
                    if (p[0],store) not in seen:
                        seen.add((p[0],store)); items.append(p); dates.setdefault(store,period)
            print(store,"брошури:",len(found),"оферти:",len(items)-n)
            if len(items)==n: open(f"debug-{slug}.html","w").write(page)
        except Exception as e: print(store,"ГРЕШКА:",e)
    found_auto=len(items)
    try: open("debug-oferti.html","w").write(get(BASE+"/oferti"))
    except Exception as e: print("oferti ГРЕШКА:",e)
    try:
        have={(x[2],x[0]) for x in items}|{(x[2],x[5]) for x in items if x[5]}
        for *p,until in json.load(open("manual.json")):
            if today.isoformat()<=until and (p[2],p[0]) not in have and (p[2],p[5]) not in have:
                items.append(p)
    except FileNotFoundError: pass
    print("Автоматични:",found_auto,"ръчни:",len(items)-found_auto)
    if not items: sys.exit("Няма намерени оферти – offers.json не е променен.")
    json.dump({"updated":today.strftime("%d.%m.%Y"),"dates":dates,"items":items},open("offers.json","w"),ensure_ascii=False,indent=0)

if __name__=="__main__": main()
