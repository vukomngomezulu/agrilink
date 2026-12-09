/* AgriLink — Farmer app (mobile-first, follows the PDF design) */
'use strict';
AL.initSession('farmer');
const { t, esc, icon, api, money, toast } = AL;

AL.addDict('en', {
  orders: 'Orders', statistics: 'Statistics', my_location: 'My Location', list_new: 'List new product', processed_orders: 'Processed orders', manage_profile: 'Manage profile', my_listings: 'My listings',
  hello: 'Hello', verify_banner: 'Your account is awaiting verification. Upload your documents under Profile → Security so an admin can verify you.', verified_ok: 'Verified farmer',
  list_veg: 'List vegetable', list_fruit: 'List fruit', list_livestock: 'List livestock', list_seed: 'List seed', product_name: 'Product name', weight: 'Weight (kg)', day_harvested: 'Day harvested',
  upload_image: 'Upload image', breed: 'Breed', age: 'Age (months)', livestock_type: 'Livestock type', add_listing: 'Add listing', price_lbl: 'Price (R)', price_kg: 'Price per kg (R)', price_head: 'Price per animal (R)',
  more_options: 'More options', storage: 'How is it stored?', demand: 'Demand nearby', refrigerated: 'Refrigerated', shaded: 'Shaded', open_air: 'Open-air', high: 'High demand nearby', moderate: 'Moderate demand', low: 'Low demand nearby',
  analysing: 'Analysing photo…', quality_good: 'Good visual quality', quality_fair: 'Fair visual quality', quality_low: 'Lower visual quality', identified: 'Looks like', use_name: 'Use this name',
  suggested_price: 'Suggested guide price', use_price: 'Use this price', suggestion_note: 'A guide from current reference prices, adjusted for freshness and demand — the price you enter is what buyers pay.', prefilled: 'Pre-filled from the guide price — change it if you like.',
  buyers_see: 'Buyers will see', listed_ok: 'Listing added!', name_required: 'Product name is required.', weight_required: 'Enter the weight (more than 0).', price_required: 'Enter a price (more than 0).', date_future: 'Harvest day can’t be in the future.',
  edit: 'Edit', remove_listing: 'Remove listing', no_listings: 'You have no listings yet.', qty_left: 'left', save: 'Save', confirm_remove: 'Remove this listing from the marketplace? Buyers will no longer see it.',
  reminder_due: 'Needs approval — 15-minute reminder sent', pending_since: 'Waiting for approval', approve: 'Confirm', decline: 'Decline', cancel_order: 'Cancel order', approve_orders: 'Approve orders', processing_orders: 'Processing orders', completed_orders: 'Completed orders', returned_orders: 'Returned orders', order_history: 'Order history',
  no_orders: 'No orders here yet.', buyer: 'Buyer', deliver_to: 'Deliver to', waiting_driver: 'Waiting for a driver', order_total: 'Order total',
  revenue: 'Revenue', orders_week: 'Orders this week', active_listings: 'Active listings', rating: 'Rating', weekly_rev: 'Weekly revenue (delivered)', by_status: 'Orders by status', top_products: 'Top products', no_data: 'Nothing to show yet.',
  weekly_summary: 'This week', on_demand: 'On demand products', on_demand_sub: 'What buyers ordered most in the last 30 days', mark_read: 'Mark all read', no_notifs: "You're all caught up.",
  personal_info: 'Personal information', address: 'Address', farm_address: 'Farm Address', change_farm_loc: 'Change farm location', security: 'Security', change_password: 'Change password', verif_docs: 'Verification documents',
  delete_account: 'Delete my account', delete_warn: 'This removes your personal data and anonymises your account. This cannot be undone.', account_deleted: 'Your account has been deleted',
  payments: 'Payments', manage_payments: 'Manage payments', payment_history: 'Payment history', notifications: 'Notifications', delivered_orders: 'Delivered orders', weekly_stats: 'Weekly stats updates', on_demand_products: 'On demand products', ratings: 'Ratings',
  account_settings: 'Account Settings', notif_prefs: 'Notification preferences', edit_info: 'Edit personal information', current_password: 'Current password', saved: 'Saved',
  location_title: 'Where is your farm?', location_sub: 'Your zone is used for new listings and for the drivers who collect from you.', save_location: 'Save location', help_title: 'Help & support', help_faq: 'Answers to common questions', help_contact: 'Talk to the AgriLink team',
  payout_label: 'Account name (e.g. FNB cheque)', last4: 'Last 4 digits', add: 'Add', no_pm: 'No payout accounts yet.', default: 'Default', no_payouts: 'No payouts yet — they appear once orders are delivered.',
  doc_name: 'Document name (e.g. ID, farm proof)', doc_hint: 'Photo or PDF, up to about 2 MB', upload: 'Upload', no_docs: 'No documents uploaded yet.', zone_lbl: 'Zone', months: 'months', kg: 'kg', per_kg: 'per kg', sale: 'Sale',
  fresh: 'Fresh', good: 'Good', soon: 'Sell soon', urgent: 'Reduced', in_stock: 'In stock', card_lbl: 'Payout method', ml_disclaimer: 'Photo checks run on your device.',
});
AL.addDict('en', {
  reminder_sent: 'Reminder sent - approve soon', final_reminder_sent: 'Final reminder sent', timed_out_note: 'Cancelled automatically: not approved within 15 minutes. The buyer was refunded.',
  change_photo: 'Change photo', photo_updated: 'Photo updated - it is visible to buyers again',
  photo_hidden_title: 'Photo hidden from buyers', photo_hidden_body: 'Buyers reported that this photo doesn’t show what you’re selling, so it’s hidden from the marketplace. Your listing is still on sale - upload a real photo of the item to show it again.',
  photo_reports_n: '{n} photo report(s)', photo_reports_hint: 'Buyers say the photo may not match. Upload a real photo of the item to clear the reports.',
});
AL.addDict('zu', { change_photo: 'Shintsha isithombe', reminder_sent: 'Isikhumbuzo sithunyelwe - vuma masinyane', final_reminder_sent: 'Isikhumbuzo sokugcina sithunyelwe' });
AL.addDict('zu', { reminder_due: 'Kudingeka ukuvunywa — isikhumbuzo semizuzu engu-15 sithunyelwe', pending_since: 'Kulindelwe ukuvunywa',
  orders: 'Ama-oda', statistics: 'Izibalo', my_location: 'Indawo yami', list_new: 'Bhala umkhiqizo omusha', processed_orders: 'Ama-oda aqhutshwayo', manage_profile: 'Phatha iphrofayela', my_listings: 'Imikhiqizo yami',
  hello: 'Sawubona', list_veg: 'Bhala imifino', list_fruit: 'Bhala izithelo', list_livestock: 'Bhala izifuyo', list_seed: 'Bhala imbewu', product_name: 'Igama lomkhiqizo', weight: 'Isisindo (kg)', day_harvested: 'Usuku lokuvuna',
  upload_image: 'Layisha isithombe', breed: 'Uhlobo', age: 'Iminyaka (izinyanga)', add_listing: 'Engeza uhlu', price_lbl: 'Intengo (R)', approve: 'Vuma', decline: 'Yenqaba', approve_orders: 'Vuma ama-oda',
  processing_orders: 'Ama-oda aqhubekayo', completed_orders: 'Ama-oda aphelile', returned_orders: 'Ama-oda abuyisiwe', order_history: 'Umlando wama-oda', no_orders: 'Awekho ama-oda lapha.', revenue: 'Imali engenile',
  personal_info: 'Ulwazi lomuntu', security: 'Ukuphepha', change_password: 'Shintsha iphasiwedi', notifications: 'Izaziso', account_settings: 'Izilungiselelo ze-akhawunti', payments: 'Ukukhokha',
  farm_address: 'Ikheli lepulazi', change_farm_loc: 'Shintsha indawo yepulazi', help_title: 'Usizo nokweseka', save: 'Londoloza', edit: 'Hlela', remove_listing: 'Susa uhlu', no_notifs: 'Konke sekwenziwe.',
  fresh: 'Kusha', good: 'Kuright', soon: 'Thengisa masinya',
});

const $view = document.getElementById('view');
const LS = { get: (k, d) => { try { return JSON.parse(localStorage.getItem('agrilink_farmer_' + k)) ?? d; } catch (e) { return d; } }, set: (k, v) => localStorage.setItem('agrilink_farmer_' + k, JSON.stringify(v)) };
let notifUnread = 0, pendingCount = 0;
const imgSrc = s => s ? (AL.safeDataUrl(s.startsWith('data:') ? s : 'data:image/jpeg;base64,' + s) || null) : null;
// Listing/order photo: the server thumbnail by URL, or a legacy inline base64 image.
const photo = x => x.image_url ? (x.image_url.includes('thumb=1') ? AL.imageUrl(x.image_url) : AL.thumbUrl(x.image_url)) : imgSrc(x.image_base64);
AL.addDict('en', {
  choose_product: 'Choose a product…', name_list_hint: 'Pick from the list - only items that belong in this category can be listed.', weight_head: 'Live weight per animal (kg)',
  photo_hint: 'Required. A clear photo of the actual item - it is checked against what you are listing.', photo_type: 'Upload a JPG, PNG or WEBP photo.',
  photo_required: 'A photo of the item is required.', photo_confirm: 'I confirm this photo shows the item I am listing',
  photo_mismatch_block: 'The photo doesn’t match what you are listing. Upload a photo of the actual item (or fix the product you chose).',
  photo_confirm_needed: 'Tick the box to confirm the photo shows the item you are listing.',
  market_price: 'Market reference price', per_kg: 'kg', per_animal: 'animal', band_rule: 'Allowed price range (±{p}%): {lo} – {hi}. Prices outside this range cannot be listed.',
  market_source: 'Price snapshot date: {d} · Wholesale benchmark, not a guaranteed farm-gate price.', prefilled_market: 'Pre-filled from the market reference. You may adjust it within the allowed ±20% range.',
  price_out_of_band: 'Price must be between {lo} and {hi} (±20% of the reference).', age_required: 'Enter the animal’s age in months.',
  fresh_discount_note: 'Perishable prices drop automatically as the produce ages.', old_name: 'old name - choose one from the list',
  return_under_review: 'Return under review', verification: 'Account status', verif_status_verified: 'Verified', verif_status_pending: 'Under review', verif_status_rejected: 'Flagged', verif_status_flagged: 'Flagged by an administrator', verif_status_unverified: 'Email not confirmed',
  name_locked: 'To change your name, gender or date of birth, contact AgriLink support.', sandbox_payouts: 'Payouts are simulated - no real money is paid out yet.',
});
AL.addDict('en', { select_breed: 'Select a breed', breed_required: 'Choose a breed from the list.', payments: 'Payouts', manage_payments: 'Payout details', payment_history: 'Payout history' });
AL.addDict('en', {
  market_observed: 'Dated Durban wholesale observation',
  market_estimate: 'Illustrative estimate only — independently verify your price',
  market_stale: 'Older reference — check a newer market report',
  market_note: 'Unit / grade note:',
  market_view_source: 'View market source',
  market_price_hint: 'A price outside the allowed range will be rejected.',
});
AL.addDict('zu', {
  market_price: 'Intengo yokuqhathanisa emakethe',
  market_observed: 'Intengo yemakethe yaseThekwini enosuku',
  market_estimate: 'Isilinganiso kuphela — qinisekisa intengo yangakini',
  market_stale: 'Ulwazi lwentengo oludala — hlola olusha',
  market_view_source: 'Buka umthombo wentengo',
  market_price_hint: 'Intengo kufanele ibe phakathi kwemikhawulo evunyelwe.',
});
// isiZulu below has not yet been reviewed by a fluent speaker
AL.addDict('zu', { select_breed: 'Khetha uhlobo', breed_required: 'Khetha uhlobo ohlwini.', payments: 'Ukukhokhelwa', manage_payments: 'Imininingwane yokukhokhelwa', payment_history: 'Umlando wokukhokhelwa' });
// Breeds a farmer may pick for each animal type (server list is loaded over it when reachable)
let BREEDS = { Cattle: ['Nguni', 'Brahman', 'Bonsmara', 'Afrikaner', 'Drakensberger', 'Other / Crossbreed'], Pigs: ['Large White', 'Landrace', 'Duroc', 'Kolbroek', 'Other / Crossbreed'], Chickens: ['Boschveld', 'Potchefstroom Koekoek', 'Venda', 'Ross 308 (broiler)', 'Lohmann Brown (layer)', 'Other / Crossbreed'], Horses: ['Boerperd', 'Nooitgedacht', 'Friesian', 'Thoroughbred', 'Other / Crossbreed'] };
let CATALOG = {
  Vegetables: ['Amadumbe', 'Baby Marrow', 'Beetroot', 'Broccoli', 'Butternut Squash', 'Cabbage', 'Carrots', 'Cauliflower', 'Chillies', 'Cucumbers', 'Garlic', 'Green Beans', 'Lettuce', 'Maize (Green Mealies)', 'Mushrooms', 'Onions', 'Peas', 'Peppers', 'Potatoes', 'Pumpkin', 'Spinach Bunches', 'Sweet Potatoes', 'Tomatoes'],
  Fruits: ['Apples', 'Avocados', 'Bananas', 'Grapes', 'Guavas', 'Lemons', 'Litchis', 'Mangoes', 'Naartjies', 'Oranges', 'Pawpaw', 'Peaches', 'Pineapple', 'Strawberries', 'Watermelon'],
  Seeds: ['Bean Seed', 'Cabbage Seed', 'Maize Seed', 'Pumpkin Seed', 'Sorghum Seed', 'Spinach Seed', 'Sunflower Seed', 'Tomato Seed'],
};
async function loadCatalog() { try { const c = await api('/products/catalog'); CATALOG = c.produce; BREEDS = c.livestock_breeds; } catch (e) { /* keep built-in lists */ } }
const nameOptions = (cat, sel) => `<option value="">${t('choose_product')}</option>` + (CATALOG[cat] || []).map(n => `<option${n === sel ? ' selected' : ''}>${esc(n)}</option>`).join('');
const breedOptions = (type, sel) => `<option value="">${t('select_breed')}</option>` + (BREEDS[type] || []).map(b => `<option${b === sel ? ' selected' : ''}>${esc(b)}</option>`).join('');
const isPerishable = c => !['Livestock', 'Seeds'].includes(c);

// ---------------------------------------------------------------- shell
const NAV = [['home', 'home', 'home'], ['orders', 'pkg', 'orders'], ['stats', 'chart', 'statistics'], ['notifications', 'bell', 'notification'], ['location', 'pin', 'my_location'], ['profile?open=settings', 'settings', 'settings']];
const TITLES = Object.fromEntries(NAV.map(([r, ic, l]) => [r.split('?')[0], l]));
function buildShell() {
  document.getElementById('sideToggle').innerHTML = icon('menu', 'lg');
  document.getElementById('meBtn').innerHTML = icon('user', 'lg');
  document.getElementById('langHost').innerHTML = AL.langSeg();
  document.getElementById('sideToggle').onclick = () => AL.sideNav(true);
  document.getElementById('sideMask').onclick = () => AL.sideNav(false);
  document.getElementById('meBtn').onclick = () => nav('profile');
  paintNav();
  AL.mountWeather('farmer');   // live weather for where this person is
}
function paintNav() {
  const cur = (location.hash.replace(/^#\//, '').split(/[/?]/)[0]) || 'home';
  document.getElementById('sideNav').innerHTML = NAV.map(([r, ic, lbl]) => {
    const base = r.split('?')[0];
    const n = base === 'orders' ? pendingCount : base === 'notifications' ? notifUnread : 0;
    return `<button class="sn ${cur === base ? 'active' : ''}" data-go="${r}" ${cur === base ? 'aria-current="page"' : ''}><span class="ico">${icon(ic, 'sm')}</span><span>${t(lbl)}</span>${n ? `<span class="dot" style="position:static;margin-left:auto">${n}</span>` : ''}</button>`;
  }).join('');
  document.getElementById('sideFoot').innerHTML =
    `<button class="sn" data-go="help"><span class="ico">${icon('help', 'sm')}</span><span>${t('help_support')}</span></button><button class="sn" id="lo"><span class="ico">${icon('logout', 'sm')}</span><span>${t('logout')}</span></button>`;
  document.querySelectorAll('#side [data-go]').forEach(b => b.onclick = () => nav(b.dataset.go));
  document.getElementById('lo').onclick = logout;
  const ttl = document.getElementById('ttl'); if (ttl) ttl.textContent = TITLES[cur] ? t(TITLES[cur]) : '';
}
function nav(route) { AL.sideNav(false); if (location.hash === '#/' + route) render(); else location.hash = '#/' + route; }
window.nav = nav;
function logout() { AL.clearSession(); location.hash = ''; location.reload(); }
function back(fb) { if (history.length > 1) history.back(); else nav(fb || 'home'); }
window.back = back;
const R = {};
function parse() { const raw = location.hash.replace(/^#\//, ''); const [path, qs] = raw.split('?'); const [name, ...rest] = path.split('/'); return { name: name || 'home', arg: rest.join('/'), q: new URLSearchParams(qs || '') }; }
async function render() {
  const tok = AL.beginRoute();
  AL.prepareRoute($view, location.hash);
  const endNavigation = AL.markNavigation(tok);
  const r = parse(); paintNav(); document.getElementById('sticky').innerHTML = '';
  try { await (R[r.name] || R.home)(r, tok); } catch (e) { if (!AL.stale(tok)) $view.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
  if (!AL.stale(tok)) AL.applyI18n($view);
  endNavigation();
}
window.addEventListener('hashchange', render);
AL.onLang(() => { buildShell(); render(); });
AL.onSessionExpired = () => location.reload();
window.addEventListener('agrilink:rt', ev => { if (ev.detail?.type === 'notification') refreshCounts(); });
function pageHead(title, opts) { opts = opts || {}; return `<div class="page-head"><button class="back" onclick="back('${opts.fallback || 'home'}')" aria-label="${t('back')}">${icon('chevl')}</button><h1 class="h1 grow">${title}</h1>${opts.right || ''}</div>`; }
async function refreshCounts() {
  try {
    const [n, o] = await Promise.all([AL.loadNotifications(), api('/orders/farmer')]);
    notifUnread = n.filter(x => !x.read).length; pendingCount = o.filter(x => x.status === 'pending').length; paintNav();
  } catch (e) { /* offline */ }
}
const statusBadge = s => `<span class="badge ${{ pending: 'warn', accepted: 'blue', transit: 'blue', delivered: '', cancelled: 'bad', returned: 'bad', return_requested: 'warn' }[s] || 'grey'}">${t('order_status_' + s)}</span>`;

// ================================================================ HOME
R.home = async (r, tok) => {
  const u = AL.session.user; let pend = 0;
  $view.innerHTML = `<div class="page-head" style="padding-bottom:0"><div><div class="muted">${t('hello')},</div><h1 class="h1">${esc(u.first_name || u.name)}</h1></div>${u.verified === 'verified' ? `<span class="badge" style="margin-left:auto">${icon('check', 'sm')} ${t('verified_ok')}</span>` : ''}</div>
    <div id="vb"></div>
    <div class="tiles one" style="margin-top:34px"><button class="tile" data-go="newproduct" style="min-height:76px"><span>${t('list_new')}</span>${icon('chev')}</button>
      <button class="tile" data-go="orders?tab=pending" style="min-height:76px"><span>${t('processed_orders')}<small id="pn"></small></span>${icon('chev')}</button>
      <button class="tile" data-go="profile" style="min-height:76px"><span>${t('manage_profile')}</span>${icon('chev')}</button>
      <button class="tile" data-go="listings" style="min-height:76px"><span>${t('my_listings')}<small id="ln"></small></span>${icon('chev')}</button></div>`;
  $view.querySelectorAll('[data-go]').forEach(b => b.onclick = () => nav(b.dataset.go));
  if (u.verified !== 'verified') AL.verificationBanner(document.getElementById('vb'), async () => { AL.updateUser(await api('/auth/me')); render(); });
  const [o, l] = await Promise.all([api('/orders/farmer'), api('/products/mine')]);
  if (AL.stale(tok)) return;
  pend = o.filter(x => x.status === 'pending').length; pendingCount = pend; paintNav();
  const pn = document.getElementById('pn'), ln = document.getElementById('ln');
  if (pn) pn.textContent = pend ? `${pend} ${t('order_status_pending').toLowerCase()}` : '';
  if (ln) ln.textContent = `${l.filter(x => x.active).length} active`;
};

// ================================================================ LIST NEW PRODUCT
R.newproduct = async (r, tok) => {
  $view.innerHTML = pageHead(t('list_new')) + `<div class="tiles one" style="margin-top:26px">${[['vegetable', 'list_veg'], ['fruit', 'list_fruit'], ['livestock', 'list_livestock'], ['seed', 'list_seed']].map(([k, l]) => `<button class="tile" data-k="${k}" style="min-height:68px"><span>${t(l)}</span>${icon('chev')}</button>`).join('')}</div>`;
  $view.querySelectorAll('[data-k]').forEach(b => b.onclick = () => nav('list/' + b.dataset.k));
};
const FORMS = {
  vegetable: { category: 'Vegetables', title: 'list_veg', harvest: true, priceLbl: 'price_kg' },
  fruit: { category: 'Fruits', title: 'list_fruit', harvest: true, priceLbl: 'price_kg' },
  livestock: { category: 'Livestock', title: 'list_livestock', livestock: true, priceLbl: 'price_head' },
  seed: { category: 'Seeds', title: 'list_seed', priceLbl: 'price_kg' },
};
R.list = async (r, tok) => {
  const cfg = FORMS[r.arg]; if (!cfg) return nav('newproduct');
  const u = AL.session.user;
  if (u.verified !== 'verified') { $view.innerHTML = pageHead(t(cfg.title), { fallback: 'newproduct' }) + '<div class="narrow" id="vb"></div>'; return AL.verificationBanner(document.getElementById('vb'), render); }
  await loadCatalog(); if (AL.stale(tok)) return;
  const today = new Date().toISOString().slice(0, 10), isLive = !!cfg.livestock, zone = u.zone || 'Ulundi';
  let img = null, quality = null, canvas = null, preds = null, align = null, market = null;
  let lastSuggested = null, marketRequest = 0;
  $view.innerHTML = pageHead(t(cfg.title), { fallback: 'newproduct' }) + `<div class="narrow">
    ${isLive ? '' : `<div class="field"><label>${t('product_name')}<span class="req">*</span></label><select id="fName">${nameOptions(cfg.category)}</select><div class="hint">${t('name_list_hint')}</div></div>`}
    ${isLive ? `<div class="field"><label>${t('livestock_type')}<span class="req">*</span></label><select id="fLtype"><option>Cattle</option><option>Pigs</option><option>Chickens</option><option>Horses</option></select></div>
      <div class="field"><label>${t('breed')}<span class="req">*</span></label><select id="fBreed">${breedOptions('Cattle')}</select></div>
      <div class="field"><label>${t('age')}<span class="req">*</span></label><input id="fAge" type="number" min="0" max="360" step="any" inputmode="decimal"></div>` : ''}
    <div class="field"><label>${t(isLive ? 'weight_head' : 'weight')}<span class="req">*</span></label><input id="fWeight" type="number" min="0" step="any" inputmode="decimal"></div>
    ${cfg.harvest ? `<div class="field"><label>${t('day_harvested')}</label><input id="fHarv" type="date" max="${today}" value="${today}"></div>
      <div class="field"><label>${t('storage')}</label><select id="fStore"><option value="1.6">${t('refrigerated')}</option><option value="1.0" selected>${t('shaded')}</option><option value="0.6">${t('open_air')}</option></select></div>` : ''}
    <div class="field"><label>${t('upload_image')}<span class="req">*</span></label><input id="fFile" type="file" accept="image/png,image/jpeg,image/webp"><div class="hint">${t('photo_hint')}</div></div><div id="analysis"></div>
    <div id="mkt"></div>
    <div class="field"><label>${t(cfg.priceLbl)}<span class="req">*</span></label><input id="fPrice" type="number" min="0" step="0.01" inputmode="decimal"><div class="hint" id="priceHint"></div></div>
    <div id="preview"></div>
    <div class="err" id="ferr"></div><div style="margin:8px 0 30px"><button class="btn" id="fSave">${t('add_listing')} ${icon('arrow', 'sm')}</button></div></div>`;
  const $ = id => document.getElementById(id); const val = id => ($(id) ? $(id).value.trim() : '');
  if (isLive) { const drawBreeds = () => { $('fBreed').innerHTML = breedOptions($('fLtype').value); }; $('fLtype').addEventListener('change', drawBreeds); drawBreeds(); }
  const hoursOld = () => { if (!cfg.harvest) return 0; const d = new Date(val('fHarv') + 'T00:00:00'); return Math.max(0, (Date.now() - d) / 36e5); };
  const listingInfo = () => ({ category: cfg.category, name: isLive ? null : val('fName'), livestock_type: isLive ? val('fLtype') : null });

  // ---- dated operator-controlled market reference (mandatory +/-20% band)
  async function loadMarket() {
    const request = ++marketRequest;
    const box = $('mkt'); if (!box) return;
    market = null;
    const q = { category: cfg.category, zone };
    if (isLive) { if (!val('fBreed')) { box.innerHTML = ''; return; } Object.assign(q, { livestock_type: val('fLtype'), breed: val('fBreed') }); if (parseFloat(val('fAge')) > 0) q.age_months = parseFloat(val('fAge')); }
    else { if (!val('fName')) { box.innerHTML = ''; return; } q.name = val('fName'); }
    try {
      const newMarket = await api('/products/market-price?' + new URLSearchParams(q));
      if (request !== marketRequest || !$('mkt')) return;
      market = newMarket;
      const observed = !!market.observed;
      const upToDate = observed && !market.stale;
      
$('mkt').innerHTML = `
  <div class="card flat" style="margin-bottom:14px">
    <div class="muted">${t('market_price')}</div>

    <div style="font-weight:800;font-size:22px;color:var(--brand-dark)">
      ${money(market.market_price)}
      <span class="muted" style="font-size:13px;font-weight:600">
        / ${t(market.unit === 'animal' ? 'per_animal' : 'per_kg')}
      </span>
    </div>

    <p class="muted" style="margin:4px 0">
      You may set your selling price within
      ±${market.band_pct}% of the market reference price.
    </p>
  </div>`;

      const field = $('fPrice');
      const hasUserPrice = field.value && (lastSuggested === null || Math.abs(parseFloat(field.value) - lastSuggested) > .005);
      if (!hasUserPrice) {
        if (upToDate) {
          field.value = market.market_price.toFixed(2);
          lastSuggested = market.market_price;
          $('priceHint').textContent = t('prefilled_market');
        } else {
          field.value = '';
          lastSuggested = null;
          $('priceHint').textContent = t('market_estimate');
        }
      }
      checkPrice(); updatePreview();
    } catch (e) { if (request === marketRequest && $('mkt')) $('mkt').innerHTML = `<div class="err">${esc(e.message)}</div>`; }
  }
  function checkPrice() {
    const el = $('fPrice'); if (!el) return false; const price = parseFloat(el.value);
    if (!(price > 0)) { AL.flag(el, t('price_required')); return false; }
    if (!market || !(market.market_price > 0)) {
      AL.flag(el, 'Select a product and load its market reference first.'); return false;
    }
    if (price < market.min_price - 0.00001 || price > market.max_price + 0.00001) {
      AL.flag(el, t('price_out_of_band', { lo: money(market.min_price), hi: money(market.max_price) }));
      return false;
    }
    AL.flag(el, ''); return true;
  }
  async function updatePreview() {
    const price = parseFloat(val('fPrice')); let box = $('preview'); if (!box) return;
    if (!price || price <= 0 || !isPerishable(cfg.category)) { box.innerHTML = ''; return; }
    try {
      const qs = new URLSearchParams({ category: cfg.category, base_price: price, hours_since_harvest: hoursOld(), storage_mult: cfg.harvest ? $('fStore').value : 1, zone });
      const pv = await api('/products/preview?' + qs); box = $('preview'); if (!box) return;
      box.innerHTML = `<div class="card flat" style="margin-bottom:14px"><div class="muted">${t('buyers_see')}</div><span class="pprice" style="font-size:22px">${money(pv.price)}</span> <span class="badge ${pv.freshness >= .75 ? '' : pv.freshness >= .5 ? 'blue' : 'warn'}">${Math.round(pv.freshness * 100)}% ${t('fresh').toLowerCase()}</span><div class="muted" style="font-size:12px">${t('fresh_discount_note')}</div></div>`;
    } catch (e) { if (box) box.innerHTML = ''; }
  }
  // ---- does the photo show what is being listed?
  function drawAlignment() {
    const box = $('align'); if (!box || !canvas) return;
    align = checkAlignment(preds, listingInfo());
    const confirm = align.status === 'unconfirmed' || align.status === 'unavailable';
    box.className = 'align-box ' + align.status;
    box.innerHTML = `${align.status === 'match' ? icon('check', 'sm') : align.status === 'mismatch' ? icon('close', 'sm') : icon('help', 'sm')} ${esc(align.message)}
      ${confirm ? `<label class="row" style="margin-top:6px;font-weight:600"><input type="checkbox" id="fConfirm"> ${t('photo_confirm')}</label>` : ''}`;
  }
  const onItemChange = () => { loadMarket(); drawAlignment(); };
  ['fName', 'fLtype', 'fBreed'].forEach(id => { if ($(id)) $(id).addEventListener('change', onItemChange); });
  if ($('fAge')) $('fAge').addEventListener('change', loadMarket);
  const upd = AL.debounce(updatePreview, 350);
  ['fHarv', 'fStore'].forEach(id => { if ($(id)) $(id).onchange = upd; });
  $('fPrice').addEventListener('input', () => { lastSuggested = null; $('priceHint').textContent = ''; checkPrice(); upd(); });

  $('fFile').onchange = async ev => {
    const f = ev.target.files[0]; img = null; canvas = null; preds = null; align = null; if (!f) { $('analysis').innerHTML = ''; return; }
    if (!/^image\/(png|jpe?g|webp)$/.test(f.type)) { $('analysis').innerHTML = `<div class="err">${t('photo_type')}</div>`; return; }
    $('analysis').innerHTML = `<div class="muted" style="margin:0 6px 12px">${t('analysing')}</div>`;
    try {
      const a = await analysePhoto(f); img = a.dataUrl; quality = a.quality; canvas = a.canvas;
      if (!$('analysis')) return;
      const band = quality >= 70 ? ['quality_good', ''] : quality >= 45 ? ['quality_fair', 'blue'] : ['quality_low', 'warn'];
      $('analysis').innerHTML = `<div class="card flat" style="margin-bottom:14px"><div class="row"><div class="thumb" style="width:64px;height:64px"><img src="${img}" alt=""></div><div><span class="badge ${band[1]}">${t(band[0])} · ${quality}/100</span><div class="muted" style="margin-top:4px">${a.method === 'ml' ? 'MobileNet' : 'Colour/brightness'} check · ${t('ml_disclaimer')}</div></div></div><div id="align" class="align-box"></div></div>`;
      preds = await topGuesses(a.canvas);
      if (!$('align')) return;
      drawAlignment();
    } catch (e) { if ($('analysis')) $('analysis').innerHTML = `<div class="err">${esc(e.message)}</div>`; }
  };
  $('fSave').onclick = async () => {
    const err = $('ferr'); err.textContent = ''; let okAll = true;
    const need = (id, ok, msg) => { if (!$(id)) return; if (!ok) { AL.flag($(id), msg); okAll = false; } else AL.flag($(id), ''); };
    const weight = parseFloat(val('fWeight'));
    if (!isLive) need('fName', !!val('fName'), t('name_required'));
    if (isLive) { need('fBreed', !!val('fBreed'), t('breed_required')); need('fAge', parseFloat(val('fAge')) > 0, t('age_required')); }
    need('fWeight', weight > 0, t('weight_required'));
    if (cfg.harvest) need('fHarv', !!val('fHarv') && new Date(val('fHarv') + 'T00:00:00') <= new Date(), t('date_future'));
    need('fFile', !!img, t('photo_required'));
    if (!checkPrice()) okAll = false;
    if (img && align && align.status === 'mismatch') { okAll = false; err.textContent = t('photo_mismatch_block'); }
    else if (img && align && $('fConfirm') && !$('fConfirm').checked) { okAll = false; err.textContent = t('photo_confirm_needed'); }
    if (!okAll) { if (!err.textContent) err.textContent = t('fix_flagged'); return; }
    const btn = $('fSave'); btn.disabled = true;
    try {
      await api('/products', { method: 'POST', body: JSON.stringify({
        name: isLive ? null : val('fName'), category: cfg.category, base_price: parseFloat(val('fPrice')), hours_since_harvest: hoursOld(),
        storage_mult: cfg.harvest ? parseFloat($('fStore').value) : 1.0, zone,
        quantity: isLive ? 1 : weight, weight_kg: weight, quality_score: quality, image_base64: img, image_check: align ? align.status : 'unavailable',
        livestock_type: isLive ? val('fLtype') : null, breed: isLive ? val('fBreed') : null, age_months: isLive ? parseFloat(val('fAge')) : null }) });
      toast(t('listed_ok'), 'good'); nav('listings');
    } catch (e) { err.textContent = e.message; btn.disabled = false; }
  };
};

// ================================================================ MY LISTINGS
R.listings = async (r, tok) => {
  $view.innerHTML = pageHead(t('my_listings'), { right: `<button class="btn sm" onclick="nav('newproduct')">${icon('plus', 'sm')} ${t('list_new')}</button>` }) + '<div class="skel" style="height:90px"></div>';
  const list = await api('/products/mine'); if (AL.stale(tok)) return;
  // reported/hidden photos first, so the farmer sees what needs fixing
  list.sort((a, b) => (b.image_hidden - a.image_hidden) || ((b.open_image_reports || 0) - (a.open_image_reports || 0)));
  $view.innerHTML = pageHead(t('my_listings'), { right: `<button class="btn sm" onclick="nav('newproduct')">${icon('plus', 'sm')}</button>` }) + `<div class="narrow">` + (list.length ? list.map(p => {
    const im = photo(p), per = isPerishable(p.category);
    const rep = p.image_hidden ? `<div class="sandbox-note" style="margin-top:8px;border-color:var(--danger)"><b>${t('photo_hidden_title')}</b><div class="muted" style="font-size:12.5px">${t('photo_hidden_body')}</div></div>`
      : p.open_image_reports ? `<div class="muted" style="margin-top:8px;font-size:12.5px"><span class="badge report">${t('photo_reports_n', { n: p.open_image_reports })}</span> ${t('photo_reports_hint')}</div>` : '';
    return `<div class="card"><div class="row"><div class="thumb">${im ? `<img src="${im}" alt="" loading="lazy" decoding="async">` : icon(AL.categoryIconName(p.category))}</div><div class="grow"><b>${esc(p.name)}</b> ${p.active ? '' : '<span class="badge grey">Inactive</span>'}
      <div class="muted">${t(AL.topCategory(p.category))} · ${p.quantity} ${p.category === 'Livestock' ? '' : t('kg')} ${t('qty_left')}</div>
      <div><b style="color:var(--brand-dark)">${money(p.price)}</b> <span class="muted">${money(p.base_price)} base</span> ${per ? `<span class="badge ${p.band === 'fresh' ? '' : p.band === 'good' ? 'blue' : 'warn'}">${t(p.band)}</span>` : ''}</div></div></div>
      ${rep}<div class="row" style="margin-top:10px;flex-wrap:wrap"><button class="btn sm ghost" data-edit="${p.id}">${icon('settings', 'sm')} ${t('edit')}</button><button class="btn sm ${p.image_hidden || p.open_image_reports ? '' : 'ghost'}" data-photo="${p.id}">${icon('upload', 'sm')} ${t('change_photo')}</button><button class="btn sm ghost" data-del="${p.id}" style="color:var(--danger)">${icon('trash', 'sm')} ${t('remove_listing')}</button></div></div>`;
  }).join('') : `<div class="empty">${icon('box', 'lg')}<p>${t('no_listings')}</p></div>`) + `</div>`;
  const by = Object.fromEntries(list.map(p => [p.id, p]));
  $view.querySelectorAll('[data-edit]').forEach(b => b.onclick = () => editListing(by[b.dataset.edit]));
  $view.querySelectorAll('[data-photo]').forEach(b => b.onclick = () => changePhoto(by[b.dataset.photo]));
  $view.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => { if (await AL.confirm(t('remove_listing'), t('confirm_remove'), t('remove_listing'), true)) { try { await api('/products/' + b.dataset.del, { method: 'DELETE' }); render(); } catch (e) { toast(e.message, 'bad'); } } });
};
// v0.9.3: replace a listing's photo (e.g. after buyers reported it). Runs the same
// in-browser photo check as a new listing; a clear mismatch is refused.
function changePhoto(p) {
  let img = null, align = null;
  const info = { category: AL.topCategory(p.category), name: p.category === 'Livestock' ? null : p.name, livestock_type: p.livestock_type };
  const m = AL.modal({ title: t('change_photo') + ' · ' + p.name, html: `${p.image_hidden ? `<p class="muted" style="font-size:13px">${t('photo_hidden_body')}</p>` : ''}
    <div class="field"><label>${t('upload_image')}</label><input id="cpF" type="file" accept="image/png,image/jpeg,image/webp"><div class="hint">${t('photo_hint')}</div></div>
    <div id="cpA"></div><div class="err" id="cpE"></div>`,
    actions: [{ label: t('cancel') }, { label: t('save'), cls: '', onClick: async root => {
      const e = root.querySelector('#cpE');
      if (!img) { e.textContent = t('photo_required'); return false; }
      if (align && align.status === 'mismatch') { e.textContent = t('photo_mismatch_block'); return false; }
      const c = root.querySelector('#cpC'); if (c && !c.checked) { e.textContent = t('photo_confirm_needed'); return false; }
      try { await api(`/products/${p.id}/photo`, { method: 'PUT', body: JSON.stringify({ image_base64: img, image_check: align ? align.status : 'unavailable' }) });
        toast(t('photo_updated'), 'good'); render(); }
      catch (x) { e.textContent = x.message; return false; } } }] });
  m.el.querySelector('#cpF').onchange = async ev => {
    const f = ev.target.files[0], box = m.el.querySelector('#cpA'); img = null; align = null; box.innerHTML = '';
    if (!f) return;
    if (!/^image\/(png|jpe?g|webp)$/.test(f.type)) { box.innerHTML = `<div class="err">${t('photo_type')}</div>`; return; }
    box.innerHTML = `<div class="muted">${t('analysing')}</div>`;
    try {
      const a = await analysePhoto(f); img = a.dataUrl;
      align = checkAlignment(await topGuesses(a.canvas), info);
      const confirm = align.status === 'unconfirmed' || align.status === 'unavailable';
      box.innerHTML = `<div class="row" style="margin:6px 0"><div class="thumb" style="width:64px;height:64px"><img src="${img}" alt=""></div><div class="align-box ${align.status}" style="flex:1">${esc(align.message)}
        ${confirm ? `<label class="row" style="margin-top:6px;font-weight:600"><input type="checkbox" id="cpC"> ${t('photo_confirm')}</label>` : ''}</div></div>`;
    } catch (x) { box.innerHTML = `<div class="err">${esc(x.message)}</div>`; }
  };
}
async function editListing(p) {
  const live = p.category === 'Livestock', cat = AL.topCategory(p.category);
  await loadCatalog();
  const inList = (CATALOG[cat] || []).includes(p.name);
  const first = live ? `<div class="field"><label>${t('breed')}</label><select id="eB">${breedOptions(p.livestock_type, p.breed)}</select></div>`
                     : `<div class="field"><label>${t('product_name')}</label><select id="eN">${inList ? '' : `<option selected value="">${esc(p.name)} (${t('old_name')})</option>`}${nameOptions(cat, p.name).replace(/^<option value="">[^<]*<\/option>/, '')}</select></div>`;
  const q = live ? { category: 'Livestock', zone: p.zone, livestock_type: p.livestock_type, breed: p.breed, ...(p.age_months ? { age_months: p.age_months } : {}) } : { category: cat, zone: p.zone, name: p.name };
  let mk = null; try { if (live || inList) mk = await api('/products/market-price?' + new URLSearchParams(q)); } catch (e) { /* shown by the server on save */ }
  AL.modal({ title: t('edit') + ' · ' + p.name, html: first + `<div class="field"><label>${t('price_lbl')}</label><input id="eP" type="number" step="0.01" value="${p.base_price}">${mk ? `<div class="hint">${t('band_rule', { p: mk.band_pct, lo: money(mk.min_price), hi: money(mk.max_price) })}</div>` : ''}</div>
    <div class="field"><label>${t(live ? 'weight_head' : 'weight')}</label><input id="eQ" type="number" step="any" value="${p.quantity}"></div><div class="err" id="ee"></div>`,
    actions: [{ label: t('cancel') }, { label: t('save'), cls: '', onClick: async root => {
      const g = i => root.querySelector('#' + i).value.trim();
      if (live && !g('eB')) { root.querySelector('#ee').textContent = t('breed_required'); return false; }
      const body = { base_price: parseFloat(g('eP')) || undefined, quantity: parseFloat(g('eQ')) };
      if (live) body.breed = g('eB'); else if (g('eN')) body.name = g('eN');
      try { await api('/products/' + p.id, { method: 'PUT', body: JSON.stringify(body) }); toast(t('saved'), 'good'); render(); }
      catch (e) { root.querySelector('#ee').textContent = e.message; return false; } } }] });
}

// ================================================================ ORDERS
const TABS = { all: null, pending: ['pending'], processing: ['accepted', 'transit'], completed: ['delivered'], returned: ['return_requested', 'returned'] };
R.orders = async (r, tok) => {
  const tab = r.q.get('tab') || 'all';
  $view.innerHTML = pageHead(t('orders')) + `<div class="narrow"><div class="tabs">${[['all', 'order_history'], ['pending', 'approve_orders'], ['processing', 'processing_orders'], ['completed', 'completed_orders'], ['returned', 'returned_orders']].map(([k, l]) => `<button class="${tab === k ? 'active' : ''}" data-tab="${k}">${t(l)}</button>`).join('')}</div><div id="ol"><div class="skel" style="height:90px"></div></div></div>`;
  $view.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => nav('orders?tab=' + b.dataset.tab));
  await AL.cachedGet('/orders/farmer', all => { if (!AL.stale(tok)) drawFarmerOrders(all, tab); });
};
function drawFarmerOrders(all, tab) {
  const ol = document.getElementById('ol'); if (!ol) return;
  pendingCount = all.filter(o => o.status === 'pending').length; paintNav();
  let list = TABS[tab] ? all.filter(o => TABS[tab].includes(o.status)) : all;
  // orders with a running clock first, the one closest to being cancelled at the top
  list = [...list].sort((a, b) => (a.seconds_left ?? Infinity) - (b.seconds_left ?? Infinity));
  ol.innerHTML = list.length ? list.map(o => {
    const im = photo(o);
    return `<div class="card"><div class="row"><div class="thumb">${im ? `<img src="${im}" alt="" loading="lazy" decoding="async">` : icon(AL.categoryIconName(o.category))}</div>
      <div class="grow"><b>${esc(o.product_name)}</b><div class="muted">${o.quantity} × · ${t('buyer')}: ${esc(o.buyer_name || '')}</div><div class="muted">${AL.fmtDate(o.created_at, true)}</div></div>
      <div style="text-align:right"><b>${money(o.price)}</b><div style="margin-top:4px">${statusBadge(o.status)}</div></div></div>
      ${o.delivery_address || o.dropoff_zone ? `<div class="muted" style="margin-top:8px">${icon('pin', 'sm')} ${t('deliver_to')}: ${esc(o.delivery_address || '')} ${o.dropoff_zone ? '(' + esc(o.dropoff_zone) + ')' : ''}</div>` : ''}
      ${o.status === 'pending' && o.farmer_reminders ? `<div style="margin-top:6px"><span class="badge warn">${t(o.farmer_reminders > 1 ? 'final_reminder_sent' : 'reminder_sent')}</span></div>` : ''}
      ${o.status === 'accepted' ? `<div class="muted" style="margin-top:4px">${icon('truck', 'sm')} ${t('waiting_driver')}</div>` : ''}
      ${AL.countdownHtml(o, 'farmer')}
      ${o.status === 'cancelled' && o.cancel_reason === 'farmer_timeout' ? `<div class="muted" style="margin-top:6px">${t('timed_out_note')}</div>` : ''}
      ${o.transport_name ? `<div class="muted" style="margin-top:4px">${icon('truck', 'sm')} ${esc(o.transport_name)}${o.transport_vehicle ? ' · ' + esc(o.transport_vehicle) : ''}</div>` : ''}
      ${['returned', 'return_requested'].includes(o.status) && o.return_reason ? `<div class="muted" style="margin-top:4px">${o.status === 'return_requested' ? t('return_under_review') + ': ' : ''}“${esc(o.return_reason)}”</div>` : ''}
      <div class="row" style="margin-top:10px">${o.status === 'pending' ? `<button class="btn sm" data-ap="${o.id}">${icon('check', 'sm')} ${t('approve')}</button><button class="btn sm ghost" data-no="${o.id}" style="color:var(--danger)">${t('decline')}</button>` : ''}
      ${o.status === 'accepted' ? `<button class="btn sm ghost" data-no="${o.id}" style="color:var(--danger)">${t('cancel_order')}</button>` : ''}</div></div>`;
  }).join('') : `<div class="empty">${t('no_orders')}</div>`;
  const act = async (url, msg) => { try { await api(url, { method: 'POST' }); toast(msg, 'good'); AL.dropCache('/orders'); render(); } catch (e) { toast(e.message, 'bad'); AL.dropCache('/orders'); render(); } };
  $view.querySelectorAll('[data-ap]').forEach(b => b.onclick = () => act(`/orders/${b.dataset.ap}/approve`, t('approve')));
  $view.querySelectorAll('[data-no]').forEach(b => b.onclick = async () => { if (await AL.confirm(t('decline'), '', t('decline'), true)) act(`/orders/${b.dataset.no}/cancel`, t('order_status_cancelled')); });
}
window.addEventListener('agrilink:deadline', AL.debounce(() => { AL.dropCache('/orders'); if (parse().name === 'orders') render(); refreshCounts(); }, 22000));
window.addEventListener('agrilink:rt', ev => { if (ev.detail?.type === 'notification' && parse().name === 'orders') { AL.dropCache('/orders'); render(); } });

// ================================================================ STATISTICS
R.stats = async (r, tok) => {
  $view.innerHTML = pageHead(t('statistics')) + '<div class="skel" style="height:120px"></div>';
  const s = await api('/farmers/me/stats'); if (AL.stale(tok)) return; const max = Math.max(1, ...s.weekly_revenue.map(w => w.revenue));
  const st = s.orders_by_status; const stKeys = ['pending', 'accepted', 'transit', 'delivered', 'cancelled', 'returned'].filter(k => st[k]);
  $view.innerHTML = pageHead(t('statistics')) + `<div class="kpis k4"><div class="kpi"><small>${t('revenue')}</small><b>${AL.money0(s.revenue)}</b></div><div class="kpi"><small>${t('orders_week')}</small><b>${s.orders_this_week}</b></div>
    <div class="kpi"><small>${t('active_listings')}</small><b>${s.active_listings}</b></div><div class="kpi"><small>${t('rating')}</small><b>${s.rating_avg ?? '—'}</b>${s.rating_count ? `<span class="muted"> (${s.rating_count})</span>` : ''}</div></div>
    <h2 class="h2">${t('weekly_rev')}</h2><div class="card"><div class="bars">${s.weekly_revenue.map(w => `<div class="b"><span>${w.revenue ? AL.money0(w.revenue) : ''}</span><i style="height:${Math.max(2, w.revenue / max * 100)}%"></i><span>${w.label}</span></div>`).join('')}</div></div>
    <h2 class="h2">${t('by_status')}</h2><div class="card">${stKeys.length ? stKeys.map(k => `<div class="row between" style="margin:5px 0">${statusBadge(k)}<b>${st[k]}</b></div>`).join('') : `<p class="muted">${t('no_data')}</p>`}</div>
    <h2 class="h2">${t('top_products')}</h2><div class="card">${s.top_products.length ? s.top_products.map(p => `<div class="row between" style="margin:5px 0"><span>${esc(p.name)}</span><b>${money(p.revenue)}</b></div>`).join('') : `<p class="muted">${t('no_data')}</p>`}</div>`;
};

// ================================================================ NOTIFICATIONS
R.notifications = async (r, tok) => {
  $view.innerHTML = pageHead(t('notifications'), { right: `<button class="link" id="mr">${t('mark_read')}</button>` }) + '<div class="narrow"><div id="nl"><div class="skel" style="height:70px"></div></div></div>';
  const prefs = (await api('/auth/preferences').catch(() => ({ notifications: {} }))).notifications || {};
  const [list, stats, demand] = await Promise.all([AL.loadNotifications(), prefs.weekly_stats === false ? null : api('/farmers/me/stats').catch(() => null), prefs.on_demand === false ? [] : api('/farmers/me/demand').catch(() => [])]);
  if (AL.stale(tok)) return;
  document.getElementById('nl').innerHTML =
    (stats ? `<div class="card"><div class="row">${icon('chart')}<b>${t('weekly_summary')}</b></div><div class="kpis" style="margin-top:8px"><div class="kpi"><small>${t('orders_week')}</small><b>${stats.orders_this_week}</b></div><div class="kpi"><small>${t('revenue')}</small><b>${AL.money0(stats.revenue_this_week)}</b></div></div></div>` : '') +
    (demand.length ? `<div class="card"><div class="row">${icon('trend')}<div><b>${t('on_demand')}</b><div class="muted">${t('on_demand_sub')}</div></div></div>${demand.map(d => `<div class="row between" style="margin-top:6px"><span>${esc(d.name)} <span class="badge grey">${t(d.category)}</span></span><b>${d.orders}×</b></div>`).join('')}</div>` : '') +
    (list.length ? list.map(n => `<div class="list-card" style="${n.read ? '' : 'border-color:var(--brand)'}"><div class="thumb">${icon(AL.NOTIF_ICON[n.kind] || 'bell')}</div><div class="grow"><b>${esc(n.title)}</b><div class="muted" style="font-size:13px">${esc(n.body || '')}</div><div class="muted" style="font-size:11px">${AL.timeAgo(n.created_at)}</div></div></div>`).join('') : `<div class="empty">${icon('bell', 'lg')}<p>${t('no_notifs')}</p></div>`);
  document.getElementById('mr').onclick = async () => { await api('/notifications/read-all', { method: 'POST' }); notifUnread = 0; paintNav(); render(); };
  api('/notifications/read-all', { method: 'POST' }).then(() => { notifUnread = 0; paintNav(); });
};

// ================================================================ LOCATION
R.location = async (r, tok) => {
  const u = AL.session.user;
  $view.innerHTML = pageHead(t('my_location')) + `<div class="narrow"><div class="card"><b>${t('location_title')}</b><p class="muted">${t('location_sub')}</p><div class="field" style="margin-top:12px"><label>${t('zone_lbl')}</label><select id="lz">${AL.ZONES.map(z => `<option ${u.zone === z ? 'selected' : ''}>${z}</option>`).join('')}</select></div>
    <div class="field"><label>${t('farm_address')}</label><textarea id="la">${esc(u.address || '')}</textarea></div><div class="err" id="le"></div><button class="btn" id="ls">${t('save_location')}</button></div></div><div class="map-box" id="lm" style="margin-top:12px"></div>`;
  const draw = () => AL.zoneMap(document.getElementById('lm'), { focus: document.getElementById('lz').value });
  document.getElementById('lz').onchange = draw; draw();
  document.getElementById('ls').onclick = async () => {
    const la = document.getElementById('la'), ar = AL.V.address(la.value); AL.flag(la, ar); if (!ar.ok) return;
    try { AL.updateUser(await api('/auth/me', { method: 'PUT', body: JSON.stringify({ zone: document.getElementById('lz').value, address: ar.value }) })); toast(t('saved'), 'good'); }
    catch (e) { document.getElementById('le').textContent = e.message; }
  };
};

// ================================================================ PROFILE
const subRow = (l, v) => `<div class="sub-row"><span>${l}</span>${v ? `<b>${esc(v)}</b>` : ''}</div>`;
const tapRow = (id, l) => `<button class="sub-row tap" id="${id}">${l}${icon('chev', 'sm')}</button>`;
R.profile = async (r, tok) => {
  const u = await api('/auth/me'); AL.updateUser(u);
  const np = (await api('/auth/preferences').catch(() => ({ notifications: {} }))).notifications || {}; const open = r.q.get('open');
  if (AL.stale(tok)) return;
  const sec = (k, ic, title, body) => `<div class="acc ${open === k ? 'open' : ''}" data-acc="${k}"><button class="acc-h">${icon(ic)}<span>${title}</span>${icon('chev', 'chev')}</button><div class="acc-b">${body}</div></div>`;
  $view.innerHTML = `<div class="page-head"><button class="back" onclick="back('home')" aria-label="${t('back')}">${icon('chevl')}</button><div class="muted" style="line-height:1.2">Manage<br>My Profile</div></div>
    <div class="narrow">
    <div class="prof-head"><span class="circ">${icon('user', 'lg')}</span><h2>${esc(u.first_name || u.name)}</h2><div class="prof-user">@${esc(u.username || '')}</div><div style="margin-top:6px">${u.verified === 'verified' ? `<span class="badge">${icon('check', 'sm')} ${t('verified_ok')}</span>` : '<span class="badge warn">Verification pending</span>'}</div></div>
    ${sec('personal', 'user', t('personal_info'), subRow(t('first_name'), u.first_name) + subRow(t('last_name'), u.last_name) + subRow(t('email'), u.email) + subRow(t('phone'), u.phone) + tapRow('editInfo', t('edit_info')))}
    ${sec('address', 'pin', t('address'), subRow(t('farm_address'), u.address) + subRow(t('zone_lbl'), u.zone) + tapRow('chgLoc', t('change_farm_loc')))}
    ${sec('security', 'lock', t('security'), subRow(t('verification'), t('verif_status_' + u.verified)) + (u.date_of_birth ? subRow(t('date_of_birth'), AL.fmtDate(u.date_of_birth)) : '') + tapRow('chgPw', t('change_password')) + tapRow('tfa', u.email_2fa_enabled ? t('disable_2fa') : t('enable_2fa')) + tapRow('delAcc', t('delete_account')))}
    ${sec('payments', 'card', t('payments'), tapRow('mngPm', t('manage_payments')) + tapRow('payHist', t('payment_history')))}
    ${sec('orders', 'pkg', t('orders'), [['all', 'order_history'], ['pending', 'approve_orders'], ['processing', 'processing_orders'], ['completed', 'completed_orders'], ['returned', 'returned_orders']].map(([k, l]) => tapRow('o_' + k, t(l))).join(''))}
    ${sec('notifs', 'bell', t('notifications'), AL.toggleRow(t('delivered_orders'), 'delivered_orders', np.delivered_orders !== false) + AL.toggleRow(t('weekly_stats'), 'weekly_stats', np.weekly_stats !== false) + AL.toggleRow(t('on_demand_products'), 'on_demand', np.on_demand !== false) + AL.toggleRow(t('ratings'), 'ratings', np.ratings !== false) + AL.toggleRow(t('email_notifs'), 'email', np.email !== false))}
    ${sec('settings', 'settings', t('account_settings'), `<div class="sub-row"><span>${t('language')}</span>${AL.langSelect()}</div>` + tapRow('np', t('notif_prefs')))}
    <div class="acc"><button class="acc-h" id="signout">${icon('logout')}<span>${t('sign_out')}</span></button></div>
    </div>`;
  $view.querySelectorAll('.acc-h').forEach(h => { if (h.id !== 'signout') h.onclick = () => h.parentElement.classList.toggle('open'); });
  const on = (id, fn) => { const e = document.getElementById(id); if (e) e.onclick = fn; };
  on('signout', logout); on('editInfo', () => editInfo(u)); on('chgLoc', () => nav('location')); on('chgPw', pwModal); on('mngPm', pmModal); on('payHist', () => nav('payouts'));
  on('tfa', () => AL.setup2FA(() => render())); on('delAcc', deleteAccountModal);
  ['all', 'pending', 'processing', 'completed', 'returned'].forEach(k => on('o_' + k, () => nav('orders?tab=' + k)));
  on('np', () => { const a = document.querySelector('[data-acc=notifs]'); a.classList.add('open'); a.scrollIntoView({ behavior: 'smooth' }); });
  $view.querySelectorAll('[data-pref]').forEach(cb => cb.onchange = async () => { try { await api('/auth/preferences', { method: 'PUT', body: JSON.stringify({ notifications: { [cb.dataset.pref]: cb.checked } }) }); toast(t('saved'), 'good'); } catch (e) { toast(e.message, 'bad'); cb.checked = !cb.checked; } });
};
function editInfo(u) {
  const ks = ['email', 'phone', 'username'];   // name and gender are what the admin verified
  const rule = { email: AL.V.email, phone: AL.V.phone, username: AL.V.username };
  AL.modal({ title: t('edit_info'), html: `<p class="muted" style="font-size:13px">${t('name_locked')}</p>` + ks.map(k => `<div class="field"><label>${t(k)}</label><input id="e_${k}" value="${esc(u[k] || '')}"></div>`).join('') + '<div class="err" id="me"></div>',
    actions: [{ label: t('cancel') }, { label: t('save'), cls: '', onClick: async root => { const b = {}; let okAll = true;
      ks.forEach(k => { const el = root.querySelector('#e_' + k), r = rule[k](el.value); AL.flag(el, r); if (!r.ok) okAll = false; else if (r.value !== '') b[k] = r.value; });
      if (!okAll) return false;
      try { AL.updateUser(await api('/auth/me', { method: 'PUT', body: JSON.stringify(b) })); toast(t('saved'), 'good'); render(); } catch (e) { root.querySelector('#me').textContent = e.message; return false; } } }] });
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
    actions: [{ label: t('cancel') }, { label: t('save'), cls: '', onClick: async root => { const g = i => root.querySelector('#' + i).value, e = root.querySelector('#me');
      const pr = AL.V.password(g('p1')); if (!pr.ok) { e.textContent = pr.msg; return false; } if (g('p1') !== g('p2')) { e.textContent = t('pw_mismatch'); return false; }
      try { await api('/auth/change-password', { method: 'POST', body: JSON.stringify({ current_password: g('p0'), new_password: g('p1') }) }); toast(t('saved'), 'good'); } catch (x) { e.textContent = x.message; return false; } } }] });
}
async function pmModal() {
  const m = AL.modal({ title: t('manage_payments'), html: '<div id="pml"></div>', actions: [{ label: t('close') }] });
  const draw = async () => {
    const list = await api('/me/payment-methods');
    m.el.querySelector('#pml').innerHTML = AL.sandboxBanner(t('sandbox_payouts')) + (list.length ? list.map(x => `<div class="row between" style="padding:8px 0;border-bottom:1px solid var(--line)"><span>${icon('card', 'sm')} ${esc(x.label)} ${x.last4 ? '•••• ' + x.last4 : ''} ${x.is_default ? `<span class="badge">${t('default')}</span>` : ''}</span><button class="icon-btn" data-del="${x.id}" style="color:var(--danger)">${icon('trash', 'sm')}</button></div>`).join('') : `<p class="muted">${t('no_pm')}</p>`) +
      `<div style="margin-top:14px"><div class="field"><label>${t('payout_label')}</label><input id="nl"></div><div class="field"><label>${t('last4')}</label><input id="n4" maxlength="4" inputmode="numeric"></div><div class="err" id="pe"></div><button class="btn sm" id="pa">${icon('plus', 'sm')} ${t('add')}</button></div>`;
    m.el.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => { await api('/me/payment-methods/' + b.dataset.del, { method: 'DELETE' }); draw(); });
    m.el.querySelector('#pa').onclick = async () => { try { await api('/me/payment-methods', { method: 'POST', body: JSON.stringify({ kind: 'bank', label: m.el.querySelector('#nl').value.trim(), last4: m.el.querySelector('#n4').value.trim() || null }) }); draw(); } catch (e) { m.el.querySelector('#pe').textContent = e.message; } };
  };
  draw();
}
R.payouts = async (r, tok) => {
  $view.innerHTML = pageHead(t('payment_history'), { fallback: 'profile' }) + '<div class="skel" style="height:60px"></div>';
  const list = (await api('/orders/farmer')).filter(o => o.status === 'delivered'); if (AL.stale(tok)) return;
  $view.innerHTML = pageHead(t('payment_history'), { fallback: 'profile' }) + `<div class="narrow">${AL.sandboxBanner(t('sandbox_payouts'))}` + (list.length ? list.map(o => `<div class="list-card"><div class="thumb">${icon('dollar')}</div><div class="grow"><b>${esc(o.product_name)}</b><div class="muted">${AL.fmtDate(o.delivered_at || o.created_at)} · ${esc(o.buyer_name || '')}</div></div><b>${money(o.price)}</b></div>`).join('') : `<div class="empty">${t('no_payouts')}</div>`) + `</div>`;
};

// ================================================================ HELP
R.help = async () => {
  $view.innerHTML = pageHead(t('help_title')) + `<div class="narrow stack"><a class="tile" href="../faq.html" target="_blank" rel="noopener"><span>${t('help_faq')}<small>FAQ</small></span>${icon('chev')}</a><a class="tile" href="../contact.html" target="_blank" rel="noopener"><span>${t('help_contact')}<small>${t('contact_us')}</small></span>${icon('chev')}</a><a class="tile" href="../terms.html" target="_blank" rel="noopener"><span>Terms &amp; privacy<small>Terms · Privacy · Cookies</small></span>${icon('chev')}</a></div>`;
};

// ================================================================ BOOT
function start() { document.getElementById('auth').hidden = true; document.getElementById('app').hidden = false; buildShell(); AL.startRealtimeNotifications(); refreshCounts(); setInterval(refreshCounts, 60000); if (!location.hash) location.hash = '#/home'; else render(); }
function showAuth() { document.getElementById('app').hidden = true; const a = document.getElementById('auth'); a.hidden = false; AL.mountAuth(a, { role: 'farmer', onAuth: () => { a.hidden = true; location.hash = '#/home'; start(); } }); }
function boot() {
  AL.setLang(AL.lang, true);
  if (AL.session.token) api('/auth/me').then(u => { if (u.role !== 'farmer') throw new Error('role'); AL.updateUser(u); start(); }).catch(() => { AL.clearSession(); showAuth(); });
  else showAuth();
}
if ('serviceWorker' in navigator && location.protocol.startsWith('http')) navigator.serviceWorker.register('sw.js').catch(() => {});
boot();
