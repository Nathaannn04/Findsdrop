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
