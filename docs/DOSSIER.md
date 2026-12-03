# FindsDrop — dossier projet

> Mémoire de référence du projet. À lire **avant** toute intervention. À mettre à jour **après** chaque changement notable (section 11 + date en bas).
> Dernière mise à jour : 3 décembre 2026 — version en production : V1.

---

## 1. En une phrase

Appli web installable sur iPhone (PWA) qui affiche, avec photo et par catégorie, les articles Hacoo postés sur deux canaux Telegram publics, mise à jour automatiquement par un robot Python qui tourne sur GitHub le lundi et le jeudi à 6 h (heure de Paris).

## 2. Contexte et propriétaire

- **Propriétaire** : Nathan Guyot, étudiant Master MAE (contrôle de gestion), IAE de Brest. **Débutant en code et en terminal**, Excel intermédiaire. Objectif double : un outil utile **et apprendre le métier de développeur**.
- **Façon de travailler attendue** : Claude est « le cerveau de l'équipe » : il propose, pose des questions courtes quand un choix est vraiment à Nathan, code, teste, déploie, puis **explique simplement ce qu'il a fait** (analogies gestion/Excel bienvenues, étapes numérotées pour les manipulations). Français. Dire quand on n'est pas sûr.
- **Besoin d'origine** : les canaux postent des dizaines de liens par jour ; trouver un jogging encore dispo en M demandait d'ouvrir des centaines de liens un par un.

## 3. Liens utiles

| Quoi | Adresse |
|---|---|
| Appli (production) | https://nathaannn04.github.io/Findsdrop/ |
| Dépôt GitHub (public) | https://github.com/Nathaannn04/Findsdrop — attention au **F majuscule** |
| Exécutions du robot | https://github.com/Nathaannn04/Findsdrop/actions |
| Réglage Pages | Settings → Pages → Source = **GitHub Actions** (déjà fait) |
| Canaux sources | https://t.me/s/linkscrewfinds (Links Hacoo Crew) · https://t.me/s/hacoolinksvip (Hacoo Links VIP) |
| Anciens livrables (V0, obsolètes) | Sheet « Joggings Telegram — à vérifier sur Hacoo », galerie « Joggings — galerie », aperçu « FindsDrop — aperçu » (artifacts claude.ai) |

## 4. Décisions prises (et pourquoi)

| Décision | Raison |
|---|---|
| **Option A : GitHub Actions + GitHub Pages** (plutôt que tout dans Claude) | Gratuit, tourne même ordi éteint, vraie compétence dev ; Claude ne peut pas lire Telegram depuis une page publiée (CSP) ni depuis son bac à sable cloud. |
| **Source = pages web publiques `t.me/s/<canal>`** | Pas de compte, pas d'API key, pas d'export Telegram (l'export impose 24 h d'attente). |
| **iPhone d'abord**, PC plus tard | Choix de Nathan : usage principal au téléphone (le lien ouvre directement l'appli Hacoo). |
| Nom **FindsDrop**, logo **cintre + avion en papier, noir sur fond blanc** | Choix de Nathan (logo original, pas les logos déposés Telegram/Hacoo). |
| **Style épuré type iOS** (police système, gris #f2f2f7, segmented controls, tab bar floutée) | Demande de Nathan. Pastille « Nouveau » et bouton filtres : **fond blanc, noir**. |
| **5 mois** d'historique, **marques/mots « femme » exclus** | Demande de Nathan (« pas de marques de meufs », liens trop vieux souvent morts). |
| Taille visée **M**, budget **60 €** | Critères de Nathan. **Non automatisables** : prix et stock ne sont visibles que dans l'appli Hacoo (site web = « télécharge l'app »). |
| Mise à jour **lundi + jeudi 6 h Paris** | Demande de Nathan. GitHub ne connaît que l'UTC → 2 crons + job de contrôle (voir §8). |
| Pas de vérification de stock automatique | Hacoo n'expose rien sur le web ; contourner l'app = fragile + contraire à ses conditions. Nathan vérifie dans l'app, l'outil réduit la liste. |

## 5. Architecture

```
t.me/s/linkscrewfinds ─┐
t.me/s/hacoolinksvip ──┤  GitHub Actions (lun + jeu 6 h Paris, push, bouton manuel)
                       ▼
        scraper/scrape.py  ──►  site/data.json  +  site/img/<canal>_<id>.jpg
          (lit, filtre,           (généré à chaque run, NON versionné)
           classe, dédoublonne,
           miniatures 360 px)
                       ▼
        actions/upload-pages-artifact → deploy-pages
                       ▼
        https://nathaannn04.github.io/Findsdrop/  (PWA : index.html + app.js + style.css + sw.js)
                       ▼
        iPhone (Safari → Partager → Sur l'écran d'accueil). Favoris/statuts en localStorage.
```

## 6. Fichiers du dépôt

| Fichier | Rôle |
|---|---|
| `config.json` | **Tous les réglages** (canaux, mois, pages max, mots/marques exclus, catégories, marques multi-mots). Premier fichier à modifier. |
| `scraper/scrape.py` | Robot (≈270 lignes). `python scraper/scrape.py --out site [--no-images]` |
| `scraper/render_icons.py` | `site/icons/logo.svg` → PNG 64/180/192/512 (Playwright + Pillow, à lancer en local). |
| `site/index.html` `app.js` `style.css` | L'appli (vanilla JS, aucune dépendance). |
| `site/sw.js` | Service worker : app = cache puis réseau, `data.json` = réseau d'abord, `img/` = cache. Cache `findsdrop-v1`. |
| `site/manifest.webmanifest` + `site/icons/` | Installation PWA, icône iPhone = `icon-180.png`. |
| `.github/workflows/update.yml` | Jobs `check` → `build` → `deploy`. |
| `tests/test_scrape.py` + `tests/fixtures/` | 6 tests pytest ; fixtures = 3 vraies pages t.me + `all_messages.json` (8 359 messages réels, juil.→déc. 2026). |
| `requirements.txt` | requests, beautifulsoup4, Pillow, pytest (versions figées). |
| `.gitignore` | Exclut `site/data.json` et `site/img/` (générés). |
| `docs/DOSSIER.md` | Ce dossier (copie aussi dans le Projet claude.ai « findsdrop »). |
| `CLAUDE.md` | Consignes courtes lues automatiquement par Claude Code. |

## 7. Le robot (`scraper/scrape.py`)

1. **Collecte** `crawl_channel` : `GET t.me/s/<canal>` puis `?before=<id>` (lien `a.tme_messages_more[data-before]`), 20 messages/page (moins si albums). Arrêt quand le message le plus récent de la page est plus vieux que `months`, ou plus de page suivante, ou `max_pages_per_channel` (600). Pause 0,4 s par page, 5 essais avec attente exponentielle (429/5xx).
2. **Lecture** `parse_page` (BeautifulSoup) : `div.tgme_widget_message[data-post]` → id, `time[datetime]`, texte, liens `onlyaff.app|hacoo.`, 1ʳᵉ photo (`.tgme_widget_message_photo_wrap` / `video_thumb` / `link_preview_image`, URL dans `style="background-image:url('…')"`, CDN `cdn*.telesco.pe`).
3. **Titre** `first_line` : 1ʳᵉ ligne sans URL, parenthèses, « Nuevo link », émojis.
4. **Exclusion** : regex `exclude_words` ou `exclude_brands` sur le **texte entier**. Messages sans lien Hacoo ignorés.
5. **Catégorie** `categorize` (sur le titre) : 1er passage = `words` de chaque catégorie **dans l'ordre du config** (1ʳᵉ qui matche gagne → l'ordre compte : shorts avant joggings, ensembles avant joggings, etc.) ; 2e passage = `late_words` (noms de modèles de baskets : Samba, Air Force, Jordan… uniquement si aucun type n'est écrit) ; sinon `autres`.
6. **Marque** `brand_of` : saute les mots descriptifs (`DESCRIPTORS` + mots des catégories, pluriels compris), cherche une marque multi-mots de `config.brands` (`"Nom affiché"` ou `"Nom=regex"`), sinon 1er mot (MAJUSCULES > 3 lettres → Capitalisé).
7. **Dédoublonnage** : clé = `catégorie|titre en minuscules` ; on garde le post **le plus récent** (les reposts « Nuevo link » remplacent les liens morts), `n` = nombre de posts, `first` = 1ʳᵉ date.
8. **Photos** `save_thumbs` : 8 en parallèle, 360 px de large, recadrage max 4:5, JPEG q74 ; réutilise les fichiers existants (cache GitHub `photos-*`), supprime ceux qui ne servent plus.

**Dernier run réel (GitHub, 3 déc. 2026)** : 8 263 messages → 442 sans lien, 678 exclus → **2 599 articles**, 2 593 photos, ≈ 8 min. Sur l'historique de test : < 1 % en « Autres ».

### Format `site/data.json`
```json
{ "updated": "2026-12-03T05:00+00:00", "since": "2026-07-03",
  "channels": [{"id":"linkscrewfinds","name":"Links Hacoo Crew"}, …],
  "categories": [{"key":"chaussures","label":"Chaussures"}, …, {"key":"autres","label":"Autres"}],
  "stats": {"messages":8263,"sans_lien":442,"exclus":678,"articles":2599,"photos":2593},
  "items": [{ "id":"linkscrewfinds_23770", "ch":"linkscrewfinds", "t":"Conjunto Supreme x Umbro",
              "m":"Supreme", "c":"ensembles", "d":"2026-12-02", "l":"<lien principal>",
              "o":["<autres pièces>"], "post":"https://t.me/linkscrewfinds/23770",
              "n":1, "first":"…(si n>1)", "img":"img/linkscrewfinds_23770.jpg" | null }] }
```
Les ids d'articles = clés des favoris côté téléphone : **ne pas changer leur format** sans migration.

### Catégories (ordre = priorité)
chaussures · sacs · lunettes · tech (High-tech et beauté) · souslinge · debardeurs · shorts · ensembles · joggings · pantalons · vestes · pulls · tshirts · accessoires · (autres)

## 8. Automatisation (`.github/workflows/update.yml`)

- **Déclencheurs** : `schedule` (`0 4 * * 1,4` et `0 5 * * 1,4`), `workflow_dispatch` (bouton *Run workflow*), `push` sur `main` (relance un run complet ≈ 8 min, **sauf** si le commit ne touche que des `.md` ou `docs/`).
- **Job `check`** : `TZ=Europe/Paris date +%z` → `+0100` (hiver) garde le cron 5 h UTC, `+0200` (été) garde 4 h UTC ; l'autre run s'arrête en quelques secondes (normal). Push/manuel = toujours lancé.
- **Job `build`** : checkout → Python 3.12 (cache pip) → `pytest` (**si un test échoue, rien n'est publié**, l'ancienne version reste) → cache `site/img` → robot → configure/upload Pages.
- **Job `deploy`** : `actions/deploy-pages@v4`.
- **Pièges** : GitHub peut retarder un cron de 5–30 min ; met les crons en pause après **60 jours sans commit** (e-mail, 1 clic pour réactiver).

## 9. L'appli (PWA)

- **Onglets** (tab bar) : Découvrir · Nouveautés (posté < 7 j avant `updated`) · Ma sélection (♥ et « Dispo en M », segmented Tous/♥/Dispo, bouton *Copier la liste*).
- **En-tête** : logo, grand titre, nombre d'articles + date de mise à jour, recherche (sans accents, titre + marque), catégories en pastilles défilantes avec compteurs, bouton filtres (rond blanc, traits noirs, badge = nb de filtres actifs).
- **Feuille Filtres** : masquer les écartés (par défaut oui), tri (récents / marque / plus repostés), 60 marques les plus fréquentes de la catégorie.
- **Fiche article** (bottom sheet, glisser vers le bas pour fermer) : photo, catégorie, titre, marque · date · canal · reposts, **Ouvrir dans Hacoo**, statut (Dispo en M / Pas dispo / Pas pour moi), ♥, autres pièces d'un ensemble, lien du post Telegram.
- **Stockage** : `localStorage['findsdrop-v1'] = { "<id>": {"f":true, "s":"ok|no|skip"} }`, par appareil (pas de synchro).
- **Performance** : rendu par paquets de 48 + IntersectionObserver, images `loading=lazy`.
- **Design (tokens)** : fond `#f2f2f7`/`#000`, cartes `#fff`/`#1c1c1e`, accent `#007aff`, vert `#34c759`, rouge `#ff3b30`, rayon 14 px, police `-apple-system`. Mode sombre automatique.

## 10. Méthode de travail pour Claude (important)

- **Copie locale** : le dossier `/home/claude/findsdrop` peut ne plus exister d'une session à l'autre → `add_repo` (owner `Nathaannn04`, repo `findsdrop`, accès push) puis cloner. Remote : `https://github.com/Nathaannn04/Findsdrop`.
- **Avant de pousser** : `python -m pytest -q tests` ; pour l'appli, tester en local (`python -m http.server --directory site`) avec Playwright en profil « iPhone 13 » et vérifier l'absence d'erreur JS ; montrer une capture à Nathan si c'est visuel.
- **Pousser** : `git -c push.negotiate=true push origin main` (un premier échec « commit_refs_rules » s'est résolu au 2e essai). Messages de commit en français.
- **Suivre un run** : `gh api repos/Nathaannn04/Findsdrop/actions/runs?per_page=3` puis `…/runs/<id>/jobs` ; logs via `…/actions/jobs/<job>/logs` **seulement une fois le job terminé** ; relancer : `gh api -X POST …/actions/workflows/update.yml/dispatches -f ref=main`. L'API Pages (`/pages`) est **bloquée** par le proxy → les réglages GitHub se font par Nathan.
- **Le bac à sable de Claude n'accède pas à t.me** (liste blanche). Pour des pages de test, utiliser le navigateur intégré de l'appli Claude sur l'ordi de Nathan (`fetch('/s/<canal>')` depuis un onglet t.me) ; les sorties > 1 Mo de l'outil JS doivent être découpées.
- **Artifacts claude.ai** : images distantes bloquées (CSP) → n'importe quelle image doit être un fichier de l'artifact.
- **Toujours** : expliquer en français simple ce qui a changé et pourquoi, sans jargon non expliqué ; ne pas pousser une modif visuelle sans validation si elle change le style choisi par Nathan.

## 11. Limites connues et risques

- Stock, prix, tailles : invisibles hors appli Hacoo → vérification manuelle par Nathan.
- Classement par mots-clés espagnols : quelques erreurs possibles ; corriger dans `config.json` (ajouter un mot, réordonner).
- Une grande partie des articles sont des **répliques de marques** : achat/import de contrefaçon = délit douanier en France (saisie + amende). Partager le lien **entre amis seulement** ; une diffusion publique peut entraîner une plainte de marque et la fermeture du site par GitHub.
- Dépôt et site **publics** (requis pour Pages gratuit). Le site est indexable par Google tant qu'on n'ajoute pas `noindex` (proposé, pas encore fait).
- Si Telegram bloque un jour les serveurs GitHub (429 répétés) : le run échoue, l'ancienne version reste en ligne ; plan B = lancer le robot en local.

## 12. Idées / prochaines étapes (backlog)

1. `<meta name="robots" content="noindex">` + `robots.txt` (proposé à Nathan, en attente de réponse).
2. Version **PC** confortable + **synchronisation des favoris** entre téléphone et ordi (nécessite un stockage partagé : Gist, Supabase, base d'un artifact…).
3. Alerte « nouveautés » sur marques favorites (notification ou résumé e-mail après chaque run).
4. Filtre par canal ; tri par prix si un jour le prix apparaît dans les annonces.
5. Skill « design Apple » à proposer une fois le style validé dans la durée.
6. Collecte incrémentale (ne relire que les nouveaux messages) si les runs deviennent longs.

## 13. Historique

| Date | Étape |
|---|---|
| 2 déc. 2026 | Besoin exprimé (joggings dispo). Export Telegram bloqué 24 h → passage par `t.me/s`. Hacoo = app only. V0 : Sheet de 316 joggings + galerie photo (artifacts). |
| 3 déc. 2026 | Choix option A, iPhone, nom FindsDrop. Robot + appli PWA + logo + tests + workflow. Dépôt créé, autorisation GitHub de Claude, Pages activé. **V1 en ligne** (2 599 articles). Logo passé en noir sur blanc. Planning lundi + jeudi 6 h Paris. Dossier projet + instructions du Projet + `CLAUDE.md`. |
