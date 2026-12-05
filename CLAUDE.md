# FindsDrop — consignes pour Claude

Lis d'abord `docs/DOSSIER.md` (architecture, décisions, méthode de travail, pièges). Mets-le à jour après tout changement notable (sections concernées + « Historique » + date).

- Propriétaire : Nathan, débutant en code. Réponds en **français**, explique simplement ce que tu changes et pourquoi, étapes numérotées pour ce qu'il doit faire lui-même.
- Réglages = `config.json` (catégories : l'ordre compte, la 1ʳᵉ qui matche gagne). Robot = `scraper/scrape.py`. Appli = `site/` (vanilla JS, aucune dépendance).
- Ne change pas le format des `id` d'articles (`<canal>_<numéro>`) : ce sont les clés des favoris stockés sur les téléphones.
- Avant chaque push : `python -m pytest -q tests`. Pour l'appli : test local avec Playwright en profil « iPhone 13 », zéro erreur JS.
- Push : `git -c push.negotiate=true push origin main`. Tout push hors `.md`/`docs/` relance le robot (≈ 12 min) puis publie.
- Canaux `source: api` (Links Hacoo Crew, Yepexpress, LINKS HACCO) = compte Telegram de Nathan via les secrets `TG_API_ID`, `TG_API_HASH`, `TG_SESSION`. Ne jamais afficher, demander ni écrire ces valeurs.
- Style validé par Nathan : épuré type iOS ; logo, pastille « Nouveau » et bouton filtres en noir sur blanc. Ne pas le changer sans son accord.
