/* AgriLink — Buyer app (mobile-first, follows the PDF design) */
'use strict';
AL.initSession('buyer');
const { t, esc, icon, api, money, toast } = AL;

AL.addDict('en', {
  cart: 'Cart', wishlist: 'Wishlist', categories: 'Categories', my_orders: 'My orders', track_delivery: 'Track Delivery', my_location: 'My Location',
  search_ph: 'Search for product', ads_welcome: 'Fresh from KwaZulu-Natal farms', ads_welcome_sub: 'Buy direct from verified local farmers', all_link: 'All',
  recently_viewed: 'Recently viewed products', deals: 'Deals & promotions', no_recent: 'Products you open will show up here.', no_deals: 'No deals right now — prices drop as produce ages, so check back soon.',
  result: 'Result', results: 'results', filter: 'Filter', sort: 'Sort', category: 'Category', price: 'Price', freshness: 'Freshness', farmer: 'Farmer',
  new_in: 'New In', price_low: 'Price: low to high', price_high: 'Price: high to low', name_az: 'Name: A-Z', name_za: 'Name: Z-A', minimum: 'Minimum', maximum: 'Maximum',
  apply: 'Apply', reset_filters: 'Reset', any: 'Any', fresh_only: 'Fresh (75%+)', good_up: 'Good or better (50%+)', farmer_ph: '@username or name', nothing_found: 'Nothing matched — try clearing a filter.',
  add_to_cart: 'Add to cart', buy_now: 'Buy now', in_stock: 'In stock', left: 'left', harvested: 'Harvested', listed: 'Listed', reviews: 'Reviews', no_reviews: 'No reviews yet.',
  cart_empty: 'Your cart is empty', cart_empty_sub: 'Browse the marketplace and add something fresh.', checkout: 'Checkout', total: 'Total', remove: 'Remove', unavailable: 'No longer available',
  delivery_to: 'Delivering to', change: 'Change', payment: 'Payment', pay_card: 'Card', pay_eft: 'Instant EFT', place_order: 'Place order & pay', sandbox_pay: 'Payments are simulated (sandbox): they are confirmed instantly and no real money moves.',
  order_placed: 'Order placed!', order_placed_sub: 'The farmer will approve it shortly — you can follow it under Track Delivery.', view_orders: 'View my orders',
  pending_orders: 'Pending orders', processing_orders: 'Processing orders', completed_orders: 'Completed orders', returns: 'Returns', order_history: 'Order history',
  rate: 'Rate', return_item: 'Return', track: 'Track', no_orders: 'No orders here yet.', qty: 'Qty', from_farmer: 'from', rate_title: 'Rate your order',
  rate_fresh: 'How fresh was it?', rate_farmer: 'The farmer', rate_driver: 'The driver', comment_ph: 'Add a comment (optional)', submit: 'Submit', return_title: 'Request a return', return_why: 'What went wrong?',
  t_placed: 'Order placed', t_approved: 'Approved', t_way: 'On the way', t_delivered: 'Delivered', driver: 'Driver', no_active: 'Nothing on its way right now.',
  mark_read: 'Mark all read', no_notifs: "You're all caught up.", personal_info: 'Personal information', delivery_address: 'Delivery Address', security: 'Security', payment_methods: 'Payment Methods',
  account_settings: 'Account Settings', notif_prefs: 'Notification preferences', order_updates: 'Order updates', promotions: 'Promotions & Deals', delivery_notifs: 'Delivery notifications',
  home_address: 'Home Address', change_location: 'Change delivery location', change_password: 'Change password', add_manage_pm: 'Add/manage payment method', payment_history: 'Payment history',
  delete_account: 'Delete my account', delete_warn: 'This removes your personal data and anonymises your account. This cannot be undone.', account_deleted: 'Your account has been deleted',
  edit_info: 'Edit personal information', current_password: 'Current password', saved: 'Saved', location_title: 'Where should we deliver?', location_sub: 'Your zone decides the delivery distance drivers see.',
  save_location: 'Save location', help_title: 'Help & support', help_faq: 'Answers to common questions', help_contact: 'Talk to the AgriLink team', added: 'Added to cart', wl_empty: 'Nothing saved yet — tap the heart on any product.',
  card_label: 'Card name (e.g. Visa)', last4: 'Last 4 digits', add: 'Add', no_pm: 'No saved payment methods yet.', default: 'Default', manage_pm: 'Payment methods', no_payments: 'No payments yet.',
  cancel_pending_order: 'Cancel order', cancel_pending_explain: 'Cancel before the farmer approves? If you paid, the sandbox payment will be marked as refunded.', awaiting_farmer: 'Paid — waiting for the farmer to approve.', cancel_pending_done: 'Order cancelled', all_orders: 'All', cancelled_note: 'Cancelled by the farmer', deals_title: 'Deals for you', see_all: 'See all', farm_prices_note: 'Prices drop automatically as produce ages.',
  voice_listening: 'Listening…', more: 'More', fresh: 'Fresh', good: 'Good', soon: 'Sell soon', urgent: 'Discounted', freshness_now: 'Freshness right now', harv: 'Harvested {h}',
  breed: 'Breed', age: 'Age', weight: 'Weight', zone_lbl: 'Zone', months: 'months',
});
AL.addDict('zu', {
  cancel_pending_order: 'Khansela i-oda', cancel_pending_explain: 'Khansela ngaphambi kokuba umlimi avume? Inkokhelo yokuhlola izomakwa njengembuyiselo.', awaiting_farmer: 'Kukhokhiwe — kulindelwe umlimi ukuthi avume.', cancel_pending_done: 'I-oda likhanseliwe', cart: 'Inqola', wishlist: 'Uhlu lokufiswa', categories: 'Izigaba', my_orders: 'Ama-oda ami', track_delivery: 'Landelela ukulethwa', my_location: 'Indawo yami',
  search_ph: 'Sesha umkhiqizo', ads_welcome: 'Kusha emapulazini aseKwaZulu-Natal', ads_welcome_sub: 'Thenga ngqo kubalimi bendawo abaqinisekisiwe', all_link: 'Konke',
  recently_viewed: 'Imikhiqizo ebukwe muva', deals: 'Amanani aphansi', result: 'Umphumela', results: 'imiphumela', filter: 'Hlunga', sort: 'Hlela', category: 'Isigaba', price: 'Intengo', freshness: 'Ukusha', farmer: 'Umlimi',
  new_in: 'Okusha', price_low: 'Intengo: ephansi iye phezulu', price_high: 'Intengo: ephezulu iye phansi', minimum: 'Okuncane', maximum: 'Okukhulu', apply: 'Faka', reset_filters: 'Setha kabusha',
  add_to_cart: 'Faka enqoleni', buy_now: 'Thenga manje', in_stock: 'Kukhona', checkout: 'Khokha', total: 'Isamba', remove: 'Susa', place_order: 'Beka i-oda ukhokhe',
  pending_orders: 'Ama-oda alindile', processing_orders: 'Ama-oda aqhubekayo', completed_orders: 'Ama-oda aphelile', returns: 'Okubuyisiwe', order_history: 'Umlando wama-oda',
  rate: 'Linganisa', return_item: 'Buyisa', track: 'Landelela', no_orders: 'Awekho ama-oda lapha.', personal_info: 'Ulwazi lomuntu', delivery_address: 'Ikheli lokulethwa', security: 'Ukuphepha',
  payment_methods: 'Izindlela zokukhokha', account_settings: 'Izilungiselelo ze-akhawunti', order_updates: 'Izibuyekezo zama-oda', promotions: 'Amanani aphansi', delivery_notifs: 'Izaziso zokulethwa',
  change_password: 'Shintsha iphasiwedi', payment_history: 'Umlando wokukhokha', notif_prefs: 'Okuthandwayo kwezaziso', help_title: 'Usizo nokweseka', no_notifs: 'Konke sekwenziwe.', mark_read: 'Maka konke njengokufundiwe',
  t_placed: 'I-oda libekiwe', t_approved: 'Kwamukelwe', t_way: 'Kusendleleni', t_delivered: 'Kulethiwe', fresh: 'Kusha', good: 'Kuright', soon: 'Thengisa masinya', urgent: 'Kudiscounted',
});

// ------------------------------------------------------------------ state
const $view = document.getElementById('view');
let P = [], PT = 0;                       // marketplace products + fetch time
let F = { q: '', cat: '', sort: 'new', min: '', max: '', fresh: '', farmer: '' };
const LS = {
  get: (k, d) => { try { return JSON.parse(localStorage.getItem('agrilink_buyer_' + k)) ?? d; } catch (e) { return d; } },
  set: (k, v) => localStorage.setItem('agrilink_buyer_' + k, JSON.stringify(v)),
};
let cart = LS.get('cart', []);           // [{id, qty}]
let wish = LS.get('wish', []);           // [productId]
let recent = LS.get('recent', []);
let reported = LS.get('reported', []);   // product ids this buyer has reported a photo for
let notifUnread = 0;
// Prefer a sanitized inline data URL; otherwise the API-served image_url.
// Never pass an unchecked string into an <img src> (stored-XSS guard).
const imgSrc = (p, thumb) => {
  if (p.image_base64) {
    const raw = p.image_base64.startsWith('data:') ? p.image_base64 : 'data:image/jpeg;base64,' + p.image_base64;
    return AL.safeDataUrl(raw) || null;
  }
  if (!p.image_url) return null;
  return thumb ? AL.thumbUrl(p.image_url) : AL.imageUrl(p.image_url);
};
// A photo hidden after buyer reports shows a neutral placeholder, never the photo.
const hiddenPhoto = () => `<div class="photo-hidden">${icon('eyeoff')}<span>${t('photo_under_review')}</span></div>`;
const isPerishable = p => !['Livestock', 'Seeds'].includes(p.category);
const discountPct = p => (isPerishable(p) && p.base_price > 0 && p.price < p.base_price * 0.97) ? Math.round((1 - p.price / p.base_price) * 100) : 0;
const catLabel = c => t(AL.topCategory(c));

async function loadProducts(force) {
  if (!force && P.length && Date.now() - PT < 45000) return P;
  P = await api('/products'); PT = Date.now(); return P;
}
const byId = id => P.find(p => p.id === id);
const saveCart = () => { LS.set('cart', cart); paintNav(); };
const cartCount = () => cart.reduce((n, c) => n + c.qty, 0);

// ---------------------------------------------------------------- shell
const NAV = [['home', 'home', 'home'], ['cart', 'cart', 'cart'], ['wishlist', 'heart', 'wishlist'], ['categories', 'grid', 'categories'], ['orders', 'pkg', 'my_orders'],
  ['track', 'truck', 'track_delivery'], ['notifications', 'bell', 'notification'], ['location', 'pin', 'my_location'], ['profile?open=settings', 'settings', 'settings']];
const TITLES = Object.fromEntries(NAV.map(([r, ic, l]) => [r.split('?')[0], l]));

function buildShell() {
  document.getElementById('sideToggle').innerHTML = icon('menu', 'lg');
  document.getElementById('meBtn').innerHTML = icon('user', 'lg');
  document.getElementById('langHost').innerHTML = AL.langSeg();
  document.getElementById('sideToggle').onclick = () => AL.sideNav(true);
  document.getElementById('sideMask').onclick = () => AL.sideNav(false);
  document.getElementById('meBtn').onclick = () => nav('profile');
  paintNav();
  AL.mountWeather('buyer');   // live weather for where this person is
}
function paintNav() {
  const cur = (location.hash.replace(/^#\//, '').split(/[/?]/)[0]) || 'home';
  document.getElementById('sideNav').innerHTML = NAV.map(([r, ic, lbl]) => {
    const base = r.split('?')[0];
    const n = base === 'cart' ? cartCount() : base === 'notifications' ? notifUnread : 0;
    return `<button class="sn ${cur === base ? 'active' : ''}" data-go="${r}" ${cur === base ? 'aria-current="page"' : ''}><span class="ico">${icon(ic, 'sm')}</span><span>${t(lbl)}</span>${n ? `<span class="dot" style="position:static;margin-left:auto">${n}</span>` : ''}</button>`;
  }).join('');
  document.getElementById('sideFoot').innerHTML =
    `<button class="sn" data-go="help"><span class="ico">${icon('help', 'sm')}</span><span>${t('help_support')}</span></button><button class="sn" id="lo"><span class="ico">${icon('logout', 'sm')}</span><span>${t('logout')}</span></button>`;
  document.querySelectorAll('#side [data-go]').forEach(b => b.onclick = () => nav(b.dataset.go));
  document.getElementById('lo').onclick = logout;
  const ttl = document.getElementById('ttl'); if (ttl) ttl.textContent = TITLES[cur] ? t(TITLES[cur]) : '';
}
function nav(route) { AL.sideNav(false); if (location.hash === '#/' + route) render(); else location.hash = '#/' + route; }
function logout() { AL.clearSession(); location.hash = ''; location.reload(); }
function back(fallback) { if (history.length > 1) history.back(); else nav(fallback || 'home'); }

// ---------------------------------------------------------------- routing
const R = {};
function parse() {
  const raw = location.hash.replace(/^#\//, '');
  const [path, qs] = raw.split('?');
  const [name, ...rest] = path.split('/');
  return { name: name || 'home', arg: rest.join('/'), q: new URLSearchParams(qs || '') };
}
async function render() {
  const tok = AL.beginRoute();
  AL.prepareRoute($view, location.hash);
  const endNavigation = AL.markNavigation(tok);
  const r = parse(); paintNav();
  document.getElementById('sticky').innerHTML = '';
  const fn = R[r.name] || R.home;
  try { await fn(r, tok); } catch (e) { if (!AL.stale(tok)) $view.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
  if (!AL.stale(tok)) AL.applyI18n($view);
  endNavigation();
}
window.addEventListener('hashchange', render);
AL.onLang(() => { buildShell(); render(); });
AL.onSessionExpired = () => location.reload();
window.addEventListener('agrilink:rt', ev => { if (ev.detail?.type === 'notification') refreshUnread(); });

// ---------------------------------------------------------------- pieces
function heartBtn(id) { return `<button class="heart ${wish.includes(id) ? 'on' : ''}" data-heart="${id}" aria-label="Wishlist">${icon('heart')}</button>`; }
function pcard(p) {
  const im = imgSrc(p, true), d = discountPct(p);
  const bandBadge = isPerishable(p)
    ? `<span class="badge ${p.band === 'fresh' ? '' : p.band === 'good' ? 'blue' : 'warn'}">${t(p.band)}</span>` : `<span class="badge blue">${t('in_stock')}</span>`;
  return `<div class="pcard" data-open="${p.id}" role="button" tabindex="0">
    <div class="pimg">${im ? `<img src="${im}" alt="${esc(p.name)}" loading="lazy" decoding="async" width="200" height="200">` : p.image_hidden ? hiddenPhoto() : icon(AL.categoryIconName(p.category), 'lg')}
      ${d ? `<span class="ribbon">-${d}%</span>` : ''}${heartBtn(p.id)}
      <button class="quick" data-quick="${p.id}" aria-label="${t('add_to_cart')}">${icon('plus')}</button></div>
    <div class="pbody"><div class="pname">${esc(p.name)}</div>
      <div class="pfarm">${p.farmer_username ? '@' + esc(p.farmer_username) : esc(p.farmer_name || '')} · ${esc(p.zone)}</div>
      <div><span class="pprice">${money(p.price)}</span>${d ? `<span class="pwas">${money(p.base_price)}</span>` : ''}</div>
      <div class="pbadges">${bandBadge}${p.farmer_verified ? `<span class="badge">${icon('check', 'sm')}</span>` : ''}</div></div></div>`;
}
function wireCards(root) {
  root.querySelectorAll('[data-open]').forEach(c => {
    c.onclick = e => {
      const h = e.target.closest('[data-heart]'), q = e.target.closest('[data-quick]');
      if (h) { e.stopPropagation(); toggleWish(h.dataset.heart, h); return; }
      if (q) { e.stopPropagation(); addToCart(q.dataset.quick, 1); return; }
      nav('product/' + c.dataset.open);
    };
    c.onkeydown = e => { if (e.key === 'Enter') c.click(); };
  });
}
function toggleWish(id, el) {
  wish = wish.includes(id) ? wish.filter(x => x !== id) : [...wish, id]; LS.set('wish', wish);
  if (el) el.classList.toggle('on', wish.includes(id));
  if (parse().name === 'wishlist') render();
}
function addToCart(id, qty) {
  const p = byId(id); if (!p) return;
  const line = cart.find(c => c.id === id); const have = line ? line.qty : 0;
  if (have + qty > p.quantity) return toast(`${p.name}: only ${p.quantity} in stock`, 'bad');
  if (line) line.qty += qty; else cart.push({ id, qty });
  saveCart(); toast(t('added'), 'good');
}
function pageHead(title, opts) {
  opts = opts || {};
  return `<div class="page-head"><button class="back" onclick="back('${opts.fallback || 'home'}')" aria-label="${t('back')}">${icon('chevl')}</button><h1 class="h1 grow">${title}</h1>${opts.right || ''}</div>`;
}
window.back = back;
function bandTxt(p) { return isPerishable(p) ? t(p.band) : t('in_stock'); }

// ================================================================ HOME
R.home = async (r, tok) => {
  $view.innerHTML = `<div id="vb"></div><div id="rateNudge"></div><div class="search" id="hs">${icon('search')}<input id="hq" placeholder="${t('search_ph')}" aria-label="${t('search_ph')}" enterkeyhint="search"><button class="icon-btn mic" id="mic" aria-label="${t('voice_search')}">${icon('mic')}</button></div>
    <div id="ads"></div><div class="sec-head"><div class="l">${icon('grid')}<span>${t('categories')}</span></div><button class="link" style="text-decoration:none;color:var(--muted);font-weight:500" data-go-cat>${t('all_link')} ${icon('chev', 'sm')}</button></div>
    <div class="tiles">${['Livestock', 'Vegetables', 'Fruits', 'Seeds'].map(c => `<button class="tile" data-cat="${c}"><span>${t(c)}</span>${icon('chev')}</button>`).join('')}</div>
    <div class="sec-head"><div class="l">${icon('search')}<span>${t('recently_viewed')}</span></div></div><div id="recent"><div class="skel" style="height:120px"></div></div>
    <div class="sec-head"><div class="l">${icon('tag')}<span>${t('deals')}</span></div></div><div id="deals"><div class="skel" style="height:120px"></div></div>`;
  wireSearch(document.getElementById('hq'));
  $view.querySelectorAll('[data-cat]').forEach(b => b.onclick = () => { F = { ...F, q: '', cat: b.dataset.cat }; nav('browse'); });
  $view.querySelector('[data-go-cat]').onclick = () => nav('categories');
  if (AL.session.user.verified !== 'verified') AL.verificationBanner(document.getElementById('vb'));
  api('/orders/mine').then(os => {
    const todo = os.filter(o => o.status === 'delivered' && !o.rated); const el = document.getElementById('rateNudge');
    if (!todo.length || !el || AL.stale(tok)) return;
    el.innerHTML = `<div class="card" style="margin:6px 0 12px;border-color:var(--brand)"><div class="row between" style="flex-wrap:wrap"><div class="row">${icon('star')}<div><b>${t('rate_nudge_title', { n: todo.length })}</b><div class="muted" style="font-size:13px">${t('rate_nudge_body')}</div></div></div><button class="btn sm" id="rateNow">${t('rate')}</button></div></div>`;
    document.getElementById('rateNow').onclick = () => rateModal(todo[0]);
  }).catch(() => {});
  await loadProducts();
  if (AL.stale(tok)) return;
  const deals = P.filter(p => discountPct(p) > 0).sort((a, b) => discountPct(b) - discountPct(a));
  const slides = [`<button class="ad" data-ad=""><b>${t('ads_welcome')}</b><span>${t('ads_welcome_sub')}</span></button>`]
    .concat(deals.slice(0, 4).map(p => `<button class="ad" data-ad="${p.id}"><b>${esc(p.name)}</b><span>${esc(p.farmer_name || '')} · ${esc(p.zone)}</span><span class="pr">${money(p.price)} <span class="badge warn">-${discountPct(p)}%</span></span></button>`));
  document.getElementById('ads').innerHTML = `<div class="carousel"><button class="car-arrow l" aria-label="Previous">${icon('chevl', 'sm')}</button><div class="car-track">${slides.join('')}</div><button class="car-arrow r" aria-label="Next">${icon('chev', 'sm')}</button></div>`;
  const track = document.querySelector('.car-track');
  document.querySelector('.car-arrow.l').onclick = () => track.scrollBy({ left: -260, behavior: 'smooth' });
  document.querySelector('.car-arrow.r').onclick = () => track.scrollBy({ left: 260, behavior: 'smooth' });
  track.querySelectorAll('[data-ad]').forEach(a => a.onclick = () => a.dataset.ad ? nav('product/' + a.dataset.ad) : (F = { ...F, q: '', cat: '' }, nav('browse')));
  const rec = recent.map(byId).filter(Boolean);
  document.getElementById('recent').innerHTML = rec.length ? `<div class="hscroll">${rec.map(pcard).join('')}</div>` : `<p class="muted" style="padding:6px 2px">${t('no_recent')}</p>`;
  document.getElementById('deals').innerHTML = deals.length ? `<div class="hscroll">${deals.slice(0, 10).map(pcard).join('')}</div>` : `<p class="muted" style="padding:6px 2px">${t('no_deals')}</p>`;
  wireCards($view);
};
function wireSearch(input) {
  input.value = F.q || '';
  const go = () => { if (parse().name !== 'browse') nav('browse'); else render(); };
  input.onkeydown = e => { if (e.key === 'Enter') { F = { ...F, q: input.value.trim(), voice: '' }; go(); } };
  AL.attachVoice(document.getElementById('mic'), input, async alts => {
    await loadProducts().catch(() => {});
    // Several guesses come back ("tomatoes", "tomato is"...): use the one that finds the most products.
    const parsed = alts.map(a => ({ a, v: parseVoice(a) }));
    const score = x => applyFilters(P, { ...F, ...x.v, farmer: '', min: '' }).length;
    const best = parsed.reduce((b, x) => (score(x) > score(b) ? x : b), parsed[0]);
    const { sort, ...found } = best.v;
    F = { ...F, cat: '', max: '', fresh: '', ...found, voice: best.a };
    if (sort) F.sort = sort;
    input.value = F.q;
    go();
  });
}

// ---- understanding a spoken (or typed) search -------------------------------
// isiZulu product words -> the English catalogue names. Not yet reviewed by a fluent speaker.
const ZU_WORDS = { utamatisi: 'tomato', amatamatisi: 'tomato', itamatisi: 'tomato', ubhanana: 'banana', obhanana: 'banana', amabhanana: 'banana',
  isipinashi: 'spinach', ispinashi: 'spinach', iklabishi: 'cabbage', amaklabishi: 'cabbage', isanqante: 'carrot', izaqathe: 'carrot', izanqante: 'carrot',
  amazambane: 'potato', izambane: 'potato', ubhatata: 'sweet potato', anyanisi: 'onion', u: '', ithanga: 'pumpkin', amathanga: 'pumpkin', ibhatanathi: 'butternut',
  ummbila: 'maize', umbila: 'maize', amadumbe: 'amadumbe', ugalikhi: 'garlic', ama: '', iapula: 'apple', amawolintshi: 'orange', iwolintshi: 'orange',
  umango: 'mango', amamango: 'mango', ukwatapheya: 'avocado', ukotapheya: 'avocado', ilamula: 'lemon', amalamula: 'lemon', amagilebhisi: 'grape',
  inkomo: 'cattle', izinkomo: 'cattle', inkukhu: 'chicken', izinkukhu: 'chicken', ingulube: 'pig', izingulube: 'pig', ihhashi: 'horse', amahhashi: 'horse',
  imbuzi: 'goat', izimbuzi: 'goat' };
const CAT_WORDS = { vegetable: 'Vegetables', vegetables: 'Vegetables', veg: 'Vegetables', veggies: 'Vegetables', fruit: 'Fruits', fruits: 'Fruits',
  livestock: 'Livestock', animals: 'Livestock', animal: 'Livestock', seed: 'Seeds', seeds: 'Seeds',
  imifino: 'Vegetables', izithelo: 'Fruits', isithelo: 'Fruits', izifuyo: 'Livestock', imfuyo: 'Livestock', imbewu: 'Seeds' };
const STOP_WORDS = new Set(('i want need some show me find search for look looking buy get please the a an in at near from of any to and with is are there ' +
  'can you could would like have do does some fresh freshest ngifuna ngicela funa khombisa ngithengele e ku kwa nge kanye').split(' '));
function parseVoice(text) {
  let s = ' ' + String(text || '').toLowerCase().replace(/[.,!?;:"“”]/g, ' ') + ' ';
  const out = { q: '', cat: '', max: '', fresh: '', sort: '' };
  const price = s.match(/(?:under|below|less than|cheaper than|max(?:imum)?|up to|at most|ngaphansi kw?a?)\s*r\s*?(\d+(?:[.,]\d+)?)|(?:under|below|less than|cheaper than|max(?:imum)?|up to|at most|ngaphansi kw?a?)\s*(\d+(?:[.,]\d+)?)\s*(?:rand|r)?/);
  if (price) { out.max = (price[1] || price[2]).replace(',', '.'); s = s.replace(price[0], ' '); }
  if (/\b(cheapest|lowest price|cheap|shibhile)\b/.test(s)) { out.sort = 'low'; s = s.replace(/\b(cheapest|lowest price|cheap|shibhile)\b/g, ' '); }
  if (/\b(fresh|freshest|okusha|kusha)\b/.test(s)) out.fresh = 'fresh';
  const words = [];
  s.split(/\s+/).filter(Boolean).forEach(w => {
    if (CAT_WORDS[w] && !out.cat) { out.cat = CAT_WORDS[w]; return; }
    const zu = ZU_WORDS[w]; if (zu !== undefined) { if (zu) words.push(...zu.split(' ')); return; }
    if (!STOP_WORDS.has(w) && !/^r?\d+$/.test(w) && w !== 'rand') words.push(w);
  });
  out.q = words.join(' ').trim();
  return out;
}
// singular/plural-insensitive word match: "tomatoes" finds "Tomato Seed", "potato" finds "Potatoes"
const stem = w => w.length > 4 && w.endsWith('ies') ? w.slice(0, -3) + 'y' : w.length > 4 && w.endsWith('oes') ? w.slice(0, -2) : w.length > 3 && w.endsWith('s') && !w.endsWith('ss') ? w.slice(0, -1) : w;
const searchWords = q => String(q || '').toLowerCase().split(/[^a-z0-9'à-ÿ@]+/).filter(Boolean).map(stem);

// ================================================================ CATEGORIES
R.categories = async (r, tok) => {
  $view.innerHTML = pageHead(t('categories')) + `<div class="tiles">${['Livestock', 'Vegetables', 'Fruits', 'Seeds'].map(c => `<button class="tile" data-cat="${c}"><span>${icon(AL.categoryIconName(c))} ${t(c)}</span>${icon('chev')}</button>`).join('')}</div>`;
  $view.querySelectorAll('[data-cat]').forEach(b => b.onclick = () => { F = { ...F, q: '', cat: b.dataset.cat }; nav('browse'); });
};

// ================================================================ BROWSE + FILTER
function applyFilters(list, f) {
  const F_ = f || F;
  const words = searchWords(F_.q);
  let out = list.filter(p => {
    if (F_.cat && AL.topCategory(p.category) !== F_.cat) return false;
    if (words.length) {
      // every spoken/typed word must appear somewhere on the listing
      const hay = [p.name, p.farmer_name, p.farmer_username, p.zone, p.category, AL.topCategory(p.category), t(AL.topCategory(p.category)), p.breed, p.livestock_type].join(' ').toLowerCase();
      if (!words.every(w => hay.includes(w))) return false;
    }
    if (F_.min !== '' && p.price < +F_.min) return false;
    if (F_.max !== '' && p.price > +F_.max) return false;
    if (F_.fresh === 'fresh' && !(p.band === 'fresh' || !isPerishable(p))) return false;
    if (F_.fresh === 'good' && !(['fresh', 'good'].includes(p.band) || !isPerishable(p))) return false;
    if (F_.farmer) { const f = F_.farmer.replace(/^@/, '').toLowerCase(); if (!((p.farmer_username || '').toLowerCase().includes(f) || (p.farmer_name || '').toLowerCase().includes(f))) return false; }
    return true;
  });
  const s = { new: (a, b) => new Date(b.harvested_at) - new Date(a.harvested_at), low: (a, b) => a.price - b.price, high: (a, b) => b.price - a.price,
    az: (a, b) => a.name.localeCompare(b.name), za: (a, b) => b.name.localeCompare(a.name) }[F_.sort] || (() => 0);
  return out.sort(s);
}
const filterCount = () => ['cat', 'min', 'max', 'fresh', 'farmer'].filter(k => F[k] !== '').length + (F.sort !== 'new' ? 1 : 0);
R.browse = async (r, tok) => {
  $view.innerHTML = `<div class="search" style="margin-top:14px"><button class="back" onclick="back('home')" aria-label="${t('back')}">${icon('chevl')}</button><input id="bq" placeholder="${t('search_ph')}" aria-label="${t('search_ph')}"><button class="icon-btn mic" id="mic" aria-label="${t('voice_search')}">${icon('mic')}</button>
    <button class="btn sm" id="openFilter" style="margin-left:2px">${icon('filter', 'sm')} ${t('filter')}${filterCount() ? ` (${filterCount()})` : ''}</button></div>
    ${F.voice ? `<div class="voice-chip">${icon('mic', 'sm')} ${t('voice_heard')}: <b>“${esc(F.voice)}”</b><button id="vclear" aria-label="${t('close')}">×</button></div>` : ''}
    <div class="chip-row" id="chips"></div><div class="row between" style="margin:2px 4px 10px"><b id="cnt" style="font-size:17px;font-weight:600"></b></div><div id="grid" class="pgrid"></div>`;
  const vc = document.getElementById('vclear'); if (vc) vc.onclick = () => { F = { ...F, q: '', voice: '', cat: '', max: '', fresh: '' }; render(); };
  wireSearch(document.getElementById('bq'));
  document.getElementById('chips').innerHTML = ['', 'Vegetables', 'Fruits', 'Livestock', 'Seeds'].map(c => `<button class="chip ${F.cat === c ? 'active' : ''}" data-c="${c}">${c ? t(c) : t('all')}</button>`).join('');
  document.querySelectorAll('#chips .chip').forEach(b => b.onclick = () => { F.cat = b.dataset.c; render(); });
  document.getElementById('openFilter').onclick = openFilter;
  document.getElementById('grid').innerHTML = Array(6).fill('<div class="skel" style="height:220px;border-radius:14px"></div>').join('');
  await loadProducts();
  if (AL.stale(tok)) return;
  const list = applyFilters(P);
  document.getElementById('cnt').textContent = `${t('result')}: ${list.length}`;
  document.getElementById('grid').innerHTML = list.length ? list.map(pcard).join('') : `<div class="empty" style="grid-column:1/-1">${t('nothing_found')}</div>`;
  wireCards($view);
};
function openFilter() {
  let tab = 'sort'; const draft = { ...F };
  const el = document.createElement('div'); el.className = 'filter-sheet open'; document.body.appendChild(el);
  const tabs = [['sort', 'sort'], ['category', 'category'], ['price', 'price'], ['freshness', 'freshness'], ['farmer', 'farmer']];
  function draw() {
    const opt = (name, val, label) => `<label class="opt"><input type="radio" name="${name}" value="${val}" ${draft[name === 'fcat' ? 'cat' : name] === val ? 'checked' : ''}> ${label}</label>`;
    const panel = {
      sort: `<h4>${t('sort')}</h4>` + [['new', 'new_in'], ['low', 'price_low'], ['high', 'price_high'], ['az', 'name_az'], ['za', 'name_za']].map(([v, l]) => opt('sort', v, t(l))).join(''),
      category: `<h4>${t('category')}</h4>` + [['', t('any')], ['Vegetables', t('Vegetables')], ['Livestock', t('Livestock')], ['Fruits', t('Fruits')], ['Seeds', t('Seeds')]].map(([v, l]) => opt('fcat', v, l)).join(''),
      price: `<h4>${t('price')}</h4><div class="field"><label>${t('minimum')}</label><input id="fmin" type="number" min="0" inputmode="decimal" placeholder="R" value="${draft.min}"></div><div class="field"><label>${t('maximum')}</label><input id="fmax" type="number" min="0" inputmode="decimal" placeholder="R" value="${draft.max}"></div>`,
      freshness: `<h4>${t('freshness')}</h4>` + [['', t('any')], ['fresh', t('fresh_only')], ['good', t('good_up')]].map(([v, l]) => opt('fresh', v, l)).join(''),
      farmer: `<h4>${t('farmer')}</h4><div class="field"><input id="ffarm" placeholder="${t('farmer_ph')}" value="${esc(draft.farmer)}" autocomplete="off"></div><div id="sug"></div>`,
    }[tab];
    el.innerHTML = `<div class="fs-top"><button class="back" id="fsClose" aria-label="${t('close')}">${icon('chevl')}</button>${icon('filter')} ${t('filter')}</div>
      <div class="fs-body"><div class="fs-left">${tabs.map(([k, l]) => `<button class="fs-tab ${tab === k ? 'active' : ''}" data-tab="${k}">${t(l)}${icon('chevd', 'sm')}</button>`).join('')}</div><div class="fs-right">${panel}</div></div>
      <div class="fs-foot"><button class="btn ghost" id="fsReset">${t('reset_filters')}</button><button class="btn" id="fsApply">${t('apply')}</button></div>`;
    el.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { readDraft(); tab = b.dataset.tab; draw(); });
    el.querySelector('#fsClose').onclick = () => el.remove();
    el.querySelector('#fsReset').onclick = () => { F = { q: F.q, cat: '', sort: 'new', min: '', max: '', fresh: '', farmer: '' }; el.remove(); render(); };
    el.querySelector('#fsApply').onclick = () => { readDraft(); F = { ...F, ...draft }; el.remove(); render(); };
    const ff = el.querySelector('#ffarm');
    if (ff) ff.oninput = () => {
      const q = ff.value.replace(/^@/, '').toLowerCase(); draft.farmer = ff.value;
      const names = [...new Map(P.map(p => [p.farmer_username || p.farmer_name, p])).values()].filter(p => q && ((p.farmer_username || '').toLowerCase().includes(q) || (p.farmer_name || '').toLowerCase().includes(q))).slice(0, 5);
      el.querySelector('#sug').innerHTML = names.length ? `<div class="suggest">${names.map(p => `<button data-s="${esc(p.farmer_username || p.farmer_name)}">@${esc(p.farmer_username || p.farmer_name)} <span class="muted">· ${esc(p.farmer_name)}</span></button>`).join('')}</div>` : '';
      el.querySelectorAll('[data-s]').forEach(b => b.onclick = () => { ff.value = '@' + b.dataset.s; draft.farmer = ff.value; el.querySelector('#sug').innerHTML = ''; });
    };
  }
  function readDraft() {
    const g = n => el.querySelector(`input[name="${n}"]:checked`);
    if (g('sort')) draft.sort = g('sort').value; if (g('fcat')) draft.cat = g('fcat').value; if (g('fresh')) draft.fresh = g('fresh').value;
    const mn = el.querySelector('#fmin'), mx = el.querySelector('#fmax'), fa = el.querySelector('#ffarm');
    if (mn) draft.min = mn.value; if (mx) draft.max = mx.value; if (fa) draft.farmer = fa.value.trim();
  }
  draw();
}

// ================================================================ PRODUCT
R.product = async (r, tok) => {
  $view.innerHTML = pageHead('') + '<div class="skel" style="height:280px"></div>';
  await loadProducts(); if (AL.stale(tok)) return; const p = byId(r.arg);
  if (!p) { $view.innerHTML = pageHead('') + `<div class="empty">${t('unavailable')}</div>`; return; }
  recent = [p.id, ...recent.filter(x => x !== p.id)].slice(0, 10); LS.set('recent', recent);
  const im = imgSrc(p), d = discountPct(p), per = isPerishable(p);
  let qty = 1;
  const hrs = p.harvested_at ? (Date.now() - new Date(p.harvested_at + 'Z')) / 36e5 : 0;
  const ago = hrs < 1 ? '<1 h' : hrs < 48 ? Math.round(hrs) + ' h' : Math.round(hrs / 24) + ' d';
  $view.innerHTML = pageHead(esc(p.name), { right: `<button class="icon-btn ${wish.includes(p.id) ? 'on' : ''}" id="wl" style="color:${wish.includes(p.id) ? 'var(--danger)' : 'var(--muted)'}" aria-label="Wishlist">${icon('heart')}</button>` }) + `
    <div class="pimg" style="aspect-ratio:16/10;border-radius:16px">${im ? `<img src="${im}" alt="${esc(p.name)}" decoding="async">` : p.image_hidden ? hiddenPhoto() : icon(AL.categoryIconName(p.category), 'lg')}${d ? `<span class="ribbon">-${d}%</span>` : ''}</div>
    ${im ? `<button class="report-link" id="repImg">${icon('help', 'sm')} ${t(reported.includes(p.id) ? 'photo_reported' : 'report_photo')}</button>` : p.image_hidden ? `<p class="muted" style="font-size:12.5px;margin:6px 2px">${t('photo_hidden_note')}</p>` : ''}
    <div class="card" style="margin-top:12px"><div class="row between"><div><div class="pprice" style="font-size:26px">${money(p.price)}</div>${d ? `<span class="pwas" style="margin:0">${money(p.base_price)}</span>` : ''}</div>
      <div style="text-align:right"><span class="badge ${per ? (p.band === 'fresh' ? '' : p.band === 'good' ? 'blue' : 'warn') : 'blue'}">${bandTxt(p)}</span><div class="muted">${p.quantity} ${t('left')}</div></div></div>
      ${per ? `<div style="margin-top:12px"><div class="row between muted"><span>${t('freshness_now')}</span><b>${Math.round(p.freshness * 100)}%</b></div><div style="height:10px;background:rgba(0,0,0,.08);border-radius:99px;overflow:hidden;margin-top:4px"><i style="display:block;height:100%;width:${Math.round(p.freshness * 100)}%;background:${p.freshness >= .5 ? 'var(--brand)' : p.freshness >= .25 ? 'var(--warn)' : 'var(--danger)'}"></i></div><p class="muted" style="margin-top:6px">${t('farm_prices_note')}</p></div>` : ''}</div>
    <div class="narrow"><table class="info-table" style="margin-top:12px"><tr><td>${t('farmer')}</td><td>${esc(p.farmer_name || '')} ${p.farmer_username ? `<span class="muted">@${esc(p.farmer_username)}</span>` : ''} ${p.farmer_verified ? `<span class="badge">${icon('check', 'sm')} Verified</span>` : ''}
      ${p.farmer_rating_avg ? `<div class="stars">${'★'.repeat(Math.round(p.farmer_rating_avg))}<small>${p.farmer_rating_avg} (${p.farmer_rating_count})</small></div>` : ''}</td></tr>
      <tr><td>${t('product_rating')}</td><td>${p.product_rating_avg ? `<div class="stars">${'★'.repeat(Math.round(p.product_rating_avg))}${'☆'.repeat(5 - Math.round(p.product_rating_avg))}<small>${Number(p.product_rating_avg).toFixed(1)} (${p.product_rating_count})</small></div>` : `<span class="muted">${t('not_rated_yet')}</span>`}</td></tr>
      <tr><td>${t('category')}</td><td>${t(AL.topCategory(p.category))}</td></tr><tr><td>${t('zone_lbl')}</td><td>${esc(p.zone)}</td></tr>
      ${per ? `<tr><td>${t('harvested')}</td><td>${t('harv', { h: ago })}</td></tr>` : `<tr><td>${t('listed')}</td><td>${AL.fmtDate(p.harvested_at)}</td></tr>`}
      ${p.breed ? `<tr><td>${t('breed')}</td><td>${esc(p.breed)}</td></tr>` : ''}${p.weight_kg ? `<tr><td>${t('weight')}</td><td>${p.weight_kg} kg</td></tr>` : ''}${p.age_months ? `<tr><td>${t('age')}</td><td>${p.age_months} ${t('months')}</td></tr>` : ''}</table>
    <h2 class="h2">${t('reviews')}</h2><div id="revs" class="skel" style="height:50px"></div></div>`;
  const rep = document.getElementById('repImg'); if (rep) rep.onclick = () => reportPhotoModal(p, rep);
  document.getElementById('wl').onclick = e => { toggleWish(p.id); const on = wish.includes(p.id); e.currentTarget.style.color = on ? 'var(--danger)' : 'var(--muted)'; };
  document.getElementById('sticky').innerHTML = `<div class="sticky-buy"><div class="sticky-buy-in"><div class="qty"><button id="qm" aria-label="-">−</button><span id="qv">1</span><button id="qp" aria-label="+">+</button></div>
    <button class="btn ghost grow" id="add">${icon('cart', 'sm')} ${t('add_to_cart')}</button><button class="btn grow" id="buy">${t('buy_now')}</button></div></div>`;
  const qv = document.getElementById('qv');
  document.getElementById('qm').onclick = () => { qty = Math.max(1, qty - 1); qv.textContent = qty; };
  document.getElementById('qp').onclick = () => { qty = Math.min(p.quantity, qty + 1); qv.textContent = qty; };
  document.getElementById('add').onclick = () => addToCart(p.id, qty);
  document.getElementById('buy').onclick = () => { const line = cart.find(c => c.id === p.id); if (!line) addToCart(p.id, qty); if (cart.find(c => c.id === p.id)) nav('checkout'); };
  api(`/farmers/${p.farmer_id}/reviews`).then(rv => {
    if (AL.stale(tok)) return;
    document.getElementById('revs').outerHTML = rv.length ? rv.slice(0, 5).map(x => `<div class="card flat"><div class="stars">${'★'.repeat(x.value)}${'☆'.repeat(5 - x.value)}</div><div style="font-size:14px">${esc(x.comment || '')}</div><div class="muted">${esc(x.buyer_name)} · ${esc(x.product_name)} · ${AL.fmtDate(x.created_at)}</div></div>`).join('') : `<p class="muted">${t('no_reviews')}</p>`;
  }).catch(() => { const e = document.getElementById('revs'); if (e) e.outerHTML = ''; });
};

// ================================================================ WISHLIST
R.wishlist = async (r, tok) => {
  await loadProducts(); if (AL.stale(tok)) return; const list = wish.map(byId).filter(Boolean);
  $view.innerHTML = pageHead(t('wishlist')) + (list.length ? `<div class="pgrid">${list.map(pcard).join('')}</div>` : `<div class="empty">${icon('heart', 'lg')}<p>${t('wl_empty')}</p></div>`);
  wireCards($view);
};

// ================================================================ CART + CHECKOUT
R.cart = async (r, tok) => {
  await loadProducts();
  if (AL.stale(tok)) return;
  cart = cart.filter(c => c.qty > 0); LS.set('cart', cart);
  if (!cart.length) { $view.innerHTML = pageHead(t('cart')) + `<div class="empty">${icon('cart', 'lg')}<h3 style="margin:8px 0">${t('cart_empty')}</h3><p>${t('cart_empty_sub')}</p><p style="margin-top:14px"><button class="btn" onclick="nav('browse')">${t('categories')}</button></p></div>`; return; }
  let total = 0;
  const rows = cart.map(c => {
    const p = byId(c.id); if (!p) return `<div class="list-card"><div class="grow muted">${t('unavailable')}</div><button class="icon-btn" data-rm="${c.id}">${icon('trash')}</button></div>`;
    total += p.price * c.qty; const im = imgSrc(p, true);
    return `<div class="list-card"><div class="thumb">${im ? `<img src="${im}" alt="">` : icon(AL.categoryIconName(p.category))}</div>
      <div class="grow"><div class="pname">${esc(p.name)}</div><div class="muted">${esc(p.farmer_name || '')} · ${money(p.price)}</div>
      <div class="qty" style="margin-top:6px"><button data-dec="${c.id}">−</button><span>${c.qty}</span><button data-inc="${c.id}">+</button></div></div>
      <div style="text-align:right"><b>${money(p.price * c.qty)}</b><div><button class="icon-btn" data-rm="${c.id}" aria-label="${t('remove')}" style="color:var(--danger)">${icon('trash', 'sm')}</button></div></div></div>`;
  }).join('');
  $view.innerHTML = pageHead(t('cart')) + `<div class="narrow">` + rows + `<div class="card"><div class="row between"><b>${t('total')}</b><b style="font-size:22px;color:var(--brand-dark)">${money(total)}</b></div></div></div>`;
  document.getElementById('sticky').innerHTML = `<div class="sticky-buy"><div class="sticky-buy-in"><button class="btn block" id="go">${t('checkout')} ${icon('arrow', 'sm')}</button></div></div>`;
  document.getElementById('go').onclick = () => nav('checkout');
  const upd = (id, d) => { const c = cart.find(x => x.id === id), p = byId(id); if (!c) return; c.qty += d; if (p && c.qty > p.quantity) { c.qty = p.quantity; toast(`Only ${p.quantity} in stock`, 'bad'); } saveCart(); render(); };
  $view.querySelectorAll('[data-inc]').forEach(b => b.onclick = () => upd(b.dataset.inc, 1));
  $view.querySelectorAll('[data-dec]').forEach(b => b.onclick = () => upd(b.dataset.dec, -1));
  $view.querySelectorAll('[data-rm]').forEach(b => b.onclick = () => { cart = cart.filter(c => c.id !== b.dataset.rm); saveCart(); render(); });
};
AL.addDict('en', {
  rate_product: 'How was the product?', rate_product_hint: 'quality and freshness', rate_delivery: 'How was the delivery?', rate_farmer: 'How was the farmer?',
  rate_app: 'How was your AgriLink experience?', rate_app_hint: 'ordering, paying, tracking', app_comment_ph: 'Anything we could improve in the app? (optional)',
  rate_missing: 'Please give stars for: {what}', rate_thanks: 'Thank you for your feedback!', later: 'Later', product_rating: 'Product rating', not_rated_yet: 'Not rated yet',
  rate_nudge_title: 'Rate your delivery ({n})', rate_nudge_body: 'Tell us how the product, the delivery and the app were - it takes 20 seconds.',
});
AL.addDict('en', { eta: 'Estimated delivery', eta_note: 'an estimate, not live tracking', today: 'Today', tomorrow: 'Tomorrow',
  finding_driver: 'Waiting for a driver to pick this up', pay_now: 'Pay now', unpaid_note: 'Payment not completed. This order is released if it is not paid shortly.',
  no_driver_note: 'Cancelled: no driver was available in time.', payment_timeout_note: 'Cancelled: payment was not completed in time.', refunded_note: 'Your payment has been refunded.',
  card_number: 'Card number', card_name: 'Name on card', card_expiry: 'Expiry (MM/YY)', card_cvv: 'CVV', pay_bank: 'Your bank', choose_bank: 'Choose your bank',
  card_invalid: 'That card number is not valid.', card_name_req: 'Enter the name on the card.', expiry_invalid: 'Enter the expiry as MM/YY.', expiry_past: 'That card has expired.', cvv_invalid: 'Enter the 3 or 4 digit security code.',
  bank_required: 'Choose your bank.', pm_no_digits: 'This saved card has no digits stored - pay with a new card instead.', processing: 'Processing…',
  pay_secure: 'Card number and expiry never leave this device - only the last 4 digits and the brand are kept. No CVV is needed because nothing is charged.', sandbox_cards: 'Sandbox test cards: 4242 4242 4242 4242 succeeds, 4000 0000 0000 0002 is declined.',
  receipt: 'Receipt', paid_with: 'Paid with', reference: 'Reference', refunded: 'refunded', failed: 'failed', paid: 'paid',
  simulated: 'Simulated', sandbox_checkout: 'Use test card 4242 4242 4242 4242 (any future expiry) - 4000 0000 0000 0002 shows a decline.',
  sandbox_receipt: 'This receipt is for a simulated payment - you were not charged.', sandbox_saved: 'Only a card brand and the last 4 digits are saved - never a full number or CVV.',
  card_brand: 'Card brand', last4_hint: 'Only the last 4 digits - never enter a full card number or CVV here.', last4_bad: 'Enter exactly 4 digits.',
  return_explain: 'Returns can be requested within 48 hours of delivery. An AgriLink administrator reviews every request - if it is approved you are refunded (sandbox: no real money moves).',
  return_submit: 'Send return request', return_reason_req: 'Tell us what went wrong (at least 5 characters).', return_sent: 'Return request sent for review',
  return_reviewing: 'Return requested - an administrator is reviewing it. You will be refunded if it is approved.',
  return_approved_note: 'Return approved and refunded', return_rejected_note: 'Return request not approved' });
// isiZulu below has not yet been reviewed by a fluent speaker
AL.addDict('zu', { eta: 'Isikhathi sokufika esilindelekile', eta_note: 'isilinganiso, hhayi ukulandelela bukhoma', today: 'Namuhla', tomorrow: 'Kusasa',
  finding_driver: 'Silindele umshayeli ozothatha', pay_now: 'Khokha manje', unpaid_note: 'Inkokhelo ayiphelelisiwe. I-oda lizakhululwa uma lingakhokhelwa maduze.',
  no_driver_note: 'Likhanseliwe: akutholakalanga umshayeli ngesikhathi.', payment_timeout_note: 'Likhanseliwe: inkokhelo ayiphelelisiwe ngesikhathi.', refunded_note: 'Imali yakho ibuyiselwe.',
  card_number: 'Inombolo yekhadi', card_name: 'Igama elikukhadi', card_expiry: 'Usuku lokuphelelwa (MM/YY)', card_cvv: 'CVV', receipt: 'Irisidi', reference: 'Inkomba', processing: 'Kuyacutshungulwa…' });

// ---------------------------------------------------------------- delivery estimate
function fmtEta(o) {
  if (!o.eta_from) return '';
  const a = new Date(o.eta_from), b = new Date(o.eta_to), now = new Date();
  const day = d => d.toDateString() === now.toDateString() ? t('today') : d.toDateString() === new Date(now.getTime() + 864e5).toDateString() ? t('tomorrow') : d.toLocaleDateString('en-ZA', { day: 'numeric', month: 'short' });
  const hm = d => d.toLocaleTimeString('en-ZA', { hour: '2-digit', minute: '2-digit' });
  return `${day(a)}, ${hm(a)} – ${day(b) === day(a) ? '' : day(b) + ', '}${hm(b)}`;
}
const etaLine = o => o.eta_from ? `<div class="row" style="margin-top:10px;align-items:flex-start;gap:8px">${icon('clock', 'sm')}<div><b>${t('eta')}:</b> ${fmtEta(o)}<div class="muted" style="font-size:12px">${t('eta_note')}</div></div></div>` : '';
const cancelNote = o => ({ no_driver: t('no_driver_note'), payment_timeout: t('payment_timeout_note'), farmer_timeout: t('farmer_timeout_note'), buyer_cancelled: t('buyer_cancelled_note') }[o.cancel_reason] || t('cancelled_note')) + (o.payment_status === 'refunded' ? ' ' + t('refunded_note') : '');

// ---------------------------------------------------------------- payment form
// SANDBOX: card number and expiry are checked here and then discarded - the
// server only ever receives the last four digits and the brand. No CVV is asked
// for (nothing is ever charged), see the banner shown with every payment form.
const luhn = n => { let sum = 0, alt = false; for (let i = n.length - 1; i >= 0; i--) { let d = +n[i]; if (alt) { d *= 2; if (d > 9) d -= 9; } sum += d; alt = !alt; } return sum % 10 === 0; };
const cardBrand = n => /^4/.test(n) ? 'Visa' : /^(5[1-5]|2(2[2-9]|[3-6]\d|7[01]|720))/.test(n) ? 'Mastercard' : /^3[47]/.test(n) ? 'Amex' : 'Card';
const BANKS = ['FNB', 'Standard Bank', 'Absa', 'Nedbank', 'Capitec'];
function mountPayPicker(host, pms) {
  let method = pms.length ? 'pm:' + (pms.find(m => m.is_default) || pms[0]).id : 'card';
  const opts = pms.map(m => [`pm:${m.id}`, `${esc(m.label)}${m.last4 ? ' •••• ' + m.last4 : ''}${m.is_default ? ` <span class="badge">${t('default')}</span>` : ''}`]).concat([['card', t('pay_card')], ['eft', t('pay_eft')]]);
  const fields = () => method === 'card' ? `<div class="field"><label>${t('card_number')}</label><input id="pcn" inputmode="numeric" autocomplete="off" maxlength="23" placeholder="1234 5678 9012 3456"></div>
      <div class="field"><label>${t('card_name')}</label><input id="pcname" autocomplete="off" maxlength="40"></div>
      <div class="field"><label>${t('card_expiry')}</label><input id="pcexp" inputmode="numeric" autocomplete="off" maxlength="5" placeholder="MM/YY" style="max-width:180px"></div>
      <p class="muted" style="font-size:12px;margin:2px 4px">${t('pay_secure')}</p><p class="muted" style="font-size:12px;margin:2px 4px">${t('sandbox_cards')}</p>`
    : method === 'eft' ? `<div class="field"><label>${t('pay_bank')}</label><select id="pbank"><option value="">${t('choose_bank')}</option>${BANKS.map(b => `<option>${b}</option>`).join('')}</select></div>` : '';
  const draw = () => {
    host.innerHTML = AL.sandboxBanner() + opts.map(([v, l]) => `<label class="opt"><input type="radio" name="pmx" value="${v}" ${method === v ? 'checked' : ''}> <span>${l}</span></label>`).join('') + `<div id="payx" style="margin-top:8px">${fields()}</div>`;
    host.querySelectorAll('[name=pmx]').forEach(r => r.onchange = () => { method = r.value; draw(); });
    const cn = host.querySelector('#pcn'); if (cn) cn.oninput = () => { cn.value = cn.value.replace(/\D/g, '').slice(0, 19).replace(/(.{4})/g, '$1 ').trim(); };
    const ex = host.querySelector('#pcexp'); if (ex) ex.oninput = () => { let d = ex.value.replace(/\D/g, '').slice(0, 4); ex.value = d.length > 2 ? d.slice(0, 2) + '/' + d.slice(2) : d; };
  };
  draw();
  // returns what the server needs, or throws a message the buyer can act on
  return () => {
    if (method.startsWith('pm:')) {
      const m = pms.find(x => 'pm:' + x.id === method);
      if (m.kind === 'card') { if (!m.last4) throw new Error(t('pm_no_digits')); return { kind: 'card', last4: m.last4, brand: m.label }; }
      return { kind: 'eft', last4: null, brand: m.label };
    }
    if (method === 'eft') { const b = host.querySelector('#pbank').value; if (!b) throw new Error(t('bank_required')); return { kind: 'eft', last4: null, brand: b }; }
    const num = host.querySelector('#pcn').value.replace(/\D/g, ''), name = host.querySelector('#pcname').value.trim();
    const exp = host.querySelector('#pcexp').value;
    if (num.length < 13 || !luhn(num)) throw new Error(t('card_invalid'));
    if (name.length < 2) throw new Error(t('card_name_req'));
    const mm = /^(\d\d)\/(\d\d)$/.exec(exp); if (!mm || +mm[1] < 1 || +mm[1] > 12) throw new Error(t('expiry_invalid'));
    if (new Date(2000 + +mm[2], +mm[1], 1) <= new Date()) throw new Error(t('expiry_past'));
    return { kind: 'card', last4: num.slice(-4), brand: cardBrand(num) };
  };
}
async function payOrder(orderId, pi) {
  const pay = await api('/payments/checkout', { method: 'POST', body: JSON.stringify({ order_id: orderId, method: pi.kind, card_last4: pi.last4 || null, card_brand: pi.brand || null }) });
  return api(`/payments/${pay.id}/confirm`, { method: 'POST' });
}
const payLabel = (paid) => paid.method === 'card' ? `${esc(paid.card_brand || 'Card')} •••• ${esc(paid.card_last4 || '')}` : `EFT${paid.card_brand ? ' · ' + esc(paid.card_brand) : ''}`;

window.nav = nav;

R.checkout = async (r, tok) => {
  await loadProducts(); if (AL.stale(tok)) return;
  const items = cart.map(c => ({ c, p: byId(c.id) })).filter(x => x.p);
  if (!items.length) return nav('cart');
  const u = AL.session.user; const pms = await api('/me/payment-methods').catch(() => []);
  const total = items.reduce((s, x) => s + x.p.price * x.c.qty, 0);
  const placed = {};    // product id -> order already created, so retrying after a declined card pays the SAME order
  $view.innerHTML = pageHead(t('checkout'), { fallback: 'cart' }) + `<div class="narrow">${AL.sandboxBanner(t('sandbox_checkout'))}
    <div class="card"><div class="row between"><div><div class="muted">${t('delivery_to')}</div><b>${esc(u.address || '—')}</b><div class="muted">${esc(u.zone || '')}</div></div><button class="btn sm ghost" onclick="nav('location')">${t('change')}</button></div></div>
    <h2 class="h2">${t('payment')}</h2><div class="card" id="pm"></div>
    <div class="card">${items.map(x => `<div class="row between" style="font-size:14px;margin:4px 0"><span>${x.c.qty} × ${esc(x.p.name)}</span><b>${money(x.p.price * x.c.qty)}</b></div>`).join('')}<hr class="section-line" style="margin:10px 0"><div class="row between"><b>${t('total')}</b><b style="font-size:20px;color:var(--brand-dark)">${money(total)}</b></div></div>
    <p class="muted" style="margin:8px 4px">${t('sandbox_pay')}</p><div class="err" id="cerr"></div></div>`;
  const readPayment = mountPayPicker(document.getElementById('pm'), pms);
  document.getElementById('sticky').innerHTML = `<div class="sticky-buy"><div class="sticky-buy-in"><button class="btn block" id="pay">${t('place_order')} · ${money(total)}</button></div></div>`;
  document.getElementById('pay').onclick = async () => {
    const btn = document.getElementById('pay'), cerr = document.getElementById('cerr'); cerr.textContent = '';
    let pi; try { pi = readPayment(); } catch (e) { cerr.textContent = e.message; return; }   // validate BEFORE any order is created
    btn.disabled = true; btn.textContent = t('processing');
    const done = [], failed = [];
    for (const { c, p } of items) {
      try {
        const o = placed[p.id] || (placed[p.id] = await api('/orders', { method: 'POST', body: JSON.stringify({ product_id: p.id, quantity: c.qty }) }));
        const paid = await payOrder(o.id, pi);
        done.push({ p, o, paid }); delete placed[p.id]; cart = cart.filter(x => x.id !== p.id);
      } catch (e) {
        failed.push(`${p.name}: ${e.message}`);
        if (/no longer be paid/.test(e.message)) delete placed[p.id];   // the unpaid order expired - the next try places a fresh one
      }
    }
    saveCart(); PT = 0; AL.dropCache('/orders');
    if (failed.length) { cerr.innerHTML = failed.map(esc).join('<br>'); btn.disabled = false; btn.textContent = `${t('place_order')} · ${money(total)}`; if (!done.length) return; }
    if (done.length) {
      $view.innerHTML = `<div class="narrow"><div class="empty">${icon('check', 'lg')}<h2 class="h1" style="margin:10px 0">${t('order_placed')}</h2><p>${t('order_placed_sub')}</p></div>
        ${AL.sandboxBanner(t('sandbox_receipt'))}<h2 class="h2">${t('receipt')}</h2>` + done.map(({ p, o, paid }) => `<div class="card"><div class="row between"><b>${esc(p.name)}</b><b>${money(paid.amount)}</b></div>
          <div class="muted">${t('paid_with')}: ${payLabel(paid)} <span class="badge warn">${t('simulated')}</span></div><div class="muted">${t('reference')}: ${esc(paid.reference || '')}</div>${etaLine(o)}</div>`).join('') +
        `<p style="margin-top:16px" class="row"><button class="btn" onclick="nav('track')">${t('track_delivery')}</button><button class="btn ghost" onclick="nav('orders')">${t('view_orders')}</button></p></div>`;
      document.getElementById('sticky').innerHTML = '';
    }
  };
};

// Pay for an order that was placed but not paid yet (e.g. after a declined card)
async function payModal(o) {
  const pms = await api('/me/payment-methods').catch(() => []);
  const m = AL.modal({ title: `${t('pay_now')} · ${money(o.price)}`, html: `<p class="muted">${esc(o.product_name)}</p><div id="pmm"></div><div class="err" id="pme"></div>`,
    actions: [{ label: t('cancel') }, { label: t('pay_now'), cls: '', onClick: async root => {
      let pi; try { pi = read(); } catch (e) { root.querySelector('#pme').textContent = e.message; return false; }
      try { await payOrder(o.id, pi); toast(t('paid'), 'good'); AL.dropCache('/orders'); render(); } catch (e) { root.querySelector('#pme').textContent = e.message; return false; } } }] });
  const read = mountPayPicker(m.el.querySelector('#pmm'), pms);
}

// ================================================================ PHOTO REPORTS (v0.9.3)
// We can't stop a farmer uploading a misleading photo, so buyers can flag one.
// Enough reports hide the photo until the farmer replaces it or an admin reviews it.
const REPORT_REASONS = ['wrong_product', 'stock_photo', 'quality_misleading', 'inappropriate', 'other'];
function reportPhotoModal(p, btn) {
  if (reported.includes(p.id)) return toast(t('photo_reported'), '');
  AL.modal({ title: t('report_photo_title'), html: `<p class="muted" style="font-size:13.5px">${esc(p.name)} - ${t('report_photo_explain')}</p>
    <div class="report-reasons" style="margin-top:8px">${REPORT_REASONS.map((r, i) => `<label class="opt"><input type="radio" name="rr" value="${r}" ${i === 0 ? 'checked' : ''}> <span>${t('rr_' + r)}<small>${t('rr_' + r + '_hint')}</small></span></label>`).join('')}</div>
    <div class="field" style="margin-top:6px"><textarea id="rn" maxlength="300" placeholder="${t('report_note_ph')}"></textarea></div><div class="err" id="re"></div>`,
    actions: [{ label: t('cancel') }, { label: t('report_send'), cls: 'danger', onClick: async root => {
      const reason = root.querySelector('input[name=rr]:checked').value, note = root.querySelector('#rn').value.trim();
      if (reason === 'other' && note.length < 5) { AL.flag(root.querySelector('#rn'), t('report_note_req')); return false; }
      try {
        const r = await api(`/products/${p.id}/report-image`, { method: 'POST', body: JSON.stringify({ reason, note: note || null }) });
        reported = [...reported, p.id]; LS.set('reported', reported);
        toast(r.just_hidden ? t('report_hidden') : t('report_thanks'), 'good');
        if (btn) { btn.textContent = t('photo_reported'); btn.disabled = true; }
        if (r.just_hidden) { PT = 0; render(); }
      } catch (e) {
        if (/already reported/i.test(e.message)) { reported = [...reported, p.id]; LS.set('reported', reported); }
        root.querySelector('#re').textContent = e.message; return false;
      } } }] });
}
AL.addDict('en', {
  report_photo: 'Photo doesn’t match? Report it', photo_reported: 'You reported this photo - thank you', report_photo_order: 'Didn’t look like the photo? Report the photo',
  report_photo_title: 'Report this photo', report_photo_explain: 'tell us what’s wrong. When several buyers report a photo it is hidden until the farmer uploads a real one, and an administrator reviews it.',
  rr_wrong_product: 'It shows a different product', rr_wrong_product_hint: 'e.g. cabbage pictured, spinach listed',
  rr_stock_photo: 'It’s a stock or internet photo', rr_stock_photo_hint: 'not a photo of the farmer’s real item',
  rr_quality_misleading: 'Quality looks much better than it is', rr_quality_misleading_hint: 'e.g. what you received looked different',
  rr_inappropriate: 'It’s inappropriate or offensive', rr_inappropriate_hint: 'e.g. offensive or unrelated images',
  rr_other: 'Something else', rr_other_hint: 'please describe it below',
  report_note_ph: 'Anything else we should know? (optional)', report_note_req: 'Please describe the problem (at least 5 characters).', report_send: 'Send report',
  report_thanks: 'Thanks - the photo has been reported for review', report_hidden: 'Thanks - this photo is now hidden until it is reviewed',
  photo_under_review: 'Photo under review', photo_hidden_note: 'Buyers reported this listing’s photo, so it’s hidden until the farmer uploads a real one.',
  farmer_timeout_note: 'Cancelled: the farmer didn’t approve it within 15 minutes.', buyer_cancelled_note: 'You cancelled this order.',
});
AL.addDict('zu', {
  report_photo: 'Isithombe asifani? Bika', photo_reported: 'Usibikile lesi sithombe - siyabonga', report_photo_title: 'Bika lesi sithombe', report_send: 'Thumela umbiko',
  rr_wrong_product: 'Sikhombisa omunye umkhiqizo', rr_stock_photo: 'Isithombe sase-inthanethi', rr_quality_misleading: 'Ikhwalithi ibukeka ingcono kunangempela',
  rr_inappropriate: 'Asifanele noma siyacasula', rr_other: 'Okunye', photo_under_review: 'Isithombe siyabuyekezwa',
  farmer_timeout_note: 'Likhanseliwe: umlimi akalivumanga phakathi kwemizuzu engu-15.',
});
// When a countdown reaches zero the server cancels the order on its next sweep
// (every ~20 s); refresh the page shortly after so the new status shows.
window.addEventListener('agrilink:deadline', AL.debounce(() => { AL.dropCache('/orders'); if (['orders', 'track'].includes(parse().name)) render(); }, 22000));
window.addEventListener('agrilink:rt', ev => { if (ev.detail?.type === 'notification' && ['orders', 'track'].includes(parse().name)) { AL.dropCache('/orders'); render(); } });

// ================================================================ ORDERS
const STAGE = { pending: 0, accepted: 1, transit: 2, delivered: 3 };
function tracker(status) {
  const cur = STAGE[status] ?? 0, labels = [t('t_placed'), t('t_approved'), t('t_way'), t('t_delivered')];
  return `<div class="tracker">${labels.map((l, i) => `<div class="tstep ${i < cur || status === 'delivered' ? 'done' : ''} ${i === cur && status !== 'delivered' ? 'cur' : ''}"><div class="d">${i < cur || status === 'delivered' ? icon('check') : ''}</div>${l}</div>`).join('')}</div>`;
}
const statusBadge = s => `<span class="badge ${{ pending: 'warn', accepted: 'blue', transit: 'blue', delivered: '', cancelled: 'bad', returned: 'bad', return_requested: 'warn' }[s] || 'grey'}">${t('order_status_' + s)}</span>`;
const TABS = { all: null, pending: ['pending'], processing: ['accepted', 'transit'], completed: ['delivered'], returns: ['return_requested', 'returned'] };
const RETURN_HOURS = 48;
const canReturn = o => o.status === 'delivered' && !o.return_reviewed_at && o.delivered_at && (Date.now() - new Date(/Z$/.test(o.delivered_at) ? o.delivered_at : o.delivered_at + 'Z')) < RETURN_HOURS * 36e5;
const returnNote = o => o.status === 'return_requested' ? `<div class="sandbox-note" style="margin-top:8px">${t('return_reviewing')}<div class="muted">“${esc(o.return_reason || '')}”</div></div>`
  : o.status === 'returned' ? `<p class="muted" style="margin-top:8px">${t('return_approved_note')}${o.return_review_note ? ` — ${esc(o.return_review_note)}` : ''}</p>`
  : (o.status === 'delivered' && o.return_reviewed_at) ? `<p class="muted" style="margin-top:8px">${t('return_rejected_note')}: ${esc(o.return_review_note || '')}</p>` : '';
R.orders = async (r, tok) => {
  const tab = r.q.get('tab') || 'all';
  $view.innerHTML = pageHead(t('my_orders')) + `<div class="narrow"><div class="tabs">${[['all', 'all_orders'], ['pending', 'pending_orders'], ['processing', 'processing_orders'], ['completed', 'completed_orders'], ['returns', 'returns']].map(([k, l]) => `<button class="${tab === k ? 'active' : ''}" data-tab="${k}">${t(l)}</button>`).join('')}</div><div id="ol"><div class="skel" style="height:90px"></div></div></div>`;
  $view.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => nav('orders?tab=' + b.dataset.tab));
  await AL.cachedGet('/orders/mine', all => { if (!AL.stale(tok)) drawOrders(all, tab); });
};
function drawOrders(all, tab) {
  const ol = document.getElementById('ol'); if (!ol) return;
  const list = TABS[tab] ? all.filter(o => TABS[tab].includes(o.status)) : all;
  ol.innerHTML = list.length ? list.map(o => {
    const im = o.image_url ? AL.imageUrl(o.image_url) : o.image_base64 ? (AL.safeDataUrl(o.image_base64.startsWith('data:') ? o.image_base64 : 'data:image/jpeg;base64,' + o.image_base64) || null) : null;
    return `<div class="card"><div class="row"><div class="thumb">${im ? `<img src="${im}" alt="" loading="lazy" decoding="async">` : icon(AL.categoryIconName(o.category))}</div>
      <div class="grow"><b>${esc(o.product_name)}</b><div class="muted">${t('qty')} ${o.quantity} · ${t('from_farmer')} ${esc(o.farmer_name || '')}</div><div class="muted">${AL.fmtDate(o.created_at)}</div></div>
      <div style="text-align:right"><b>${money(o.price)}</b><div style="margin-top:4px">${statusBadge(o.status)}</div></div></div>
      ${['pending', 'accepted', 'transit'].includes(o.status) ? tracker(o.status) + etaLine(o) : ''}
      ${o.status === 'accepted' ? `<p class="muted" style="margin-top:8px">${t('finding_driver')}</p>` : ''}
      ${o.status === 'pending' ? `<p class="muted" style="margin-top:8px">${t(o.payment_status === 'paid' ? 'awaiting_farmer' : 'unpaid_note')}</p>` : ''}
      ${AL.countdownHtml(o, 'buyer')}
      ${o.status === 'cancelled' ? `<p class="muted" style="margin-top:8px">${cancelNote(o)}</p>` : ''}
      ${returnNote(o)}
      ${['accepted', 'transit'].includes(o.status) && o.handoff_code ? `<div class="sandbox-note" style="margin-top:8px">${t('handoff_code')}: <b class="mono" style="font-size:18px;letter-spacing:3px">${esc(o.handoff_code)}</b><div class="muted" style="font-size:12px">${t('handoff_hint')}</div></div>` : ''}
      <div class="row" style="margin-top:10px;flex-wrap:wrap">
        ${o.status === 'delivered' && !o.rated ? `<button class="btn sm" data-rate="${o.id}">${icon('star', 'sm')} ${t('rate')}</button>` : ''}
        ${canReturn(o) ? `<button class="btn sm ghost" data-ret="${o.id}">${t('return_item')}</button>` : ''}
        ${o.status === 'pending' && ['unpaid', 'failed', 'pending'].includes(o.payment_status) ? `<button class="btn sm" data-pay="${o.id}">${icon('card', 'sm')} ${t('pay_now')}</button>` : ''}
        ${o.status === 'pending' ? `<button class="btn sm ghost" data-cancel="${o.id}">${t('cancel_pending_order')}</button>` : ''}
        ${o.status === 'transit' ? `<button class="btn sm ghost" data-track="${o.id}">${icon('truck', 'sm')} ${t('track')}</button>` : ''}
        ${['pending', 'accepted', 'transit'].includes(o.status) ? `<button class="btn sm ghost" data-msg="${o.id}">${icon('headset', 'sm')} ${t('message')}</button>` : ''}
        ${['delivered', 'return_requested', 'returned'].includes(o.status) && o.image_url && !reported.includes(o.product_id) ? `<button class="report-link" data-rep="${o.id}">${t('report_photo_order')}</button>` : ''}</div></div>`;
  }).join('') : `<div class="empty">${t('no_orders')}</div>`;
  const orders = Object.fromEntries(all.map(o => [o.id, o]));
  $view.querySelectorAll('[data-rep]').forEach(b => b.onclick = () => { const o = orders[b.dataset.rep]; reportPhotoModal({ id: o.product_id, name: o.product_name }, b); });
  $view.querySelectorAll('[data-rate]').forEach(b => b.onclick = () => rateModal(orders[b.dataset.rate]));
  $view.querySelectorAll('[data-ret]').forEach(b => b.onclick = () => returnModal(orders[b.dataset.ret]));
  $view.querySelectorAll('[data-pay]').forEach(b => b.onclick = () => payModal(orders[b.dataset.pay]));
  $view.querySelectorAll('[data-cancel]').forEach(b => b.onclick = async () => {
    if (!await AL.confirm(t('cancel_pending_order'), t('cancel_pending_explain'), t('cancel_pending_order'), true)) return;
    b.disabled = true;
    try { await api(`/orders/${b.dataset.cancel}/buyer-cancel`, { method: 'POST' }); toast(t('cancel_pending_done'), 'good'); AL.dropCache('/orders'); render(); }
    catch (e) { toast(e.message, 'bad'); b.disabled = false; }
  });
  $view.querySelectorAll('[data-track]').forEach(b => b.onclick = () => AL.trackOrder(b.dataset.track, orders[b.dataset.track].product_name));
  $view.querySelectorAll('[data-msg]').forEach(b => b.onclick = () => AL.openChat(b.dataset.msg, orders[b.dataset.msg].product_name));
}
function starPick(id) { return `<div class="starpick" id="${id}" data-v="0">${[1, 2, 3, 4, 5].map(i => `<span data-i="${i}" role="button" aria-label="${i} stars">★</span>`).join('')}</div>`; }
function wireStars(root) {
  root.querySelectorAll('.starpick').forEach(sp => sp.querySelectorAll('span').forEach(s => s.onclick = () => {
    sp.dataset.v = s.dataset.i; sp.querySelectorAll('span').forEach(x => x.classList.toggle('on', +x.dataset.i <= +s.dataset.i));
  }));
}
function rateModal(o) {
  const row = (id, label, hint) => `<div class="lbl" style="margin-top:10px">${label}${hint ? ` <span class="muted" style="font-weight:400;font-size:12px">${hint}</span>` : ''}</div>${starPick(id)}`;
  const m = AL.modal({ title: t('rate_title'), html: `<p class="muted">${esc(o.product_name)} · ${esc(o.farmer_name || '')}</p>
    ${row('s1', t('rate_product'), t('rate_product_hint'))}
    ${o.transport_id ? row('s3', t('rate_delivery'), o.transport_name ? '(' + esc(o.transport_name) + ')' : '') : ''}
    ${row('s2', t('rate_farmer'), '')}
    <div class="field" style="margin-top:8px"><textarea id="rc" maxlength="500" placeholder="${t('comment_ph')}" style="width:100%;border:3px solid var(--brand);border-radius:16px;padding:10px"></textarea></div>
    <hr class="section-line" style="margin:12px 0">
    ${row('s4', t('rate_app'), t('rate_app_hint'))}
    <div class="field" style="margin-top:8px"><textarea id="ra" maxlength="500" placeholder="${t('app_comment_ph')}" style="width:100%;border:3px solid var(--brand);border-radius:16px;padding:10px"></textarea></div><div class="err" id="re"></div>`,
    actions: [{ label: t('later') }, { label: t('submit'), cls: 'primary', onClick: async root => {
      const v = id => +root.querySelector('#' + id)?.dataset.v || 0;
      const missing = [['s1', 'rate_product'], ...(o.transport_id ? [['s3', 'rate_delivery']] : []), ['s2', 'rate_farmer'], ['s4', 'rate_app']].filter(([id]) => !v(id));
      if (missing.length) { root.querySelector('#re').textContent = t('rate_missing', { what: missing.map(([, k]) => t(k).replace(/\?$/, '')).join(', ') }); return false; }
      try {
        await api('/orders/rate', { method: 'POST', body: JSON.stringify({ order_id: o.id, product_value: v('s1'), delivery_value: v('s3') || null, farmer_value: v('s2'), app_value: v('s4'),
          comment: root.querySelector('#rc').value.trim() || null, app_comment: root.querySelector('#ra').value.trim() || null }) });
        toast(t('rate_thanks'), 'good'); render();
      } catch (e) { root.querySelector('#re').textContent = e.message; return false; } } }] });
  wireStars(m.el);
}
function returnModal(o) {
  AL.modal({ title: t('return_title'), html: `<p class="muted">${esc(o.product_name)} · ${money(o.price)}</p><p class="muted" style="font-size:13px">${t('return_explain')}</p><div class="field"><label>${t('return_why')}</label><textarea id="rr" maxlength="300"></textarea></div><div class="err" id="re"></div>`,
    actions: [{ label: t('cancel') }, { label: t('return_submit'), cls: 'danger', onClick: async root => {
      const why = root.querySelector('#rr');
      if (why.value.trim().length < 5) { AL.flag(why, t('return_reason_req')); return false; }
      try { await api(`/orders/${o.id}/return`, { method: 'POST', body: JSON.stringify({ reason: why.value.trim() }) }); toast(t('return_sent'), 'good'); render(); }
      catch (e) { root.querySelector('#re').textContent = e.message; return false; } } }] });
}

R.track = async (r, tok) => {
  $view.innerHTML = pageHead(t('track_delivery')) + '<div class="skel" style="height:110px"></div>';
  const list = (await AL.cachedGet('/orders/mine', () => {})).filter(o => ['pending', 'accepted', 'transit'].includes(o.status));
  if (AL.stale(tok)) return;
  $view.innerHTML = pageHead(t('track_delivery')) + `<div class="narrow">` + (list.length ? list.map(o => `<div class="card"><div class="row between"><b>${esc(o.product_name)}</b>${statusBadge(o.status)}</div>
    <div class="muted">${esc(o.farmer_name || '')} → ${esc(o.dropoff_zone || '')}${o.distance_km ? ` · ${o.distance_km} km` : ''}</div>${tracker(o.status)}${etaLine(o)}${o.status === 'accepted' ? `<p class="muted" style="margin-top:8px">${t('finding_driver')}</p>` : ''}${AL.countdownHtml(o, 'buyer')}
    ${o.transport_name ? `<div class="row" style="margin-top:10px">${icon('truck')}<div><b>${esc(o.transport_name)}</b><div class="muted">${esc(o.transport_vehicle || t('driver'))}</div></div></div>` : ''}</div>`).join('') : `<div class="empty">${icon('truck', 'lg')}<p>${t('no_active')}</p></div>`) + `</div>`;
};

// ================================================================ NOTIFICATIONS
async function refreshUnread() { try { notifUnread = (await AL.loadNotifications()).filter(n => !n.read).length; paintNav(); } catch (e) { /* offline */ } }
R.notifications = async (r, tok) => {
  $view.innerHTML = pageHead(t('notifications'), { right: `<button class="link" id="mr">${t('mark_read')}</button>` }) + '<div class="narrow"><div id="nl"><div class="skel" style="height:70px"></div></div></div>';
  const [list] = await Promise.all([AL.loadNotifications(), loadProducts()]);
  if (AL.stale(tok)) return;
  const prefs = await api('/auth/preferences').catch(() => ({ notifications: {} }));
  const deals = prefs.notifications.promotions === false ? [] : P.filter(p => discountPct(p) > 0).sort((a, b) => discountPct(b) - discountPct(a)).slice(0, 3);
  document.getElementById('nl').innerHTML =
    (deals.length ? `<div class="sec-head"><div class="l">${icon('tag')}<span>${t('deals_title')}</span></div></div><div class="hscroll">${deals.map(pcard).join('')}</div>` : '') +
    (list.length ? list.map(n => `<div class="list-card" style="${n.read ? '' : 'border-color:var(--brand);background:rgba(255,255,255,.95)'}"><div class="thumb">${icon(AL.NOTIF_ICON[n.kind] || 'bell')}</div><div class="grow"><b>${esc(n.title)}</b><div class="muted" style="font-size:13px">${esc(n.body || '')}</div><div class="muted" style="font-size:11px">${AL.timeAgo(n.created_at)}</div></div></div>`).join('') : `<div class="empty">${icon('bell', 'lg')}<p>${t('no_notifs')}</p></div>`);
  wireCards($view);
  document.getElementById('mr').onclick = async () => { await api('/notifications/read-all', { method: 'POST' }); notifUnread = 0; paintNav(); render(); };
  api('/notifications/read-all', { method: 'POST' }).then(() => { notifUnread = 0; paintNav(); });
};

// ================================================================ LOCATION
R.location = async (r, tok) => {
  const u = AL.session.user;
  $view.innerHTML = pageHead(t('my_location')) + `<div class="narrow"><div class="card"><b>${t('location_title')}</b><p class="muted">${t('location_sub')}</p>
    <div class="field" style="margin-top:12px"><label>${t('zone')}</label><select id="lz">${AL.ZONES.map(z => `<option ${u.zone === z ? 'selected' : ''}>${z}</option>`).join('')}</select></div>
    <div class="field"><label>${t('home_address')}</label><textarea id="la">${esc(u.address || '')}</textarea></div><div class="err" id="le"></div><button class="btn" id="ls">${t('save_location')}</button></div></div><div class="map-box" id="lm" style="margin-top:12px"></div>`;
  const draw = () => AL.zoneMap(document.getElementById('lm'), { focus: document.getElementById('lz').value });
  document.getElementById('lz').onchange = draw; draw();
  document.getElementById('ls').onclick = async () => {
    const la = document.getElementById('la'), ar = AL.V.address(la.value); AL.flag(la, ar); if (!ar.ok) return;
    try { const nu = await api('/auth/me', { method: 'PUT', body: JSON.stringify({ zone: document.getElementById('lz').value, address: ar.value }) }); AL.updateUser(nu); toast(t('saved'), 'good'); }
    catch (e) { document.getElementById('le').textContent = e.message; }
  };
};

// ================================================================ PROFILE (accordion from the design)
function subRow(label, val) { return `<div class="sub-row"><span>${label}</span>${val ? `<b>${esc(val)}</b>` : ''}</div>`; }
function tapRow(id, label) { return `<button class="sub-row tap" id="${id}">${label}${icon('chev', 'sm')}</button>`; }
R.profile = async (r, tok) => {
  let u = await api('/auth/me'); AL.updateUser(u);
  const prefs = await api('/auth/preferences').catch(() => ({ language: AL.lang, notifications: {} })); const np = prefs.notifications || {};
  if (AL.stale(tok)) return;
  const open = r.q.get('open');
  const sec = (key, ic, title, body) => `<div class="acc ${open === key ? 'open' : ''}" data-acc="${key}"><button class="acc-h">${icon(ic)}<span>${title}</span>${icon('chev', 'chev')}</button><div class="acc-b">${body}</div></div>`;
  $view.innerHTML = `<div class="page-head"><button class="back" onclick="back('home')" aria-label="${t('back')}">${icon('chevl')}</button><div class="muted" style="line-height:1.2">Manage<br>My Profile</div></div>
    <div class="narrow">
    <div class="prof-head"><span class="circ">${icon('user', 'lg')}</span><h2>${esc(u.first_name ? u.first_name : u.name)}</h2><div class="prof-user">@${esc(u.username || '')}</div></div>
    ${sec('personal', 'user', t('personal_info'), subRow(t('first_name'), u.first_name) + subRow(t('last_name'), u.last_name) + subRow(t('email'), u.email) + subRow(t('phone'), u.phone) + tapRow('editInfo', t('edit_info')))}
    ${sec('address', 'pin', t('delivery_address'), subRow(t('home_address'), u.address) + subRow(t('zone'), u.zone) + tapRow('chgLoc', t('change_location')))}
    ${sec('security', 'lock', t('security'), tapRow('chgPw', t('change_password')) + tapRow('tfa', u.email_2fa_enabled ? t('disable_2fa') : t('enable_2fa')) + tapRow('delAcc', t('delete_account')))}
    ${sec('payment', 'card', t('payment_methods'), tapRow('mngPm', t('add_manage_pm')) + tapRow('payHist', t('payment_history')))}
    ${sec('orders', 'pkg', t('my_orders'), [['all', 'order_history'], ['pending', 'pending_orders'], ['processing', 'processing_orders'], ['completed', 'completed_orders'], ['returns', 'returns']].map(([k, l]) => tapRow('o_' + k, t(l))).join(''))}
    ${sec('notifs', 'bell', t('notifications'), AL.toggleRow(t('order_updates'), 'order_updates', np.order_updates !== false) + AL.toggleRow(t('promotions'), 'promotions', np.promotions !== false) + AL.toggleRow(t('delivery_notifs'), 'delivery_notifications', np.delivery_notifications !== false) + AL.toggleRow(t('email_notifs'), 'email', np.email !== false))}
    ${sec('settings', 'settings', t('account_settings'), `<div class="sub-row"><span>${t('language')}</span>${AL.langSelect()}</div>` + tapRow('np', t('notif_prefs')))}
    <div class="acc"><button class="acc-h" id="signout">${icon('logout')}<span>${t('sign_out')}</span></button></div>
    </div>`;
  $view.querySelectorAll('.acc-h[class*=acc-h]').forEach(h => { if (h.id !== 'signout') h.onclick = () => h.parentElement.classList.toggle('open'); });
  const on = (id, fn) => { const e = document.getElementById(id); if (e) e.onclick = fn; };
  on('signout', logout);
  on('editInfo', () => editInfoModal(u)); on('chgLoc', () => nav('location')); on('chgPw', pwModal); on('mngPm', pmModal); on('payHist', () => nav('payments'));
  on('tfa', () => AL.setup2FA(() => render())); on('delAcc', deleteAccountModal);
  ['all', 'pending', 'processing', 'completed', 'returns'].forEach(k => on('o_' + k, () => nav('orders?tab=' + k)));
  on('np', () => { document.querySelector('[data-acc=notifs]').classList.add('open'); document.querySelector('[data-acc=notifs]').scrollIntoView({ behavior: 'smooth' }); });
  $view.querySelectorAll('[data-pref]').forEach(cb => cb.onchange = async () => {
    try { await api('/auth/preferences', { method: 'PUT', body: JSON.stringify({ notifications: { [cb.dataset.pref]: cb.checked } }) }); toast(t('saved'), 'good'); } catch (e) { toast(e.message, 'bad'); cb.checked = !cb.checked; }
  });
};
function editInfoModal(u) {
  const ks = ['first_name', 'last_name', 'email', 'phone', 'username'];
  const rule = { first_name: v => AL.V.name(v, t('first_name')), last_name: v => AL.V.name(v, t('last_name')), email: AL.V.email, phone: AL.V.phone, username: AL.V.username };
  AL.modal({ title: t('edit_info'), html: ks.map(k => `<div class="field"><label>${t(k)}</label><input id="e_${k}" value="${esc(u[k] || '')}"></div>`).join('') + '<div class="err" id="me"></div>',
    actions: [{ label: t('cancel') }, { label: t('save'), cls: '', onClick: async root => {
      const body = {}; let okAll = true;
      ks.forEach(k => { const el = root.querySelector('#e_' + k), r = rule[k](el.value); AL.flag(el, r); if (!r.ok) okAll = false; else if (r.value !== '') body[k] = r.value; });
      if (!okAll) return false;
      try { AL.updateUser(await api('/auth/me', { method: 'PUT', body: JSON.stringify(body) })); toast(t('saved'), 'good'); render(); }
      catch (e) { Object.entries(e.fields || {}).forEach(([f, m]) => AL.flag(root.querySelector('#e_' + f), m)); root.querySelector('#me').textContent = e.message; return false; } } }] });
}
function deleteAccountModal() {
  AL.modal({ title: t('delete_account'),
    html: `<p class="muted">${t('delete_warn')}</p><div class="field"><label>${t('current_password')}</label><input id="dpw" type="password"></div><div class="err" id="de"></div>`,
    actions: [{ label: t('cancel') }, { label: t('delete_account'), cls: 'danger', onClick: async root => {
      const pw = root.querySelector('#dpw').value, e = root.querySelector('#de');
      try { await api('/me', { method: 'DELETE', body: JSON.stringify({ password: pw }) }); toast(t('account_deleted'), 'good'); logout(); }
      catch (x) { e.textContent = x.message; return false; } } }] });
}
function pwModal() {
  AL.modal({ title: t('change_password'), html: `<div class="field"><label>${t('current_password')}</label><input id="p0" type="password"></div><div class="field"><label>${t('new_password').replace(':', '')}</label><input id="p1" type="password"></div><div class="field"><label>${t('confirm_password')}</label><input id="p2" type="password"></div><div class="err" id="me"></div>`,
    actions: [{ label: t('cancel') }, { label: t('save'), cls: '', onClick: async root => {
      const g = i => root.querySelector('#' + i).value, e = root.querySelector('#me');
      const pr = AL.V.password(g('p1')); if (!pr.ok) { e.textContent = pr.msg; return false; } if (g('p1') !== g('p2')) { e.textContent = t('pw_mismatch'); return false; }
      try { await api('/auth/change-password', { method: 'POST', body: JSON.stringify({ current_password: g('p0'), new_password: g('p1') }) }); toast(t('saved'), 'good'); } catch (x) { e.textContent = x.message; return false; } } }] });
}
async function pmModal() {
  const m = AL.modal({ title: t('manage_pm'), html: '<div id="pml"></div>', actions: [{ label: t('close') }] });
  const draw = async () => {
    const list = await api('/me/payment-methods');
    m.el.querySelector('#pml').innerHTML = AL.sandboxBanner(t('sandbox_saved')) + (list.length ? list.map(x => `<div class="row between" style="padding:8px 0;border-bottom:1px solid var(--line)"><span>${icon('card', 'sm')} ${esc(x.label)} ${x.last4 ? '•••• ' + x.last4 : ''} ${x.is_default ? `<span class="badge">${t('default')}</span>` : ''}</span><button class="icon-btn" data-del="${x.id}" style="color:var(--danger)" aria-label="${t('remove')}">${icon('trash', 'sm')}</button></div>`).join('') : `<p class="muted">${t('no_pm')}</p>`) +
      `<div style="margin-top:14px"><div class="field"><label>${t('card_brand')}</label><select id="nl"><option value="">${t('choose')}</option>${['Visa', 'Mastercard', 'American Express', 'Other card'].map(b => `<option>${b}</option>`).join('')}</select></div>
       <div class="field"><label>${t('last4')}</label><input id="n4" maxlength="4" inputmode="numeric" placeholder="4242" style="max-width:140px"><div class="hint">${t('last4_hint')}</div></div><div class="err" id="pe"></div><button class="btn sm" id="pa">${icon('plus', 'sm')} ${t('add')}</button></div>`;
    m.el.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => { await api('/me/payment-methods/' + b.dataset.del, { method: 'DELETE' }); draw(); });
    m.el.querySelector('#pa').onclick = async () => {
      const lbl = m.el.querySelector('#nl'), l4 = m.el.querySelector('#n4'); let okAll = true;
      if (!lbl.value) { AL.flag(lbl, t('v_choose', { f: t('card_brand').toLowerCase() })); okAll = false; } else AL.flag(lbl, '');
      if (!/^\d{4}$/.test(l4.value.trim())) { AL.flag(l4, t('last4_bad')); okAll = false; } else AL.flag(l4, '');
      if (!okAll) return;
      try { await api('/me/payment-methods', { method: 'POST', body: JSON.stringify({ kind: 'card', label: lbl.value, last4: l4.value.trim() }) }); draw(); } catch (e) { m.el.querySelector('#pe').textContent = e.message; } };
  };
  draw();
}
R.payments = async (r, tok) => {
  $view.innerHTML = pageHead(t('payment_history'), { fallback: 'profile' }) + '<div class="skel" style="height:60px"></div>';
  const list = await api('/payments/mine'); if (AL.stale(tok)) return;
  $view.innerHTML = pageHead(t('payment_history'), { fallback: 'profile' }) + `<div class="narrow">${AL.sandboxBanner()}` + (list.length ? list.map(x => `<div class="list-card"><div class="thumb">${icon('card')}</div><div class="grow"><b>${esc(x.product_name || 'Order')}</b><div class="muted">${AL.fmtDate(x.created_at)} · ${x.method === 'card' && x.card_last4 ? esc(x.card_brand || 'Card') + ' •••• ' + esc(x.card_last4) : esc(x.method.toUpperCase())} · ${esc(x.reference || '')}</div></div><div style="text-align:right"><b>${money(x.amount)}</b><div><span class="badge ${x.status === 'paid' ? '' : x.status === 'refunded' ? 'blue' : 'warn'}">${esc(t(x.status) || x.status)}</span></div></div></div>`).join('') : `<div class="empty">${t('no_payments')}</div>`) + `</div>`;
};

// ================================================================ HELP
R.help = async () => {
  $view.innerHTML = pageHead(t('help_title')) + `<div class="narrow stack"><a class="tile" href="../faq.html" target="_blank" rel="noopener"><span>${t('help_faq')}<small>FAQ</small></span>${icon('chev')}</a>
    <a class="tile" href="../contact.html" target="_blank" rel="noopener"><span>${t('help_contact')}<small>${t('contact_us')}</small></span>${icon('chev')}</a>
    <a class="tile" href="../terms.html" target="_blank" rel="noopener"><span>Terms &amp; privacy<small>Terms · Privacy · Cookies</small></span>${icon('chev')}</a></div>`;
};

// ================================================================ BOOT
function start() {
  document.getElementById('auth').hidden = true; document.getElementById('app').hidden = false;
  buildShell(); AL.startRealtimeNotifications(); refreshUnread(); setInterval(refreshUnread, 60000);
  if (!location.hash) location.hash = '#/home'; else render();
}
function boot() {
  AL.setLang(AL.lang, true);
  if (AL.session.token) {
    api('/auth/me').then(u => { if (u.role !== 'buyer') throw new Error('role'); AL.updateUser(u); start(); })
      .catch(() => { AL.clearSession(); showAuth(); });
  } else showAuth();
}
function showAuth() {
  document.getElementById('app').hidden = true; const a = document.getElementById('auth'); a.hidden = false;
  AL.mountAuth(a, { role: 'buyer', onAuth: () => { a.hidden = true; location.hash = '#/home'; start(); } });
}
if ('serviceWorker' in navigator && location.protocol.startsWith('http')) navigator.serviceWorker.register('sw.js').catch(() => {});
boot();
