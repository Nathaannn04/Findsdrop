# FindsDrop — dossier projet

> Mémoire de référence du projet. À lire **avant** toute intervention. À mettre à jour **après** chaque changement notable (section 11 + date en bas).
> Dernière mise à jour : 5 décembre 2026 — version en production : V2 (5 canaux, mise à jour quotidienne).

---

## 1. En une phrase

Appli web installable sur iPhone (PWA) qui affiche, avec photo et par catégorie, les articles Hacoo du dernier mois postés sur cinq canaux Telegram, mise à jour automatiquement par un robot Python qui tourne sur GitHub tous les matins (lancé à 7 h 30, en ligne vers 8 h, heure de Paris).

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
| Canaux sources (web) | https://t.me/s/hacoolinksvip (Hacoo Links VIP) · https://t.me/s/hacoo_hacco_links_enlaces (Vamos Hacoo Links) |
| Canaux sources (API) | https://t.me/linkscrewfinds (Links Hacoo Crew, page web désactivée le 5 déc.) · https://t.me/yepexpress (Yepexpress, page web désactivée) · https://t.me/haccocutylinks (LINKS HACCO, groupe en mode diffusion) |
| Secrets GitHub | Settings → Secrets and variables → Actions : `TG_API_ID`, `TG_API_HASH`, `TG_SESSION` (compte Telegram perso de Nathan) |
| Anciens livrables (V0, obsolètes) | Sheet « Joggings Telegram — à vérifier sur Hacoo », galerie « Joggings — galerie », aperçu « FindsDrop — aperçu » (artifacts claude.ai) |

## 4. Décisions prises (et pourquoi)

| Décision | Raison |
|---|---|
| **Option A : GitHub Actions + GitHub Pages** (plutôt que tout dans Claude) | Gratuit, tourne même ordi éteint, vraie compétence dev ; Claude ne peut pas lire Telegram depuis une page publiée (CSP) ni depuis son bac à sable cloud. |
| **Source = pages web publiques `t.me/s/<canal>`** | Pas de compte, pas d'API key, pas d'export Telegram (l'export impose 24 h d'attente). |
| **iPhone d'abord**, PC plus tard | Choix de Nathan : usage principal au téléphone (le lien ouvre directement l'appli Hacoo). |
| Nom **FindsDrop**, logo **cintre + avion en papier, noir sur fond blanc** | Choix de Nathan (logo original, pas les logos déposés Telegram/Hacoo). |
| **Style épuré type iOS** (police système, gris #f2f2f7, segmented controls, tab bar floutée) | Demande de Nathan. Pastille « Nouveau » et bouton filtres : **fond blanc, noir**. |
| **1 mois** d'historique pour tous les canaux (5 mois jusqu'au 5 déc.), **marques/mots « femme » exclus** | Demande de Nathan (« pas de marques de meufs », liens trop vieux souvent morts ; 1 mois depuis l'ajout des 3 canaux, Yepexpress seul ≈ 165 articles/jour). Réglage `months` de `config.json`. |
| Taille visée **M**, budget **60 €** | Critères de Nathan. **Non automatisables** : prix et stock ne sont visibles que dans l'appli Hacoo (site web = « télécharge l'app »). |
| Mise à jour **tous les matins, en ligne vers 8 h** (lancement 7 h 30 Paris) | Demande de Nathan (5 déc., avant : lundi + jeudi 6 h). GitHub ne connaît que l'UTC → 2 crons + job de contrôle (voir §8). Lancement 30 min avant car le robot met ≈ 12 min et GitHub démarre avec 5–20 min de retard. |
| **API Telegram (Telethon) avec le compte perso de Nathan** pour Yepexpress et LINKS HACCO | Yepexpress a coupé sa page t.me/s ; un groupe n'en a jamais. Choix de Nathan : compte perso plutôt qu'un 2e compte (risque faible de limitation accepté). Lecture seule, 1 fois/jour. |
| **Links Hacoo Crew passé en API** (5 déc.) | Le canal a désactivé sa page t.me/s le 5 déc. (run du jour : 0 message). Les ids restent `linkscrewfinds_<n°>` (même numérotation dans l'API) → favoris conservés. Filet de sécurité : tout canal « web » dont la page devient vide est lu par l'API automatiquement. |
| Canaux « web » toujours relus en entier (pas d'incrémental) | Les messages supprimés (liens morts) disparaissent ainsi de l'appli. Un run quotidien de ≈ 12 min reste gratuit (dépôt public). |
| Pas de vérification de stock automatique | Hacoo n'expose rien sur le web ; contourner l'app = fragile + contraire à ses conditions. Nathan vérifie dans l'app, l'outil réduit la liste. |

## 5. Architecture

```
t.me/s/hacoolinksvip ───────┐  web (pages publiques)
t.me/s/hacoo_hacco_links… ──┤
linkscrewfinds ─────────────┤  API Telegram (Telethon, compte de Nathan, secrets GitHub)
yepexpress ─────────────────┤
haccocutylinks (groupe) ────┤
                            ▼   GitHub Actions (tous les jours 7 h 30 Paris, push, bouton manuel)
        scraper/scrape.py (+ tg_api.py) ──►  site/data.json  +  site/img/<canal>_<id>.jpg
          (lit, découpe, décode, filtre,       (généré à chaque run, NON versionné)
           classe, dédoublonne, miniatures 360 px ; canal en panne = articles de la veille gardés)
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
| `config.json` | **Tous les réglages** (canaux + leurs options, mois, pages max, mots/marques exclus, catégories `words` espagnol + `words_en` anglais, marques multi-mots). Premier fichier à modifier. |
| `scraper/scrape.py` | Robot (≈400 lignes). `python scraper/scrape.py --out site [--previous <data.json ou URL>] [--no-images]` |
| `scraper/tg_api.py` | Lecture des canaux `source: api` via Telethon (messages + photos). Ignoré proprement si les secrets manquent. |
| `scraper/tg_login.py` | Script à lancer **une fois par Nathan** (Codespaces) pour créer la clé `TG_SESSION`. |
| `scraper/render_icons.py` | `site/icons/logo.svg` → PNG 64/180/192/512 (Playwright + Pillow, à lancer en local). |
| `site/index.html` `app.js` `style.css` | L'appli (vanilla JS, aucune dépendance). |
| `site/sw.js` | Service worker : app = cache puis réseau, `data.json` = réseau d'abord, `img/` = cache. Cache appli `findsdrop-v2` (**à incrémenter à chaque modif de l'appli**), cache photos `findsdrop-v1-img` (fixe). |
| `site/manifest.webmanifest` + `site/icons/` | Installation PWA, icône iPhone = `icon-180.png`. |
| `.github/workflows/update.yml` | Jobs `check` → `build` → `deploy`. |
| `tests/test_app_ui.py` | 3 tests de l'appli sur écran iPhone 13 (Playwright) : position gardée en fermant une fiche, carte masquée retirée sans saut, filtres. Sautés automatiquement sur GitHub (Playwright non installé). |
| `tests/test_scrape.py` + `tests/fixtures/` | 20 tests pytest ; fixtures = 3 vraies pages t.me + 1 page Vamos reconstruite d'après la vraie structure + `all_messages.json` (8 359 messages réels, juil.→déc. 2026) ; messages API simulés. |
| `requirements.txt` | requests, beautifulsoup4, Pillow, pytest, Telethon (versions figées). |
| `.gitignore` | Exclut `site/data.json` et `site/img/` (générés). |
| `docs/DOSSIER.md` | Ce dossier (copie aussi dans le Projet claude.ai « findsdrop »). |
| `CLAUDE.md` | Consignes courtes lues automatiquement par Claude Code. |

## 7. Le robot (`scraper/scrape.py`)

1. **Collecte** `crawl_channel` : `GET t.me/s/<canal>` puis `?before=<id>` (lien `a.tme_messages_more[data-before]`), 20 messages/page (moins si albums). Arrêt quand le message le plus récent de la page est plus vieux que `months`, ou plus de page suivante, ou `max_pages_per_channel` (600). Pause 0,4 s par page, 5 essais avec attente exponentielle (429/5xx).
2. **Lecture** `parse_page` (BeautifulSoup) : `div.tgme_widget_message[data-post]` → id, `time[datetime]`, texte, liens `onlyaff.app|hacoo.`, 1ʳᵉ photo (`.tgme_widget_message_photo_wrap` / `video_thumb` / `link_preview_image`, URL dans `style="background-image:url('…')"`, CDN `cdn*.telesco.pe`).
3. **Titre** `first_line` : 1ʳᵉ ligne sans URL, parenthèses (prix « (28€) » compris), « Nuevo link », « Errores de precio », ce qui suit un « | » ou « en Hacoo … », émojis.
   - **Canaux API** (`tg_api.py`) : `iter_messages` jusqu'à la date limite du canal ; les albums (même `grouped_id`) sont regroupés en un message avec la liste ordonnée de leurs photos (`photos` = `tg:<canal>:<id>`, `nums` = ids). Liens = URLs du texte + liens cachés derrière un mot.
   - **Découpage** `explode` (option `split_lines`, Yepexpress) : 1 article par ligne contenant un lien Hacoo ; photo n° i ↔ ligne n° i si l'album a autant de photos que de lignes (sinon 1ʳᵉ photo pour tous) ; id = `<canal>_<id de la photo>` (format inchangé ; suffixe `-<rang>` seulement si photos et lignes ne correspondent pas). **Piège Yepexpress** : dans ses posts automatiques (pied « Hac00 channel / viwest14 promo »), l'album est rangé ligne 1, **ligne 10**, ligne 2, …, ligne 9 (vérifié à l'œil dans Telegram sur 3 posts le 5 déc.) → option `last_photo_second`. Les posts écrits à la main sont dans l'ordre normal. Si des photos semblent décalées un jour, revérifier dans web.telegram.org.
   - **Décodage** `decode_line` (Yepexpress) : `aliases` (« N-k » → Nike, « Addz » → Adidas, « N bb » → New Balance…), puis « leet » (0→o, 1→i, 3→e, 7→y, @→a… seulement dans les mots du type « Am1r1 », pas « MA-1 » ni « 90-60 »), puis `strip` (« y » final, « kids », « 46 size »).
4. **Exclusion** : regex `exclude_words` (dont anglais : kids, women, girls, dress, skirt…) ou `exclude_brands` sur le **texte entier** (sur **la ligne** pour un canal découpé). Messages sans lien Hacoo ignorés.
5. **Catégorie** `categorize` (sur le titre) : 1er passage = mots de type **dans la langue du canal** (`words` espagnol, ou `words_en` si `lang: en`) dans l'ordre du config (1ʳᵉ qui matche gagne → l'ordre compte : shorts avant joggings, ensembles avant joggings, etc.) ; 2e = `late_words` (modèles de baskets : Samba, Air Force, Jordan, Prada Cup, Lanvin Curb…) ; 3e = mots de type de l'autre langue ; 4e = même chose sur le reste de l'annonce (« THE NORTH FACE (… forro polar) ») ; sinon `autres`. Attention : en anglais « jersey » = maillot (T-shirts), en espagnol = pull.
6. **Marque** `brand_of` (« Sans marque » pour « Casual sneakers » en anglais) : saute les mots descriptifs (`DESCRIPTORS` + mots des catégories, pluriels compris), cherche une marque multi-mots de `config.brands` (`"Nom affiché"` ou `"Nom=regex"`), sinon 1er mot (MAJUSCULES > 3 lettres → Capitalisé).
7. **Dédoublonnage** : clé = `catégorie|titre en minuscules` (ou `link|<lien>` si `dedupe: link`, Yepexpress dont les titres « Nike sneakers » ne sont pas uniques) ; on garde le post **le plus récent** (les reposts « Nuevo link » remplacent les liens morts), `n` = nombre de posts, `first` = 1ʳᵉ date.
8. **Photos** `save_thumbs` : photos `tg:` téléchargées via l'API (6 en parallèle, plus petite taille ≥ 360 px **passée à Telethon par son type** (« x », « y »…) — passée comme objet, une taille « progressive » est ignorée sans erreur : bug du 5 déc., 1 900 photos manquantes —, seulement celles absentes du cache) ; photos web 8 en parallèle, 360 px de large, recadrage max 4:5, JPEG q74 ; réutilise les fichiers existants (cache GitHub `photos-*`), supprime ceux qui ne servent plus.

9. **Canal en panne** (API en erreur ou secrets absents) : avec `--previous` (le workflow passe l'URL du data.json en ligne), ses articles de la veille sont repris (photos du cache) et `stats.canaux_en_panne` le signale.

**Run réel du 3 déc. 2026 (avant V2)** : 8 263 messages → 442 sans lien, 678 exclus → **2 599 articles**, 2 593 photos, ≈ 8 min. Sur l'historique de test : < 1 % en « Autres ».

### Format `site/data.json`
```json
{ "updated": "2026-12-03T05:00+00:00", "since": "2026-07-03",
  "channels": [{"id":"linkscrewfinds","name":"Links Hacoo Crew"}, …],
  "categories": [{"key":"chaussures","label":"Chaussures"}, …, {"key":"autres","label":"Autres"}],
  "stats": {"messages":8263,"sans_lien":442,"exclus":678,"articles":2599,"photos":2593, "canaux_en_panne":[…si besoin]},
  "items": [{ "id":"linkscrewfinds_23770", "ch":"linkscrewfinds", "t":"Conjunto Supreme x Umbro",
              "m":"Supreme", "c":"ensembles", "d":"2026-12-02", "l":"<lien principal>",
              "o":["<autres pièces>"], "post":"https://t.me/linkscrewfinds/23770",
              "n":1, "first":"…(si n>1)", "img":"img/linkscrewfinds_23770.jpg" | null }] }
```
Les ids d'articles = clés des favoris côté téléphone : **ne pas changer leur format** sans migration.

### Catégories (ordre = priorité)
chaussures · sacs · lunettes · tech (High-tech et beauté) · souslinge · debardeurs · shorts · ensembles · joggings · pantalons · vestes · pulls · tshirts · accessoires · (autres)

## 8. Automatisation (`.github/workflows/update.yml`)

- **Déclencheurs** : `schedule` (`30 5 * * *` et `30 6 * * *` = tous les jours), `workflow_dispatch` (bouton *Run workflow*), `push` sur `main` (relance un run complet ≈ 12 min, **sauf** si le commit ne touche que des `.md` ou `docs/`).
- **Job `check`** : `TZ=Europe/Paris date +%z` → `+0100` (hiver) garde le cron 6 h 30 UTC, `+0200` (été) garde 5 h 30 UTC ; l'autre run s'arrête en quelques secondes (normal). Push/manuel = toujours lancé. Étape « Garder le robot actif » (cron seulement) : `gh api -X PUT …/workflows/update.yml/enable` pour éviter la pause des 60 jours (permission `actions: write` limitée à ce job ; efficacité non garantie par GitHub → surveiller les e-mails).
- **Job `build`** : checkout → Python 3.12 (cache pip) → `pytest` (**si un test échoue, rien n'est publié**, l'ancienne version reste) → cache `site/img` → robot (secrets `TG_*` en variables d'environnement, `--previous` = data.json en ligne) → configure/upload Pages.
- **Job `deploy`** : `actions/deploy-pages@v4`.
- **Pièges** : GitHub peut retarder un cron de 5–30 min ; met les crons en pause après **60 jours sans commit** (e-mail, 1 clic pour réactiver).

## 9. L'appli (PWA)

- **Onglets** (tab bar) : Découvrir · Nouveautés (posté < 7 j avant `updated`) · Ma sélection (♥ et « Dispo en M », segmented Tous/♥/Dispo, bouton *Copier la liste*).
- **En-tête** : logo, grand titre, nombre d'articles + date de mise à jour, recherche (sans accents, titre + marque), catégories en pastilles défilantes avec compteurs, bouton filtres (rond blanc, traits noirs, badge = nb de filtres actifs).
- **Feuille Filtres** : masquer les écartés (par défaut oui), tri (récents / marque / plus repostés), 60 marques les plus fréquentes de la catégorie.
- **Fiche article** (bottom sheet, glisser vers le bas pour fermer) : photo, catégorie, titre, marque · date · canal · reposts, **Ouvrir dans Hacoo**, statut (Dispo en M / Pas dispo / Pas pour moi), ♥, autres pièces d'un ensemble, lien du post Telegram.
- **En-tête** : « N articles · mis à jour aujourd'hui / hier / le dim. 6 déc. à 07:52 » (heure ajoutée en V2).
- **Stockage** : `localStorage['findsdrop-v1'] = { "<id>": {"f":true, "s":"ok|no|skip"} }`, par appareil (pas de synchro).
- **Performance** : rendu par paquets de 48 + IntersectionObserver, images `loading=lazy`.
- **Fermer une fiche ne fait plus remonter la page** (bug corrigé le 5 déc.) : avant, la fermeture reconstruisait toute la liste… avec seulement les 48 premières cartes → retour en haut. Maintenant `syncCard` met à jour **la seule carte** concernée (♥, « Dispo M ») ou la retire si elle ne doit plus s'afficher. La feuille Filtres ne reconstruit la liste (et ne remonte en haut) que si un filtre a changé. **Règle : ne jamais appeler `render()` après une action sur un seul article.**
- **Design (tokens)** : fond `#f2f2f7`/`#000`, cartes `#fff`/`#1c1c1e`, accent `#007aff`, vert `#34c759`, rouge `#ff3b30`, rayon 14 px, police `-apple-system`. Mode sombre automatique.

## 10. Méthode de travail pour Claude (important)

- **Copie locale** : le dossier `/home/claude/findsdrop` peut ne plus exister d'une session à l'autre → `add_repo` (owner `Nathaannn04`, repo `findsdrop`, accès push) puis cloner. Remote : `https://github.com/Nathaannn04/Findsdrop`.
- **Avant de pousser** : `python -m pytest -q tests` (inclut les tests iPhone si Playwright est installé) ; pour l'appli, tester en local (`python -m http.server --directory site`) avec Playwright en profil « iPhone 13 » et vérifier l'absence d'erreur JS ; montrer une capture à Nathan si c'est visuel.
- **Pousser** : `git -c push.negotiate=true push origin main` (un premier échec « commit_refs_rules » s'est résolu au 2e essai). Messages de commit en français.
- **Suivre un run** : `gh api repos/Nathaannn04/Findsdrop/actions/runs?per_page=3` puis `…/runs/<id>/jobs` ; logs via `…/actions/jobs/<job>/logs` **seulement une fois le job terminé** ; relancer : `gh api -X POST …/actions/workflows/update.yml/dispatches -f ref=main`. L'API Pages (`/pages`) est **bloquée** par le proxy → les réglages GitHub se font par Nathan.
- **Le bac à sable de Claude n'accède pas à t.me** (liste blanche). Pour des pages de test, utiliser Claude in Chrome sur l'ordi de Nathan (`fetch('/s/<canal>')` depuis un onglet t.me ; **lire le HTML via fetch, pas le DOM de l'onglet : Chrome traduit automatiquement la page en français**). Les sorties de l'outil JS sont tronquées vers 1 000 caractères et celles contenant des URL à paramètres sont bloquées → résumer/découper dans le navigateur. Nathan est connecté à web.telegram.org dans Chrome : utile pour **lire** Yepexpress / LINKS HACCO (ne jamais rien y envoyer).
- **Canaux API** : impossible de les lancer depuis le bac à sable (pas d'accès Telegram ni de clé) → tester avec des messages simulés (`tests/`), puis vérifier le vrai run GitHub.
- **Artifacts claude.ai** : images distantes bloquées (CSP) → n'importe quelle image doit être un fichier de l'artifact.
- **Toujours** : expliquer en français simple ce qui a changé et pourquoi, sans jargon non expliqué ; ne pas pousser une modif visuelle sans validation si elle change le style choisi par Nathan.

## 11. Limites connues et risques

- Stock, prix, tailles : invisibles hors appli Hacoo → vérification manuelle par Nathan.
- Classement par mots-clés espagnols : quelques erreurs possibles ; corriger dans `config.json` (ajouter un mot, réordonner).
- Une grande partie des articles sont des **répliques de marques** : achat/import de contrefaçon = délit douanier en France (saisie + amende). Partager le lien **entre amis seulement** ; une diffusion publique peut entraîner une plainte de marque et la fermeture du site par GitHub.
- Dépôt et site **publics** (requis pour Pages gratuit). Le site est indexable par Google tant qu'on n'ajoute pas `noindex` (proposé, pas encore fait).
- Si Telegram bloque un jour les serveurs GitHub (429 répétés) : le run échoue, l'ancienne version reste en ligne ; plan B = lancer le robot en local.
- **Clé `TG_SESSION`** = accès complet au compte Telegram de Nathan. Elle n'existe que dans les secrets GitHub (jamais dans le code, les logs ou un chat). Si fuite ou doute : Telegram → Paramètres → Appareils → « FindsDrop robot » → Terminer la session, puis refaire `tg_login.py`. Si Telegram coupe la session, le robot continue avec les autres canaux et garde les articles de la veille (voir §7.9).
- Yepexpress déguise les marques ; de nouvelles abréviations apparaîtront → les ajouter dans `aliases` du canal. Certaines restent inconnues (« Cmp Essntl », « LCS »…).

## 12. Idées / prochaines étapes (backlog)

1. `<meta name="robots" content="noindex">` + `robots.txt` (proposé à Nathan, en attente de réponse).
2. Version **PC** confortable + **synchronisation des favoris** entre téléphone et ordi (nécessite un stockage partagé : Gist, Supabase, base d'un artifact…).
3. Alerte « nouveautés » sur marques favorites (notification ou résumé e-mail après chaque run).
4. Filtre par canal (utile maintenant qu'il y en a 5) ; **prix** : LINKS HACCO l'écrit dans le titre (« (28€) ») → on pourrait l'extraire et filtrer ≤ 60 €.
5. Skill « design Apple » à proposer une fois le style validé dans la durée.
6. Collecte incrémentale (ne relire que les nouveaux messages) si les runs deviennent longs.
7. Élargir l'historique au-delà d'1 mois si besoin (réglage `months`, global ou par canal).

## 13. Historique

| Date | Étape |
|---|---|
| 2 déc. 2026 | Besoin exprimé (joggings dispo). Export Telegram bloqué 24 h → passage par `t.me/s`. Hacoo = app only. V0 : Sheet de 316 joggings + galerie photo (artifacts). |
| 3 déc. 2026 | Choix option A, iPhone, nom FindsDrop. Robot + appli PWA + logo + tests + workflow. Dépôt créé, autorisation GitHub de Claude, Pages activé. **V1 en ligne** (2 599 articles). Logo passé en noir sur blanc. Planning lundi + jeudi 6 h Paris. Dossier projet + instructions du Projet + `CLAUDE.md`. |
| 5 déc. 2026 | **V2** : mise à jour **tous les matins** (lancement 7 h 30, en ligne vers 8 h). 3 canaux ajoutés : Vamos Hacoo Links (web), LINKS HACCO et Yepexpress (API Telegram avec le compte perso de Nathan, secrets GitHub). Yepexpress : 1 article par ligne avec sa photo, marques déguisées décodées, mots anglais. Links Hacoo Crew a coupé sa page web le jour même → passé en API (+ bascule automatique web → API). **Historique réduit à 1 mois pour tous** (demande de Nathan). Canal en panne = articles de la veille gardés. Heure de mise à jour dans l'appli. 15 tests. |
| 5 déc. 2026 (soir) | Secrets Telegram ajoutés par Nathan (Codespaces + `tg_login.py`). 1er run complet : **7 726 articles** (Yepexpress 6 025, LINKS HACCO 756, Links Hacoo Crew 605, Vamos 242, VIP 98), ≈ 20 min (photos). Corrigé ensuite : photos « progressives » non téléchargées, suffixe d'id inutile, ≈ 30 abréviations Yepexpress en plus (Smb, Alr Mx, Aj, Uug…), objets de Noël/jouets télécommandés exclus. Ordre des photos des posts automatiques Yepexpress corrigé (photo de la dernière ligne en 2e). 20 tests. |
| 5 déc. 2026 (nuit) | Bug signalé par Nathan : fermer un article ramenait en haut de la liste. Corrigé (mise à jour de la seule carte) + 3 tests iPhone qui échouaient sur l'ancienne version. Cache appli → `findsdrop-v2`. |
