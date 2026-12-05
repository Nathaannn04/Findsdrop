# FindsDrop

Les trouvailles Hacoo de 5 canaux Telegram (**Links Hacoo Crew**, **Hacoo Links VIP**, **Vamos Hacoo Links**, **LINKS HACCO**, **Yepexpress**), triées par catégorie, avec photo, dans une appli installable sur iPhone.

## Comment ça marche

```
Telegram (pages publiques t.me/s/… + API Telegram pour Links Hacoo Crew, Yepexpress et LINKS HACCO)
        │  tous les matins à 7 h 30 (Paris), GitHub lance le robot → en ligne vers 8 h
        ▼
scraper/scrape.py ──► site/data.json + site/img/   (annonces du dernier mois, classées)
        │
        ▼
GitHub Pages publie le dossier site/  ──►  l'appli sur ton iPhone
```

| Fichier | Rôle |
|---|---|
| `config.json` | **Les réglages** : canaux, nombre de mois, catégories, mots exclus, marques. C'est le fichier à modifier en premier. |
| `scraper/scrape.py` | Le robot : lit les canaux, range les articles, télécharge les photos. |
| `scraper/tg_api.py` | Lecture des canaux sans page web (via ton compte Telegram, secrets GitHub `TG_API_ID`, `TG_API_HASH`, `TG_SESSION`). |
| `scraper/tg_login.py` | À lancer une seule fois pour créer la clé `TG_SESSION`. |
| `site/` | L'application (HTML, CSS, JavaScript) + logo et icônes. |
| `.github/workflows/update.yml` | L'automatisation : quand et comment le robot tourne. |
| `tests/` | Les tests qui vérifient le robot avant chaque mise à jour. |

## Modifier quelque chose

- **Ajouter un mot à une catégorie** : dans `config.json`, ajoute le mot espagnol dans la liste `words` de la catégorie.
- **Ajouter un canal** : ajoute une ligne dans `channels` (`"source": "api"` si sa page t.me/s/… est vide ou si c'est un groupe ; options expliquées dans `_aide_channels`).
- **Changer l'heure de mise à jour** : modifie les 2 lignes `cron` dans `.github/workflows/update.yml` **et** les 2 tests de l'étape « Vérifier l'heure de Paris ». L'heure y est en UTC : 6 h 30 UTC = 7 h 30 à Paris l'hiver, 5 h 30 UTC = 7 h 30 l'été.
- **Lancer une mise à jour tout de suite** : onglet *Actions* → *Mise à jour FindsDrop* → *Run workflow*.

## Lancer le robot sur un ordinateur (facultatif)

```bash
pip install -r requirements.txt
python -m pytest -q tests          # vérifie que tout va bien
python scraper/scrape.py --out site
python -m http.server --directory site 8000   # puis ouvre http://localhost:8000
```

## Bon à savoir

- GitHub met en pause les tâches automatiques d'un projet qui n'a reçu aucune modification depuis 60 jours. Il prévient par e-mail : un clic suffit pour les réactiver.
- Tes favoris et statuts sont stockés sur ton téléphone uniquement (pas sur GitHub).
