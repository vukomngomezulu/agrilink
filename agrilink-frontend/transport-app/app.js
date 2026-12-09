/* AgriLink — Driver / Logistics app (sidebar layout from the design) */
'use strict';
AL.initSession('transport');
const { t, esc, icon, api, money, toast } = AL;

AL.addDict('en', {
  dashboard: 'Dashboard', route_map: 'Route Map', delivery_queue: 'Delivery Queue', active_delivery: 'Active Delivery', delivery_history: 'Delivery History', zones: 'Zones', earnings: 'Earnings',
  driver_profile: 'Driver Profile', todays_deliveries: "Today's deliveries", earnings_today: 'Earnings today', total_trips: 'Total trips', pending_pickups: 'Pending pickups', deliveries_by_zone: 'Deliveries by zone',
  queue_empty: 'No approved orders are waiting right now.', accept: 'Accept delivery', pickup_farm: 'Pickup farm', dropoff_buyer: 'Drop-off buyer', produce: 'Produce', distance: 'Distance', payout: 'Payout', all_zones: 'All Zones', zone_lbl: 'Zone',
  available: 'Available', offline_note: "You're set to unavailable — switch on to accept deliveries.", search_loc: 'Search Locations', all_deliveries: 'All Deliveries', in_queue: 'In queue', my_active: 'My active', next_stop: 'Next stop', buyer: 'Buyer',
  start_next: 'Start Next Delivery', no_route: 'Nothing to route — no approved orders or active deliveries.', pickup_point: 'Pickup Point', dropoff: 'Drop-off', mark_delivered: 'Mark delivered', no_active: 'You have no active deliveries.', delivered_ok: 'Delivered — payout added',
  accepted_ok: 'Delivery accepted', total_week: 'Total earnings this week', completed_deliveries: 'Completed deliveries', recent_payouts: 'Recent completed payouts', no_payouts: 'No completed deliveries yet.', no_history: 'No deliveries in your history yet.',
  total_deliveries: 'Total deliveries', rating: 'Rating', years_active: 'Years active', transport_provider: 'Transport Provider', open_deliveries: 'open', in_zone: 'Your zone', spoilage_saved: 'Urgency ordering could save about {n}% spoilage vs nearest-first.',
  edit_details: 'Edit details', change_password: 'Change password', current_password: 'Current password', saved: 'Saved', help_title: 'Help & support', help_faq: 'Answers to common questions', help_contact: 'Talk to the AgriLink team',
  weather_today: 'Today', weather_tomorrow: 'Tomorrow', fresh_urgent: 'Urgent', no_rating: 'No ratings yet', route_hint: 'Stops are ordered so the most spoilage-prone loads go first.',
});
AL.addDict('zu', {
  dashboard: 'Ideshibhodi', route_map: 'Imephu yomzila', delivery_queue: 'Umugqa wokulethwa', active_delivery: 'Ukulethwa okuqhubekayo', delivery_history: 'Umlando wokulethwa', zones: 'Izifunda', earnings: 'Imali engenile',
  driver_profile: 'Iphrofayela yomshayeli', todays_deliveries: 'Ukulethwa kwanamuhla', earnings_today: 'Imali yanamuhla', total_trips: 'Uhambo lwesamba', pending_pickups: 'Okulindele ukuthathwa', deliveries_by_zone: 'Ukulethwa ngesifunda',
  queue_empty: 'Awekho ama-oda amukelwe alindile njengamanje.', accept: 'Yamukela ukulethwa', all_zones: 'Zonke izifunda', available: 'Ukhona', start_next: 'Qala ukulethwa okulandelayo', mark_delivered: 'Maka njengokulethiwe',
  total_week: 'Isamba semali yalesi sonto', completed_deliveries: 'Ukulethwa okuphelile', recent_payouts: 'Inkokhelo zakamuva', total_deliveries: 'Ukulethwa konke', rating: 'Isilinganiso', years_active: 'Iminyaka esebenzayo',
  edit_details: 'Hlela imininingwane', change_password: 'Shintsha iphasiwedi', help_title: 'Usizo nokweseka', next_stop: 'Isiteshi esilandelayo', distance: 'Ibanga',
});

const $view = document.getElementById('view');
let available = localStorage.getItem('agrilink_driver_available') !== '0';

// ---------------------------------------------------------------- shell
const NAV = [['dashboard', 'grid', 'dashboard'], ['route', 'pin', 'route_map'], ['queue', 'list', 'delivery_queue'], ['active', 'truck', 'active_delivery'], ['history', 'clock', 'delivery_history'], ['zones', 'zones', 'zones'], ['earnings', 'wallet', 'earnings']];
function buildShell() {
  document.getElementById('sideToggle').innerHTML = icon('menu', 'lg'); document.getElementById('sideToggle').onclick = () => AL.sideNav(true);
  document.getElementById('sideMask').onclick = () => AL.sideNav(false);
  document.getElementById('langHost').innerHTML = AL.langSeg();
  const me = document.getElementById('meBtn'); me.innerHTML = icon('user', 'lg'); me.onclick = () => nav('profile');
  paintNav();
  AL.mountWeather('transport');   // live weather for where this person is
}
function paintNav() {
  const cur = location.hash.replace(/^#\//, '').split(/[/?]/)[0] || 'dashboard';
  document.getElementById('sideNav').innerHTML = NAV.map(([r, ic, l]) => `<button class="sn ${cur === r ? 'active' : ''}" data-go="${r}" ${cur === r ? 'aria-current="page"' : ''}><span class="ico">${icon(ic, 'sm')}</span><span>${t(l)}</span></button>`).join('');
  document.getElementById('sideFoot').innerHTML = `<button class="sn" data-go="help"><span class="ico">${icon('headset', 'sm')}</span><span>${t('help_support')}</span></button><button class="sn" id="lo"><span class="ico">${icon('logout', 'sm')}</span><span>${t('logout')}</span></button>`;
  document.querySelectorAll('#side [data-go]').forEach(b => b.onclick = () => nav(b.dataset.go));
  document.getElementById('lo').onclick = () => { AL.clearSession(); location.hash = ''; location.reload(); };
}
function nav(r) { AL.sideNav(false); if (location.hash === '#/' + r) render(); else location.hash = '#/' + r; }
window.nav = nav;
const R = {};
const routeName = () => location.hash.replace(/^#\//, '').split(/[/?]/)[0] || 'dashboard';
const TITLES = { dashboard: 'driver_dashboard', route: 'route_map', queue: 'delivery_queue', active: 'active_delivery', history: 'delivery_history', zones: 'zones', earnings: 'earnings', profile: 'driver_profile', help: 'help_title' };
AL.addDict('en', { driver_dashboard: 'Driver Dashboard', verification: 'Account status', verif_status_verified: 'Verified', verif_status_pending: 'Under review', verif_status_rejected: 'Flagged', verif_status_flagged: 'Flagged by an administrator', verif_status_unverified: 'Email not confirmed' }); AL.addDict('zu', { driver_dashboard: 'Ideshibhodi yomshayeli' });
async function render() {
  const tok = AL.beginRoute();
  AL.prepareRoute($view, location.hash);
  const endNavigation = AL.markNavigation(tok);
  const name = location.hash.replace(/^#\//, '').split(/[/?]/)[0] || 'dashboard'; paintNav();
  document.getElementById('ttl').textContent = t(TITLES[name] || 'dashboard'); 
  const gated = ['dashboard', 'route', 'queue', 'zones'].includes(name) || !R[name];
  if (gated && AL.session.user && AL.session.user.verified !== 'verified') {
    $view.innerHTML = '<div id="vb" style="max-width:640px"></div>';
    AL.verificationBanner(document.getElementById('vb'), async () => { AL.updateUser(await api('/auth/me')); render(); });
    endNavigation();
    return;
  }
  try { await (R[name] || R.dashboard)(null, tok); } catch (e) { if (!AL.stale(tok)) $view.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
  if (!AL.stale(tok)) AL.applyI18n($view);
  endNavigation();
}
window.addEventListener('hashchange', render);
AL.onLang(() => { buildShell(); render(); });
AL.onSessionExpired = () => location.reload();
const zoneTag = z => `<b>${esc(z || '—')}</b>`;
const routeTxt = d => `${esc(d.pickup_zone || d.zone)} → ${esc(d.dropoff_zone || '')}`;

// ================================================================ DASHBOARD
R.dashboard = async (r, tok) => {
  $view.innerHTML = '<div class="skel" style="height:200px"></div>';
  const [s, q] = await Promise.all([api('/deliveries/summary'), api('/deliveries/pending')]);
  if (AL.stale(tok)) return;
  const max = Math.max(1, ...s.by_zone.map(z => z.count));
  $view.innerHTML = `<div class="row between" style="flex-wrap:wrap"><div class="grow"><div class="stat-grid" style="max-width:520px"><div><small>${t('todays_deliveries')}</small><b>${s.today_deliveries}</b></div><div><small>${t('earnings_today')}</small><b>${AL.money0(s.earnings_today)}</b></div>
      <div><small>${t('total_trips')}</small><b>${s.total_trips}</b></div><div><small>${t('pending_pickups')}</small><b>${s.pending_pickups}</b></div></div></div><div class="wx" id="wx"></div></div>
    <h2 class="h2" style="color:var(--forest);text-transform:uppercase;font-size:15px">${t('delivery_queue')} <span class="badge">${q.length}</span></h2><div id="dq">${q.length ? q.slice(0, 4).map(dcard).join('') : `<div class="card empty">${t('queue_empty')}</div>`}</div>
    ${q.length > 4 ? `<button class="link" onclick="nav('queue')">${t('all')} →</button>` : ''}
    <h2 class="h2" style="color:var(--forest);text-transform:uppercase;font-size:15px;margin-top:26px">${t('deliveries_by_zone')}</h2><div class="card">${s.by_zone.map(z => `<div class="hbar"><span>${esc(z.zone)}</span><div class="t"><i style="width:${z.count / max * 100}%"></i></div><b>${z.count}</b></div>`).join('')}</div>`;
  wireAccept($view);
  AL.liveWeather().then(w => { if (AL.stale(tok)) return; const el = document.getElementById('wx'); if (!w || !el) return; const [d0, d1] = w.days; el.style.cursor = 'pointer'; el.onclick = () => AL.weatherModal('transport');
    el.innerHTML = `<div>${icon(w.now.icon)}<br>${t('wx_now').toUpperCase()}<br>${w.now.temp}°C</div><div>${icon(d0.icon)}<br>${t('weather_today').toUpperCase()}<br>${d0.max}°C</div><div>${icon(d1.icon)}<br>${t('weather_tomorrow').toUpperCase()}<br>${d1.max}°C</div>`; }).catch(() => {});
};
AL.addDict('en', { claim_within: 'Claim within {n} min or it is cancelled and refunded', claim_reminded: 'Reminder: still waiting for a driver - {n} min left', claim_now: 'Claim now - about to be cancelled' });
// isiZulu below has not yet been reviewed by a fluent speaker
AL.addDict('zu', { claim_within: 'Yamukele phakathi kwemizuzu engu-{n} noma likhanselwe futhi imali ibuyiselwe', claim_reminded: 'Isikhumbuzo: kusalindwe umshayeli - kusele imizuzu engu-{n}', claim_now: 'Yamukele manje - lizokhanselwa' });
// How long is left to claim an approved order before the system cancels and
// refunds it - a live countdown (v0.9.3: 15 minutes, reminders at 10 and 5 left).
function claimNote(d) {
  if (d.claim_seconds_left == null) return '';
  return AL.countdownHtml({ seconds_left: d.claim_seconds_left, total_seconds: d.claim_total_seconds, waiting_on: 'driver', _at: d._at }, 'driver');
}
function dcard(d, opts) {
  opts = opts || {};
  return `<div class="dcard"><div><small>${t('pickup_farm')}</small><b>${esc(d.pickup_farm || '')}</b><div class="muted">${esc(d.pickup_zone)} → ${esc(d.dropoff_zone)}</div></div>
    <div><small>${t('dropoff_buyer')}</small><b>${esc(d.buyer_name || '')}</b></div><div><small>${t('produce')}</small><b>${esc(d.product_name || '')}</b> <span class="muted">×${d.quantity}</span></div>
    <div style="text-align:right"><small>${t('distance')}</small><b>${d.distance_km} km</b><div class="muted">${money(d.payout_estimate)}</div>${opts.deliver ? `<button class="btn sm" data-deliver="${d.id}" style="margin-top:6px">${icon('check', 'sm')} ${t('mark_delivered')}</button> <button class="btn sm ghost" data-msg="${d.id}" style="margin-top:6px">${icon('headset', 'sm')} ${t('message')}</button>` : `<button class="btn sm" data-accept="${d.id}" style="margin-top:6px" ${available ? '' : 'disabled'}>${t('accept')}</button>`}</div>${opts.deliver ? '' : claimNote(d)}</div>`;
}
// Delivery requires the buyer's 4-digit hand-off code.
function deliverWithCode(orderId) {
  return new Promise(resolve => {
    AL.modal({ title: t('mark_delivered'),
      html: `<p class="muted">${t('enter_handoff')}</p><div class="field"><input id="hc" inputmode="numeric" maxlength="4" placeholder="1234" style="text-align:center;letter-spacing:6px;font-size:22px"></div><div class="err" id="hce"></div>`,
      actions: [{ label: t('cancel'), onClick: () => resolve(false) },
        { label: t('mark_delivered'), cls: 'primary', onClick: async () => {
            const code = (document.getElementById('hc').value || '').trim();
            try { const r = await api(`/deliveries/${orderId}/deliver`, { method: 'POST', body: JSON.stringify({ code }) });
              toast(`${t('delivered_ok')} (${money(r.amount)})`, 'good'); AL.stopDriverLocation(); resolve(true); }
            catch (e) { document.getElementById('hce').textContent = e.message; return false; } } }] });
  });
}
function wireAccept(root) {
  root.querySelectorAll('[data-accept]').forEach(b => b.onclick = async () => { try { await api(`/deliveries/${b.dataset.accept}/accept`, { method: 'POST' }); toast(t('accepted_ok'), 'good'); nav('active'); } catch (e) { toast(e.message, 'bad'); render(); } });
  root.querySelectorAll('[data-deliver]').forEach(b => b.onclick = async () => { const ok = await deliverWithCode(b.dataset.deliver); if (ok) render(); });
  root.querySelectorAll('[data-msg]').forEach(b => b.onclick = () => AL.openChat(b.dataset.msg));
}

// ================================================================ ROUTE MAP
R.route = async (r, tok) => {
  $view.innerHTML = `<div class="filters"><input id="rs" placeholder="${t('search_loc')}" style="min-width:150px"><select id="rf"><option value="all">${t('all_deliveries')}</option><option value="queue">${t('in_queue')}</option><option value="mine">${t('my_active')}</option></select></div>
    <div class="map-box" id="rm" style="height:320px"></div><div id="ns"></div>`;
  const [rt, mine] = await Promise.all([api('/deliveries/route'), api('/deliveries/mine')]);
  if (AL.stale(tok)) return;
  const stops = { queue: rt.route, mine };
  const draw = () => {
    const f = document.getElementById('rf').value, q = document.getElementById('rs').value.trim().toLowerCase();
    let list = f === 'queue' ? stops.queue : f === 'mine' ? stops.mine : [...stops.mine, ...stops.queue];
    if (q) list = list.filter(d => [d.pickup_zone, d.dropoff_zone, d.pickup_farm, d.buyer_name, d.product_name].some(x => (x || '').toLowerCase().includes(q)));
    const next = list[0];
    AL.zoneMap(document.getElementById('rm'), next ? { highlight: [next.pickup_zone, next.dropoff_zone], route: [next.pickup_zone, next.dropoff_zone] } : {});
    document.getElementById('ns').innerHTML = next ? `<div class="next-stop"><small>${t('next_stop')}</small><small>${t('buyer')}</small><small>${t('produce')}</small><small>${t('distance')}</small>
      <b>${esc(next.pickup_farm || '')}<br><span class="muted" style="font-weight:600">${esc(next.pickup_zone)} → ${esc(next.dropoff_zone)}</span></b><b>${esc(next.buyer_name || '')}</b><b>${esc(next.product_name || '')}</b><b>${next.distance_km} km</b></div>
      <div class="center"><button class="btn" id="sn">${next.status === 'transit' ? t('mark_delivered') : t('start_next')}</button></div>
      ${list.length > 1 ? `<p class="muted center" style="margin-top:10px">${t('route_hint')}</p>` : ''}${rt.naive_loss > rt.urgency_loss && stops.queue.length > 1 ? `<p class="muted center">${t('spoilage_saved', { n: Math.round((rt.naive_loss - rt.urgency_loss) * 100) / 100 })}</p>` : ''}` : `<div class="card empty" style="margin-top:12px">${t('no_route')}</div>`;
    const sn = document.getElementById('sn');
    if (sn) sn.onclick = async () => {
      if (next.status === 'transit') { const ok = await deliverWithCode(next.id); if (ok) render(); return; }
      try { await api(`/deliveries/${next.id}/accept`, { method: 'POST' }); toast(t('accepted_ok'), 'good'); render(); } catch (e) { toast(e.message, 'bad'); }
    };
  };
  document.getElementById('rf').onchange = draw; document.getElementById('rs').oninput = AL.debounce(draw, 250); draw();
};

// ================================================================ QUEUE / ACTIVE / HISTORY
R.queue = async (r, tok) => {
  $view.innerHTML = `<div class="filters"><label class="muted">${t('zone_lbl')}</label><select id="qz"><option value="">${t('all_zones')}</option>${AL.ZONES.map(z => `<option>${z}</option>`).join('')}</select>
    <span style="margin-left:auto" class="row"><span class="muted">${t('available')}</span><label class="switch"><input type="checkbox" id="av" ${available ? 'checked' : ''}><span></span></label></span></div><div id="ql"><div class="skel" style="height:100px"></div></div>`;
  const load = async () => {
    const z = document.getElementById('qz').value; const list = await api('/deliveries/pending' + (z ? '?zone=' + encodeURIComponent(z) : '')); if (AL.stale(tok)) return;
    document.getElementById('ql').innerHTML = (available ? '' : `<div class="card" style="border-color:var(--warn);margin-bottom:10px">${t('offline_note')}</div>`) + (list.length ? list.map(d => dcard(d)).join('') : `<div class="card empty">${t('queue_empty')}</div>`);
    wireAccept($view);
  };
  document.getElementById('qz').onchange = load;
  // keep the queue fresh while it's open: new jobs appear, expired ones drop off
  const poll = setInterval(() => { if (AL.stale(tok) || routeName() !== 'queue') return clearInterval(poll); if (!document.hidden) load(); }, 30000);
  document.getElementById('av').onchange = e => { available = e.target.checked; localStorage.setItem('agrilink_driver_available', available ? '1' : '0'); load(); };
  load();
};
window.addEventListener('agrilink:deadline', AL.debounce(() => { if (['queue', 'dashboard'].includes(routeName())) render(); }, 22000));
window.addEventListener('agrilink:rt', ev => { if (ev.detail?.type === 'notification' && ['queue', 'dashboard'].includes(routeName())) render(); });
R.active = async (r, tok) => {
  const list = await api('/deliveries/mine'); if (AL.stale(tok)) return;
  $view.innerHTML = list.length ? list.map(d => dcard(d, { deliver: true })).join('') : `<div class="card empty">${icon('truck', 'lg')}<p>${t('no_active')}</p></div>`;
  wireAccept($view);
  // Stream this driver's GPS for the active (in-transit) delivery so the buyer
  // can watch it move; stop when there's nothing active.
  const act = list.find(d => d.status === 'transit');
  if (act) AL.startDriverLocation(act.id); else AL.stopDriverLocation();
};
R.history = async (r, tok) => {
  const list = await api('/deliveries/history'); if (AL.stale(tok)) return;
  $view.innerHTML = list.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Date</th><th>${t('produce')}</th><th>Route</th><th>${t('distance')}</th><th>${t('payout')}</th></tr></thead><tbody>${list.map(d => `<tr><td>${AL.fmtDate(d.delivered_at)}</td><td>${esc(d.product_name || '')} ×${d.quantity}</td><td>${routeTxt(d)}</td><td>${d.distance_km} km</td><td><b>${money(d.payout_estimate)}</b></td></tr>`).join('')}</tbody></table></div>` : `<div class="card empty">${t('no_history')}</div>`;
};

// ================================================================ ZONES
R.zones = async (r, tok) => {
  const [s, q] = await Promise.all([api('/deliveries/summary'), api('/deliveries/pending')]);
  if (AL.stale(tok)) return;
  const open = {}; q.forEach(d => open[d.pickup_zone] = (open[d.pickup_zone] || 0) + 1); const mine = AL.session.user.zone;
  $view.innerHTML = `<div class="map-box" id="zm" style="height:280px;margin-bottom:14px"></div><div class="tiles">${s.by_zone.map(z => `<div class="card flat"><div class="row between"><b style="color:var(--forest)">${esc(z.zone)}</b>${z.zone === mine ? `<span class="badge">${t('in_zone')}</span>` : ''}</div><div class="muted">${z.count} ${t('deliveries_by_zone').toLowerCase()}</div><div><b>${open[z.zone] || 0}</b> <span class="muted">${t('open_deliveries')}</span></div></div>`).join('')}</div>`;
  AL.zoneMap(document.getElementById('zm'), { highlight: Object.keys(open), focus: mine });
};

// ================================================================ EARNINGS
R.earnings = async (r, tok) => {
  const e = await api('/deliveries/earnings'); if (AL.stale(tok)) return;
  $view.innerHTML = `<div class="card" style="display:grid;grid-template-columns:1fr 1fr;gap:14px;text-align:center"><div><small class="muted" style="font-weight:800;text-transform:uppercase;color:var(--forest)">${t('total_week')}</small><div style="font-size:30px;font-weight:800;color:var(--forest)">${money(e.week_total)}</div></div>
    <div><small class="muted" style="font-weight:800;color:var(--forest)">${t('completed_deliveries')}</small><div style="font-size:30px;font-weight:800;color:var(--forest)">${e.week_count}</div></div></div>
    <h2 class="h2" style="color:var(--forest);text-transform:uppercase;font-size:14px">${t('recent_payouts')}</h2>${e.entries.length ? `<div class="card" style="padding:4px 16px">${e.entries.slice(0, 20).map(x => `<div class="row between" style="padding:11px 0;border-bottom:1px solid var(--line)"><span style="font-weight:700;color:var(--forest)">${AL.fmtDate(x.created_at)}</span><span>${esc(x.pickup_zone || '')} → ${esc(x.dropoff_zone || '')}</span><b style="color:var(--forest)">${money(x.amount)}</b></div>`).join('')}</div>` : `<div class="card empty">${t('no_payouts')}</div>`}
    <p class="muted" style="margin-top:10px">Total to date: <b>${money(e.total)}</b></p>`;
};

// ================================================================ PROFILE
R.profile = async (r, tok) => {
  const [u, p] = await Promise.all([api('/auth/me'), api('/deliveries/profile')]); if (AL.stale(tok)) return; AL.updateUser(u);
  $view.innerHTML = `<div class="row" style="flex-wrap:wrap;gap:14px;align-items:flex-start"><div class="grow" style="min-width:260px"><div class="row" style="flex-wrap:wrap"><h2 style="font-size:26px;font-weight:800;color:var(--forest)">${esc(p.name)}</h2><span class="muted">— ${t('transport_provider')}</span></div>
    <div class="row" style="margin:12px 0;flex-wrap:wrap"><span class="status">${esc(p.vehicle_type || '—')}</span><span class="status">${esc(p.zone || '—')}</span>${p.vehicle_reg ? `<span class="status">${esc(p.vehicle_reg)}</span>` : ''}</div>
    <div class="kpis k3"><div class="kpi"><small>${t('total_deliveries')}</small><b>${p.total_deliveries}</b></div><div class="kpi"><small>${t('rating')}</small><b>${p.rating ?? '—'}</b>${p.rating ? '<span class="muted"> /5</span>' : `<div class="muted" style="font-size:11px">${t('no_rating')}</div>`}</div><div class="kpi"><small>${t('years_active')}</small><b>${p.years_active}</b></div></div>
    <div class="row" style="margin-top:18px;flex-wrap:wrap"><button class="btn sm" id="ed">${t('edit_details')}</button><button class="btn sm ghost" id="pw">${t('change_password')}</button><button class="btn sm ghost" id="tfa">${u.email_2fa_enabled ? t('disable_2fa') : t('enable_2fa')}</button></div></div>
    <div class="avatar-lg">${icon('user', 'lg')}</div></div>
    <div class="card" style="margin-top:16px"><div class="muted">${t('email')}: <b>${esc(u.email)}</b> · ${t('phone')}: <b>${esc(u.phone || '—')}</b> · ${t('verification')}: <b>${t('verif_status_' + u.verified)}</b></div></div><div id="vb"></div>`;
  document.getElementById('tfa').onclick = () => AL.setup2FA(() => render());
  if (u.verified !== 'verified') AL.verificationBanner(document.getElementById('vb'), async () => { AL.updateUser(await api('/auth/me')); render(); });
  document.getElementById('ed').onclick = () => AL.modal({ title: t('edit_details'), html: `<div class="field"><label>${t('phone')}</label><input id="e1" value="${esc(u.phone || '')}"></div><div class="field"><label>${t('zone')}</label><select id="e2">${AL.ZONES.map(z => `<option ${u.zone === z ? 'selected' : ''}>${z}</option>`).join('')}</select></div>
    <div class="field"><label>${t('vehicle_type')}</label><select id="e3">${['Bakkie', 'Truck', 'Van', 'Motorbike'].map(v => `<option ${u.vehicle_type === v ? 'selected' : ''}>${v}</option>`).join('')}</select></div><div class="field"><label>${t('vehicle_reg')}</label><input id="e4" value="${esc(u.vehicle_reg || '')}"></div><div class="err" id="ee"></div>`,
    actions: [{ label: t('cancel') }, { label: t('save'), cls: '', onClick: async root => { const g = i => root.querySelector('#' + i).value.trim();
      const ph = AL.V.phone(g('e1')), vr = AL.V.vehicleReg(g('e4')); AL.flag(root.querySelector('#e1'), ph); AL.flag(root.querySelector('#e4'), vr); if (!ph.ok || !vr.ok) return false;
      try { AL.updateUser(await api('/auth/me', { method: 'PUT', body: JSON.stringify({ phone: ph.value, zone: g('e2'), vehicle_type: g('e3'), vehicle_reg: vr.value }) })); toast(t('saved'), 'good'); render(); }
      catch (e) { Object.entries(e.fields || {}).forEach(([f, m]) => AL.flag(root.querySelector({ phone: '#e1', vehicle_reg: '#e4' }[f] || '#ee'), m)); root.querySelector('#ee').textContent = e.message; return false; } } }] });
  document.getElementById('pw').onclick = () => AL.modal({ title: t('change_password'), html: `<div class="field"><label>${t('current_password')}</label><input id="p0" type="password"></div><div class="field"><label>${t('new_password').replace(':', '')}</label><input id="p1" type="password"></div><div class="field"><label>${t('confirm_password')}</label><input id="p2" type="password"></div><div class="err" id="ee"></div>`,
    actions: [{ label: t('cancel') }, { label: t('save'), cls: '', onClick: async root => { const g = i => root.querySelector('#' + i).value, e = root.querySelector('#ee'); const pr = AL.V.password(g('p1')); if (!pr.ok) { e.textContent = pr.msg; return false; } if (g('p1') !== g('p2')) { e.textContent = t('pw_mismatch'); return false; }
      try { await api('/auth/change-password', { method: 'POST', body: JSON.stringify({ current_password: g('p0'), new_password: g('p1') }) }); toast(t('saved'), 'good'); } catch (x) { e.textContent = x.message; return false; } } }] });
};
R.help = async () => {
  $view.innerHTML = `<div class="stack" style="max-width:520px"><a class="tile" href="../faq.html" target="_blank" rel="noopener"><span>${t('help_faq')}<small>FAQ</small></span>${icon('chev')}</a><a class="tile" href="../contact.html" target="_blank" rel="noopener"><span>${t('help_contact')}<small>${t('contact_us')}</small></span>${icon('chev')}</a></div>`;
};

// ================================================================ BOOT
function start() { document.getElementById('auth').hidden = true; document.getElementById('app').hidden = false; buildShell(); AL.startRealtimeNotifications(); if (!location.hash) location.hash = '#/dashboard'; else render(); }
function showAuth() { document.getElementById('app').hidden = true; const a = document.getElementById('auth'); a.hidden = false; AL.mountAuth(a, { role: 'transport', onAuth: () => { a.hidden = true; location.hash = '#/dashboard'; start(); } }); }
function boot() {
  AL.setLang(AL.lang, true);
  if (AL.session.token) api('/auth/me').then(u => { if (u.role !== 'transport') throw new Error('role'); AL.updateUser(u); start(); }).catch(() => { AL.clearSession(); showAuth(); });
  else showAuth();
}
if ('serviceWorker' in navigator && location.protocol.startsWith('http')) navigator.serviceWorker.register('sw.js').catch(() => {});
boot();
