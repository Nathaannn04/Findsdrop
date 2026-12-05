"""Connexion du robot à Telegram — à lancer UNE seule fois, par toi.

    pip install telethon
    python scraper/tg_login.py

Le script demande ton api_id et ton api_hash (my.telegram.org), ton numéro,
puis le code que Telegram t'envoie (et ton mot de passe s'il y a la double
authentification). Il affiche ensuite une longue « clé de session » à coller
dans le secret GitHub TG_SESSION.

ATTENTION : cette clé donne accès à ton compte Telegram. Ne la partage avec
personne (ni dans un chat, ni dans un fichier du dépôt). Si elle fuit :
Telegram → Paramètres → Appareils → « FindsDrop robot » → Terminer la session.
"""
from telethon.sessions import StringSession
from telethon.sync import TelegramClient

api_id = int(input("api_id (chiffres) : ").strip())
api_hash = input("api_hash : ").strip()

with TelegramClient(StringSession(), api_id, api_hash, device_model="FindsDrop robot") as client:
    me = client.get_me()
    print(f"\nConnecté en tant que {me.first_name}.")
    print("\nCopie TOUTE la ligne ci-dessous dans le secret GitHub TG_SESSION :\n")
    print(client.session.save())
    print("\n(Ne la colle nulle part ailleurs.)")
