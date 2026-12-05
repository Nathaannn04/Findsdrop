"""Tests automatiques : ils vérifient que le robot lit bien les pages Telegram
et range bien les articles. GitHub les lance avant chaque mise à jour :
si un test échoue, le site n'est pas modifié (on garde la version d'avant)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
import scrape  # noqa: E402

CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
CC = scrape.compile_cfg(CFG)
FIX = ROOT / "tests" / "fixtures"


def test_parse_page_reads_messages_photos_and_next_page():
    msgs, before = scrape.parse_page((FIX / "linkscrewfinds_latest.html").read_text())
    assert len(msgs) == 20
    assert before == 23757
    m = next(x for x in msgs if x["num"] == 23770)
    assert m["links"] == ["https://c.onlyaff.app/eZdPI3", "https://c.onlyaff.app/eZdPrd"]
    assert m["photo"].startswith("https://cdn")
    assert m["date"].startswith("2026-12-02")


def test_parse_page_handles_albums():
    msgs, before = scrape.parse_page((FIX / "hacoolinksvip_before40500.html").read_text())
    assert msgs and before == 40474
    assert all(m["photo"] for m in msgs)


def test_categories():
    cases = {
        "Zapatos Nike Shox TL": "chaussures", "Adidas Samba": "chaussures",
        "Chándal zip Corteiz": "joggings", "Pantalón chándal Adidas": "joggings",
        "Pantalón corto Corteiz": "shorts", "Pantalón vaquero Ralph Lauren": "pantalons",
        "Conjunto Supreme x Umbro": "ensembles", "Chaquetón Canada Goose": "vestes",
        "Sudadera Stussy": "pulls", "Camiseta Real Betis": "tshirts",
        "Camiseta de tirantes Nike": "debardeurs", "Gafas Prada": "lunettes",
        "Bolso Coach": "sacs", "Gorras Corteiz": "accessoires", "Airpods Pro 3": "tech",
        "Boxers Ralph Lauren": "souslinge", "Sudadera Nike Jordan": "pulls",
    }
    for title, cat in cases.items():
        assert scrape.categorize(title, CC) == cat, title


def test_brands():
    cases = {"Zapatos Nike Air Jordan 4": "Nike", "Chándal zip The North Face": "The North Face",
             "Conjunto deportivo ON": "On", "3ª camiseta Juventus": "Juventus",
             "Polar The North Face": "The North Face", "Pantalón chándal Adidas": "Adidas"}
    for title, brand in cases.items():
        assert scrape.brand_of(title, CC) == brand, title


def test_build_items_dedupes_and_excludes():
    msgs = [
        {"ch": "a", "num": 1, "date": "2026-11-01T10:00:00+00:00", "text": "Chándal Corteiz\nhttps://x", "links": ["L1"], "photo": None},
        {"ch": "a", "num": 2, "date": "2026-11-20T10:00:00+00:00", "text": "Chándal Corteiz (Nuevo link)", "links": ["L2"], "photo": None},
        {"ch": "a", "num": 3, "date": "2026-11-21T10:00:00+00:00", "text": "Chándal mujer Adidas", "links": ["L3"], "photo": None},
        {"ch": "a", "num": 4, "date": "2026-11-21T10:00:00+00:00", "text": "Bonjour à tous", "links": [], "photo": None},
    ]
    items, stats = scrape.build_items(msgs, CFG)
    assert len(items) == 1 and items[0]["l"] == "L2" and items[0]["n"] == 2
    assert stats["exclus"] == 1 and stats["sans_lien"] == 1


def test_whole_history_mostly_classified():
    msgs = json.loads((FIX / "all_messages.json").read_text())
    items, _ = scrape.build_items(msgs, CFG)
    autres = sum(1 for i in items if i["c"] == "autres")
    assert len(items) > 2000 and autres / len(items) < 0.03


# ------------------------------------------------ nouveaux canaux (déc. 2026) ----
from types import SimpleNamespace as NS  # noqa: E402
import datetime as dt  # noqa: E402


def chan(cid):
    return next(c for c in CFG["channels"] if c["id"] == cid)


def test_vamos_page_titles_links_and_photos():
    msgs, before = scrape.parse_page((FIX / "hacoo_hacco_links_enlaces_latest.html").read_text())
    assert before == 6417 and len(msgs) == 7
    items, stats = scrape.build_items(msgs, CFG)
    t = {i["t"]: i for i in items}
    assert set(t) == {"Sudadera Fred Perry", "Calzoncillos Ralph Lauren", "Camisa Ralph Lauren", "Prada America's Cup",
                      "Chandal Syna World x Nike", "Bufanda Acne Studios"}
    assert stats["sans_lien"] == 1                      # le message « Cupón de descuento »
    cup = t["Prada America's Cup"]
    assert cup["l"] == "https://c.onlyaff.app/f78JkH" and cup["o"] == []      # le lien « Errores de precio » est ignoré
    assert cup["id"] == "hacoo_hacco_links_enlaces_6423" and cup["c"] == "chaussures"
    assert cup["photo"] == "https://cdn4.telesco.pe/file/p6423_0.jpg"
    assert t["Chandal Syna World x Nike"]["c"] == "joggings" and t["Chandal Syna World x Nike"]["m"] == "Syna World"


def test_group_titles_are_cleaned():
    cc = CC
    assert scrape.first_line("THE NORTH FACE (28€)(varios colores)(Por dentro tienen forro polar)\nhttps://c.onlyaff.app/x") == "THE NORTH FACE"
    assert scrape.first_line("Lanvin Curb |Yepexpress y HACOO (varios colores)") == "Lanvin Curb"
    assert scrape.first_line("On Cloud Tilt en Hacoo ENLACE OCULTO, el producto correcto es el de la imagen") == "On Cloud Tilt"
    assert scrape.first_line("ADIDAS “Superstar” (25€)(+6 Colores)") == "ADIDAS Superstar"
    # pas de type dans le titre : on regarde le reste de l'annonce
    assert scrape.categorize("THE NORTH FACE", cc, more="(varios colores)(Por dentro tienen forro polar)") == "pulls"
    assert scrape.categorize("Lanvin Curb", cc) == "chaussures"


def test_yepexpress_decoding_and_english_categories():
    ch = dict(chan("yepexpress"))
    import re
    ch["_aliases"] = [(re.compile(r"(?<![\w@$])(?:" + rx + r")(?![\w@$])", re.I), n) for rx, n in ch["aliases"].items()]
    cases = {"N-k J0rd@n 14 sneakers y": ("Nike Jordan 14 sneakers", "chaussures", "Nike"),
             "Am1r1 Sk3l sneakers y": ("Amiri Skel sneakers", "chaussures", "Amiri"),
             "Pr0digdy jersey": ("Prodigdy jersey", "tshirts", "Prodigdy"),
             "St0ne sweatshirt": ("Stone Island sweatshirt", "pulls", "Stone Island"),
             "jacket cg": ("Jacket Canada Goose", "vestes", "Canada Goose"),
             "asx suit": ("Asics suit", "joggings", "Asics"),
             "N bb 90-60 sneakers y": ("New Balance 90-60 sneakers", "chaussures", "New Balance"),
             "Am1r1 MA-1 sneakers y": ("Amiri MA-1 sneakers", "chaussures", "Amiri"),
             "Casual sandals y": ("Casual sandals", "chaussures", "Sans marque")}
    for raw, (title, cat, brand) in cases.items():
        t = scrape.first_line(scrape.decode_line(raw, ch))
        assert (t, scrape.categorize(t, CC, "en"), scrape.brand_of(t, CC, "en")) == (title, cat, brand), raw


def fake(id_, text="", grouped=None, photo=True, date="2026-12-05T16:31:00+00:00", entities=()):
    return NS(id=id_, message=text, grouped_id=grouped, photo=NS(sizes=[]) if photo else None, document=None,
              date=dt.datetime.fromisoformat(date), action=None, get_entities_text=lambda: list(entities))


def test_api_album_is_split_one_photo_per_line():
    import tg_api
    text = ("N-k sneakers y - https://c.onlyaff.app/AAA\nAddz S@mba sneakers y - https://c.onlyaff.app/BBB\n"
            "R33b00k sneakers kids y - https://c.onlyaff.app/CCC\nSee you tomorrow")
    album = [fake(101, text, grouped=7), fake(102, grouped=7), fake(103, grouped=7), fake(90, "Hola", photo=False)]
    recs = tg_api.to_records("yepexpress", album)
    assert len(recs) == 2 and recs[0]["num"] == 101 and recs[0]["nums"] == [101, 102, 103]
    assert recs[0]["photos"] == ["tg:yepexpress:101", "tg:yepexpress:102", "tg:yepexpress:103"]
    items, stats = scrape.build_items(recs, CFG)
    by = {i["l"]: i for i in items}
    assert set(by) == {"https://c.onlyaff.app/AAA", "https://c.onlyaff.app/BBB"}   # la ligne « kids » est exclue
    assert stats["exclus"] == 1 and stats["sans_lien"] == 1
    samba = by["https://c.onlyaff.app/BBB"]
    assert samba["t"] == "Adidas Samba sneakers" and samba["c"] == "chaussures" and samba["m"] == "Adidas"
    assert samba["id"] == "yepexpress_102" and samba["photo"] == "tg:yepexpress:102"   # 2e ligne = 2e photo
    assert samba["post"] == "https://t.me/yepexpress/102"


def test_api_links_hidden_behind_words_are_found():
    import tg_api
    m = fake(5, "Sudadera Corteiz\nENLACE", entities=[(NS(url="https://c.onlyaff.app/ZZZ"), "ENLACE")])
    rec = tg_api.to_records("haccocutylinks", [m])[0]
    assert rec["links"] == ["https://c.onlyaff.app/ZZZ"]
    items, _ = scrape.build_items([rec], CFG)
    assert items[0]["id"] == "haccocutylinks_5" and items[0]["c"] == "pulls"


def test_api_channels_skipped_without_secrets_and_previous_items_kept(tmp_path, monkeypatch):
    for k in ("TG_API_ID", "TG_API_HASH", "TG_SESSION"):
        monkeypatch.delenv(k, raising=False)
    cfg = dict(CFG, channels=[c for c in CFG["channels"] if c.get("source") == "api"])
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    prev = {"items": [{"id": "yepexpress_1", "ch": "yepexpress", "t": "Nike sneakers", "m": "Nike", "c": "chaussures",
                       "d": "2026-12-01", "l": "L", "o": [], "post": "P", "n": 1, "img": "img/yepexpress_1.jpg"},
                      {"id": "hacoolinksvip_1", "ch": "hacoolinksvip", "t": "X", "m": "X", "c": "autres",
                       "d": "2026-12-01", "l": "L", "o": [], "post": "P", "n": 1, "img": None}]}
    (tmp_path / "prev.json").write_text(json.dumps(prev))
    scrape.main(["--out", str(tmp_path / "site"), "--config", str(tmp_path / "config.json"),
                 "--previous", str(tmp_path / "prev.json"), "--no-images"])
    data = json.loads((tmp_path / "site" / "data.json").read_text())
    assert [i["id"] for i in data["items"]] == ["yepexpress_1"]
    assert set(data["stats"]["canaux_en_panne"]) == {"yepexpress", "haccocutylinks", "linkscrewfinds"}
    assert all(set(c) == {"id", "name"} for c in data["channels"])


def test_daily_schedule_is_8am_paris():
    wf = (ROOT / ".github" / "workflows" / "update.yml").read_text()
    assert '"30 5 * * *"' in wf and '"30 6 * * *"' in wf


def test_web_channel_that_goes_empty_falls_back_to_api(tmp_path, monkeypatch):
    for k in ("TG_API_ID", "TG_API_HASH", "TG_SESSION"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(scrape, "crawl_channel", lambda *a, **k: [])
    cfg = dict(CFG, channels=[{"id": "hacoolinksvip", "name": "VIP"}])
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    scrape.main(["--out", str(tmp_path / "site"), "--config", str(tmp_path / "config.json"), "--no-images"])
    data = json.loads((tmp_path / "site" / "data.json").read_text())
    assert data["stats"]["canaux_en_panne"] == ["hacoolinksvip"]


def test_one_month_everywhere():
    assert CFG["months"] == 1 and not any("months" in c for c in CFG["channels"])


def test_photo_size_choice_works_with_progressive_photos():
    """Bug du 5 déc. : Telethon ignorait les tailles « progressives » passées
    comme objet → 1 900 photos manquantes. On passe maintenant leur type."""
    import tg_api
    from telethon import types
    from telethon.client.downloads import DownloadMethods
    sizes = [types.PhotoStrippedSize(type="i", bytes=b"x"), types.PhotoSize(type="m", w=320, h=320, size=9000),
             types.PhotoSizeProgressive(type="x", w=800, h=800, sizes=[1000, 5000, 20000]),
             types.PhotoSizeProgressive(type="y", w=1280, h=1280, sizes=[2000, 9000, 60000])]
    best = tg_api._best_size(sizes, 360)
    assert best.type == "x"
    assert DownloadMethods._get_thumb(sizes, best.type) is sizes[2]     # ce que Telethon téléchargera
    assert tg_api._best_size([], 360) is None


def test_caption_on_last_photo_keeps_clean_ids():
    import tg_api
    text = "asx suit - https://c.onlyaff.app/AAA\nPr0digdy jersey - https://c.onlyaff.app/BBB"
    recs = tg_api.to_records("yepexpress", [fake(84471, grouped=3), fake(84472, text, grouped=3)])
    items, _ = scrape.build_items(recs, CFG)
    assert sorted(i["id"] for i in items) == ["yepexpress_84471", "yepexpress_84472"]
    assert {i["l"]: i["photo"] for i in items} == {"https://c.onlyaff.app/AAA": "tg:yepexpress:84471",
                                                   "https://c.onlyaff.app/BBB": "tg:yepexpress:84472"}


def test_more_yepexpress_abbreviations():
    import re
    ch = dict(chan("yepexpress"))
    ch["_aliases"] = [(re.compile(r"(?<![\w@$])(?:" + rx + r")(?![\w@$])", re.I), n) for rx, n in ch["aliases"].items()]
    got = {raw: scrape.categorize(scrape.first_line(scrape.decode_line(raw, ch)), CC, "en")
           for raw in ["Smb", "alr mx 90", "aj 1 low", "ski mask bape", "hair dryer", "Palm Angels"]}
    assert got == {"Smb": "chaussures", "alr mx 90": "chaussures", "aj 1 low": "chaussures",
                   "ski mask bape": "accessoires", "hair dryer": "tech", "Palm Angels": "autres"}
    uug = scrape.decode_line("Uug boots y", ch)
    assert CC["nobrands"].search(uug)                       # UGG reste exclu


def test_yepexpress_auto_posts_have_last_photo_second():
    """Vérifié dans Telegram (post 84504) : photos = Asics, Samba, Bape, … alors que
    les lignes sont Asics, Bape, …, Samba. Les posts écrits à la main sont dans l'ordre."""
    import tg_api
    lines = ["Asxz G3l Qu@ntum sneakers y", "B@pe Sh@rk St@ sneakers y", "TNF sneakers y", "Addz S@mba"]
    text = "\n".join(f"{l} - https://c.onlyaff.app/L{i}" for i, l in enumerate(lines)) + \
           "\nHac00 channel - https://t.me/+jRTAcStkr8ZlM2M6\nviwest14 promo for 1st order, Work on yep & hacoo"
    album = [fake(84504, text, grouped=1)] + [fake(84505 + k, grouped=1) for k in range(3)]
    items, _ = scrape.build_items(tg_api.to_records("yepexpress", album), CFG)
    photo = {i["t"]: i["photo"] for i in items}
    assert photo == {"Asics Gel Quantum sneakers": "tg:yepexpress:84504", "Adidas Samba": "tg:yepexpress:84505",
                     "Bape Shark Sta sneakers": "tg:yepexpress:84506", "The North Face sneakers": "tg:yepexpress:84507"}
    assert {i["t"]: i["id"] for i in items}["Adidas Samba"] == "yepexpress_84505"
    # post écrit à la main (sans le pied « Hac00 channel ») : ordre normal
    manual = [fake(84483, "LFC jacket - https://c.onlyaff.app/A\nfootball jersey - https://c.onlyaff.app/B\n"
                          "ua jacket - https://c.onlyaff.app/C", grouped=2), fake(84484, grouped=2), fake(84485, grouped=2)]
    items, _ = scrape.build_items(tg_api.to_records("yepexpress", manual), CFG)
    assert {i["t"]: i["id"] for i in items} == {"LFC jacket": "yepexpress_84483", "Football jersey": "yepexpress_84484",
                                                "Under Armour jacket": "yepexpress_84485"}


def test_yepexpress_junk_after_link_is_removed():
    import re
    ch = dict(chan("yepexpress"))
    ch["_aliases"] = [(re.compile(r"(?<![\w@$])(?:" + rx + r")(?![\w@$])", re.I), n) for rx, n in ch["aliases"].items()]
    t = scrape.first_line(scrape.decode_line("D1or sneakers - link 7000 Spreadsheet Link The best spreadsheet\nhttps://c.onlyaff.app/x", ch))
    assert t == "Dior sneakers"
