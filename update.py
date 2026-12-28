import re, json, sys, time, datetime as dt, urllib.request, urllib.robotparser
from urllib.parse import urljoin
from bs4 import BeautifulSoup
BASE="https://broshuri.net"; UA="promocii-personal/1.0"
STORES={"lidl":"Lidl","kaufland":"Kaufland","billa":"Billa"}
ALC=re.compile(r"\b(бира|вино|уиски|водка|ракия|джин|ром|ликьор|мастика|узо|текила|коняк|бренди|вермут|шампанско)\b|гроздова|пенливо",re.I)
EUR=re.compile(r"(\d+(?:[.,]\d{1,2})?)\s*€")
rp=urllib.robotparser.RobotFileParser(BASE+"/robots.txt"); rp.read()

def get(url):
    if not rp.can_fetch(UA,url): raise RuntimeError("robots.txt забранява "+url)
    time.sleep(3)
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA}),timeout=30) as r:
        return r.read().decode("utf-8","replace")

def products(html,store,today):
    res=[]
    for c in BeautifulSoup(html,"html.parser").select("article.p-card"):
        name=c.select_one(".p-card__name"); new=c.select_one(".price .sr-only")
        old=c.select_one(".p-card__old"); img=c.select_one("img.p-card__img")
        if not (name and new and old): continue
        n=EUR.search(new.get_text()); o=EUR.search(old.get_text())
        if not (n and o): continue
        n,o=(float(x[1].replace(",",".")) for x in (n,o))
        if not 0<n<o: continue
        unit=c.select_one(".p-card__unit"); text=unit.get_text(" ",strip=True) if unit else ""
        m=re.search(r"От (\d\d)\.(\d\d)\. до (\d\d)\.(\d\d)",text)
        period=""
        if m:
            d1,m1,d2,m2=m.groups()
            y=today.year+(int(m2)<today.month-6)-(int(m2)>today.month+6)
            if dt.date(y,int(m2),int(d2))<today: continue
            period=f" (от {d1}.{m1} до {d2}.{m2})"
        size=text.split("От ")[0].strip()
        title=name.get_text(strip=True)+(f", {size}" if size else "")+period
        res.append([title,"Алкохол" if ALC.search(title) else "Храни",store,o,n,urljoin(BASE,img["src"]) if img else ""])
    return res

def main():
    today=dt.datetime.now(dt.timezone(dt.timedelta(hours=2))).date()
    items,seen=[],set()
    for slug,store in STORES.items():
        n=len(items); page=""
        try:
            for num in range(1,16):
                page=get(f"{BASE}/oferti?store={slug}"+(f"&page={num}" if num>1 else ""))
                new=[p for p in products(page,store,today) if (store,p[0],p[5]) not in seen]
                if not new: break
                for p in new: seen.add((store,p[0],p[5])); items.append(p)
        except Exception as e: print(store,"ГРЕШКА:",e)
        print(store,"оферти:",len(items)-n)
        if len(items)==n: open(f"debug-{slug}.html","w").write(page)
    found_auto=len(items)
    try:
        have={(x[2],x[5]) for x in items if x[5]}
        for *p,until in json.load(open("manual.json")):
            if today.isoformat()<=until and (p[2],p[5]) not in have and not any(x[2]==p[2] and x[0].startswith(p[0].split(" (")[0]) for x in items):
                items.append(p)
    except FileNotFoundError: pass
    print("Автоматични:",found_auto,"ръчни:",len(items)-found_auto)
    if not items: sys.exit("Няма намерени оферти – offers.json не е променен.")
    dates={s:"актуална оферта" for s in STORES.values()}
    json.dump({"updated":today.strftime("%d.%m.%Y"),"dates":dates,"items":items},open("offers.json","w"),ensure_ascii=False,indent=0)

if __name__=="__main__": main()
