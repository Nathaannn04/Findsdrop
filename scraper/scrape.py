"""FindsDrop — robot de collecte.

Lit les canaux Telegram — par leur page web publique (t.me/s/<canal>) ou, pour
ceux qui n'en ont pas, par l'API Telegram (voir tg_api.py) —, garde les annonces
des N derniers mois, les range par catégorie, télécharge une miniature de chaque
photo et écrit le tout dans <sortie>/data.json + <sortie>/img/.

Utilisation :
    python scraper/scrape.py --out site
    python scraper/scrape.py --out site --no-images      (plus rapide, pour tester)
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (FindsDrop personal catalogue; +https://github.com)"
LINK_RE = re.compile(r"onlyaff\.app|hacoo\.", re.I)
URL_RE = re.compile(r"https?://\S+")


# ---------------------------------------------------------------- réseau ----
class Fetcher:
    """Télécharge les pages avec une pause polie et des nouvelles tentatives."""

    def __init__(self, delay: float = 0.4):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.delay = delay

    def get(self, url: str, binary: bool = False, polite: bool = True):
        for attempt in range(5):
            try:
                r = self.s.get(url, timeout=30)
                if r.status_code == 429 or r.status_code >= 500:
                    raise requests.HTTPError(f"HTTP {r.status_code}")
                r.raise_for_status()
                if polite:
                    time.sleep(self.delay)
                return r.content if binary else r.text
            except requests.RequestException as e:
                wait = 2 ** attempt * 3
                print(f"  ! {url} : {e} — nouvel essai dans {wait}s", file=sys.stderr)
                time.sleep(wait)
        raise RuntimeError(f"Impossible de télécharger {url}")


# --------------------------------------------------------------- lecture ----
def parse_page(html: str) -> tuple[list[dict], int | None]:
    """Extrait les messages d'une page t.me/s/… et l'id pour la page précédente."""
    soup = BeautifulSoup(html, "html.parser")
    msgs = []
    for m in soup.select("div.tgme_widget_message[data-post]"):
        post = m["data-post"]                      # ex. "linkscrewfinds/23770"
        ch, _, num = post.partition("/")
        t = m.select_one("time[datetime]")
        txt_el = m.select_one(".tgme_widget_message_text")
        text = txt_el.get_text("\n", strip=True) if txt_el else ""
        links = [a["href"] for a in (txt_el.select("a[href]") if txt_el else []) if LINK_RE.search(a["href"])]
        photo = None
        for el in m.select(".tgme_widget_message_photo_wrap, .tgme_widget_message_video_thumb, .link_preview_image"):
            mm = re.search(r"url\('([^']+)'\)", el.get("style", ""))
            if mm:
                photo = mm.group(1)
                break
        msgs.append({"ch": ch, "num": int(num), "date": t["datetime"] if t else None,
                     "text": text, "links": links, "photo": photo})
    more = soup.select_one("a.tme_messages_more[data-before]")
    before = int(more["data-before"]) if more else None
    return msgs, before


def crawl_channel(f: Fetcher, ch: str, since: dt.datetime, max_pages: int) -> list[dict]:
    out, before, pages = {}, None, 0
    while pages < max_pages:
        url = f"https://t.me/s/{ch}" + (f"?before={before}" if before else "")
        msgs, nxt = parse_page(f.get(url))
        pages += 1
        if not msgs:
            break
        for m in msgs:
            out[m["num"]] = m
        newest = max(dt.datetime.fromisoformat(m["date"]) for m in msgs if m["date"])
        print(f"  {ch} page {pages} : {len(msgs)} messages, jusqu'au {newest:%d/%m/%Y}")
        if newest < since or not nxt or (before is not None and nxt >= before):
            break
        before = nxt
    return [m for m in out.values() if m["date"] and dt.datetime.fromisoformat(m["date"]) >= since]


# ------------------------------------------------------------- classement ----
def first_line(text: str) -> str:
    """Le titre de l'annonce = sa première ligne sans lien ni émoji."""
    t = URL_RE.sub(" ", text).split("\n")[0]
    t = re.sub(r"\(.*?\)", " ", t)
    t = t.split("|")[0]                                         # « Lanvin Curb |Yepexpress y HACOO »
    t = re.sub(r"(nuevos? links?|se agotan.*|m[aá]s modelos.*|errores de precio.*)", " ", t, flags=re.I)
    t = re.sub(r"(?<=\w)\s+(en|on)\s+(hacoo|yep(express)?)\b.*", " ", t, flags=re.I)  # « … en Hacoo ENLACE OCULTO… »
    t = "".join(c for c in t if unicodedata.category(c)[0] in "LNZ" or c in ".&'-/")
    t = re.sub(r"\s+", " ", t).strip(" -/")
    return t[:1].upper() + t[1:]


LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "y", "@": "a", "$": "s"})


def decode_line(line: str, ch: dict) -> str:
    """Pour les canaux qui déguisent les marques (« N-k A1r M@x » = Nike Air Max) :
    1) remplace les abréviations connues (config « aliases »),
    2) remet les lettres à la place des chiffres dans les mots « l33t »,
    3) enlève les mentions inutiles (config « strip »)."""
    for rx, name in ch.get("_aliases", []):
        line = rx.sub(name, line)
    if ch.get("deleet"):
        def fix(m):
            w = m.group(0)
            return w.translate(LEET) if "@" in w or "$" in w or re.search(r"[a-z][0-9]+[a-z]", w, re.I) else w
        line = re.sub(r"[\w@$]+", fix, line)
    if ch.get("strip"):
        line = re.sub(ch["strip"], " ", line, flags=re.I)
    return re.sub(r"\s+", " ", line).strip()


DESCRIPTORS = set("""de del la el los las y con zip half largo larga largos cortos corto corta deportivo deportiva deporte
ropa interior set pack lista retro mini manga cremallera capucha cropped oversize nuevo nueva nuevos
completo completa zapatillas calidad premium edición edicion temporada local visitante 1ª 2ª 3ª equip equipación
equipacion futbol fútbol polar casual kids""".split())


def brand_of(title: str, cc: dict | None = None, lang: str = "es") -> str:
    """Devine la marque : on saute les mots qui décrivent l'article (« Zapatos »,
    « Chándal zip »…), puis on cherche une marque connue, sinon on prend le premier mot."""
    words = re.split(r"\s+", title.strip())
    cc = cc or {}
    cat_rx = [rx for _, rx in cc.get("cats", []) + (cc.get("cats_en", []) if lang == "en" else []) + cc.get("late_generic", [])]
    i = 0
    while i < len(words) - 1:
        w = words[i].lower().strip(".,-/")
        if w in DESCRIPTORS or re.fullmatch(r"\d+[ªº]?", w) or any(rx.fullmatch(v) for rx in cat_rx for v in {w, w[:-1], w[:-2]} if v):
            i += 1
        else:
            break
    rest = " ".join(words[i:])
    if lang == "en" and any(rx.fullmatch(rest.lower()) for rx in cat_rx):   # « Casual sneakers » : pas de marque
        return "Sans marque"
    for name, rx in (cc or {}).get("brands", []):
        if rx.match(rest):
            return name
    first = re.split(r"[\s/]+", rest.strip(" -"))[0]
    if not first:
        return "?"
    if first.isupper() and len(first) > 3:
        first = first.capitalize()
    return first[:1].upper() + first[1:]


def compile_cfg(cfg: dict) -> dict:
    j = lambda ws: re.compile("|".join(f"(?:{w})" for w in ws), re.I)
    return {"excl": j(cfg["exclude_words"]), "nobrands": j(cfg["exclude_brands"]),
            "cats": [(c["key"], j(c["words"])) for c in cfg["categories"]],
            "cats_en": [(c["key"], j(c["words_en"])) for c in cfg["categories"] if c.get("words_en")],
            "brands": [(b.split("=")[0], re.compile(r"(?:" + (b.split("=", 1)[1] if "=" in b else re.escape(b)) + r")\b", re.I))
                       for b in cfg.get("brands", [])],
            "late_generic": [(c["key"], j(c["words"] + ["camisetas?", "sudaderas?", "zapatos", "gorras?", "gorros?", "chandals?", "chándals?",
                                                         "pulseras?", "botas", "chanclas", "bolsas?", "boxers?", "auriculares",
                                                         "cardigan", "c[aá]rdigan", "forros?", "tops?", "collares", "relojes"]))
                             for c in cfg["categories"][:1]],
            "late": [(c["key"], j(c["late_words"])) for c in cfg["categories"] if c.get("late_words")]}


def categorize(title: str, cc: dict, lang: str = "es", more: str = "") -> str:
    """Ordre des essais : 1) mots qui disent le type d'article dans la langue du
    canal (zapatos, sudadera… ou sneakers, hoodie…) ; 2) noms de modèles (Samba,
    Air Force…) ; 3) mots de type dans l'autre langue ; 4) le reste de l'annonce
    (« THE NORTH FACE (… forro polar) »)."""
    main, other = (cc["cats"], cc.get("cats_en", [])) if lang != "en" else (cc.get("cats_en", []), cc["cats"])
    for passe in (main, cc["late"], other):
        for key, rx in passe:
            if rx.search(title):
                return key
    return categorize(more, cc, lang) if more else "autres"


def explode(m: dict, ch: dict) -> list[dict]:
    """Un message peut contenir plusieurs articles (Yepexpress : 10 lignes
    « article - lien » + un album de 10 photos). On le découpe alors en un
    article par ligne, avec la photo du même rang."""
    hacoo = lambda line: [u for u in URL_RE.findall(line) if LINK_RE.search(u)]
    rows = [ln for ln in m["text"].split("\n") if hacoo(ln)] if ch.get("split_lines") else []
    if len(rows) < 2:
        return [{"num": m["num"], "id": f'{m["ch"]}_{m["num"]}', "text": m["text"], "links": m["links"],
                 "photo": m["photo"]}]
    photos, nums = m.get("photos") or [], m.get("nums") or []
    same = len(photos) == len(rows) and len(nums) == len(rows)
    n = len(rows)
    # Posts automatiques de Yepexpress : l'album est rangé « ligne 1, ligne 10,
    # ligne 2, …, ligne 9 » (vérifié à la main sur plusieurs posts le 5 déc.)
    rotate = same and n >= 3 and ch.get("last_photo_second") and re.search(ch["last_photo_second"], m["text"], re.I)
    slot = (lambda j: 0 if j == 0 else 1 if j == n - 1 else j + 1) if rotate else (lambda j: j)
    out = []
    for i, ln in enumerate(rows):
        num = nums[slot(i)] if same else m["num"]
        out.append({"num": num, "id": f'{m["ch"]}_{num}' + ("" if same or i == 0 else f"-{i}"),
                    "text": re.sub(r"[\s\-–:]+$", "", URL_RE.sub(" ", ln)), "links": hacoo(ln),
                    "photo": photos[slot(i)] if same else m["photo"]})
    return out


def build_items(msgs: list[dict], cfg: dict) -> tuple[list[dict], dict]:
    cc = compile_cfg(cfg)
    chans = {c["id"]: dict(c) for c in cfg["channels"]}
    for c in chans.values():
        c["_aliases"] = [(re.compile(r"(?<![\w@$])(?:" + rx + r")(?![\w@$])", re.I), name)
                         for rx, name in c.get("aliases", {}).items()]
    stats = {"messages": len(msgs), "sans_lien": 0, "exclus": 0}
    groups: dict[str, dict] = {}
    for m in msgs:
        if not m["links"]:
            stats["sans_lien"] += 1
            continue
        ch = chans.get(m["ch"], {})
        for part in explode(m, ch):
            text = decode_line(part["text"], ch) if ch.get("_aliases") or ch.get("deleet") or ch.get("strip") else part["text"]
            title = first_line(text)
            if not title or not part["links"]:
                continue
            if cc["excl"].search(text) or cc["nobrands"].search(text):
                stats["exclus"] += 1
                continue
            rest = URL_RE.sub(" ", text)
            cat = categorize(title, cc, ch.get("lang", "es"), more=rest)
            key = ("link|" + part["links"][0]) if ch.get("dedupe") == "link" else (cat + "|" + title.lower())
            g = groups.get(key)
            item = {"id": part["id"], "ch": m["ch"], "t": title, "m": brand_of(title, cc, ch.get("lang", "es")), "c": cat,
                    "d": m["date"][:10], "l": part["links"][0], "o": part["links"][1:],
                    "post": f'https://t.me/{m["ch"]}/{part["num"]}', "photo": part["photo"], "n": 1}
            if g is None:
                groups[key] = item
            elif item["d"] >= g["d"]:
                item["n"] = g["n"] + 1
                item["first"] = g.get("first", g["d"])
                groups[key] = item
            else:
                g["n"] += 1
                g["first"] = min(g.get("first", g["d"]), item["d"])
    items = sorted(groups.values(), key=lambda x: (x["d"], x["id"]), reverse=True)
    stats["articles"] = len(items)
    return items, stats


# --------------------------------------------------------------- images -----
def save_thumbs(f: Fetcher, items: list[dict], img_dir: Path, width: int = 360, workers: int = 8) -> int:
    """Télécharge et réduit les photos (8 en parallèle). Les miniatures déjà
    présentes sont réutilisées, celles qui ne servent plus sont supprimées.
    Les photos « tg:… » (canaux lus par l'API) sont téléchargées via Telegram."""
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    img_dir.mkdir(parents=True, exist_ok=True)

    # photos des canaux « API » : on ne récupère que celles qu'on n'a pas déjà
    tg_refs = [it["photo"] for it in items if (it.get("photo") or "").startswith("tg:")
               and not (img_dir / f'{it["id"]}.jpg').exists()]
    tg_data = {}
    if tg_refs:
        import tg_api
        try:
            tg_data = tg_api.download_photos(tg_refs, width)
        except Exception as e:
            print(f"  ! photos Telegram (API) : {type(e).__name__} : {e}", file=sys.stderr)
        print(f"  photos API : {len(tg_data)}/{len(tg_refs)} nouvelles")

    def one(it: dict) -> bool:
        url = it.pop("photo", None)
        dest = img_dir / f'{it["id"]}.jpg'
        if not url:  # article repris de la version précédente : on garde sa photo si elle existe
            it["img"] = f"img/{dest.name}" if it.get("img") and dest.exists() else None
            return bool(it["img"])
        it["img"] = None
        try:
            if not dest.exists():
                raw = tg_data.get(url) if url.startswith("tg:") else f.get(url, binary=True, polite=False)
                if not raw:
                    return False
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                h = round(im.height * width / im.width)
                im = im.resize((width, h), Image.LANCZOS).crop((0, 0, width, min(h, round(width * 1.25))))
                im.save(dest, "JPEG", quality=74, optimize=True, progressive=True)
            it["img"] = f"img/{dest.name}"
            return True
        except Exception as e:  # une photo cassée ne doit pas tout arrêter
            print(f"  ! photo {it['id']} : {e}", file=sys.stderr)
            return False

    with ThreadPoolExecutor(workers) as ex:
        ok = sum(ex.map(one, items))
    keep = {f'{it["id"]}.jpg' for it in items}
    for old in img_dir.glob("*.jpg"):
        if old.name not in keep:
            old.unlink()
    print(f"  photos : {ok}/{len(items)}")
    return ok


# ----------------------------------------------------------------- main -----
def since_for(ch: dict, cfg: dict, now: dt.datetime) -> dt.datetime:
    """Date de début de collecte d'un canal (réglage « months » du canal, sinon global)."""
    return now - dt.timedelta(days=round(ch.get("months", cfg["months"]) * 30.4))


def load_previous(path: str | None) -> list[dict]:
    """Articles de la version en ligne, pour garder ceux d'un canal en panne."""
    if not path:
        return []
    try:
        txt = requests.get(path, timeout=30).text if path.startswith("http") else Path(path).read_text(encoding="utf-8")
        return json.loads(txt).get("items", [])
    except Exception as e:
        print(f"  ! version précédente illisible ({e}) — on continue sans", file=sys.stderr)
        return []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="site", help="dossier du site à remplir")
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--previous", help="data.json de la version en ligne (fichier ou adresse)")
    ap.add_argument("--no-images", action="store_true")
    a = ap.parse_args(argv)

    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    now = dt.datetime.now(dt.timezone.utc)
    since = now - dt.timedelta(days=round(cfg["months"] * 30.4))
    out = Path(a.out)
    f = Fetcher()

    msgs, failed = [], []
    api_chans = [ch for ch in cfg["channels"] if ch.get("source") == "api"]
    for ch in cfg["channels"]:
        if ch.get("source", "web") == "web":
            print(f"Lecture du canal {ch['name']} ({ch['id']})…")
            try:
                got = crawl_channel(f, ch["id"], since_for(ch, cfg, now), cfg["max_pages_per_channel"])
            except Exception as e:
                print(f"  ! {ch['id']} : {e}", file=sys.stderr)
                got = []
            if got:
                msgs += got
            else:  # page web vide ou coupée par le canal : on tente l'API Telegram
                print(f"  ! {ch['id']} : page web vide → lecture par l'API", file=sys.stderr)
                api_chans.append(ch)

    if api_chans:
        import tg_api
        if tg_api.available():
            print("Lecture via l'API Telegram :", ", ".join(c["name"] for c in api_chans))
            for cid, recs in tg_api.crawl(api_chans, lambda c: since_for(c, cfg, now)).items():
                if recs is None:
                    failed.append(cid)
                else:
                    msgs += recs
        else:
            print("  ! secrets TG_API_ID / TG_API_HASH / TG_SESSION absents : canaux API ignorés", file=sys.stderr)
            failed += [c["id"] for c in api_chans]

    items, stats = build_items(msgs, cfg)
    if failed:  # canal en panne : on garde ses articles de la veille plutôt que de les perdre
        prev = [dict(it, photo=None) for it in load_previous(a.previous) if it.get("ch") in failed]
        seen = {it["id"] for it in items}
        items += [it for it in prev if it["id"] not in seen]
        items.sort(key=lambda x: (x["d"], x["id"]), reverse=True)
        stats["articles"] = len(items)
        stats["canaux_en_panne"] = failed
        print(f"  canaux en panne {failed} : {len(prev)} articles repris de la version précédente")
    if not a.no_images:
        stats["photos"] = save_thumbs(f, items, out / "img")
    else:
        for it in items:
            it.pop("photo", None)
            it["img"] = None

    data = {"updated": now.isoformat(timespec="minutes"), "since": since.date().isoformat(),
            "channels": [{"id": c["id"], "name": c["name"]} for c in cfg["channels"]],
            "categories": [{"key": c["key"], "label": c["label"]} for c in cfg["categories"]] + [{"key": "autres", "label": "Autres"}],
            "stats": stats, "items": items}
    out.mkdir(parents=True, exist_ok=True)
    (out / "data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Terminé :", json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
