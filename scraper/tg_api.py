"""FindsDrop — lecture des canaux qui ne s'ouvrent pas sur le web.

Certains canaux (Yepexpress) ont coupé leur page web t.me/s/…, et les groupes
(LINKS HACCO) n'en ont jamais. Pour eux, le robot se connecte à Telegram avec
le compte de Nathan, via l'API officielle (bibliothèque Telethon), en lecture
seule : il ne poste rien, ne rejoint rien, ne lit rien d'autre que ces canaux.

Les trois clés viennent des « secrets » GitHub (jamais écrites dans le code) :
    TG_API_ID, TG_API_HASH  -> my.telegram.org
    TG_SESSION              -> créée une fois avec scraper/tg_login.py
Sans ces clés, les canaux « api » sont simplement ignorés (le reste marche).
"""
from __future__ import annotations

import asyncio
import datetime as dt
import os
import re
import sys

URL_RE = re.compile(r"https?://\S+")
ENV = ("TG_API_ID", "TG_API_HASH", "TG_SESSION")


def available() -> bool:
    """True si les 3 secrets sont là et que Telethon est installé."""
    if not all(os.environ.get(k) for k in ENV):
        return False
    try:
        import telethon  # noqa: F401
    except ImportError:
        return False
    return True


def _client():
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    return TelegramClient(StringSession(os.environ["TG_SESSION"]), int(os.environ["TG_API_ID"]),
                          os.environ["TG_API_HASH"], device_model="FindsDrop robot",
                          flood_sleep_threshold=300, request_retries=6)


# ------------------------------------------------------------ conversion ----
def _links(msg) -> list[str]:
    """Tous les liens d'un message : ceux écrits en clair et ceux cachés derrière un mot."""
    out = []
    try:
        for ent, txt in msg.get_entities_text():
            url = getattr(ent, "url", None) or (txt if txt.startswith("http") else None)
            if url and url not in out:
                out.append(url)
    except Exception:  # entités illisibles : on se rabat sur le texte
        pass
    for u in URL_RE.findall(msg.message or ""):
        if u not in out:
            out.append(u)
    return out


def _has_picture(msg) -> bool:
    return bool(getattr(msg, "photo", None) or getattr(getattr(msg, "document", None), "thumbs", None))


def to_records(ch: str, messages: list) -> list[dict]:
    """Transforme les messages Telethon en messages FindsDrop (même format que
    la lecture web). Les albums (plusieurs photos envoyées d'un coup) sont
    regroupés : un seul message, la liste de ses photos dans l'ordre."""
    groups: dict = {}
    order = []
    for m in messages:
        key = ("g", m.grouped_id) if getattr(m, "grouped_id", None) else ("m", m.id)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(m)
    out = []
    for key in order:
        ms = sorted(groups[key], key=lambda x: x.id)
        cap = next((x for x in ms if (x.message or "").strip()), ms[0])
        pics = [x for x in ms if _has_picture(x)]
        refs = [f"tg:{ch}:{x.id}" for x in pics]
        out.append({"ch": ch, "num": cap.id, "date": cap.date.astimezone(dt.timezone.utc).isoformat(),
                    "text": cap.message or "", "links": [u for x in ms for u in _links(x)],
                    "photo": refs[0] if refs else None, "photos": refs, "nums": [x.id for x in pics]})
    return out


# ---------------------------------------------------------------- lecture ----
async def _crawl(channels: list[dict], since_of) -> dict:
    res = {}
    async with _client() as client:
        for c in channels:
            try:
                ent = await client.get_entity(c["id"])
                since = since_of(c)
                msgs = []
                async for m in client.iter_messages(ent, wait_time=0.5):
                    if m.date < since:
                        break
                    if getattr(m, "action", None):  # « X a rejoint », épinglages…
                        continue
                    msgs.append(m)
                res[c["id"]] = to_records(c["id"], msgs)
                print(f"  {c['id']} (API) : {len(msgs)} messages → {len(res[c['id']])} annonces")
            except Exception as e:  # un canal en panne ne bloque pas les autres
                print(f"  ! {c['id']} (API) : {type(e).__name__} : {e}", file=sys.stderr)
                res[c["id"]] = None
    return res


def crawl(channels: list[dict], since_of) -> dict:
    """{canal: [messages] ou None si la lecture a échoué}."""
    return asyncio.run(_crawl(channels, since_of))


# ----------------------------------------------------------------- photos ----
def _best_size(sizes, width: int):
    """La plus petite version de la photo qui fait au moins `width` px de large."""
    sized = [s for s in sizes or [] if getattr(s, "w", 0) and getattr(s, "type", None)
             and type(s).__name__ != "PhotoPathSize"]
    if not sized:
        return None
    big = [s for s in sized if s.w >= width]
    return min(big, key=lambda s: s.w) if big else max(sized, key=lambda s: s.w)


async def _download(refs: list[str], width: int, workers: int) -> dict:
    by_ch: dict[str, list[int]] = {}
    for r in refs:
        _, ch, num = r.split(":")
        by_ch.setdefault(ch, []).append(int(num))
    out: dict[str, bytes] = {}
    sem = asyncio.Semaphore(workers)
    async with _client() as client:
        for ch, nums in by_ch.items():
            ent = await client.get_entity(ch)
            msgs = []
            for i in range(0, len(nums), 100):  # 100 messages par demande
                msgs += [m for m in await client.get_messages(ent, ids=nums[i:i + 100]) if m]

            async def one(m):
                async with sem:
                    try:
                        sizes = m.photo.sizes if m.photo else (m.document.thumbs if m.document else None)
                        best = _best_size(sizes, width)
                        if best is None:  # pas de miniature (sans ça, on téléchargerait une vidéo entière)
                            return
                        # on passe le « type » de la taille (« x », « y »…) : Telethon ignore
                        # silencieusement les tailles « progressives » passées comme objet
                        data = await client.download_media(m, file=bytes, thumb=best.type)
                        if data:
                            out[f"tg:{ch}:{m.id}"] = data
                        else:
                            print(f"  ! photo {ch}/{m.id} : vide", file=sys.stderr)
                    except Exception as e:
                        print(f"  ! photo {ch}/{m.id} : {e}", file=sys.stderr)
            await asyncio.gather(*(one(m) for m in msgs))
    return out


def download_photos(refs: list[str], width: int = 360, workers: int = 6) -> dict:
    """{ "tg:canal:id": octets de l'image } pour les photos demandées."""
    if not refs:
        return {}
    return asyncio.run(_download(refs, width, workers))
