// FindsDrop — logique de l'application.
// Les données viennent de data.json (créé chaque matin par le robot).
// Tes favoris et statuts sont enregistrés sur ton téléphone (localStorage).
{
  const $ = (s) => document.querySelector(s);
  const KEY = 'findsdrop-v1';
  const PAGE = 48;            // nombre de cartes affichées d'un coup
  const NEW_DAYS = 7;         // « Nouveauté » = posté depuis moins de 7 jours

  // ---------- état ----------
  let DATA = null, ITEMS = [], CATS = [];
  const ui = { tab: 'discover', cat: 'all', q: '', brands: new Set(), hide: true, sort: 'date', mine: 'all', shown: 0, list: [] };
  let store = {};
  try { store = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { store = {}; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) {} };
  const st = (id) => store[id] || {};
  const setSt = (id, patch) => { store[id] = { ...st(id), ...patch }; if (!store[id].f && !store[id].s) delete store[id]; save(); };

  // ---------- outils ----------
  const norm = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const months = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
  const fmtDate = (iso) => { const [y, m, d] = iso.split('-').map(Number); return `${d} ${months[m - 1]}`; };
  const toast = (m) => { const t = $('#toast'); t.textContent = m; t.classList.add('on'); clearTimeout(toast.h); toast.h = setTimeout(() => t.classList.remove('on'), 1800); };
  let newSince = '';

  // ---------- filtrage ----------
  function baseList() {
    let L = ITEMS;
    if (ui.tab === 'new') L = L.filter((x) => x.d >= newSince);
    if (ui.tab === 'mine') L = L.filter((x) => { const s = st(x.id); return ui.mine === 'fav' ? s.f : ui.mine === 'ok' ? s.s === 'ok' : (s.f || s.s === 'ok'); });
    if (ui.q) { const q = norm(ui.q); L = L.filter((x) => x._n.includes(q)); }
    if (ui.brands.size && ui.tab !== 'mine') L = L.filter((x) => ui.brands.has(x.m));
    if (ui.hide && ui.tab !== 'mine') L = L.filter((x) => { const s = st(x.id).s; return s !== 'no' && s !== 'skip'; });
    return L;
  }
  function compute() {
    const B = baseList();
    const L = ui.cat === 'all' ? B.slice() : B.filter((x) => x.c === ui.cat);
    if (ui.sort === 'brand') L.sort((a, b) => a.m.localeCompare(b.m, 'fr') || (a.d < b.d ? 1 : -1));
    else if (ui.sort === 'reposts') L.sort((a, b) => b.n - a.n || (a.d < b.d ? 1 : -1));
    return { B, L };
  }

  // ---------- rendu ----------
  function renderCats(B) {
    const nav = $('#cats'); nav.textContent = '';
    const counts = {}; B.forEach((x) => { counts[x.c] = (counts[x.c] || 0) + 1; });
    const mk = (key, label, n) => {
      const b = el('button'); b.dataset.c = key; b.setAttribute('aria-pressed', ui.cat === key);
      b.append(label); const s = el('span', 'n', String(n)); b.append(s); nav.append(b);
    };
    mk('all', 'Tout', B.length);
    CATS.forEach((c) => { if (counts[c.key]) mk(c.key, c.label, counts[c.key]); });
    if (ui.cat !== 'all' && !counts[ui.cat]) { ui.cat = 'all'; nav.firstChild.setAttribute('aria-pressed', 'true'); }
  }
  function card(x) {
    const s = st(x.id);
    const b = el('button', 'card'); b.dataset.id = x.id; if (s.s) b.dataset.s = s.s;
    const ph = el('div', 'ph');
    if (x.img) { const im = el('img'); im.loading = 'lazy'; im.decoding = 'async'; im.alt = ''; im.dataset.l = '1'; im.onload = () => im.removeAttribute('data-l'); im.src = x.img; ph.append(im); }
    if (x.d >= newSince) ph.append(el('span', 'tag new', 'Nouveau'));
    marks(b, ph, s);
    b.append(ph, el('p', 'ct', x.t), el('p', 'cm', `${x.m} · ${fmtDate(x.d)}`));
    return b;
  }
  // pastilles ♥ et « Dispo M » d'une carte (posées à la création, mises à jour en place)
  function marks(b, ph, s) {
    ph.querySelectorAll('.heart, .ok').forEach((e) => e.remove());
    if (s.s) b.dataset.s = s.s; else delete b.dataset.s;
    if (s.f) ph.append(el('span', 'heart', '♥'));
    if (s.s === 'ok') ph.append(el('span', 'ok', 'Dispo M'));
  }
  function renderMore() {
    const g = $('#grid'); const frag = document.createDocumentFragment();
    ui.list.slice(ui.shown, ui.shown + PAGE).forEach((x) => frag.append(card(x)));
    g.append(frag); ui.shown = Math.min(ui.shown + PAGE, ui.list.length);
  }
  function render(keepScroll) {
    const { B, L } = compute();
    renderCats(B);
    ui.list = ui.cat === 'all' ? L : L.filter((x) => x.c === ui.cat);
    ui.shown = 0; $('#grid').textContent = ''; renderMore();
    renderCount();
    const nf = ui.brands.size + (ui.sort !== 'date' ? 1 : 0) + (ui.hide ? 0 : 1);
    $('#filterBadge').hidden = !nf; $('#filterBadge').textContent = nf;
    if (!keepScroll) window.scrollTo({ top: 0 });
  }
  function renderCount() {
    $('#count').textContent = `${ui.list.length} article${ui.list.length > 1 ? 's' : ''}`;
    const empty = ui.list.length === 0; $('#empty').hidden = !empty;
    if (empty) {
      $('#emptyTitle').textContent = ui.tab === 'mine' ? 'Rien ici pour l’instant' : 'Aucun article';
      $('#emptyText').textContent = ui.tab === 'mine' ? 'Touche un article puis ♡ ou « Dispo en M » pour le retrouver ici.' : 'Essaie une autre catégorie, une autre recherche ou enlève des filtres.';
    }
  }
  // Après la fiche d'un article : on met à jour SA carte, sans reconstruire la
  // liste (sinon on revient en haut — bug du 5 déc.). Si l'article ne doit plus
  // être affiché (« Pas pour moi », retiré des favoris dans Ma sélection…), on
  // enlève juste sa carte : la page ne bouge pas.
  function syncCard(x) {
    if (!x) return;
    const cat = ui.cat;
    const { B, L } = compute();
    renderCats(B);
    if (ui.cat !== cat) { render(); return; }          // la catégorie s'est vidée
    const node = [...$('#grid').children].find((c) => c.dataset.id === x.id);
    if (L.includes(x)) { if (node) marks(node, node.querySelector('.ph'), st(x.id)); return; }
    const i = ui.list.indexOf(x);
    if (i >= 0) { ui.list.splice(i, 1); if (i < ui.shown) ui.shown -= 1; }
    node?.remove();
    renderCount();
  }
  new IntersectionObserver((es) => { if (es[0].isIntersecting && ui.shown < ui.list.length) renderMore(); }, { rootMargin: '800px' }).observe($('#more'));

  // ---------- onglets ----------
  const TITLES = { discover: 'Découvrir', new: 'Nouveautés', mine: 'Ma sélection' };
  $('#tabbar').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-tab]'); if (!b) return;
    ui.tab = b.dataset.tab;
    document.querySelectorAll('#tabbar button').forEach((x) => x.toggleAttribute('aria-current', x === b) || x.removeAttribute('aria-current'));
    b.setAttribute('aria-current', 'page');
    $('#title').textContent = TITLES[ui.tab];
    $('#favbar').hidden = ui.tab !== 'mine';
    ui.cat = 'all';
    render();
  });
  $('#favSeg').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return; ui.mine = b.dataset.v;
    $('#favSeg').querySelectorAll('button').forEach((x) => x.setAttribute('aria-selected', x === b)); render();
  });
  $('#cats').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; ui.cat = b.dataset.c; render(); b.scrollIntoView({ inline: 'nearest', block: 'nearest' }); });
  let qt; $('#q').addEventListener('input', (e) => { clearTimeout(qt); qt = setTimeout(() => { ui.q = e.target.value.trim(); render(); }, 150); });

  // ---------- feuilles ----------
  let openSheet = null, lastFocus = null, filtersBefore = '';
  const filterKey = () => JSON.stringify([[...ui.brands].sort(), ui.hide, ui.sort]);
  function showSheet(id) { lastFocus = document.activeElement; openSheet = $(id); $('#scrim').hidden = false; openSheet.hidden = false; document.body.style.overflow = 'hidden'; openSheet.querySelector('[data-close], button')?.focus({ preventScroll: true }); }
  function closeSheet() {
    if (!openSheet) return;
    const which = openSheet.id;
    openSheet.hidden = true; $('#scrim').hidden = true; document.body.style.overflow = ''; openSheet = null;
    lastFocus?.focus?.({ preventScroll: true });
    if (which === 'detail') syncCard(cur);                         // la page reste où elle était
    else if (filterKey() !== filtersBefore) render();              // nouveaux filtres : nouvelle liste, depuis le haut
  }
  $('#scrim').addEventListener('click', closeSheet);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeSheet(); });
  document.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', closeSheet));
  // glisser vers le bas pour fermer
  document.querySelectorAll('.sheet').forEach((sh) => {
    let y0 = null;
    sh.addEventListener('touchstart', (e) => { y0 = sh.scrollTop <= 0 ? e.touches[0].clientY : null; }, { passive: true });
    sh.addEventListener('touchmove', (e) => { if (y0 == null) return; const dy = e.touches[0].clientY - y0; if (dy > 0) sh.style.transform = `translateY(${dy}px)`; }, { passive: true });
    sh.addEventListener('touchend', (e) => { if (y0 == null) return; const dy = e.changedTouches[0].clientY - y0; sh.style.transform = ''; y0 = null; if (dy > 110) closeSheet(); });
  });

  // détail d'un article
  let cur = null;
  const CATLABEL = () => Object.fromEntries(CATS.map((c) => [c.key, c.label]));
  function fillDetail() {
    const x = cur, s = st(x.id);
    $('#dImg').src = x.img || ''; $('#dImg').alt = x.t; $('#dImg').parentElement.hidden = !x.img;
    $('#dCat').textContent = CATLABEL()[x.c] || 'Autres';
    $('#dTitle').textContent = x.t;
    const ch = (DATA.channels.find((c) => c.id === x.ch) || {}).name || x.ch;
    $('#dMeta').textContent = `${x.m} · posté le ${fmtDate(x.d)} · ${ch}` + (x.n > 1 ? ` · reposté ${x.n} fois` : '');
    $('#dGo').href = x.l;
    $('#dStatus').querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', s.s === b.dataset.v));
    $('#dFav').setAttribute('aria-pressed', !!s.f); $('#dFav').textContent = s.f ? '♥ Dans tes favoris' : '♡ Ajouter aux favoris';
    const L = $('#dLinks'); L.textContent = '';
    const a = (href, txt) => { const e = el('a', '', txt); e.href = href; e.target = '_blank'; e.rel = 'noopener'; L.append(e); };
    x.o.forEach((u, i) => a(u, x.o.length === 1 ? 'Autre pièce de l’ensemble' : `Autre pièce ${i + 1}`));
    a(x.post, 'Voir l’annonce sur Telegram');
  }
  $('#grid').addEventListener('click', (e) => { const c = e.target.closest('.card'); if (!c) return; cur = ITEMS.find((x) => x.id === c.dataset.id); fillDetail(); showSheet('#detail'); });
  $('#dStatus').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; const v = st(cur.id).s === b.dataset.v ? '' : b.dataset.v; setSt(cur.id, { s: v }); fillDetail(); if (v) toast(b.textContent); });
  $('#dFav').addEventListener('click', () => { const f = !st(cur.id).f; setSt(cur.id, { f }); fillDetail(); toast(f ? 'Ajouté aux favoris' : 'Retiré des favoris'); });

  // filtres
  function fillFilters() {
    const { B } = compute(); const pool = ui.cat === 'all' ? B : B.filter((x) => x.c === ui.cat);
    const counts = {}; pool.forEach((x) => { counts[x.m] = (counts[x.m] || 0) + 1; });
    ui.brands.forEach((m) => { if (!counts[m]) counts[m] = 0; });
    const top = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 60);
    const box = $('#brands'); box.textContent = '';
    top.forEach(([m, n]) => { const b = el('button'); b.dataset.m = m; b.setAttribute('aria-pressed', ui.brands.has(m)); b.append(m); b.append(el('span', 'n', String(n))); box.append(b); });
    $('#hideDone').checked = ui.hide; $('#sort').value = ui.sort;
  }
  $('#openFilters').addEventListener('click', () => { filtersBefore = filterKey(); fillFilters(); showSheet('#filters'); });
  $('#brands').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; const m = b.dataset.m; ui.brands.has(m) ? ui.brands.delete(m) : ui.brands.add(m); b.setAttribute('aria-pressed', ui.brands.has(m)); });
  $('#clearBrands').addEventListener('click', () => { ui.brands.clear(); fillFilters(); });
  $('#hideDone').addEventListener('change', (e) => { ui.hide = e.target.checked; });
  $('#sort').addEventListener('change', (e) => { ui.sort = e.target.value; });

  // copier la sélection
  $('#copy').addEventListener('click', async () => {
    const sel = ITEMS.filter((x) => st(x.id).f || st(x.id).s === 'ok');
    if (!sel.length) { toast('Ta sélection est vide'); return; }
    const txt = sel.map((x) => `• ${x.t} (${x.m})${st(x.id).s === 'ok' ? ' — dispo en M' : ''}\n  ${x.l}`).join('\n');
    try { await navigator.clipboard.writeText(txt); toast(`${sel.length} article${sel.length > 1 ? 's' : ''} copié${sel.length > 1 ? 's' : ''}`); }
    catch (e) { toast('Copie impossible ici'); }
  });

  // ---------- chargement ----------
  fetch('data.json', { cache: 'no-cache' }).then((r) => r.json()).then((d) => {
    DATA = d; CATS = d.categories;
    ITEMS = d.items.map((x) => ({ ...x, _n: norm(x.t + ' ' + x.m) }));
    const up = new Date(d.updated);
    const ref = new Date(up); ref.setDate(ref.getDate() - NEW_DAYS); newSince = ref.toISOString().slice(0, 10);
    // « aujourd'hui à 07:52 », « hier à 07:52 » ou « le dim. 6 déc. à 07:52 »
    const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
    const ago = Math.round((day(new Date()) - day(up)) / 864e5);
    const when = ago === 0 ? 'aujourd’hui' : ago === 1 ? 'hier' : 'le ' + up.toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric', month: 'short' });
    $('#updated').textContent = `${ITEMS.length} articles · mis à jour ${when} à ${up.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}`;
    render();
  }).catch(() => { $('#updated').textContent = 'Impossible de charger les articles. Vérifie ta connexion.'; });

  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
}
