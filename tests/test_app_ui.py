"""Tests de l'appli sur un écran d'iPhone 13 (navigateur automatique Playwright).
Ils tournent sur l'ordinateur de développement ; sans Playwright installé
(cas du robot GitHub), ils sont simplement sautés."""
import functools
import http.server
import json
import shutil
import sys
import threading
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
import scrape  # noqa: E402


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """Copie de l'appli + data.json fabriqué avec l'historique réel (≈ 2 700 articles)."""
    d = tmp_path_factory.mktemp("site")
    shutil.copytree(ROOT / "site", d, dirs_exist_ok=True)
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    items, stats = scrape.build_items(json.loads((ROOT / "tests/fixtures/all_messages.json").read_text()), cfg)
    for it in items:
        it.pop("photo", None)
        it["img"] = None
    (d / "data.json").write_text(json.dumps({
        "updated": "2026-12-03T05:00+00:00", "since": "2026-11-03", "channels": [{"id": c["id"], "name": c["name"]} for c in cfg["channels"]],
        "categories": [{"key": c["key"], "label": c["label"]} for c in cfg["categories"]] + [{"key": "autres", "label": "Autres"}],
        "stats": stats, "items": items}), encoding="utf-8")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(d)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()


@pytest.fixture()
def page(site):
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # navigateur absent
            pytest.skip(f"Chromium indisponible : {e}")
        ctx = b.new_context(**p.devices["iPhone 13"], service_workers="block")
        pg = ctx.new_page()
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.goto(site)
        pg.wait_for_selector(".card")
        yield pg
        assert pg.errors == [], pg.errors          # zéro erreur JavaScript
        b.close()


def scroll_far(pg, cards=300):
    """Descend dans la liste jusqu'à avoir chargé au moins `cards` cartes."""
    while pg.locator("#grid .card").count() < cards:
        pg.mouse.wheel(0, 4000)
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(300)


def card_in_view(pg):
    """Id d'une carte visible au milieu de l'écran."""
    return pg.evaluate("""() => { const h = innerHeight;
        const c = [...document.querySelectorAll('#grid .card')].find(c => { const r = c.getBoundingClientRect(), m = (r.top + r.bottom) / 2; return m > h * .3 && m < h * .7; });
        return c.dataset.id; }""")


def test_closing_an_article_keeps_the_scroll_position(page):
    scroll_far(page)
    y = page.evaluate("scrollY")
    assert y > 5000
    cid = card_in_view(page)
    page.click(f'#grid .card[data-id="{cid}"]')
    page.click("#dFav")                       # ♥
    page.click("#detail [data-close]")        # fermer avec la croix
    page.wait_for_timeout(300)
    assert abs(page.evaluate("scrollY") - y) < 2
    assert page.locator(f'#grid .card[data-id="{cid}"] .heart').count() == 1
    assert page.locator("#grid .card").count() >= 300          # la liste n'a pas été recoupée


def test_hiding_an_article_removes_only_its_card(page):
    scroll_far(page)
    y = page.evaluate("scrollY")
    n = page.locator("#grid .card").count()
    cid = card_in_view(page)
    page.click(f'#grid .card[data-id="{cid}"]')
    page.click('#dStatus button[data-v="skip"]')   # « Pas pour moi » (masqué par défaut)
    page.click("#scrim", position={"x": 10, "y": 10})   # fermer en touchant le fond
    page.wait_for_timeout(300)
    assert page.locator(f'#grid .card[data-id="{cid}"]').count() == 0
    assert page.locator("#grid .card").count() == n - 1
    assert abs(page.evaluate("scrollY") - y) < 2


def test_changing_filters_starts_from_top_but_closing_them_unchanged_does_not(page):
    scroll_far(page, 150)
    y = page.evaluate("scrollY")
    page.evaluate("document.querySelector('#openFilters').click()")
    page.click("#filters [data-close]")
    page.wait_for_timeout(200)
    assert abs(page.evaluate("scrollY") - y) < 2       # rien changé : on ne bouge pas
    page.evaluate("document.querySelector('#openFilters').click()")
    page.select_option("#sort", "brand")
    page.click("#filters [data-close]")
    page.wait_for_timeout(200)
    assert page.evaluate("scrollY") == 0               # nouveau tri : on repart du haut
