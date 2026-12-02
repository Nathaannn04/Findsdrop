"""FindsDrop — robot de collecte.

Lit la version web publique des canaux Telegram (t.me/s/<canal>), garde les
annonces des N derniers mois, les range par catégorie, télécharge une miniature
de chaque photo et écrit le tout dans <sortie>/data.json + <sortie>/img/.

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
    t = re.sub(r"(nuevos? links?|se agotan.*|m[aá]s modelos.*)", " ", t, flags=re.I)
    t = "".join(c for c in t if unicodedata.category(c)[0] in "LNZ" or c in ".&'-/")
    return re.sub(r"\s+", " ", t).strip(" -/")


DESCRIPTORS = set("""de del la el los las y con zip half largo larga largos cortos corto corta deportivo deportiva deporte
ropa interior set pack lista retro mini manga cremallera capucha cropped oversize nuevo nueva nuevos
completo completa zapatillas calidad premium edición edicion temporada local visitante 1ª 2ª 3ª equip equipación
equipacion futbol fútbol polar""".split())


def brand_of(title: str, cc: dict | None = None) -> str:
    """Devine la marque : on saute les mots qui décrivent l'article (« Zapatos »,
    « Chándal zip »…), puis on cherche une marque connue, sinon on prend le premier mot."""
    words = re.split(r"\s+", title.strip())
    cat_rx = [rx for _, rx in (cc or {}).get("cats", [])] + [rx for _, rx in (cc or {}).get("late_generic", [])]
    i = 0
    while i < len(words) - 1:
        w = words[i].lower().strip(".,-/")
        if w in DESCRIPTORS or re.fullmatch(r"\d+[ªº]?", w) or any(rx.fullmatch(v) for rx in cat_rx for v in {w, w[:-1], w[:-2]} if v):
            i += 1
        else:
            break
    rest = " ".join(words[i:])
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
            "brands": [(b.split("=")[0], re.compile(r"(?:" + (b.split("=", 1)[1] if "=" in b else re.escape(b)) + r")\b", re.I))
                       for b in cfg.get("brands", [])],
            "late_generic": [(c["key"], j(c["words"] + ["camisetas?", "sudaderas?", "zapatos", "gorras?", "gorros?", "chandals?", "chándals?",
                                                         "pulseras?", "botas", "chanclas", "bolsas?", "boxers?", "auriculares",
                                                         "cardigan", "c[aá]rdigan", "forros?", "tops?", "collares", "relojes"]))
                             for c in cfg["categories"][:1]],
            "late": [(c["key"], j(c["late_words"])) for c in cfg["categories"] if c.get("late_words")]}


def categorize(title: str, cc: dict) -> str:
    # 1er passage : mots qui disent le type d'article (zapatos, sudadera…)
    for key, rx in cc["cats"]:
        if rx.search(title):
            return key
    # 2e passage : noms de modèles (Samba, Air Force…) quand le type n'est pas écrit
    for key, rx in cc["late"]:
        if rx.search(title):
            return key
    return "autres"


def build_items(msgs: list[dict], cfg: dict) -> tuple[list[dict], dict]:
    cc = compile_cfg(cfg)
    stats = {"messages": len(msgs), "sans_lien": 0, "exclus": 0}
    groups: dict[str, dict] = {}
    for m in msgs:
        if not m["links"]:
            stats["sans_lien"] += 1
            continue
        title = first_line(m["text"])
        if not title:
            continue
        if cc["excl"].search(m["text"]) or cc["nobrands"].search(m["text"]):
            stats["exclus"] += 1
            continue
        cat = categorize(title, cc)
        key = cat + "|" + title.lower()
        g = groups.get(key)
        item = {"id": f'{m["ch"]}_{m["num"]}', "ch": m["ch"], "t": title, "m": brand_of(title, cc), "c": cat,
                "d": m["date"][:10], "l": m["links"][0], "o": m["links"][1:],
                "post": f'https://t.me/{m["ch"]}/{m["num"]}', "photo": m["photo"], "n": 1}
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
    présentes sont réutilisées, celles qui ne servent plus sont supprimées."""
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    img_dir.mkdir(parents=True, exist_ok=True)

    def one(it: dict) -> bool:
        url = it.pop("photo", None)
        it["img"] = None
        if not url:
            return False
        dest = img_dir / f'{it["id"]}.jpg'
        try:
            if not dest.exists():
                im = Image.open(io.BytesIO(f.get(url, binary=True, polite=False))).convert("RGB")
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
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="site", help="dossier du site à remplir")
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--no-images", action="store_true")
    a = ap.parse_args(argv)

    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    now = dt.datetime.now(dt.timezone.utc)
    since = now - dt.timedelta(days=round(cfg["months"] * 30.4))
    out = Path(a.out)
    f = Fetcher()

    msgs = []
    for ch in cfg["channels"]:
        print(f"Lecture du canal {ch['name']} ({ch['id']})…")
        msgs += crawl_channel(f, ch["id"], since, cfg["max_pages_per_channel"])

    items, stats = build_items(msgs, cfg)
    if not a.no_images:
        stats["photos"] = save_thumbs(f, items, out / "img")
    else:
        for it in items:
            it.pop("photo", None)
            it["img"] = None

    data = {"updated": now.isoformat(timespec="minutes"), "since": since.date().isoformat(),
            "channels": cfg["channels"],
            "categories": [{"key": c["key"], "label": c["label"]} for c in cfg["categories"]] + [{"key": "autres", "label": "Autres"}],
            "stats": stats, "items": items}
    out.mkdir(parents=True, exist_ok=True)
    (out / "data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Terminé :", json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
