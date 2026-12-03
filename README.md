# FindsDrop

Les trouvailles Hacoo des canaux Telegram **Links Hacoo Crew** et **Hacoo Links VIP**, triées par catégorie, avec photo, dans une appli installable sur iPhone.

## Comment ça marche

```
Telegram (pages publiques t.me/s/…)
        │  lundi et jeudi à 6 h (Paris), GitHub lance le robot
        ▼
scraper/scrape.py ──► site/data.json + site/img/   (annonces des 5 derniers mois, classées)
        │
        ▼
GitHub Pages publie le dossier site/  ──►  l'appli sur ton iPhone
```

| Fichier | Rôle |
|---|---|
| `config.json` | **Les réglages** : canaux, nombre de mois, catégories, mots exclus, marques. C'est le fichier à modifier en premier. |
| `scraper/scrape.py` | Le robot : lit les canaux, range les articles, télécharge les photos. |
| `site/` | L'application (HTML, CSS, JavaScript) + logo et icônes. |
| `.github/workflows/update.yml` | L'automatisation : quand et comment le robot tourne. |
| `tests/` | Les tests qui vérifient le robot avant chaque mise à jour. |

## Modifier quelque chose

- **Ajouter un mot à une catégorie** : dans `config.json`, ajoute le mot espagnol dans la liste `words` de la catégorie.
- **Ajouter un canal** : ajoute une ligne dans `channels`.
- **Changer les jours de mise à jour** : modifie les lignes `cron` dans `.github/workflows/update.yml` (les jours sont à la fin : 1 = lundi, 4 = jeudi). L'heure y est en UTC : 5 h UTC = 6 h à Paris l'hiver, 4 h UTC = 6 h l'été.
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
