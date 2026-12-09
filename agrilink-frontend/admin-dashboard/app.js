/* AgriLink — Admin dashboard (sidebar layout from the design) */
'use strict';
AL.initSession('admin');
const { t, esc, icon, api, money, toast } = AL;

AL.addDict('en', {
  overview: 'Overview', verification_queue: 'Verification Queue', buyers: 'Buyers', listings: 'Listings', orders: 'Orders', zone_demand: 'Zone Demand', price_model: 'Price Model',
  admin_zones: 'ADMIN - 6 KZN ZONES', marketplace_value: 'Marketplace Value', total_orders: 'Total Orders', active_listings: 'Active Listings', pending_verification: 'Pending Verification',
  total_farmers: 'Total farmers', total_buyers: 'Total buyers', avg_freshness: 'Avg. freshness', at_risk: 'At spoilage risk', transport_providers: 'Transport providers', delivered_orders: 'Delivered orders',
  fulfilment_rate: 'Fulfilment rate', delivery_payouts: 'Delivery payouts', demand_by_zone: 'Demand by zone', farmer_vq: 'Farmer Verification Queue', search_farmers: 'Search farmers', view_docs: 'View documents', verify: 'Verify',
  verified: 'Verified', no_farmers: 'No farmers match.', no_docs: 'This farmer has not uploaded any documents yet.', verified_ok: 'Farmer verified', all_listings: 'All Listings', produce: 'Produce', livestock: 'Livestock', all_zones: 'All Zones',
  product: 'Product', farmer: 'Farmer', zone: 'Zone', price: 'Price', stock: 'Stock', status: 'Status', action: 'Action', remove: 'Remove', active: 'Active', inactive: 'Removed', confirm_remove: 'Remove this listing from the marketplace?',
  all_orders: 'All Orders', all: 'All', pending: 'Pending', accepted: 'Accepted', transit: 'In transit', delivered: 'Delivered', cancelled: 'Cancelled', returned: 'Returned', order_id: 'Order ID', buyer: 'Buyer', transport: 'Transport', placed: 'Placed',
  orders_today: 'Orders today', delivered_week: 'Delivered this week', cancelled_week: 'Cancelled this week', avg_fulfil: 'Avg. fulfilment time', hours: 'h', demand_title: 'Demand by Zone', demand_sub: 'Listings vs. orders placed, across the six KZN pilot zones',
  listings_lbl: 'Listings', orders_lbl: 'Orders', trend_title: 'Demand trend — last 30 days', model_title: 'Price Model & Zone Settings', ml_status: 'ML Price Model Status', training_status: 'Training status', last_trained: 'Last trained',
  confidence: 'Confidence level', real_orders: 'Real orders used', retrain: 'Retrain model', zone_settings: 'Zone Settings', active_in_market: 'Active in marketplace', trained: 'Trained', not_trained: 'Not trained', retraining: 'Refreshing…', retrained_ok: 'Reference prices refreshed',
  pricing_status: 'Pricing (reference method)', pricing_method: 'Method', method_reference: 'Freshness-adjusted reference prices', reference_date: 'Reference date', items_covered: 'Items covered', refresh_prices: 'Refresh reference prices',
  conf_low_cold_start: 'Low (mostly synthetic data)', conf_medium: 'Medium', conf_high_real_data: 'High (real sales data)', zone_on: 'is now active', zone_off: 'is now switched off — its listings are hidden from buyers',
  buyers_title: 'Buyers', name: 'Name', email: 'Email', phone: 'Phone', joined: 'Joined', no_data: 'Nothing to show yet.', help_title: 'Help & Support', no_orders: 'No orders match those filters.', no_listings: 'No listings match.',
  from: 'From', to: 'To',
  farmer_vq: 'User review - farmers & drivers', verification_queue: 'User Review', feedback: 'Feedback', feedback_title: 'Buyer feedback',
  review_howto: 'Farmers and drivers verify their own accounts with a code emailed to them at registration. Review their details here; if you are not happy with something, flag the account - the reason is emailed to them, and while flagged a farmer’s listings are hidden and a driver can’t take deliveries.',
  flag: 'Flag', unflag: 'Remove flag', approve: 'Approve', flagged_lbl: 'Flagged', unverified_lbl: 'Email not confirmed', vs_unverified: 'Email not confirmed', vs_flagged: 'Flagged',
  flag_explain: 'Say what you are not happy with. The reason is emailed to {e}. Their account is restricted until you remove the flag.',
  unflag_explain: 'Remove the flag on {n}? They are emailed that their account is active again.', flagged_ok: 'Flagged - the person has been emailed the reason', unflagged_ok: 'Flag removed - the person has been emailed',
  fp_details: 'The name or details on this account look false or incomplete.', fp_listings: 'Your listings do not match the products you actually sell.',
  fp_complaints: 'We have received complaints from other users about this account.', fp_vehicle: 'The vehicle details on this account could not be confirmed.',
  date_of_birth: 'Date of birth', age_n: 'age {n}', confirmed: 'confirmed', not_confirmed: 'not confirmed', address: 'Address', activity: 'Activity',
  n_listings: '{n} listings', n_orders: '{n} orders', no_ratings: 'no ratings yet', flag_reason: 'Flag reason', flagged_accounts: 'Flagged accounts', app_rating: 'App rating',
  fb_app: 'App experience', fb_product: 'Products', fb_delivery: 'Deliveries', fb_farmer: 'Farmers', fb_app_dist: 'App experience ratings', fb_products: 'Product ratings (lowest first)',
  fb_products_note: 'Low-rated products are worth checking - you can remove a listing from the Listings page.', fb_comments: 'What buyers said about the app', no_comment: 'No comment', fb_none: 'No ratings yet - buyers are asked after each delivery.',
  status: 'Status', action: 'Action', returns: 'Returns', returns_title: 'Return requests', rejected_lbl: 'Rejected', farmers_and_drivers: 'Farmers & drivers',
  farmers: 'Farmers', drivers: 'Drivers', driver: 'Driver', search_people: 'Search name, email, phone, zone, registration', no_people: 'Nobody matches.',
  verif_howto: 'Check that the ID number belongs to this person: the name and surname must match the ID, and the gender they chose must match the gender encoded in the ID number. Verify or reject - either way the ID number is deleted from the system.',
  vs_pending: 'Pending review', vs_verified: 'Verified', vs_rejected: 'Rejected', vehicle: 'Vehicle', no_id: 'No ID on file - ask them to resubmit', id_says: 'ID number says', born: 'Born',
  gender_check: 'Gender vs ID', matches: 'Matches', does_not_match: 'Does not match', id_check: 'ID check', reason: 'Reason', verified_on: 'Verified on', id_deleted: 'ID number deleted',
  reject: 'Reject', reject_title: 'Reject verification', reject_explain: 'Say what doesn’t match. The reason is emailed to the person, their ID number is deleted and they can send corrected details.',
  rejected_ok: 'Rejected - the person has been emailed', verified_ok: 'Verified - the person has been emailed', verify_mismatch_warn: 'The gender does not match the ID number. Verify anyway?',
  reason_short: 'Give a reason of at least 10 characters.', returns_waiting: '{n} return request(s) waiting for review', review_now: 'Review now',
  returns_howto: 'A buyer’s return is only refunded after you approve it. Approving refunds the (sandbox) payment; rejecting keeps the sale and emails the buyer your reason.',
  awaiting_review: 'Awaiting review', outcome_approved: 'Approved & refunded', outcome_rejected: 'Rejected', outcome_null: '—', requested: 'Requested', reviewed: 'Reviewed',
  payment: 'Payment', sandbox: 'sandbox', approve_refund: 'Approve & refund', reject_return: 'Reject return', approve_explain: 'The buyer is refunded to their original payment method (sandbox - no real money moves) and both sides are notified.',
  note_optional: 'Note to the buyer (optional)', refund_done: 'Return approved and refunded', reject_return_explain: 'The order stays delivered and nothing is refunded. Your reason is emailed to the buyer.',
  return_rejected_ok: 'Return rejected - the buyer has been emailed', no_returns: 'No return requests yet.', messages: 'Messages',
  photo_check: 'Photo check', pc_match: 'Matches', pc_unconfirmed: 'Unconfirmed', pc_unavailable: 'Not checked', unlisted: 'Unlisted',
  remove_explain: 'The listing is taken off the marketplace and the reason is emailed to {f}. They can’t relist it.', removed_ok: 'Listing removed - the farmer has been emailed',
  rm_photo: 'The photo does not show the product being sold.', rm_name: 'The product name or category is misleading.', rm_price: 'The price is not reasonable for this product.', rm_quality: 'We received complaints about the quality of this product.',
  zones_explain: 'Switch a pilot zone off to hide its listings from buyers and stop new orders there. Nothing is deleted.', return_requested: 'Return requested',
});
AL.addDict('zu', {
  overview: 'Ukubuka konke', verification_queue: 'Umugqa wokuqinisekisa', buyers: 'Abathengi', listings: 'Izinhlu', orders: 'Ama-oda', zone_demand: 'Isidingo ngesifunda', price_model: 'Imodeli yentengo',
  marketplace_value: 'Inani lemakethe', total_orders: 'Ama-oda onke', active_listings: 'Izinhlu ezisebenzayo', pending_verification: 'Okulindele ukuqinisekiswa', verify: 'Qinisekisa', view_docs: 'Buka amadokhumenti',
  all_orders: 'Wonke ama-oda', all: 'Konke', pending: 'Kuyalindwa', accepted: 'Kwamukelwe', delivered: 'Kulethiwe', cancelled: 'Kukhanisiwe', retrain: 'Qeqesha kabusha', help_title: 'Usizo nokweseka', all_listings: 'Zonke izinhlu',
  pricing_status: 'Intengo (indlela yereferensi)', pricing_method: 'Indlela', method_reference: 'Amanani ereferensi alungiselelwe ubuntsha', reference_date: 'Usuku lwereferensi', items_covered: 'Izinto ezihlanganisiwe', refresh_prices: 'Vuselela amanani ereferensi',
  zone_settings: 'Izilungiselelo zesifunda', demand_title: 'Isidingo ngesifunda',
});

const $view = document.getElementById('view');
const NAV = [['overview', 'grid', 'overview'], ['verification', 'clipboard', 'verification_queue'], ['returns', 'refresh', 'returns'], ['photos', 'eye', 'photo_reports'], ['feedback', 'star', 'feedback'], ['buyers', 'users', 'buyers'], ['listings', 'box', 'listings'], ['orders', 'cart', 'orders'], ['demand', 'pin', 'zone_demand'], ['zones', 'zones', 'zone_settings']];
const TITLES = { overview: null, verification: 'farmer_vq', returns: 'returns_title', photos: 'photo_reports_title', feedback: 'feedback_title', buyers: 'buyers_title', listings: 'all_listings', orders: 'all_orders', demand: 'demand_title', zones: 'zone_settings', help: 'help_title' };

function buildShell() {
  document.getElementById('sideToggle').innerHTML = icon('menu', 'lg'); document.getElementById('sideToggle').onclick = () => AL.sideNav(true);
  document.getElementById('sideMask').onclick = () => AL.sideNav(false); document.getElementById('langHost').innerHTML = AL.langSeg();
  const me = document.getElementById('meBtn'); me.innerHTML = icon('user', 'lg'); me.onclick = () => { AL.modal({ title: AL.session.user.name, html: `<p class="muted">${esc(AL.session.user.email)}</p>`, actions: [{ label: AL.session.user.email_2fa_enabled ? t('disable_2fa') : t('enable_2fa'), onClick: () => { AL.setup2FA(); return false; } }, { label: t('logout'), cls: 'danger', onClick: logout }, { label: t('close') }] }); };
  paintNav();
}
function logout() { AL.clearSession(); location.hash = ''; location.reload(); }
function paintNav() {
  const cur = location.hash.replace(/^#\//, '') || 'overview';
  document.getElementById('sideNav').innerHTML = NAV.map(([r, ic, l]) => `<button class="sn ${cur === r ? 'active' : ''}" data-go="${r}" ${cur === r ? 'aria-current="page"' : ''}><span class="ico">${icon(ic, 'sm')}</span><span>${t(l)}</span></button>`).join('');
  document.getElementById('sideFoot').innerHTML = `<button class="sn" data-go="help"><span class="ico">${icon('headset', 'sm')}</span><span>${t('help_support')}</span></button><button class="sn" id="lo"><span class="ico">${icon('logout', 'sm')}</span><span>${t('logout')}</span></button>`;
  document.querySelectorAll('#side [data-go]').forEach(b => b.onclick = () => { AL.sideNav(false); location.hash = '#/' + b.dataset.go; });
  document.getElementById('lo').onclick = logout;
}
const R = {};
async function render() {
  const tok = AL.beginRoute();
  AL.prepareRoute($view, location.hash);
  const endNavigation = AL.markNavigation(tok);
  const name = location.hash.replace(/^#\//, '') || 'overview'; paintNav();
  document.getElementById('ttl').innerHTML = TITLES[name] ? esc(t(TITLES[name])) : `<span style="font-size:20px">AGRI-LINK</span> <span class="muted" style="font-size:12px;margin-left:14px;font-weight:700">${t('admin_zones')}</span>`;
  try { await (R[name] || R.overview)(null, tok); } catch (e) { if (!AL.stale(tok)) $view.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
  if (!AL.stale(tok)) AL.applyI18n($view);
  endNavigation();
}
window.addEventListener('hashchange', render);
AL.onLang(() => { buildShell(); render(); });
AL.onSessionExpired = () => location.reload();
const kpiBox = (label, val, big) => `<div class="card" style="${big ? 'padding:18px 14px' : 'padding:10px 8px'};text-align:center;border:1.5px solid var(--brand)"><div style="font-size:${big ? 14 : 11}px;font-weight:700;color:var(--brand-dark)">${label}</div><div style="font-size:${big ? 36 : 24}px;font-weight:800;color:var(--brand-dark);line-height:1.3">${val}</div></div>`;
const dateFmt = iso => AL.fmtDate(iso);

// ================================================================ OVERVIEW
R.overview = async (r, tok) => {
  $view.innerHTML = '<div class="skel" style="height:200px"></div>';
  const [s, z, q] = await Promise.all([api('/admin/stats'), api('/admin/zone-breakdown'), api('/admin/verification-queue')]);
  if (AL.stale(tok)) return;
  const max = Math.max(1, ...z.map(x => x.listings + x.orders)); const pending = q.filter(f => f.status === 'flagged');
  $view.innerHTML = `<div class="kpis k4" style="gap:14px">${kpiBox(t('marketplace_value'), AL.money0(s.marketplace_value), 1)}${kpiBox(t('total_orders'), s.total_orders, 1)}${kpiBox(t('active_listings'), s.total_listings, 1)}${kpiBox(t('app_rating'), s.app_rating_avg == null ? '—' : s.app_rating_avg + '★', 1)}</div>
    ${s.photo_reports_to_review ? `<div class="card" style="margin-top:12px;border-color:var(--danger)"><div class="row between"><b>${t('photos_waiting', { n: s.photo_reports_to_review })}</b><button class="pillbtn active" onclick="location.hash='#/photos'">${t('review_now')}</button></div></div>` : ''}
    ${s.returns_to_review ? `<div class="card" style="margin-top:12px;border-color:var(--warn)"><div class="row between"><b>${t('returns_waiting', { n: s.returns_to_review })}</b><button class="pillbtn active" onclick="location.hash='#/returns'">${t('review_now')}</button></div></div>` : ''}
    <div class="kpis k4" style="gap:10px;margin-top:12px;grid-template-columns:repeat(auto-fit,minmax(120px,1fr))">${kpiBox(t('total_farmers'), s.total_farmers)}${kpiBox(t('total_buyers'), s.total_buyers)}${kpiBox(t('avg_freshness'), s.avg_freshness_pct + '%')}${kpiBox(t('at_risk'), s.at_risk_listings)}
      ${kpiBox(t('transport_providers'), s.transport_providers)}${kpiBox(t('delivered_orders'), s.delivered_orders)}${kpiBox(t('fulfilment_rate'), s.fulfilment_rate_pct + '%')}${kpiBox(t('delivery_payouts'), AL.money0(s.total_delivery_payouts))}</div>
    <div class="gridc" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin-top:16px"><div class="card" style="border:1.5px solid var(--brand)"><b style="color:var(--brand-dark)">${t('demand_by_zone')}</b>${z.map(x => `<div class="hbar" style="grid-template-columns:125px 1fr 34px;color:var(--brand-dark)"><span>${esc(x.zone)}</span><div class="t"><i style="width:${(x.listings + x.orders) / max * 100}%"></i></div><b>${x.listings + x.orders}</b></div>`).join('')}</div>
      <div class="card" style="border:1.5px solid var(--brand)"><b style="color:var(--brand-dark)">${t('flagged_accounts')} (${s.flagged_users})</b><div style="margin-top:8px">${pending.length ? pending.slice(0, 5).map(f => `<div class="row" style="padding:7px 10px;border:1px solid var(--line);border-radius:10px;margin-bottom:6px">${icon(f.role === 'transport' ? 'truck' : 'farmer', 'sm')}<span class="grow">${esc(f.name)}</span><span class="muted">${t(f.role === 'transport' ? 'driver' : 'farmer')} · ${esc(f.zone || '')}</span></div>`).join('') : `<p class="muted">${t('no_data')}</p>`}</div></div></div>`;
};

// ================================================================ USER REVIEW
// Accounts verify themselves with the emailed code at registration. The admin
// reviews farmers and drivers here and flags anyone they're not happy with;
// the reason is emailed and the account is restricted until it is unflagged.
const FLAG_PRESETS = () => [t('fp_details'), t('fp_listings'), t('fp_complaints'), t('fp_vehicle')];
function flagUser(u, done) {
  reasonModal(`${t('flag')} · ${u.name}`, t('flag_explain', { e: esc(u.email) }), t('flag'), async reason => {
    await api('/admin/flag/' + u.id, { method: 'POST', body: JSON.stringify({ reason }) }); toast(t('flagged_ok'), 'good'); done && done(); }, FLAG_PRESETS());
}
async function unflagUser(u, done) {
  if (!await AL.confirm(t('unflag'), t('unflag_explain', { n: u.name }), t('unflag'))) return;
  try { await api('/admin/unflag/' + u.id, { method: 'POST' }); toast(t('unflagged_ok'), 'good'); done && done(); } catch (e) { toast(e.message, 'bad'); }
}
R.verification = async (r, tok) => {
  let st = '', role = '';
  $view.innerHTML = `<div class="filters">${[['', 'all'], ['verified', 'verified'], ['flagged', 'flagged_lbl'], ['unverified', 'unverified_lbl']].map(([v, l]) => `<button class="pillbtn ${v === st ? 'active' : ''}" data-st="${v}">${t(l)}</button>`).join('')}
    <select id="vr"><option value="">${t('farmers_and_drivers')}</option><option value="farmer">${t('farmers')}</option><option value="transport">${t('drivers')}</option></select>
    <div class="search" style="border-color:var(--brand);flex:1;min-width:200px">${icon('search')}<input id="vs" placeholder="${t('search_people')}"></div></div>
    <p class="muted" style="margin:4px 4px 10px;font-size:13px">${t('review_howto')}</p><div id="vl"><div class="skel" style="height:80px"></div></div>`;
  let all = await api('/admin/verification-queue'); if (AL.stale(tok)) return;
  const reload = async () => { all = await api('/admin/verification-queue'); draw(); };
  const stCls = s => s === 'verified' ? '' : s === 'flagged' || s === 'rejected' ? 'cancelled' : 'pending';
  const card = f => `<div class="card" style="border:1.5px solid ${f.status === 'flagged' ? 'var(--danger)' : 'var(--line)'}"><div class="row between" style="flex-wrap:wrap">
      <div class="row">${icon(f.role === 'transport' ? 'truck' : 'farmer')}<div><b style="font-size:16px">${esc(f.first_name || '')} ${esc(f.last_name || '')}</b><div class="muted">${t(f.role === 'transport' ? 'driver' : 'farmer')} · ${esc(f.zone || '—')} · ${t('joined')} ${AL.fmtDate(f.registered)}</div></div></div>
      <span class="status ${stCls(f.status)}">${t('vs_' + f.status)}</span></div>
    <div class="idgrid"><span>${t('first_name')}</span><b>${esc(f.first_name || '—')}</b><span>${t('last_name')}</span><b>${esc(f.last_name || '—')}</b>
      <span>${t('gender')}</span><b>${esc(f.gender ? t(f.gender.toLowerCase()) : '—')}</b>
      <span>${t('date_of_birth')}</span><b>${f.date_of_birth ? `${AL.fmtDate(f.date_of_birth)} (${t('age_n', { n: f.age })})` : '—'}</b>
      <span>${t('email')}</span><b>${esc(f.email)} ${f.email_verified ? `<span class="match-yes">✓ ${t('confirmed')}</span>` : `<span class="match-no">✗ ${t('not_confirmed')}</span>`}</b>
      <span>${t('phone')}</span><b>${esc(f.phone || '—')}</b><span>${t('address')}</span><b>${esc(f.address || '—')}</b>
      ${f.role === 'transport' ? `<span>${t('vehicle')}</span><b>${esc(f.vehicle_type || '—')} · ${esc(f.vehicle_reg || '—')}</b>` : ''}
      <span>${t('activity')}</span><b>${f.listings != null ? t('n_listings', { n: f.listings }) + ' · ' : ''}${t('n_orders', { n: f.orders })} · ${f.rating_avg ? f.rating_avg + '★ (' + f.rating_count + ')' : t('no_ratings')}</b>
      ${f.status === 'flagged' ? `<span>${t('flag_reason')}</span><b class="match-no">${esc(f.flag_reason || '')} <span class="muted">(${AL.fmtDate(f.flagged_at)})</span></b>` : ''}</div>
    <div class="row" style="flex-wrap:wrap">${f.status === 'flagged' || f.status === 'pending' || f.status === 'rejected' ? `<button class="pillbtn active" data-unflag="${f.id}">${icon('check', 'sm')} ${t(f.status === 'flagged' ? 'unflag' : 'approve')}</button>` : ''}
      ${f.status !== 'flagged' && f.status !== 'unverified' ? `<button class="pillbtn red" data-flag="${f.id}">${t('flag')}</button>` : ''}</div></div>`;
  const draw = () => {
    const q = document.getElementById('vs').value.trim().toLowerCase();
    const list = all.filter(f => (!st || f.status === st || (st === 'flagged' && f.status === 'rejected')) && (!role || f.role === role) && (!q || [f.name, f.zone, f.email, f.phone, f.vehicle_reg].some(x => (x || '').toLowerCase().includes(q))));
    document.getElementById('vl').innerHTML = list.length ? list.map(card).join('') : `<div class="card empty">${t('no_people')}</div>`;
    $view.querySelectorAll('[data-flag]').forEach(b => b.onclick = () => flagUser(all.find(x => x.id === b.dataset.flag), reload));
    $view.querySelectorAll('[data-unflag]').forEach(b => b.onclick = () => unflagUser(all.find(x => x.id === b.dataset.unflag), reload));
  };
  $view.querySelectorAll('[data-st]').forEach(b => b.onclick = () => { st = b.dataset.st; $view.querySelectorAll('[data-st]').forEach(x => x.classList.toggle('active', x === b)); draw(); });
  document.getElementById('vr').onchange = e => { role = e.target.value; draw(); };
  document.getElementById('vs').oninput = draw; draw();
};
// A modal that requires a written reason (min 10 characters) before running `run(reason)`.
function reasonModal(title, explain, okLabel, run, presets) {
  AL.modal({ title, html: `<p class="muted" style="font-size:13px">${explain}</p>${presets ? `<div class="row" style="flex-wrap:wrap;gap:6px;margin-bottom:8px">${presets.map(p => `<button class="pillbtn" type="button" data-preset="${esc(p)}">${esc(p)}</button>`).join('')}</div>` : ''}<div class="field"><label>${t('reason')}</label><textarea id="rsn" maxlength="500"></textarea></div><div class="err" id="rse"></div>`,
    actions: [{ label: t('cancel') }, { label: okLabel, cls: 'danger', onClick: async root => {
      const el = root.querySelector('#rsn'), v = el.value.trim();
      if (v.length < 10) { AL.flag(el, t('reason_short')); return false; }
      try { await run(v); } catch (e) { root.querySelector('#rse').textContent = e.message; return false; } } }] });
  setTimeout(() => document.querySelectorAll('[data-preset]').forEach(b => b.onclick = () => { document.getElementById('rsn').value = b.dataset.preset; }), 30);
}

// ================================================================ RETURNS
R.returns = async (r, tok) => {
  $view.innerHTML = `<p class="muted" style="margin:4px 4px 10px;font-size:13px">${t('returns_howto')}</p><div id="rl"><div class="skel" style="height:80px"></div></div>`;
  let list = await api('/admin/returns'); if (AL.stale(tok)) return;
  const draw = () => {
    document.getElementById('rl').innerHTML = list.length ? list.map(o => `<div class="card" style="border:1.5px solid ${o.status === 'return_requested' ? 'var(--warn)' : 'var(--line)'}">
      <div class="row between" style="flex-wrap:wrap"><div><b style="font-size:16px">${esc(o.product_name || '')}</b> <span class="muted">×${o.quantity} · ${money(o.price)} · ${esc(o.zone)}</span>
        <div class="muted">${t('buyer')}: ${esc(o.buyer_name || '')} · ${t('farmer')}: ${esc(o.farmer_name || '')} · ${t('transport')}: ${esc(o.transport_name || '—')}</div></div>
        <span class="status ${o.status === 'return_requested' ? 'pending' : o.outcome === 'approved' ? 'returned' : ''}">${t(o.status === 'return_requested' ? 'awaiting_review' : 'outcome_' + o.outcome)}</span></div>
      <div class="idgrid"><span>${t('reason')}</span><b>“${esc(o.reason || '')}”</b><span>${t('delivered')}</span><b>${AL.fmtDate(o.delivered_at, true)}</b><span>${t('requested')}</span><b>${AL.fmtDate(o.requested_at, true)}</b>
        <span>${t('payment')}</span><b>${esc(o.payment_status)} <span class="badge warn">${t('sandbox')}</span></b>
        ${o.reviewed_at ? `<span>${t('reviewed')}</span><b>${AL.fmtDate(o.reviewed_at, true)} · ${esc(o.reviewed_by || '')}${o.review_note ? ' · “' + esc(o.review_note) + '”' : ''}</b>` : ''}</div>
      ${o.status === 'return_requested' ? `<div class="row" style="flex-wrap:wrap"><button class="pillbtn active" data-ok="${o.id}">${icon('check', 'sm')} ${t('approve_refund')}</button><button class="pillbtn red" data-no="${o.id}">${t('reject_return')}</button><button class="pillbtn" data-chat="${o.id}">${icon('headset', 'sm')} ${t('messages')}</button></div>` : ''}</div>`).join('')
      : `<div class="card empty">${t('no_returns')}</div>`;
    const reload = async () => { list = await api('/admin/returns'); draw(); };
    $view.querySelectorAll('[data-ok]').forEach(b => b.onclick = () => AL.modal({ title: t('approve_refund'), html: `<p class="muted" style="font-size:13px">${t('approve_explain')}</p><div class="field"><label>${t('note_optional')}</label><textarea id="an" maxlength="500"></textarea></div><div class="err" id="ae"></div>`,
      actions: [{ label: t('cancel') }, { label: t('approve_refund'), cls: 'primary', onClick: async root => {
        try { await api(`/admin/returns/${b.dataset.ok}/approve`, { method: 'POST', body: JSON.stringify({ note: root.querySelector('#an').value.trim() || null }) }); toast(t('refund_done'), 'good'); reload(); }
        catch (e) { root.querySelector('#ae').textContent = e.message; return false; } } }] }));
    $view.querySelectorAll('[data-no]').forEach(b => b.onclick = () => reasonModal(t('reject_return'), t('reject_return_explain'), t('reject_return'), async reason => {
      await api(`/admin/returns/${b.dataset.no}/reject`, { method: 'POST', body: JSON.stringify({ reason }) }); toast(t('return_rejected_ok'), 'good'); reload(); }));
    $view.querySelectorAll('[data-chat]').forEach(b => b.onclick = () => AL.openChat(b.dataset.chat));
  };
  draw();
};

// ================================================================ PHOTO REPORTS (v0.9.3)
AL.addDict('en', {
  photo_reports: 'Photo reports', photo_reports_title: 'Reported listing photos', photos_waiting: '{n} listing photo(s) reported by buyers',
  photos_howto: 'Buyers can report a listing photo that doesn’t show what is being sold. When reports reach the limit the photo is hidden automatically (a report from a buyer who received the product counts double); the listing stays on sale. Dismiss to show the photo again, or keep it hidden - the farmer is asked to upload a real photo. To take the whole listing down use Listings → Remove.',
  photo_hidden_lbl: 'Hidden from buyers', photo_visible_lbl: 'Visible to buyers', report_weight: 'Report weight {w} / {h}', verified_buyer: 'received this product',
  dismiss_reports: 'Photo is fine - dismiss', keep_hidden: 'Keep hidden', dismissed_ok: 'Reports dismissed - photo visible again', upheld_ok: 'Photo hidden - the farmer has been asked for a real photo',
  hide_explain: 'The photo stays hidden until the farmer uploads a new one. Your reason is emailed to {f}.', no_photo_reports: 'No reported photos - nothing to review.',
  hp_wrong: 'The photo shows a different product from the one listed.', hp_stock: 'The photo is a stock/internet image, not the farmer’s own item.', hp_quality: 'The photo misrepresents the quality of the product.',
  view_listing: 'Listing', removed_listing: 'Listing removed',
});
R.photos = async (r, tok) => {
  $view.innerHTML = `<p class="muted" style="margin:4px 4px 10px;font-size:13px">${t('photos_howto')}</p><div id="pr"><div class="skel" style="height:120px"></div></div>`;
  let list = await api('/admin/image-reports'); if (AL.stale(tok)) return;
  const reload = async () => { list = await api('/admin/image-reports'); draw(); };
  const draw = () => {
    document.getElementById('pr').innerHTML = list.length ? list.map(g => `<div class="card" style="border:1.5px solid ${g.image_hidden ? 'var(--danger)' : 'var(--warn)'}">
      <div class="row" style="align-items:flex-start;gap:14px;flex-wrap:wrap">
        ${g.image_url ? `<a href="${AL.imageUrl(g.image_url)}" target="_blank" rel="noopener"><img src="${AL.imageUrl(g.image_url)}" alt="" style="width:120px;height:120px;object-fit:cover;border-radius:12px;border:1px solid var(--line)"></a>` : ''}
        <div class="grow" style="min-width:220px"><b style="font-size:16px">${esc(g.product_name)}</b> <span class="muted">${esc(g.category)} · ${esc(g.zone)}</span>
          <div class="muted">${t('farmer')}: ${esc(g.farmer_name || '')} · ${t('photo_check')}: ${esc(t('pc_' + (g.image_check || 'unavailable')))}</div>
          <div style="margin:6px 0"><span class="badge ${g.image_hidden ? 'bad' : 'warn'}">${t(g.image_hidden ? 'photo_hidden_lbl' : 'photo_visible_lbl')}</span> <span class="badge grey">${t('report_weight', { w: g.weight, h: g.hide_at })}</span>${g.admin_removed ? ` <span class="badge grey">${t('removed_listing')}</span>` : ''}</div>
          ${g.reports.map(x => `<div style="font-size:13px;margin-top:4px">• <b>${esc(x.reason_label)}</b>${x.note ? ` - “${esc(x.note)}”` : ''} <span class="muted">${esc(x.reporter || '')}${x.verified_purchase ? ' · ' + t('verified_buyer') : ''} · ${AL.timeAgo(x.created_at)}</span></div>`).join('')}
        </div></div>
      <div class="row" style="flex-wrap:wrap;margin-top:10px"><button class="pillbtn active" data-ok="${g.product_id}">${icon('check', 'sm')} ${t('dismiss_reports')}</button><button class="pillbtn red" data-hide="${g.product_id}">${t('keep_hidden')}</button></div></div>`).join('')
      : `<div class="card empty">${t('no_photo_reports')}</div>`;
    $view.querySelectorAll('[data-ok]').forEach(b => b.onclick = async () => {
      b.disabled = true;
      try { await api(`/admin/image-reports/${b.dataset.ok}/dismiss`, { method: 'POST', body: '{}' }); toast(t('dismissed_ok'), 'good'); reload(); }
      catch (e) { toast(e.message, 'bad'); b.disabled = false; } });
    $view.querySelectorAll('[data-hide]').forEach(b => b.onclick = () => { const g = list.find(x => x.product_id === b.dataset.hide);
      reasonModal(`${t('keep_hidden')} · ${g.product_name}`, t('hide_explain', { f: esc(g.farmer_name || '') }), t('keep_hidden'), async reason => {
        await api(`/admin/image-reports/${g.product_id}/uphold`, { method: 'POST', body: JSON.stringify({ reason }) }); toast(t('upheld_ok'), 'good'); reload(); },
        [t('hp_wrong'), t('hp_stock'), t('hp_quality')]); });
  };
  draw();
};

// ================================================================ BUYERS
R.buyers = async (r, tok) => {
  const list = await api('/admin/buyers'); if (AL.stale(tok)) return;
  $view.innerHTML = list.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>${t('name')}</th><th>${t('email')}</th><th>${t('phone')}</th><th>${t('zone')}</th><th>${t('orders_lbl')}</th><th>${t('joined')}</th><th>${t('status')}</th><th>${t('action')}</th></tr></thead><tbody>${list.map(b => `<tr><td><b>${esc(b.name)}</b></td><td>${esc(b.email)}</td><td>${esc(b.phone || '—')}</td><td>${esc(b.zone || '—')}</td><td>${b.order_count}</td><td>${dateFmt(b.joined)}</td>
    <td><span class="status ${b.status === 'flagged' ? 'cancelled' : b.status === 'verified' ? '' : 'pending'}">${t('vs_' + (b.status || 'verified'))}</span>${b.flag_reason ? `<div class="muted" style="font-size:11.5px;max-width:200px">${esc(b.flag_reason)}</div>` : ''}</td>
    <td>${b.status === 'flagged' ? `<button class="pillbtn active" data-unflag="${b.id}">${t('unflag')}</button>` : b.status === 'verified' ? `<button class="pillbtn red" data-flag="${b.id}">${t('flag')}</button>` : ''}</td></tr>`).join('')}</tbody></table></div>` : `<div class="card empty">${t('no_data')}</div>`;
  $view.querySelectorAll('[data-flag]').forEach(x => x.onclick = () => flagUser(list.find(b => b.id === x.dataset.flag), render));
  $view.querySelectorAll('[data-unflag]').forEach(x => x.onclick = () => unflagUser(list.find(b => b.id === x.dataset.unflag), render));
};

// ================================================================ FEEDBACK
R.feedback = async (r, tok) => {
  const f = await api('/admin/feedback'); if (AL.stale(tok)) return;
  const stars = v => v == null ? '—' : `${v}★`;
  const tile = (k, s) => kpiBox(`${t(k)} (${s.count})`, stars(s.avg), 1);
  const total = Object.values(f.app_distribution).reduce((a, b) => a + b, 0) || 1;
  $view.innerHTML = `<div class="kpis k4" style="gap:14px">${tile('fb_app', f.summary.app)}${tile('fb_product', f.summary.product)}${tile('fb_delivery', f.summary.delivery)}${tile('fb_farmer', f.summary.farmer)}</div>
    <div class="gridc" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin-top:16px">
      <div class="card" style="border:1.5px solid var(--brand)"><b style="color:var(--brand-dark)">${t('fb_app_dist')}</b>${[5, 4, 3, 2, 1].map(n => `<div class="hbar" style="grid-template-columns:40px 1fr 34px;color:var(--brand-dark)"><span>${n}★</span><div class="t"><i style="width:${(f.app_distribution[n] || 0) / total * 100}%"></i></div><b>${f.app_distribution[n] || 0}</b></div>`).join('')}</div>
      <div class="card" style="border:1.5px solid var(--brand)"><b style="color:var(--brand-dark)">${t('fb_products')}</b>${f.products.length ? f.products.slice(0, 10).map(p => `<div class="row between" style="padding:6px 0;border-bottom:1px solid var(--line)"><span>${esc(p.name)} <span class="muted">· ${esc(p.farmer || '')}</span></span><b>${p.avg}★ <span class="muted">(${p.count})</span></b></div>`).join('') : `<p class="muted">${t('no_data')}</p>`}<p class="muted" style="font-size:12px">${t('fb_products_note')}</p></div></div>
    <h2 class="h2">${t('fb_comments')}</h2>${f.recent_app_feedback.length ? f.recent_app_feedback.map(c => `<div class="card flat"><div class="row between"><b>${'★'.repeat(c.value)}${'☆'.repeat(5 - c.value)}</b><span class="muted">${esc(c.buyer || '')} · ${AL.fmtDate(c.created_at, true)}</span></div>${c.comment ? `<div style="margin-top:4px">${esc(c.comment)}</div>` : `<div class="muted">${t('no_comment')}</div>`}</div>`).join('') : `<div class="card empty">${t('fb_none')}</div>`}`;
};

// ================================================================ LISTINGS
R.listings = async (r, tok) => {
  let kind = 'all', zone = '';
  $view.innerHTML = `<div class="filters"><button class="pillbtn active" data-k="all">${t('all')}</button><button class="pillbtn" data-k="produce">${t('produce')}</button><button class="pillbtn" data-k="livestock">${t('livestock')}</button>
    <select id="lz"><option value="">${t('all_zones')}</option>${AL.ZONES.map(z => `<option>${z}</option>`).join('')}</select></div><div id="ll"><div class="skel" style="height:80px"></div></div>`;
  const all = await api('/admin/products'); if (AL.stale(tok)) return;
  const draw = () => {
    const list = all.filter(p => (kind === 'all' || (kind === 'livestock' ? p.category === 'Livestock' : p.category !== 'Livestock')) && (!zone || p.zone === zone));
    document.getElementById('ll').innerHTML = list.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>${t('product')}</th><th>${t('farmer')}</th><th>${t('zone')}</th><th>${t('price')}</th><th>${t('stock')}</th><th>${t('photo_check')}</th><th>${t('status')}</th><th>${t('action')}</th></tr></thead><tbody>${list.map(p => `<tr><td>${p.image_url ? `<img src="${AL.imageUrl(p.image_url + '?thumb=true')}" alt="" style="width:40px;height:40px;object-fit:cover;border-radius:8px;float:left;margin-right:8px">` : ''}<b>${esc(p.name)}</b><div class="muted">${t(p.top_category || p.category) === (p.top_category || p.category) ? esc(p.top_category || p.category) : esc(t(p.top_category))}</div></td><td>${esc(p.farmer_name || '')}</td><td>${esc(p.zone)}</td><td>${money(p.price)}</td><td>${p.quantity}</td><td>${p.image_check ? `<span class="badge ${p.image_check === 'match' ? '' : 'warn'}">${t('pc_' + p.image_check)}</span>` : '<span class="muted">—</span>'}</td>
      <td><span class="status ${p.active ? '' : 'cancelled'}">${p.active ? t('active') : p.admin_removed ? t('inactive') : t('unlisted')}</span>${p.removal_reason ? `<div class="muted" style="font-size:11.5px;max-width:200px">${esc(p.removal_reason)}</div>` : ''}</td><td>${p.active ? `<button class="pillbtn red" data-rm="${p.id}">${t('remove')}</button>` : ''}</td></tr>`).join('')}</tbody></table></div>` : `<div class="card empty">${t('no_listings')}</div>`;
    $view.querySelectorAll('[data-rm]').forEach(b => b.onclick = () => { const p = all.find(x => x.id === b.dataset.rm);
      reasonModal(`${t('remove')} · ${p.name}`, t('remove_explain', { f: esc(p.farmer_name || '') }), t('remove'), async reason => {
        await api(`/admin/products/${p.id}/remove`, { method: 'POST', body: JSON.stringify({ reason }) });
        Object.assign(p, { active: false, admin_removed: true, removal_reason: reason }); toast(t('removed_ok'), 'good'); draw(); },
        [t('rm_photo'), t('rm_name'), t('rm_price'), t('rm_quality')]); });
  };
  $view.querySelectorAll('[data-k]').forEach(b => b.onclick = () => { kind = b.dataset.k; $view.querySelectorAll('[data-k]').forEach(x => x.classList.toggle('active', x === b)); draw(); });
  document.getElementById('lz').onchange = e => { zone = e.target.value; draw(); }; draw();
};

// ================================================================ ORDERS
R.orders = async (r, tok) => {
  let st = '';
  const chips = [['', 'all'], ['pending', 'pending'], ['accepted', 'accepted'], ['transit', 'transit'], ['delivered', 'delivered'], ['return_requested', 'return_requested'], ['cancelled', 'cancelled'], ['returned', 'returned']];
  $view.innerHTML = `<div class="filters">${chips.map(([v, l]) => `<button class="pillbtn ${v === '' ? 'active' : ''}" data-s="${v}">${t(l)}</button>`).join('')}<select id="oz"><option value="">${t('all_zones')}</option>${AL.ZONES.map(z => `<option>${z}</option>`).join('')}</select>
    <label class="muted">${t('from')}</label><input type="date" id="d1"><label class="muted">${t('to')}</label><input type="date" id="d2"></div><div id="ol"></div><div class="kpis k4" id="sm" style="margin-top:16px"></div>`;
  const load = async () => {
    const qs = new URLSearchParams(); if (st) qs.set('status', st); if (document.getElementById('oz').value) qs.set('zone', document.getElementById('oz').value);
    if (document.getElementById('d1').value) qs.set('date_from', document.getElementById('d1').value); if (document.getElementById('d2').value) qs.set('date_to', document.getElementById('d2').value);
    const list = await api('/admin/orders?' + qs);
    if (AL.stale(tok)) return;
    document.getElementById('ol').innerHTML = list.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>${t('order_id')}</th><th>${t('product')}</th><th>${t('buyer')}</th><th>${t('farmer')}</th><th>${t('transport')}</th><th>${t('zone')}</th><th>${t('price')}</th><th>${t('status')}</th><th>${t('placed')}</th></tr></thead><tbody>${list.map(o => `<tr><td class="mono">${esc(o.id.slice(0, 8))}</td><td>${esc(o.product_name || '')}</td><td>${esc(o.buyer_name || '')}</td><td>${esc(o.farmer_name || '')}</td><td>${esc(o.transport_name || '—')}</td><td>${esc(o.zone)}</td><td>${money(o.price)}</td><td><span class="status ${o.status}">${t(o.status === 'accepted' ? 'accepted' : o.status)}</span></td><td>${dateFmt(o.created_at)}</td></tr>`).join('')}</tbody></table></div>` : `<div class="card empty">${t('no_orders')}</div>`;
  };
  $view.querySelectorAll('[data-s]').forEach(b => b.onclick = () => { st = b.dataset.s; $view.querySelectorAll('[data-s]').forEach(x => x.classList.toggle('active', x === b)); load(); });
  ['oz', 'd1', 'd2'].forEach(id => document.getElementById(id).onchange = load);
  const sm = await api('/admin/orders/summary'); if (AL.stale(tok)) return;
  document.getElementById('sm').innerHTML = `<div class="kpi"><small>${t('orders_today')}</small><b>${sm.orders_today}</b></div><div class="kpi"><small>${t('delivered_week')}</small><b>${sm.delivered_this_week}</b></div><div class="kpi"><small>${t('cancelled_week')}</small><b>${sm.cancelled_this_week}</b></div><div class="kpi"><small>${t('avg_fulfil')}</small><b>${sm.avg_fulfilment_hours == null ? '—' : sm.avg_fulfilment_hours + t('hours')}</b></div>`;
  load();
};

// ================================================================ ZONE DEMAND
R.demand = async (r, tok) => {
  const z = await api('/admin/zone-breakdown'); if (AL.stale(tok)) return; const max = Math.max(1, ...z.map(x => Math.max(x.listings, x.orders)));
  $view.innerHTML = `<p class="muted" style="font-weight:600;color:var(--brand-dark)">${t('demand_sub')}</p><div class="legend" style="justify-content:flex-end"><span><i></i>${t('listings_lbl')}</span><span><i class="o"></i>${t('orders_lbl')}</span></div>
    <div class="card" style="border:1.5px solid var(--brand);margin-top:8px">${z.map(x => `<div class="dbar-row"><span>${esc(x.zone)}</span><div><div class="bar" style="width:${x.listings / max * 100}%"></div><div class="bar o" style="width:${x.orders / max * 100}%"></div></div><span class="num">${x.listings}</span><span class="num">${x.orders}</span></div>`).join('')}</div>
    <div class="row" style="align-items:flex-start;margin-top:16px;flex-wrap:wrap"><select id="tz" class="input" style="width:160px;border-width:1.5px"><option value="">${t('all_zones')}</option>${AL.ZONES.map(zz => `<option>${zz}</option>`).join('')}</select><div class="card grow" style="border:1.5px solid var(--brand);min-width:280px"><b style="color:var(--brand-dark);font-size:13px">${t('trend_title')}</b><div id="tr"></div></div></div>`;
  const draw = async () => {
    const d = await api('/admin/demand-trend?days=30' + (document.getElementById('tz').value ? '&zone=' + encodeURIComponent(document.getElementById('tz').value) : ''));
    const W = 640, H = 200, m = 26, mx = Math.max(1, ...d.map(x => x.orders)); const X = i => m + i / (d.length - 1) * (W - 2 * m), Y = v => H - m - v / mx * (H - 2 * m);
    document.getElementById('tr').innerHTML = `<svg class="trend" viewBox="0 0 ${W} ${H}" role="img" aria-label="${t('trend_title')}"><line x1="${m}" y1="${H - m}" x2="${W - m}" y2="${H - m}" stroke="#189648"/><line x1="${m}" y1="${m / 2}" x2="${m}" y2="${H - m}" stroke="#189648"/>
      <polyline fill="none" stroke="#189648" stroke-width="2.5" points="${d.map((x, i) => X(i) + ',' + Y(x.orders)).join(' ')}"/>${d.map((x, i) => x.orders ? `<circle cx="${X(i)}" cy="${Y(x.orders)}" r="3.5" fill="#189648"><title>${x.date}: ${x.orders}</title></circle>` : '').join('')}
      <text x="${m - 6}" y="${m / 2 + 4}" text-anchor="end" font-size="11" fill="#5F6B62">${mx}</text><text x="${m - 6}" y="${H - m + 4}" text-anchor="end" font-size="11" fill="#5F6B62">0</text>
      <text x="${m}" y="${H - 6}" font-size="11" fill="#5F6B62">${d[0].date.slice(5)}</text><text x="${W - m}" y="${H - 6}" text-anchor="end" font-size="11" fill="#5F6B62">${d[d.length - 1].date.slice(5)}</text></svg>`;
  };
  document.getElementById('tz').onchange = draw; draw();
};

// ================================================================ ZONE SETTINGS
R.zones = async (r, tok) => {
  const zs = await api('/admin/zones'); if (AL.stale(tok)) return;
  $view.innerHTML = `<div class="card" style="border:1.5px solid var(--brand);max-width:560px"><b style="color:var(--brand-dark)">${t('zone_settings')}</b><p class="muted" style="font-size:13px">${t('zones_explain')}</p><div style="margin-top:8px">${zs.map(z => `<div class="zone-row"><b style="color:var(--brand-dark)">${esc(z.zone)}</b><span class="row"><span class="st">${t('active_in_market')}</span><label class="switch"><input type="checkbox" data-z="${esc(z.zone)}" ${z.active ? 'checked' : ''}><span></span></label></span></div>`).join('')}</div></div>`;
  $view.querySelectorAll('[data-z]').forEach(cb => cb.onchange = async () => { try { await api('/admin/zones/' + encodeURIComponent(cb.dataset.z), { method: 'PUT', body: JSON.stringify({ active: cb.checked }) }); toast(`${cb.dataset.z} ${cb.checked ? t('zone_on') : t('zone_off')}`, 'good'); } catch (e) { toast(e.message, 'bad'); cb.checked = !cb.checked; } });
};
R.model = R.zones;   // old bookmark
R.help = async () => { $view.innerHTML = `<div class="stack" style="max-width:520px"><a class="tile" href="../faq.html" target="_blank" rel="noopener"><span>FAQ</span>${icon('chev')}</a><a class="tile" href="../contact.html" target="_blank" rel="noopener"><span>${t('contact_us')}</span>${icon('chev')}</a></div>`; };

// ================================================================ BOOT
function start() { document.getElementById('auth').hidden = true; document.getElementById('app').hidden = false; buildShell(); AL.startRealtimeNotifications(); if (!location.hash) location.hash = '#/overview'; else render(); }
function showAuth() { document.getElementById('app').hidden = true; const a = document.getElementById('auth'); a.hidden = false; AL.mountAuth(a, { role: 'admin', allowRegister: false, onAuth: () => { a.hidden = true; location.hash = '#/overview'; start(); } }); }
function boot() {
  AL.setLang(AL.lang, true);
  if (AL.session.token) api('/auth/me').then(u => { if (u.role !== 'admin') throw new Error('role'); AL.updateUser(u); start(); }).catch(() => { AL.clearSession(); showAuth(); });
  else showAuth();
}
if ('serviceWorker' in navigator && location.protocol.startsWith('http')) navigator.serviceWorker.register('sw.js').catch(() => {});
boot();
