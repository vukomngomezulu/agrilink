/* AgriLink shared runtime: API client, session, i18n, icons, toasts/modals,
   weather, and the login / register / forgot-password screens that are
   identical across all four apps in the design. */
(function () {
  const script = document.currentScript;
  const ASSETS = script ? script.src.replace(/agrilink\.js.*$/, '') : '../branding/';

  // ---- API base: same host the page was served from, port 8000 (so opening the
  // app from a phone on the LAN just works). Override: window.AGRILINK_API or
  // localStorage.agrilink_api.
  const host = location.hostname || 'localhost';
  // Public HTTPS or local tunnel gateway (:8080): API is at /api on this origin.
  // Keeping the original :8000 behavior for local Docker development preserves
  // the existing localhost / LAN workflow. window.AGRILINK_API remains an override.
  const API_BASE = window.AGRILINK_API ||
    (location.protocol === 'https:' || location.port === '8080' ? '/api' :
      (localStorage.getItem('agrilink_api') ||
       (location.protocol.startsWith('http') ? `${location.protocol}//${host}:8000` : 'http://localhost:8000')));

  const ZONES = ['Ulundi', 'Empangeni', 'Richards Bay', 'Eshowe', 'Nongoma', 'Melmoth'];
  const ZONE_COORDS = {
    'Ulundi': { lat: -28.325, lng: 31.417 }, 'Empangeni': { lat: -28.755, lng: 31.893 },
    'Richards Bay': { lat: -28.783, lng: 32.038 }, 'Eshowe': { lat: -28.882, lng: 31.471 },
    'Nongoma': { lat: -27.883, lng: 31.650 }, 'Melmoth': { lat: -28.583, lng: 31.400 },
  };

  // ------------------------------------------------------------------ icons
  const P = {
    home: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h5v-6h4v6h5V10"/>',
    cart: '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.4a2 2 0 0 0 2 1.6h7.8a2 2 0 0 0 2-1.5L21 7H6"/>',
    bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.9 1.9 0 0 0 3.4 0"/>',
    pin: '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    menu: '<path d="M3 6h18M3 12h18M3 18h18" stroke-width="2.8"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/>',
    heart: '<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.6l-1-1a5.5 5.5 0 0 0-7.8 7.8l1 1L12 21l7.8-7.6 1-1a5.5 5.5 0 0 0 0-7.8z"/>',
    grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    box: '<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
    truck: '<path d="M2 6h11v10H2z"/><path d="M13 9h4l4 4v3h-8"/><circle cx="6.5" cy="17.5" r="1.8"/><circle cx="17.5" cy="17.5" r="1.8"/>',
    delivery: '<path d="M6 6h9v10H6z"/><path d="M15 9h3l3 3.5V16h-6"/><circle cx="9.5" cy="17.5" r="1.7"/><circle cx="17.5" cy="17.5" r="1.7"/><path d="M1 9h3M0 12h4M2 15h2"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 2.5-3 4.5M12 17.5v.01"/>',
    logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
    lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    card: '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20M6 15h4"/>',
    chev: '<path d="M9 6l6 6-6 6"/>', chevd: '<path d="M6 9l6 6 6-6"/>', chevl: '<path d="M15 6l-6 6 6 6"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    close: '<path d="M6 6l12 12M18 6L6 18"/>', plus: '<path d="M12 5v14M5 12h14"/>', minus: '<path d="M5 12h14"/>',
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    eyeoff: '<path d="M3 3l18 18M10.6 5.1A9.7 9.7 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3.2 4M6.6 6.6A16.6 16.6 0 0 0 2 12s3.6 7 10 7a9.8 9.8 0 0 0 4.2-.9"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
    arrow: '<path d="M4 12h16M14 6l6 6-6 6"/>',
    leaf: '<path d="M5 19c0-8 5-14 15-14 0 10-6 15-14 15"/><path d="M5 19c3-5 6-8 10-10"/>',
    list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    wallet: '<path d="M3 7a2 2 0 0 1 2-2h13v4"/><path d="M3 7v11a2 2 0 0 0 2 2h15V9H5a2 2 0 0 1-2-2z"/><circle cx="16.5" cy="14.5" r="1"/>',
    map: '<path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
    headset: '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/><path d="M19 20c0 1.5-2 2-5 2"/>',
    clipboard: '<rect x="6" y="4" width="12" height="17" rx="2"/><path d="M9 4h6v3H9zM9 11h6M9 15h4"/>',
    users: '<circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-3.6 3-6 7-6s7 2.4 7 6"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M22 20c0-3-2-5-4.5-5.7"/>',
    cloud: '<path d="M7 18a4 4 0 0 1-.5-7.97A6 6 0 0 1 18 9.5 4.3 4.3 0 0 1 17.5 18z"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M19.1 4.9L17 7M7 17l-2.1 2.1"/>',
    rain: '<path d="M7 15a4 4 0 0 1-.5-7.97A6 6 0 0 1 18 6.5 4.3 4.3 0 0 1 17.5 15z"/><path d="M8 19l-1 2M12 19l-1 2M16 19l-1 2"/>',
    farmer: '<path d="M3 9h18M7 9c0-3 2-5 5-5s5 2 5 5"/><circle cx="12" cy="13.5" r="3"/><path d="M5 21c0-3.5 3-5 7-5s7 1.5 7 5"/>',
    trash: '<path d="M3 6h18M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2m2 0v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6h12z"/>',
    check: '<path d="M20 6L9 17l-5-5"/>',
    tag: '<path d="M3 12V3h9l9 9-9 9z"/><circle cx="7.5" cy="7.5" r="1.3"/>',
    upload: '<path d="M12 16V4M6 10l6-6 6 6M4 20h16"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    filter: '<path d="M4 6h16M7 12h10M10 18h4"/>',
    refresh: '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16M3 12a9 9 0 0 1 15.5-6.2L21 8M21 3v5h-5M3 21v-5h5"/>',
    doc: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/>',
    shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    trend: '<path d="M3 17l6-6 4 4 8-8M15 7h6v6"/>',
    zones: '<path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z"/>',
    dollar: '<path d="M12 2v20M17 6.5A4 4 0 0 0 13 5h-2a3.5 3.5 0 0 0 0 7h2a3.5 3.5 0 0 1 0 7h-2a4 4 0 0 1-4-1.5"/>',
    seed: '<path d="M12 21v-8M12 13c-4 0-6-3-6-7 4 0 6 3 6 7zM12 13c0-3 2-6 6-6 0 4-2 6-6 6z"/>',
    cow: '<path d="M7 8c-1.3-1-2.6-.7-2.8.6-.2 1.2.8 2 2 1.9M17 8c1.3-1 2.6-.7 2.8.6.2 1.2-.8 2-2 1.9"/><path d="M7.5 7.5C9 6.6 10.4 6.3 12 6.3s3 .3 4.5 1.2c.5 2.2.4 5.2-1 8.2-.5 1.2-1.5 2.3-3.5 2.3s-3-1.1-3.5-2.3c-1.4-3-1.5-6-1-8.2z"/><path d="M10.2 13.2h.01M13.8 13.2h.01"/>',
    apple: '<path d="M12 8c-3.5 0-6 2.7-6 6.3 0 3 2 6.2 4.4 6.2.7 0 1-.3 1.6-.3s.9.3 1.6.3c2.4 0 4.4-3.4 4.4-6.4C18 10.5 15.5 8 12 8z"/><path d="M12 8c0-2 1-3.6 3-4"/>',
    carrot: '<path d="M12 4c1 1.4 1 2.6 0 4M9.5 6.5c1.2.6 1.8 1.4 2 2.5"/><path d="M12 8c3.2.3 5 3 4.6 6.4-.4 3.4-2.2 6.2-4.6 7.6-2.4-1.4-4.2-4.2-4.6-7.6C7 11 8.8 8.3 12 8z"/>',
    stats: '<path d="M4 20V4M4 20h16"/><path d="M8 16l4-5 3 3 5-7"/>',
    pkg: '<path d="M16.5 9.4L7.5 4.2"/><path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3.3 7L12 12l8.7-5M12 22V12"/>',
  };
  function icon(name, cls) {
    return `<svg class="svg-i ${cls || ''}" viewBox="0 0 24 24" aria-hidden="true">${P[name] || ''}</svg>`;
  }
  const LEAF_GLOBE = `<svg class="svg-i" viewBox="0 0 32 32" aria-hidden="true" style="stroke-width:2"><circle cx="16" cy="16" r="13"/><path d="M8 22c0-7 5-12 15-12-.4 9-5 13-13 13" fill="currentColor" fill-opacity=".18"/><path d="M8 24c3-5 7-9 12-12"/></svg>`;

  // ------------------------------------------------------------------- i18n
  const dict = { en: {}, zu: {} };
  const langHooks = [];
  let lang = localStorage.getItem('agrilink_lang') === 'zu' ? 'zu' : 'en';
  function addDict(l, obj) { Object.assign(dict[l], obj); }
  function t(key, vars) {
    let s = (dict[lang] && dict[lang][key]) || dict.en[key] || key;
    if (vars) for (const k in vars) s = s.replace(new RegExp('\\{' + k + '\\}', 'g'), vars[k]);
    return s;
  }
  function applyI18n(root) {
    (root || document).querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
    (root || document).querySelectorAll('[data-i18n-ph]').forEach(el => { el.placeholder = t(el.dataset.i18nPh); });
    (root || document).querySelectorAll('[data-i18n-title]').forEach(el => { el.title = t(el.dataset.i18nTitle); });
    document.documentElement.lang = lang === 'zu' ? 'zu' : 'en';
  }
  function setLang(l, silent) {
    lang = l === 'zu' ? 'zu' : 'en';
    localStorage.setItem('agrilink_lang', lang);
    applyI18n();
    document.querySelectorAll('select[data-langsel]').forEach(s => { s.value = lang; });
    document.querySelectorAll('.seg[data-langseg] button').forEach(b => b.classList.toggle('active', b.dataset.l === lang));
    if (!silent) {
      langHooks.forEach(fn => { try { fn(lang); } catch (e) { console.error(e); } });
      if (session.token) api('/auth/preferences', { method: 'PUT', body: JSON.stringify({ language: lang }) }).catch(() => {});
    }
  }
  function onLang(fn) { langHooks.push(fn); }
  // <select> in the design's "Language ˅ English / IsiZulu" style
  function langSelect(cls) {
    return `<label class="lang-pill ${cls || ''}" style="position:relative">${icon('globe', 'sm')}<select data-langsel aria-label="Language" style="border:none;background:none;font:inherit;font-weight:700;appearance:none;-webkit-appearance:none;padding-right:2px;cursor:pointer" onchange="AL.setLang(this.value)"><option value="en" ${lang === 'en' ? 'selected' : ''}>English</option><option value="zu" ${lang === 'zu' ? 'selected' : ''}>IsiZulu</option></select></label>`;
  }
  function langSeg() {
    return `<span class="seg" data-langseg><button data-l="en" class="${lang === 'en' ? 'active' : ''}" onclick="AL.setLang('en')">EN</button><button data-l="zu" class="${lang === 'zu' ? 'active' : ''}" onclick="AL.setLang('zu')">ZU</button></span>`;
  }

  addDict('en', {
    language: 'Language', english: 'English', zulu: 'IsiZulu', welcome_back: 'Welcome back!', email_address: 'Email Address', password: 'Password',
    forgot_password: 'Forgot password?', login: 'Login', or: 'or', no_account: "Don't have an account?", register_here: 'Register here',
    create_account: 'Create account', create_new_account: 'Create new account', first_name: 'First Name', last_name: 'Last Name', email: 'Email',
    phone: 'Phone number', username: 'Username', confirm_password: 'Confirm password', address_location: 'Address or location', zone: 'Your zone',
    step1: 'Step 1', step2: 'Step 2', enter_email: 'Enter your Email:', send_otp: 'Send OTP', resend: 'Resend', enter_otp: 'Enter OTP:', next: 'Next',
    new_password: 'New password:', reset: 'Reset', have_account: 'Already have an account?', login_here: 'Login here', back: 'Back',
    two_factor: 'Two-factor authentication', enter_2fa: 'Enter the 6-digit code from your authenticator app.', verify: 'Verify',
    messages: 'Messages', type_message: 'Type a message…', no_messages: 'No messages yet.',
    live_tracking: 'Live tracking', eta: 'ETA', arriving_now: 'Arriving now', awaiting_driver: 'Waiting for a driver…', destination: 'Destination', driver: 'Driver', no_geo: 'Location is not available on this device',
    twofa_on: 'Two-factor is on. Enter a current code to turn it off.', disable_2fa: 'Turn off', twofa_disabled: 'Two-factor turned off', enable_2fa: 'Enable two-factor', scan_qr: 'Scan this QR code with Google Authenticator (or any TOTP app), then enter a code to confirm.', or_key: 'Or enter this key', twofa_enabled: 'Two-factor enabled',
    push_unavailable: 'Push notifications are not available', push_on: 'Push notifications enabled', enable_push: 'Enable notifications', handoff_code: 'Hand-off code', handoff_hint: 'Read this code to your driver on delivery', enter_handoff: 'Enter the buyer’s 4-digit hand-off code', track: 'Track', message: 'Message',
    save: 'Save', cancel: 'Cancel', logout: 'Logout', sign_out: 'Sign out', help_support: 'Help & support', home: 'Home', cart: 'Cart', notification: 'Notification',
    notifications: 'Notifications', location: 'Location', menu: 'Menu', me: 'Me', settings: 'Settings', loading: 'Loading…', vehicle_type: 'Vehicle type', vehicle_reg: 'Vehicle registration',
    sandbox_otp: 'Sandbox mode: no email is sent, so your one-time code is', otp_sent_generic: 'If that email is registered, a code has been issued.',
    otp_verified: 'Code verified — choose a new password below.', password_updated: 'Password updated — you can log in now.',
    fill_all: 'Please fill in all required fields.', pw_short: 'Password must be at least 8 characters.', pw_mismatch: 'The two passwords do not match.',
    wrong_role: 'This is a {have} account. Please use the {want} app.', mic_unavailable: 'Voice search is not supported in this browser.',
    buyer: 'Buyer', farmer: 'Farmer', logistics: 'Logistics', driver: 'Driver', admin: 'Admin', all: 'All', view: 'View', yes: 'Yes', no: 'No', close: 'Close', done: 'Done',
    order_status_pending: 'Pending', order_status_accepted: 'Approved', order_status_transit: 'In transit', order_status_delivered: 'Delivered',
    order_status_cancelled: 'Cancelled', order_status_returned: 'Returned',
    Vegetables: 'Vegetables', Fruits: 'Fruits', Livestock: 'Livestock', Seeds: 'Seeds', today: 'Today', tomorrow: 'Tomorrow',
    contact_us: 'Contact us', read_faq: 'Read the FAQ', opens_page: 'Opens in a new tab',
  });
  addDict('zu', {
    language: 'Ulimi', english: 'IsiNgisi', zulu: 'IsiZulu', welcome_back: 'Siyakwemukela futhi!', email_address: 'Ikheli le-imeyili', password: 'Iphasiwedi',
    forgot_password: 'Ukhohlwe iphasiwedi?', login: 'Ngena', or: 'noma', no_account: 'Awunayo i-akhawunti?', register_here: 'Bhalisa lapha',
    create_account: 'Vula i-akhawunti', create_new_account: 'Vula i-akhawunti entsha', first_name: 'Igama', last_name: 'Isibongo', email: 'I-imeyili',
    phone: 'Inombolo yefoni', username: 'Igama lomsebenzisi', confirm_password: 'Qinisekisa iphasiwedi', address_location: 'Ikheli noma indawo', zone: 'Isifunda sakho',
    step1: 'Isinyathelo 1', step2: 'Isinyathelo 2', enter_email: 'Faka i-imeyili yakho:', send_otp: 'Thumela i-OTP', resend: 'Thumela futhi', enter_otp: 'Faka i-OTP:', next: 'Okulandelayo',
    new_password: 'Iphasiwedi entsha:', reset: 'Setha kabusha', have_account: 'Usunayo i-akhawunti?', login_here: 'Ngena lapha', back: 'Emuva',
    two_factor: 'Ukuqinisekisa ngezigaba ezimbili', enter_2fa: 'Faka ikhodi enezinombolo ezi-6 evela ku-app yakho yokuqinisekisa.', verify: 'Qinisekisa',
    messages: 'Imiyalezo', type_message: 'Bhala umyalezo…', no_messages: 'Ayikho imiyalezo okwamanje.',
    live_tracking: 'Ukulandelela bukhoma', eta: 'Isikhathi esilindelekile', arriving_now: 'Sekufika manje', awaiting_driver: 'Kulindwe umshayeli…', destination: 'Indawo oya kuyo', driver: 'Umshayeli', no_geo: 'Indawo ayitholakali kule divayisi',
    twofa_on: 'Ukuqinisekisa ngezigaba ezimbili kuvuliwe. Faka ikhodi yamanje ukuze ukuvale.', disable_2fa: 'Vala', twofa_disabled: 'Ukuqinisekisa kuvaliwe', enable_2fa: 'Vula ukuqinisekisa ngezigaba ezimbili', scan_qr: 'Skena le-QR khodi nge-Google Authenticator (noma noma iyiphi i-app ye-TOTP), bese ufaka ikhodi ukuqinisekisa.', or_key: 'Noma faka le khiye', twofa_enabled: 'Ukuqinisekisa kuvuliwe',
    push_unavailable: 'Izaziso ze-push azitholakali', push_on: 'Izaziso ze-push zivuliwe', enable_push: 'Vula izaziso', handoff_code: 'Ikhodi yokudlulisa', handoff_hint: 'Fundela umshayeli le khodi lapho kulethwa', enter_handoff: 'Faka ikhodi yezinombolo ezi-4 yomthengi', track: 'Landelela', message: 'Umyalezo',
    save: 'Londoloza', cancel: 'Khansela', logout: 'Phuma', sign_out: 'Phuma', help_support: 'Usizo nokweseka', home: 'Ikhaya', cart: 'Inqola', notification: 'Izaziso',
    notifications: 'Izaziso', location: 'Indawo', menu: 'Imenyu', me: 'Mina', settings: 'Izilungiselelo', loading: 'Iyalayisha…', vehicle_type: 'Uhlobo lwemoto', vehicle_reg: 'Inombolo yemoto',
    sandbox_otp: 'Imodi yokuhlola: akukho i-imeyili ethunyelwayo, ikhodi yakho yesikhathi esisodwa ithi', otp_sent_generic: 'Uma leyo imeyili ibhalisiwe, ikhodi ithunyelwe.',
    otp_verified: 'Ikhodi iqinisekisiwe — khetha iphasiwedi entsha ngezansi.', password_updated: 'Iphasiwedi ivuselelwe — manje ungangena.',
    fill_all: 'Sicela ugcwalise zonke izinkambu ezidingekayo.', pw_short: 'Iphasiwedi kufanele ibe okungenani nezinhlamvu ezi-8.', pw_mismatch: 'Amaphasiwedi womabili awafani.',
    wrong_role: 'Le i-akhawunti ye-{have}. Sicela usebenzise uhlelo lwe-{want}.', mic_unavailable: 'Ukusesha ngezwi akusekelwa yileli bhrawuza.',
    buyer: 'Umthengi', farmer: 'Umlimi', logistics: 'Ezokuthutha', driver: 'Umshayeli', admin: 'Umphathi', all: 'Konke', view: 'Buka', yes: 'Yebo', no: 'Cha', close: 'Vala', done: 'Kwenziwe',
    order_status_pending: 'Kuyalindwa', order_status_accepted: 'Kwamukelwe', order_status_transit: 'Kusendleleni', order_status_delivered: 'Kulethiwe',
    order_status_cancelled: 'Kukhanseliwe', order_status_returned: 'Kubuyisiwe',
    Vegetables: 'Imifino', Fruits: 'Izithelo', Livestock: 'Izifuyo', Seeds: 'Imbewu', today: 'Namuhla', tomorrow: 'Kusasa',
    contact_us: 'Xhumana nathi', read_faq: 'Funda i-FAQ', opens_page: 'Kuvulwa kuthebhu entsha',
  });

  // v0.8 strings: validation flags, ID verification, email 2FA, sandbox payments
  addDict('en', {
    v_required: '{f} is required.', v_choose: 'Choose your {f}.', v_zone: 'Choose the zone you are in.', v_name: '{f} must be 2-50 letters (spaces, hyphens and apostrophes are fine).',
    v_email: 'Enter a valid email address, e.g. name@example.com.', v_phone: 'Enter a 10-digit South African number, e.g. 082 555 0101.',
    v_phone_chars: 'Phone numbers can only contain digits, spaces and +.', v_phone_sa: 'Only South African numbers (+27) are supported.',
    v_pw_mix: 'Use at least one letter and one number.', v_address: 'Enter a real address (5-200 characters), e.g. 14 Marine Drive, Richards Bay.',
    v_addr_chars: 'The address contains characters that aren’t allowed.', v_username: '3-30 characters: letters, numbers, _ or .',
    v_vreg: 'Enter a valid registration, e.g. NP 12 AB GP or ND 123-456.', v_id_len: 'An ID number is exactly 13 digits.',
    v_id_dob: 'The first 6 digits must be a real date of birth (YYMMDD).', v_id_future: 'That date of birth is in the future.',
    v_id_cit: 'The 11th digit of an ID number must be 0, 1 or 2.', v_id_check: 'That ID number isn’t valid - please check every digit.',
    v_id_age: 'You must be at least 18 years old to register.', v_id_gender: 'This ID number belongs to a {g} - check your gender and ID number.',
    fix_flagged: 'Please fix the fields marked in red.', pw_short: 'Password must be 8-128 characters.',
    gender: 'Gender', female: 'Female', male: 'Male', choose: 'Choose…',
    phone_hint: 'South African number, e.g. 082 555 0101 or +27 82 555 0101.', username_hint: 'Optional. 3-30 letters, numbers, _ or .',
    pw_hint: 'At least 8 characters with a letter and a number.',
    date_of_birth: 'Date of birth', dob_hint: 'You must be 18 or older.', dob_age: 'Age {n}', v_dob_format: 'Enter a real date of birth.',
    v_dob_future: 'Date of birth can’t be in the future.', v_dob_age: 'You must be at least 18 years old to register.', v_dob_old: 'Check the year of your date of birth.',
    email_code_note: 'When you click Create account we’ll email you a 6-digit code to confirm your email address and verify your account.',
    check_email: 'Check your email', verify_explain: 'Enter it below to verify your account.', verify_account: 'Verify my account',
    account_verified: 'Your account is verified - welcome to AgriLink!', spam_hint: 'No email after a minute? Check your spam folder, or send a new code.',
    flagged_title: 'Your account has been flagged by an administrator', verif_pending_old: 'An administrator is reviewing your account.',
    flag_effect_farmer: 'While flagged, your listings are hidden from buyers and you can’t add new ones.',
    flag_effect_driver: 'While flagged, you can’t see or accept deliveries.', flag_effect_buyer: 'While flagged, you can’t place new orders.',
    two_factor: 'Two-factor sign-in', code_sent_to: 'We emailed a 6-digit code to {e}.', sandbox_code: 'Local test mode - your code is', resend_code: 'Send a new code',
    code_6: 'Enter the 6-digit code from the email.', code_resent: 'A new code is on its way',
    enable_2fa: 'Turn on two-factor sign-in', disable_2fa: 'Turn off two-factor sign-in', twofa_enabled: 'Two-factor sign-in is on', twofa_disabled: 'Two-factor sign-in is off',
    twofa_explain: 'Each time you sign in we’ll email you a 6-digit code to enter after your password.', twofa_on: 'Two-factor sign-in is on. Enter your password to turn it off.',
    verif_pending: 'Your account is being verified', verif_rejected: 'We couldn’t verify your details', verif_reason: 'Reason',
    verif_pending_body: 'An administrator is checking that your ID number matches your name and gender. We’ll email you as soon as you can start listing.',
    verif_pending_body_driver: 'An administrator is checking that your ID number matches your name and gender. We’ll email you as soon as you can accept deliveries.',
    verif_missing: 'We need your ID details before an administrator can verify you.', verif_send: 'Send my ID details', verif_sent: 'Sent - an administrator will review your details',
    sandbox_title: 'SANDBOX - SIMULATED PAYMENTS', sandbox_body: 'This is a test system: no real money moves and no card is ever charged.',
    order_status_return_requested: 'Return under review', email_notifs: 'Email me notifications', security_lbl: 'Security',
  });
  // isiZulu below has not yet been reviewed by a fluent speaker
  addDict('zu', {
    gender: 'Ubulili', female: 'Owesifazane', male: 'Owesilisa', choose: 'Khetha…', date_of_birth: 'Usuku lokuzalwa', check_email: 'Hlola i-imeyili yakho',
    two_factor: 'Ukungena ngezigaba ezimbili', resend_code: 'Thumela ikhodi entsha', verif_pending: 'I-akhawunti yakho iyaqinisekiswa',
    verif_rejected: 'Asikwazanga ukuqinisekisa imininingwane yakho', verif_reason: 'Isizathu', verif_send: 'Thumela imininingwane kamazisi',
    sandbox_title: 'I-SANDBOX - INKOKHELO YOKUHLOLA', order_status_return_requested: 'Ukubuyisa kuyabuyekezwa', email_notifs: 'Ngithumelele izaziso nge-imeyili',
    enable_2fa: 'Vula ukungena ngezigaba ezimbili', disable_2fa: 'Vala ukungena ngezigaba ezimbili',
  });

  // ---------------------------------------------------------------- session
  const session = { role: null, token: null, user: null, key: null };
  function initSession(role) {
    session.role = role;
    session.key = 'agrilink_' + role;
    session.token = localStorage.getItem(session.key + '_token') || null;
    try { session.user = JSON.parse(localStorage.getItem(session.key + '_user') || 'null'); } catch (e) { session.user = null; }
  }
  function setSession(token, user) {
    session.token = token; session.user = user;
    localStorage.setItem(session.key + '_token', token);
    localStorage.setItem(session.key + '_user', JSON.stringify(user));
  }
  function updateUser(user) { session.user = user; localStorage.setItem(session.key + '_user', JSON.stringify(user)); }
  function clearSession() {
    disconnectRealtime();
    session.token = null; session.user = null;
    localStorage.removeItem(session.key + '_token'); localStorage.removeItem(session.key + '_user');
  }

  async function api(path, opts) {
    opts = opts || {};
    const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
    if (session.token) headers.Authorization = 'Bearer ' + session.token;
    let res;
    try { res = await fetch(API_BASE + path, { ...opts, headers }); }
    catch (e) { throw new Error("Can't reach the AgriLink server at " + API_BASE + ' — is the backend running?'); }
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      if (res.status === 401 && session.token && !path.startsWith('/auth/login')) { clearSession(); if (AL.onSessionExpired) AL.onSessionExpired(); }
      let msg = err.detail; const fields = {};
      if (Array.isArray(msg)) {
        msg.forEach(d => { const f = (d.loc || []).filter(x => x !== 'body').pop(); if (typeof f === 'string') fields[f] = (d.msg || '').replace(/^Value error, /, ''); });
        msg = msg.map(d => (d.msg || '').replace(/^Value error, /, '')).join('; ');
      }
      const e = new Error(msg || 'Request failed (' + res.status + ')'); e.fields = fields; e.status = res.status;
      throw e;
    }
    return res.json();
  }

  // ---------------------------------------------------------------- helpers
  const esc = s => { const d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; };
  // Only ever let a genuine base64 image/PDF data URL through to a src=""
  // attribute. Anything else (e.g. a crafted  data:x" onerror=...  string a
  // farmer put in an image field) returns '' so it can't break out of the
  // attribute and run script. Defence-in-depth alongside server validation.
  const SAFE_DATA_URL = /^data:(image\/(png|jpe?g|gif|webp)|application\/pdf);base64,[A-Za-z0-9+/=\s]+$/;
  function safeDataUrl(s) { s = (s == null ? '' : String(s)).trim(); return SAFE_DATA_URL.test(s) ? s : ''; }
  // Absolute URL for an image the API serves by reference (GET /products/{id}/image).
  function imageUrl(path) { return path ? (API_BASE + path) : ''; }
  const money = n => 'R' + Number(n || 0).toLocaleString('en-ZA', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const money0 = n => 'R' + Number(n || 0).toLocaleString('en-ZA', { maximumFractionDigits: 0 });
  const fmtDate = (iso, withTime) => {
    if (!iso) return '—';
    const d = new Date(/Z|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + 'Z');
    return d.toLocaleDateString('en-ZA', { day: '2-digit', month: 'short', year: 'numeric' }) +
      (withTime ? ' ' + d.toLocaleTimeString('en-ZA', { hour: '2-digit', minute: '2-digit' }) : '');
  };
  function timeAgo(iso) {
    const d = new Date(/Z|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + 'Z'); const s = (Date.now() - d) / 1000;
    if (s < 60) return 'just now'; if (s < 3600) return Math.floor(s / 60) + ' min ago';
    if (s < 86400) return Math.floor(s / 3600) + ' h ago'; return Math.floor(s / 86400) + ' d ago';
  }
  const initials = n => (n || '?').split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase();
  function debounce(fn, ms) { let h; return (...a) => { clearTimeout(h); h = setTimeout(() => fn(...a), ms); }; }
  function categoryIconName(c) { return { Vegetables: 'carrot', 'Leafy Greens': 'leaf', 'Root Vegetables': 'carrot', Fruits: 'apple', Fruit: 'apple', Livestock: 'cow', Seeds: 'seed' }[c] || 'leaf'; }
  const topCategory = c => ({ 'Leafy Greens': 'Vegetables', 'Root Vegetables': 'Vegetables', Fruit: 'Fruits', Dairy: 'Vegetables' }[c] || c);

  function toast(msg, kind) {
    let host = document.querySelector('.toast-host');
    if (!host) { host = document.createElement('div'); host.className = 'toast-host'; document.body.appendChild(host); }
    const el = document.createElement('div'); el.className = 'toast ' + (kind || ''); el.textContent = msg; host.appendChild(el);
    setTimeout(() => el.remove(), 3200);
  }
  function modal(o) {
    const mask = document.createElement('div'); mask.className = 'modal-mask';
    mask.innerHTML = `<div class="modal" role="dialog" aria-modal="true">${o.title ? `<h3>${esc(o.title)}</h3>` : ''}<div class="m-body">${o.html || ''}</div><div class="actions"></div></div>`;
    const close = () => mask.remove();
    const acts = mask.querySelector('.actions');
    (o.actions || [{ label: t('close') }]).forEach(a => {
      const b = document.createElement('button'); b.className = 'btn sm ' + (a.cls || 'ghost'); b.textContent = a.label;
      b.onclick = async () => { if (a.onClick) { const keep = await a.onClick(mask); if (keep === false) return; } close(); };
      acts.appendChild(b);
    });
    mask.addEventListener('click', e => { if (e.target === mask && !o.persistent) close(); });
    document.body.appendChild(mask);
    const first = mask.querySelector('input,select,textarea'); if (first) first.focus();
    return { close, el: mask };
  }
  function confirmBox(title, body, okLabel, danger) {
    return new Promise(res => modal({ title, html: `<p class="muted" style="font-size:14px">${esc(body || '')}</p>`, actions: [
      { label: t('cancel'), onClick: () => res(false) }, { label: okLabel || t('yes'), cls: danger ? 'danger' : 'primary', onClick: () => res(true) }] }));
  }

  // ---------------------------------------------------------------- weather
  const WX_CACHE = {};
  async function weather(zone) {
    const c = ZONE_COORDS[zone] || ZONE_COORDS['Richards Bay'];
    const key = zone + new Date().getHours();
    if (WX_CACHE[key]) return WX_CACHE[key];
    try {
      const r = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${c.lat}&longitude=${c.lng}&current=temperature_2m,weather_code&daily=temperature_2m_max,weather_code&timezone=auto&forecast_days=2`);
      if (!r.ok) return null;
      const j = await r.json();
      return (WX_CACHE[key] = {
        now: { temp: Math.round(j.current.temperature_2m), icon: wxIcon(j.current.weather_code) },
        today: { temp: Math.round(j.daily.temperature_2m_max[0]), icon: wxIcon(j.daily.weather_code[0]) },
        tomorrow: { temp: Math.round(j.daily.temperature_2m_max[1]), icon: wxIcon(j.daily.weather_code[1]) },
      });
    } catch (e) { return null; }
  }
  const wxIcon = code => (code <= 1 ? 'sun' : code >= 51 ? 'rain' : 'cloud');

  // ------------------------------------------------------------- validation
  // Mirrors agrilink-backend/app/validators.py so people see a flag next to
  // the field before they submit. The server enforces the same rules.
  const V = (() => {
    const NAME = /^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ' \-]{0,48}[A-Za-zÀ-ÖØ-öø-ÿ]$/;
    const EMAIL = /^[A-Za-z0-9](?:[A-Za-z0-9._%+\-]{0,62}[A-Za-z0-9_%+\-])?@(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24}$/;
    const ok = v => ({ ok: true, value: v }), bad = m => ({ ok: false, msg: m });
    function name(v, label) { v = (v || '').trim().replace(/\s+/g, ' '); if (!v) return bad(t('v_required', { f: label }));
      return NAME.test(v) && !/--|''/.test(v) ? ok(v) : bad(t('v_name', { f: label })); }
    function email(v) { v = (v || '').trim().toLowerCase(); if (!v) return bad(t('v_required', { f: t('email') }));
      return EMAIL.test(v) && !v.includes('..') && v.length <= 120 ? ok(v) : bad(t('v_email')); }
    function phone(v) { const raw = (v || '').trim(); if (!raw) return bad(t('v_required', { f: t('phone') }));
      if (/[^\d+\s()\-]/.test(raw)) return bad(t('v_phone_chars'));
      let d = raw.replace(/\D/g, '');
      if (raw.startsWith('+') || (d.startsWith('27') && d.length === 11)) { if (!d.startsWith('27')) return bad(t('v_phone_sa')); d = '0' + d.slice(2); }
      return d.length === 10 && d[0] === '0' && d[1] !== '0' ? ok(`${d.slice(0, 3)} ${d.slice(3, 6)} ${d.slice(6)}`) : bad(t('v_phone')); }
    function password(v) { v = v || ''; if (v.length < 8 || v.length > 128) return bad(t('pw_short'));
      return /[A-Za-z]/.test(v) && /\d/.test(v) ? ok(v) : bad(t('v_pw_mix')); }
    function address(v) { v = (v || '').trim().replace(/\s+/g, ' '); if (!v) return bad(t('v_required', { f: t('address_location') }));
      if (/[<>{}]/.test(v)) return bad(t('v_addr_chars'));
      return v.length >= 5 && v.length <= 200 && (v.match(/[A-Za-z]/g) || []).length >= 3 ? ok(v) : bad(t('v_address')); }
    function username(v) { v = (v || '').trim(); if (!v) return ok(''); return /^[A-Za-z0-9_.]{3,30}$/.test(v) ? ok(v) : bad(t('v_username')); }
    function vehicleReg(v) { v = (v || '').trim().toUpperCase().replace(/\s+/g, ' '); if (!v) return bad(t('v_required', { f: t('vehicle_reg') }));
      return /^(?=.*[A-Z])(?=.*\d)[A-Z0-9][A-Z0-9 \-]{2,10}[A-Z0-9]$/.test(v) ? ok(v) : bad(t('v_vreg')); }
    // Farmers and drivers give a date of birth (v0.9 - replaces the SA ID number): 18-100 years old
    function dob(v) {
      if (!v) return bad(t('v_required', { f: t('date_of_birth') }));
      const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v); if (!m) return bad(t('v_dob_format'));
      const d = new Date(+m[1], +m[2] - 1, +m[3]), now = new Date();
      if (d.getMonth() !== +m[2] - 1) return bad(t('v_dob_format'));
      if (d > now) return bad(t('v_dob_future'));
      const age = now.getFullYear() - d.getFullYear() - ((now.getMonth() < d.getMonth() || (now.getMonth() === d.getMonth() && now.getDate() < d.getDate())) ? 1 : 0);
      if (age < 18) return bad(t('v_dob_age'));
      if (age > 100) return bad(t('v_dob_old'));
      return { ok: true, value: v, age };
    }
    return { name, email, phone, password, address, username, vehicleReg, dob };
  })();
  // Show/clear a flag under one field: el = the input; res = a V.* result or a message string
  function flag(el, res, okMsg) {
    if (!el) return; const f = el.closest('.field'); if (!f) return;
    let box = f.querySelector('.ferr,.fok'); if (!box) { box = document.createElement('div'); f.appendChild(box); }
    const msg = typeof res === 'string' ? res : (res && !res.ok ? res.msg : '');
    f.classList.toggle('invalid', !!msg); f.classList.toggle('valid', !msg && !!okMsg);
    box.className = msg ? 'ferr' : 'fok'; box.textContent = msg || okMsg || '';
  }
  const fmtDob = d => d.toLocaleDateString('en-ZA', { day: 'numeric', month: 'short', year: 'numeric' });

  // ------------------------------------------------------------ auth screens
  function pwField(id, ph) {
    return `<div class="field pw"><input id="${id}" type="password" placeholder="${esc(ph)}" autocomplete="${id === 'a-pw' ? 'current-password' : 'new-password'}"><button type="button" class="eye" data-eye="${id}" aria-label="Show password">${icon('eyeoff', 'sm')}</button></div>`;
  }
  function mountAuth(root, cfg) {
    let view = 'login', otpVerified = false, resetToken = null, prefillEmail = '', pendingVerify = null;
    const role = cfg.role;
    const logo = ASSETS + 'logo.png';
    const zoneOpts = ZONES.map(z => `<option>${z}</option>`).join('');
    const VEHICLES = ['Bakkie', 'Truck', 'Van', 'Motorbike'];
    const head = `<div class="auth-lang">${langSelect()}</div>`;

    function draw() {
      if (view === 'login') {
        root.innerHTML = `<div class="auth-wrap">${head}
          <div class="auth-logo"><img src="${logo}" alt="AgriLink"></div>
          <div class="auth-card brown">
            <div class="welcome" data-i18n="welcome_back">${t('welcome_back')}</div>
            <div class="field"><input id="a-id" class="input" data-i18n-ph="email_address" placeholder="${esc(t('email_address'))}" autocomplete="username" value="${esc(prefillEmail)}"></div>
            ${pwField('a-pw', t('password'))}
            <div class="auth-links"><button class="link" id="a-forgot" data-i18n="forgot_password">${t('forgot_password')}</button></div>
            <div class="center"><button class="btn" id="a-login"><span data-i18n="login">${t('login')}</span> ${icon('arrow', 'sm')}</button></div>
            <div class="err center" id="a-err" role="alert"></div>
            ${cfg.allowRegister === false ? '' : `<div class="divider"><span data-i18n="or">${t('or')}</span></div>
            <div class="auth-foot"><span data-i18n="no_account">${t('no_account')}</span> <button class="link" id="a-reg" data-i18n="register_here">${t('register_here')}</button></div>`}
          </div></div>`;
      } else if (view === 'register') {
        const needsDob = role === 'farmer' || role === 'transport';
        const iso = d => d.toISOString().slice(0, 10), now = new Date();
        const maxDob = iso(new Date(now.getFullYear() - 18, now.getMonth(), now.getDate())), minDob = iso(new Date(now.getFullYear() - 100, now.getMonth(), now.getDate()));
        const req = '<span class="req" aria-hidden="true">*</span>';
        const fld = (id, key, input, hint) => `<div class="field"><label for="r-${id}"><span data-i18n="${key}">${t(key)}</span>${req}</label>${input}${hint ? `<div class="hint">${hint}</div>` : ''}</div>`;
        root.innerHTML = `<div class="auth-wrap">${head}
          <div class="reg-layout"><div class="reg-photo" aria-hidden="true"></div>
          <form class="reg-form" id="r-form" novalidate>
            <div class="reg-title" data-i18n="create_new_account">${t('create_new_account')}</div>
            ${fld('first', 'first_name', '<input id="r-first" autocomplete="given-name" maxlength="50">')}
            ${fld('last', 'last_name', '<input id="r-last" autocomplete="family-name" maxlength="50">')}
            ${needsDob ? fld('gender', 'gender', `<select id="r-gender"><option value="">${t('choose')}</option><option value="Female">${t('female')}</option><option value="Male">${t('male')}</option></select>`)
              + fld('dob', 'date_of_birth', `<input id="r-dob" type="date" min="${minDob}" max="${maxDob}" autocomplete="bday">`, t('dob_hint')) : ''}
            ${fld('email', 'email', '<input id="r-email" type="email" autocomplete="email" maxlength="120" placeholder="name@example.com">')}
            ${fld('phone', 'phone', '<input id="r-phone" type="tel" autocomplete="tel" maxlength="20" placeholder="082 555 0101">', t('phone_hint'))}
            <div class="field"><label for="r-user" data-i18n="username">${t('username')}</label><input id="r-user" autocomplete="username" autocapitalize="none" maxlength="30"><div class="hint">${t('username_hint')}</div></div>
            <div class="field"><label><span data-i18n="password">${t('password')}</span>${req}</label>${pwField('r-pw', '').replace('field pw', 'pw')}<div class="hint">${t('pw_hint')}</div></div>
            <div class="field"><label><span data-i18n="confirm_password">${t('confirm_password')}</span>${req}</label>${pwField('r-pw2', '').replace('field pw', 'pw')}</div>
            ${fld('addr', 'address_location', '<input id="r-addr" autocomplete="street-address" maxlength="200">')}
            ${fld('zone', 'zone', `<select id="r-zone"><option value="">${t('choose')}</option>${zoneOpts}</select>`)}
            ${role === 'transport' ? fld('vtype', 'vehicle_type', `<select id="r-vtype"><option value="">${t('choose')}</option>${VEHICLES.map(v => `<option>${v}</option>`).join('')}</select>`)
              + fld('vreg', 'vehicle_reg', '<input id="r-vreg" autocapitalize="characters" maxlength="14" placeholder="NP 12 AB GP">') : ''}
            <p class="muted" style="font-size:12px;margin:-4px 6px 10px">${t('email_code_note')}</p>
            <div class="err" id="a-err" role="alert"></div>
            <div style="margin:16px 0 8px"><button class="btn" id="a-create" type="submit"><span data-i18n="create_account">${t('create_account')}</span> ${icon('arrow', 'sm')}</button></div>
            <div class="auth-foot" style="text-align:left"><span data-i18n="have_account">${t('have_account')}</span> <button class="link" id="a-back" type="button" data-i18n="login_here">${t('login_here')}</button></div>
          </form></div></div>`;
      } else if (view === 'verify') {
        root.innerHTML = `<div class="auth-wrap">${head}
          <div class="auth-logo"><img src="${logo}" alt="AgriLink"></div>
          <div class="auth-card" style="max-width:440px">
            <div class="reg-title" style="font-size:22px">${t('check_email')}</div>
            <p class="muted" style="font-size:14px">${t('code_sent_to', { e: esc(pendingVerify.sent_to || '') })} ${t('verify_explain')}</p>
            <div class="field"><input id="v-code" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="123456" style="letter-spacing:6px;text-align:center;font-size:22px"></div>
            <div class="center"><button class="btn" id="v-go">${t('verify_account')} ${icon('arrow', 'sm')}</button></div>
            <div class="err center" id="a-err" role="alert"></div>
            <div class="auth-links" style="justify-content:space-between;display:flex;margin-top:14px"><button class="link" id="v-resend" type="button">${t('resend_code')}</button><button class="link" id="a-back" type="button">← ${t('login_here')}</button></div>
            <p class="muted" style="font-size:12px;margin-top:10px">${t('spam_hint')}</p>
          </div></div>`;
      } else {
        root.innerHTML = `<div class="auth-wrap">${head}
          <div class="auth-card" style="max-width:420px">
            <div class="step-label" data-i18n="step1">${t('step1')}</div>
            <div class="field"><label data-i18n="enter_email">${t('enter_email')}</label><input id="f-email" type="email" value="${esc(prefillEmail)}" autocomplete="email"></div>
            <div class="otp-row"><button class="btn sm" id="f-send" data-i18n="send_otp">${t('send_otp')}</button><button class="btn sm" id="f-resend" data-i18n="resend">${t('resend')}</button></div>
            <div id="f-sandbox"></div>
            <div class="field"><label data-i18n="enter_otp">${t('enter_otp')}</label><input id="f-otp" inputmode="numeric" maxlength="6" autocomplete="one-time-code" style="max-width:220px"></div>
            <div class="otp-row"><button class="btn sm" id="f-next"><span data-i18n="next">${t('next')}</span> ${icon('arrow', 'sm')}</button></div>
            <div class="step-bar"></div>
            <div id="f-step2" class="${otpVerified ? '' : 'step-locked'}">
              <div class="step-label" data-i18n="step2">${t('step2')}</div>
              <div class="field"><label data-i18n="new_password">${t('new_password')}</label>${pwField('f-pw', '').replace('field pw', 'pw')}</div>
              <div class="field"><label data-i18n="confirm_password">${t('confirm_password')}</label>${pwField('f-pw2', '').replace('field pw', 'pw')}</div>
              <div class="otp-row"><button class="btn sm" id="f-reset" data-i18n="reset">${t('reset')}</button></div>
            </div>
            <div class="err" id="a-err" role="alert"></div>
            <div class="auth-foot" style="margin-top:18px"><button class="link" id="a-back">← <span data-i18n="login_here">${t('login_here')}</span></button></div>
          </div></div>`;
      }
      wire();
    }
    const $ = id => root.querySelector('#' + id);
    const err = (m, ok) => { const e = $('a-err'); if (e) { e.textContent = m || ''; e.className = ok ? 'ok center' : 'err' + (view === 'login' ? ' center' : ''); } };
    function go(v) { view = v; draw(); }

    function wire() {
      root.querySelectorAll('[data-eye]').forEach(b => b.onclick = () => {
        const i = $(b.dataset.eye); const show = i.type === 'password'; i.type = show ? 'text' : 'password';
        b.innerHTML = icon(show ? 'eye' : 'eyeoff', 'sm');
      });
      const on = (id, fn) => { const e = $(id); if (e) e.onclick = fn; };
      on('a-forgot', () => { prefillEmail = ($('a-id').value || '').includes('@') ? $('a-id').value : ''; otpVerified = false; go('forgot'); });
      on('a-reg', () => go('register'));
      on('a-back', () => go('login'));
      const pwEl = $('a-pw'); if (pwEl) pwEl.addEventListener('keydown', e => { if (e.key === 'Enter') $('a-login').click(); });

      on('a-login', async () => {
        const id = $('a-id').value.trim(), pw = $('a-pw').value;
        if (!id || !pw) return err(t('fill_all'));
        const btn = $('a-login'); btn.disabled = true; err('');
        try {
          const r = await api('/auth/login', { method: 'POST', body: JSON.stringify({ email: id, password: pw }) });
          await accept(r);
        } catch (e) { err(e.message); } finally { btn.disabled = false; }
      });

      // ---- registration: check every field, flag it inline, then submit
      const RULES = {
        first: el => V.name(el.value, t('first_name')), last: el => V.name(el.value, t('last_name')),
        email: el => V.email(el.value), phone: el => V.phone(el.value), user: el => V.username(el.value),
        pw: el => V.password(el.value), pw2: el => (el.value && el.value === ($('r-pw') || {}).value) ? { ok: true } : { ok: false, msg: t('pw_mismatch') },
        addr: el => V.address(el.value), zone: el => el.value ? { ok: true } : { ok: false, msg: t('v_zone') },
        gender: el => el.value ? { ok: true } : { ok: false, msg: t('v_choose', { f: t('gender').toLowerCase() }) },
        dob: el => V.dob(el.value),
        vtype: el => el.value ? { ok: true } : { ok: false, msg: t('v_choose', { f: t('vehicle_type').toLowerCase() }) },
        vreg: el => V.vehicleReg(el.value),
      };
      const okText = (k, r) => k === 'dob' && r.ok ? t('dob_age', { n: r.age }) : '';
      const check = k => { const el = $('r-' + k); if (!el) return true; const r = RULES[k](el); flag(el, r, okText(k, r)); return r.ok; };
      Object.keys(RULES).forEach(k => { const el = $('r-' + k); if (!el) return;
        // Skip the blur check when focus is moving to the submit button: the submit
        // handler checks everything, and a flag appearing mid-click shifts the
        // layout so the click would miss the button.
        el.addEventListener('blur', e => { if (e.relatedTarget && e.relatedTarget.id === 'a-create') return; if (el.value || el.tagName === 'SELECT') check(k); });
        el.addEventListener('input', () => { if (el.closest('.field').classList.contains('invalid')) check(k); });
        if (el.tagName === 'SELECT' || el.type === 'date') el.addEventListener('change', () => check(k)); });
      const form = $('r-form');
      if (form) form.addEventListener('submit', async ev => {
        ev.preventDefault();
        const bad = Object.keys(RULES).filter(k => !check(k));
        if (bad.length) { err(t('fix_flagged')); const first = $('r-' + bad[0]); if (first) first.focus(); return; }
        const v = k => ($('r-' + k) ? $('r-' + k).value.trim() : '');
        const btn = $('a-create'); btn.disabled = true; err('');
        try {
          const body = { first_name: V.name(v('first')).value, last_name: V.name(v('last')).value, email: V.email(v('email')).value,
            phone: V.phone(v('phone')).value, username: v('user') || null, password: $('r-pw').value, address: V.address(v('addr')).value,
            zone: v('zone'), role };
          if (role === 'farmer' || role === 'transport') { body.gender = v('gender'); body.date_of_birth = v('dob'); }
          if (role === 'transport') { body.vehicle_type = v('vtype'); body.vehicle_reg = V.vehicleReg(v('vreg')).value; }
          const r = await api('/auth/register', { method: 'POST', body: JSON.stringify(body) });
          await accept(r);
        } catch (e) {
          const map = { first_name: 'first', last_name: 'last', email: 'email', phone: 'phone', username: 'user', password: 'pw', address: 'addr', zone: 'zone', gender: 'gender', date_of_birth: 'dob', vehicle_type: 'vtype', vehicle_reg: 'vreg' };
          Object.entries(e.fields || {}).forEach(([f, m]) => flag($('r-' + (map[f] || f)), m));
          if (/email already/i.test(e.message)) flag($('r-email'), e.message);
          if (/username/i.test(e.message)) flag($('r-user'), e.message);
          err(e.message);
        } finally { btn.disabled = false; }
      });

      // ---- email verification code (after Register, or signing in before confirming)
      const vgo = async () => {
        const code = ($('v-code').value || '').trim(); if (!/^\d{6}$/.test(code)) return err(t('code_6'));
        const b = $('v-go'); b.disabled = true; err('');
        try { const r = await api('/auth/register/verify', { method: 'POST', body: JSON.stringify({ verify_token: pendingVerify.verify_token, code }) });
          toast(t('account_verified'), 'good'); await accept(r); }
        catch (e) { err(e.message); } finally { if ($('v-go')) $('v-go').disabled = false; }
      };
      on('v-go', vgo);
      const vc = $('v-code'); if (vc) { vc.focus(); vc.addEventListener('keydown', e => { if (e.key === 'Enter') vgo(); }); }
      on('v-resend', async () => {
        try { pendingVerify = await api('/auth/register/resend', { method: 'POST', body: JSON.stringify({ verify_token: pendingVerify.verify_token }) }); draw(); err(t('code_resent'), true); }
        catch (e) { err(e.message); }
      });

      // forgot password: email -> OTP -> new password
      const sendOtp = async () => {
        const email = $('f-email').value.trim(); if (!email) return err(t('fill_all'));
        err('');
        try {
          const r = await api('/auth/forgot-password', { method: 'POST', body: JSON.stringify({ email }) });
          err(t('otp_sent_generic'), true);   // codes are only ever sent by email, never shown here
          $('f-otp').focus();
        } catch (e) { err(e.message); }
      };
      on('f-send', sendOtp); on('f-resend', sendOtp);
      on('f-next', async () => {
        const email = $('f-email').value.trim(), otp = $('f-otp').value.trim();
        if (!email || !otp) return err(t('fill_all'));
        err('');
        try {
          const r = await api('/auth/verify-otp', { method: 'POST', body: JSON.stringify({ email, otp }) });
          resetToken = r.reset_token; otpVerified = true; $('f-step2').classList.remove('step-locked');
          err(t('otp_verified'), true); $('f-pw').focus();
        } catch (e) { err(e.message); }
      });
      on('f-reset', async () => {
        const pw = $('f-pw').value; if (!resetToken) return;
        const pr = V.password(pw); if (!pr.ok) return err(pr.msg);
        if (pw !== $('f-pw2').value) return err(t('pw_mismatch'));
        try {
          await api('/auth/reset-password', { method: 'POST', body: JSON.stringify({ token: resetToken, new_password: pw }) });
          prefillEmail = $('f-email').value.trim(); otpVerified = false; resetToken = null; view = 'login'; draw();
          err(t('password_updated'), true);
        } catch (e) { err(e.message); }
      });
    }

    async function accept(r) {
      // Registered (or signed in) but the email isn't confirmed yet: ask for the emailed code.
      if (r.verification_required) {
        pendingVerify = r; view = 'verify'; draw(); return;
      }
      // Two-factor: password was right but a 6-digit code is required.
      if (r.twofa_required) {
        return prompt2FA(r);
      }
      if (r.user.role !== cfg.role) {
        const names = { buyer: 'Buyer', farmer: 'Farmer', transport: 'Driver', admin: 'Admin' };
        return err(t('wrong_role', { have: names[r.user.role] || r.user.role, want: names[cfg.role] }));
      }
      setSession(r.access_token, r.user);
      try { const p = await api('/auth/preferences'); if (p.language && p.language !== lang) setLang(p.language, true); } catch (e) { /* optional */ }
      cfg.onAuth(r.user);  // each app starts its one SSE stream when mounting its shell
    }

    function prompt2FA(r0) {
      let loginToken = r0.login_token;
      const note = r => `${t('code_sent_to', { e: esc(r.sent_to || '') })}`;
      modal({
        title: t('two_factor'),
        html: `<p class="muted" id="tf-note">${note(r0)}</p><div class="field"><input id="tf-code" inputmode="numeric" maxlength="6" placeholder="123456" autocomplete="one-time-code" style="letter-spacing:4px;text-align:center;font-size:20px"></div>
               <button class="link" id="tf-resend" type="button">${t('resend_code')}</button><div class="err" id="tf-err"></div>`,
        actions: [
          { label: t('cancel') },
          { label: t('verify'), cls: 'primary', onClick: async () => {
              const code = (document.getElementById('tf-code').value || '').trim();
              const e = document.getElementById('tf-err');
              if (!/^\d{6}$/.test(code)) { e.textContent = t('code_6'); return false; }
              try {
                const r = await api('/auth/login/2fa', { method: 'POST', body: JSON.stringify({ login_token: loginToken, code }) });
                await accept(r);   // success: let the modal close
              } catch (x) { if (e) e.textContent = x.message; return false; }   // stay open on error
            } },
        ],
      });
      setTimeout(() => {
        const el = document.getElementById('tf-code'); if (el) el.focus();
        const rs = document.getElementById('tf-resend');
        if (rs) rs.onclick = async () => {
          try { const r = await api('/auth/login/2fa/resend', { method: 'POST', body: JSON.stringify({ login_token: loginToken }) });
            document.getElementById('tf-note').innerHTML = note(r); toast(t('code_resent'), 'good'); }
          catch (x) { document.getElementById('tf-err').textContent = x.message; }
        };
      }, 50);
    }
    draw();
    return { showLogin: () => go('login') };
  }

  // -------------------------------------------------------- shared UI pieces
  function toggleRow(label, key, checked) {
    return `<div class="sub-row"><span>${label}</span><label class="switch"><input type="checkbox" data-pref="${key}" ${checked ? 'checked' : ''}><span></span></label></div>`;
  }
  function weatherChip(el, zone) {
    weather(zone).then(w => { if (w && el) el.innerHTML = `${icon(w.now.icon, 'sm')} ${w.now.temp}°`; });
  }
  // Leaflet loader (needs internet); resolves to L or null
  let leafletPromise = null;
  function loadLeaflet() {
    if (window.L) return Promise.resolve(window.L);
    if (leafletPromise) return leafletPromise;
    leafletPromise = new Promise(res => {
      const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'; document.head.appendChild(css);
      const s = document.createElement('script'); s.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
      s.onload = () => res(window.L); s.onerror = () => res(null); document.head.appendChild(s);
      setTimeout(() => res(window.L || null), 6000);
    });
    return leafletPromise;
  }
  // A map of the six zones. Real Leaflet/OSM map when online; otherwise a simple SVG sketch.
  async function zoneMap(el, opts) {
    opts = opts || {}; // {highlight:[zone], route:[zone,...], focus: zone}
    const L = await loadLeaflet();
    if (L) {
      el.innerHTML = ''; const map = L.map(el, { scrollWheelZoom: false }).setView([-28.55, 31.65], 8);
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '&copy; OpenStreetMap contributors', maxZoom: 13 }).addTo(map);
      const pts = [];
      ZONES.forEach(z => {
        const c = ZONE_COORDS[z]; const hi = (opts.highlight || []).includes(z) || opts.focus === z;
        L.circleMarker([c.lat, c.lng], { radius: hi ? 11 : 7, color: '#fff', weight: 2, fillColor: hi ? '#00BF63' : '#8aa494', fillOpacity: 1 })
          .addTo(map).bindTooltip(z, { permanent: true, direction: 'top' });
        if (hi) pts.push([c.lat, c.lng]);
      });
      if (opts.route && opts.route.length > 1) {
        const ll = opts.route.map(z => [ZONE_COORDS[z].lat, ZONE_COORDS[z].lng]);
        const straight = L.polyline(ll, { color: '#00601E', weight: 3, dashArray: '8 6' }).addTo(map);
        map.fitBounds(L.latLngBounds(ll).pad(0.4));
        // Try real road geometry from OSRM; keep the straight dashed line as a
        // fallback if routing is unavailable (offline / blocked).
        const coords = opts.route.map(z => `${ZONE_COORDS[z].lng},${ZONE_COORDS[z].lat}`).join(';');
        fetch(`https://router.project-osrm.org/route/v1/driving/${coords}?overview=full&geometries=geojson`)
          .then(r => r.ok ? r.json() : null)
          .then(j => {
            const g = j && j.routes && j.routes[0] && j.routes[0].geometry;
            if (!g) return;
            straight.remove();
            const line = L.geoJSON(g, { style: { color: '#00601E', weight: 4 } }).addTo(map);
            try { map.fitBounds(line.getBounds().pad(0.3)); } catch (e) { /* ignore */ }
          }).catch(() => { /* keep straight line */ });
      } else if (pts.length) map.fitBounds(L.latLngBounds(pts).pad(0.6), { maxZoom: 10 });
      return map;
    }
    const lats = Object.values(ZONE_COORDS).map(c => c.lat), lngs = Object.values(ZONE_COORDS).map(c => c.lng);
    const [a, b, c2, d] = [Math.min(...lngs), Math.max(...lngs), Math.min(...lats), Math.max(...lats)];
    const X = lng => 40 + (lng - a) / (b - a) * 520, Y = lat => 30 + (d - lat) / (d - c2) * 240;
    const routeLine = (opts.route || []).length > 1 ? `<polyline fill="none" stroke="#00601E" stroke-width="3" stroke-dasharray="8 6" points="${opts.route.map(z => X(ZONE_COORDS[z].lng) + ',' + Y(ZONE_COORDS[z].lat)).join(' ')}"/>` : '';
    el.innerHTML = `<svg viewBox="0 0 600 300" style="width:100%;height:100%;background:rgba(255,255,255,.6)" role="img" aria-label="Map of the six KZN zones">${routeLine}${ZONES.map(z => {
      const c = ZONE_COORDS[z], hi = (opts.highlight || []).includes(z) || opts.focus === z;
      return `<circle cx="${X(c.lng)}" cy="${Y(c.lat)}" r="${hi ? 10 : 6}" fill="${hi ? '#00BF63' : '#8aa494'}" stroke="#fff" stroke-width="2"/><text x="${X(c.lng)}" y="${Y(c.lat) - 14}" text-anchor="middle" font-size="12" font-weight="700" fill="#16261C">${z}</text>`;
    }).join('')}<text x="300" y="292" text-anchor="middle" font-size="10" fill="#5F6B62">Offline sketch — connect to the internet for the live OpenStreetMap view</text></svg>`;
    return null;
  }

  // Drawer (buyer/farmer) + side nav (driver/admin) open/close
  function drawer(open) {
    const d = document.getElementById('drawer'), m = document.getElementById('drawerMask');
    if (!d) return; d.classList.toggle('open', open); m.classList.toggle('open', open);
  }
  function sideNav(open) {
    const s = document.getElementById('side'), m = document.getElementById('sideMask');
    if (!s) return; s.classList.toggle('open', open); m.classList.toggle('open', open);
  }
  // Notification feed shared by buyer + farmer
  async function loadNotifications() { return api('/notifications'); }
  const NOTIF_ICON = { order: 'box', order_update: 'clipboard', delivery: 'truck', delivered_order: 'check', rating: 'star', return: 'refresh', security: 'lock', verification: 'shield', moderation: 'trash', message: 'headset' };
  // A clear "this is a simulation" banner for every payment surface.
  const sandboxBanner = (extra) => `<div class="sandbox-banner" role="note">${icon('shield', 'sm')}<div><b>${t('sandbox_title')}</b><div>${t('sandbox_body')}${extra ? ' ' + extra : ''}</div></div></div>`;
  P.star = '<path d="M12 3l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.8 6.1 21l1.2-6.5L2.5 9.9l6.6-.9z"/>';

  // ======================================================= v0.7 shared pieces

  // ---- In-app chat (order-scoped) --------------------------------------
  async function openChat(orderId, title) {
    const m = modal({ title: title || t('messages'), persistent: false,
      html: `<div id="chat-list" style="max-height:46vh;overflow:auto;display:flex;flex-direction:column;gap:8px;padding:4px 2px"></div>
             <div class="field" style="display:flex;gap:8px;margin-top:10px"><input id="chat-in" placeholder="${t('type_message')}" style="flex:1"><button class="btn" id="chat-send">${t('send')}</button></div>`,
      actions: [{ label: t('close') }] });
    const list = document.getElementById('chat-list');
    const bubble = (msg) => `<div style="align-self:${msg.mine ? 'flex-end' : 'flex-start'};max-width:80%;background:${msg.mine ? 'var(--brand)' : '#eef2ee'};color:${msg.mine ? '#fff' : '#16261C'};padding:8px 11px;border-radius:12px"><div style="font-size:11px;opacity:.7;margin-bottom:2px">${esc(msg.sender_name || '')}</div>${esc(msg.body)}</div>`;
    async function refresh() {
      try { const rows = await api('/messages/order/' + orderId); list.innerHTML = rows.map(bubble).join('') || `<p class="muted">${t('no_messages')}</p>`; list.scrollTop = list.scrollHeight; } catch (e) { /* ignore */ }
    }
    const send = async () => {
      const inp = document.getElementById('chat-in'); const body = inp.value.trim(); if (!body) return;
      inp.value = ''; try { await api('/messages/order/' + orderId, { method: 'POST', body: JSON.stringify({ body }) }); await refresh(); } catch (e) { toast(e.message, 'bad'); }
    };
    document.getElementById('chat-send').onclick = send;
    document.getElementById('chat-in').addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
    await refresh();
    return m;
  }

  // ---- Buyer live-tracking map -----------------------------------------
  async function trackOrder(orderId, productName) {
    const m = modal({ title: (productName ? productName + ' — ' : '') + t('live_tracking'),
      html: `<div id="trk-map" style="height:300px;border-radius:12px;overflow:hidden;background:#eef2ee"></div><div class="muted" id="trk-eta" style="margin-top:8px;font-size:13px"></div>`,
      actions: [{ label: t('close') }] });
    const L = await loadLeaflet();
    let map = null, marker = null, dest = null;
    const etaEl = document.getElementById('trk-eta');
    async function tick() {
      let loc; try { loc = await api('/orders/' + orderId + '/location'); } catch (e) { return; }
      if (etaEl) etaEl.textContent = loc.arrived_dropoff ? t('arriving_now')
        : (loc.eta_from ? t('eta') + ' ' + fmtDate(loc.eta_from, true) : t('awaiting_driver'));
      const dc = ZONE_COORDS[loc.dropoff_zone] || ZONE_COORDS['Richards Bay'];
      if (L && document.getElementById('trk-map')) {
        if (!map) {
          map = L.map('trk-map', { scrollWheelZoom: false }).setView([dc.lat, dc.lng], 10);
          L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '&copy; OpenStreetMap', maxZoom: 16 }).addTo(map);
          dest = L.marker([dc.lat, dc.lng]).addTo(map).bindTooltip(t('destination'), { permanent: true, direction: 'top' });
        }
        if (loc.lat != null && loc.lng != null) {
          if (!marker) marker = L.circleMarker([loc.lat, loc.lng], { radius: 9, color: '#fff', weight: 2, fillColor: '#00BF63', fillOpacity: 1 }).addTo(map).bindTooltip(t('driver'), { permanent: true, direction: 'top' });
          else marker.setLatLng([loc.lat, loc.lng]);
          map.fitBounds(L.latLngBounds([[loc.lat, loc.lng], [dc.lat, dc.lng]]).pad(0.5), { maxZoom: 13 });
        }
      }
    }
    await tick();
    const iv = setInterval(() => { if (!document.body.contains(m.el)) { clearInterval(iv); return; } tick(); }, 8000);
    return m;
  }

  // ---- Driver GPS emitter (start on an active delivery) -----------------
  let _geoWatch = null, _geoOrder = null;
  function startDriverLocation(orderId) {
    stopDriverLocation();
    if (!navigator.geolocation) { toast(t('no_geo'), 'bad'); return; }
    _geoOrder = orderId;
    _geoWatch = navigator.geolocation.watchPosition(
      pos => { api('/deliveries/' + orderId + '/location', { method: 'POST', body: JSON.stringify({ lat: pos.coords.latitude, lng: pos.coords.longitude }) }).catch(() => {}); },
      () => {}, { enableHighAccuracy: true, maximumAge: 5000, timeout: 20000 });
  }
  function stopDriverLocation() {
    if (_geoWatch != null && navigator.geolocation) navigator.geolocation.clearWatch(_geoWatch);
    _geoWatch = null; _geoOrder = null;
  }

  // ---- 2FA by emailed code: turn on / off ----------------------------
  async function setup2FA(onChange) {
    const enabled = session.user && session.user.email_2fa_enabled;
    if (enabled) {
      return modal({ title: t('two_factor'), html: `<p class="muted">${t('twofa_on')}</p><div class="field"><label>${t('current_password')}</label><input id="d-pw" type="password" autocomplete="current-password"></div><div class="err" id="d-err"></div>`,
        actions: [{ label: t('cancel') }, { label: t('disable_2fa'), cls: 'danger', onClick: async () => {
          try { await api('/auth/2fa/disable', { method: 'POST', body: JSON.stringify({ password: document.getElementById('d-pw').value }) });
            if (session.user) { session.user.email_2fa_enabled = false; updateUser(session.user); } toast(t('twofa_disabled'), 'good'); onChange && onChange(); }
          catch (x) { document.getElementById('d-err').textContent = x.message; return false; } } }] });
    }
    let data; try { data = await api('/auth/2fa/start', { method: 'POST' }); } catch (e) { return toast(e.message, 'bad'); }
    return modal({ title: t('enable_2fa'),
      html: `<p class="muted">${t('twofa_explain')}</p><p class="muted">${t('code_sent_to', { e: esc(data.sent_to || '') })}</p>

             <div class="field"><input id="e-code" inputmode="numeric" maxlength="6" placeholder="123456" autocomplete="one-time-code" style="text-align:center;letter-spacing:4px;font-size:20px"></div><div class="err" id="e-err"></div>`,
      actions: [{ label: t('cancel') }, { label: t('verify'), cls: 'primary', onClick: async () => {
        const code = (document.getElementById('e-code').value || '').trim();
        if (!/^\d{6}$/.test(code)) { document.getElementById('e-err').textContent = t('code_6'); return false; }
        try { await api('/auth/2fa/enable', { method: 'POST', body: JSON.stringify({ code }) });
          if (session.user) { session.user.email_2fa_enabled = true; updateUser(session.user); } toast(t('twofa_enabled'), 'good'); onChange && onChange(); }
        catch (x) { document.getElementById('e-err').textContent = x.message; return false; } } }] });
  }

  // ---- Account status banner -------------------------------------------
  // Accounts are verified by the emailed code at registration. An admin can
  // flag an account (the reason is emailed); show that, or an older v0.8
  // "pending" review, to the person.
  async function verificationBanner(el) {
    if (!el) return;
    let st; try { st = await api('/me/verification'); } catch (e) { el.innerHTML = ''; return; }
    if (st.status === 'verified') { el.innerHTML = ''; return; }
    const flagged = st.status === 'flagged' || st.status === 'rejected';
    const what = { farmer: 'flag_effect_farmer', transport: 'flag_effect_driver', buyer: 'flag_effect_buyer' }[session.role] || 'flag_effect_buyer';
    el.innerHTML = `<div class="card" style="margin:10px 0;border-color:${flagged ? 'var(--danger)' : 'var(--warn)'}"><div class="row" style="align-items:flex-start">${icon('shield')}<div class="grow">
      <b>${flagged ? t('flagged_title') : t('verif_pending')}</b>
      <p class="muted" style="font-size:13.5px;margin:4px 0">${flagged ? `${t('verif_reason')}: “${esc(st.note || '')}”<br>${t(what)}` : t('verif_pending_old')}</p>
      ${flagged ? `<a class="btn sm ghost" href="../contact.html" target="_blank" rel="noopener">${t('contact_us')}</a>` : ''}</div></div></div>`;
  }

  // ---- Realtime (SSE or Quick Tunnel fallback) ---------------------------
  let _es = null, _rtOn = false, _rtTimer = null, _pollTimer = null, _pollSeen = null;
  // Normal/named Cloudflare tunnels support SSE. Quick Tunnel does not, so
  // use lightweight authenticated polling only for *.trycloudflare.com.
  function connectRealtime(onEvent) {
    if (!session.token) return;
    disconnectRealtime();
    _rtOn = true;
    if (/\.trycloudflare\.com$/i.test(location.hostname)) {
      async function poll() {
        if (!_rtOn || !session.token || document.hidden) return;
        try {
          const rows = await loadNotifications();
          if (!_rtOn || !Array.isArray(rows)) return;
          const next = new Set(rows.map(n => n.id));
          if (_pollSeen !== null) {
            // Server responds newest first. Present any new events oldest first.
            for (const n of rows.slice().reverse()) {
              if (!_pollSeen.has(n.id)) onEvent({ type: 'notification', kind: n.kind, title: n.title, body: n.body });
            }
          }
          _pollSeen = next;
        } catch (e) { /* offline; retry on the next interval */ }
      }
      poll();
      _pollTimer = setInterval(poll, 20000);
      return;
    }
    if (typeof EventSource === 'undefined') return;
    // The stream URL uses a short-lived ticket, not the account token.
    const handler = ev => { try { onEvent(JSON.parse(ev.data)); } catch (e) { /* ignore */ } };
    async function open() {
      if (!_rtOn || !session.token) return;
      let ticket;
      try { ticket = (await api('/realtime/ticket', { method: 'POST' })).ticket; }
      catch (e) { _rtTimer = setTimeout(open, 15000); return; }
      if (!_rtOn) return;
      try { _es = new EventSource(API_BASE + '/realtime/stream?ticket=' + encodeURIComponent(ticket)); }
      catch (e) { _rtTimer = setTimeout(open, 15000); return; }
      ['notification', 'message', 'location'].forEach(tp => _es.addEventListener(tp, handler));
      _es.onerror = () => { if (_es) { _es.close(); _es = null; } if (_rtOn) _rtTimer = setTimeout(open, 4000); };
    }
    open();
  }
  function startRealtimeNotifications() {
    try {
      connectRealtime(ev => {
        if (ev.type === 'message') toast((ev.sender_name ? ev.sender_name + ': ' : '') + (ev.body || ''), '');
        else if (ev.type === 'notification') toast(ev.title || '', '');
        window.dispatchEvent(new CustomEvent('agrilink:rt', { detail: ev }));
      });
    } catch (e) { /* inbox and polling remain available */ }
  }
  function disconnectRealtime() {
    _rtOn = false;
    if (_rtTimer) { clearTimeout(_rtTimer); _rtTimer = null; }
    if (_pollTimer) { clearInterval(_pollTimer); _pollTimer = null; }
    _pollSeen = null;
    if (_es) { _es.close(); _es = null; }
  }

  // ---------------------------------------------------------------- staleness
  // Each app's render() calls AL.beginRoute() once per navigation; a route
  // handler that awaits a fetch can call AL.stale(token) afterwards to check
  // whether the person has since navigated elsewhere, and skip the DOM write
  // if so (otherwise it would write into a view that's no longer on screen).
  let _routeToken = 0;
  function beginRoute() { return ++_routeToken; }
  function stale(token) { return token !== _routeToken; }

  // Shared, lightweight route transitions (v0.9.3).
  //  * re-rendering the SAME route (after an action) keeps the scroll position
  //  * a new section starts at the top
  //  * going BACK restores where you were (e.g. product -> back to the grid)
  //  * a short opacity fade only - no lingering transform, so fixed/sticky
  //    children and scrolling stay on the compositor
  try { if ('scrollRestoration' in history) history.scrollRestoration = 'manual'; } catch (e) { /* old browser */ }
  let _lastRoute = null, _pendingRestore = null;
  const _scrollMem = {}, _navStack = [];
  function prepareRoute(view, routeKey) {
    routeKey = routeKey || '';
    if (_lastRoute === routeKey) { _pendingRestore = null; return; }
    if (_lastRoute !== null) _scrollMem[_lastRoute] = window.scrollY;
    const isBack = _navStack.length >= 2 && _navStack[_navStack.length - 2] === routeKey;
    if (isBack) _navStack.pop(); else { _navStack.push(routeKey); if (_navStack.length > 30) _navStack.shift(); }
    const previousSection = (_lastRoute || '').replace(/^#\//, '').split(/[/?]/)[0];
    const nextSection = routeKey.replace(/^#\//, '').split(/[/?]/)[0];
    _lastRoute = routeKey;
    _pendingRestore = isBack && _scrollMem[routeKey] != null ? _scrollMem[routeKey] : null;
    if (_pendingRestore == null && previousSection !== nextSection) window.scrollTo(0, 0);
    if (view && !REDUCED_MOTION) {
      view.classList.remove('route-enter');
      void view.offsetWidth; // restart the animation on consecutive page changes
      view.classList.add('route-enter');
    }
  }
  function markNavigation(token) {
    // Only show the loading line if the page takes more than 150 ms - a flash
    // of it on every fast navigation reads as flicker.
    const timer = setTimeout(() => { if (!stale(token)) document.body.classList.add('route-loading'); }, 150);
    return () => {
      clearTimeout(timer);
      if (stale(token)) return;
      syncTitle();
      document.body.classList.remove('route-loading');
      if (_pendingRestore != null) {
        const y = _pendingRestore; _pendingRestore = null;
        requestAnimationFrame(() => window.scrollTo(0, y));
      }
    };
  }
  // The page's own heading (.page-head) replaces the top-bar title, so a page
  // never shows its name twice ("Notification" above "Notifications").
  function syncTitle() {
    const v = document.getElementById('view');
    document.body.classList.toggle('has-page-head', !!(v && v.querySelector('.page-head')));
  }
  if (window.MutationObserver) {
    const hook = () => { const v = document.getElementById('view'); if (!v) return false;
      new MutationObserver(syncTitle).observe(v, { childList: true }); syncTitle(); return true; };
    if (!hook()) document.addEventListener('DOMContentLoaded', hook);
  }
  const REDUCED_MOTION = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  // ------------------------------------------------- cached GETs (v0.9.3)
  // Show the last copy of a list instantly, then refresh it in the background
  // and re-draw only if something changed. Removes the skeleton -> content
  // jump when moving between pages you've already visited.
  const _getCache = new Map();
  function cachedGet(path, draw, opts) {
    opts = opts || {};
    const hit = _getCache.get(path);
    if (hit) { try { draw(hit.data, true); } catch (e) { console.error(e); } }
    return api(path).then(data => {
      const json = JSON.stringify(data);
      // remember when each row was fetched, so a countdown drawn from the cache later is still right
      const at = Date.now(); if (Array.isArray(data)) data.forEach(x => { if (x && typeof x === 'object') Object.defineProperty(x, '_at', { value: at, enumerable: false }); });
      _getCache.set(path, { data, json, at: Date.now() });
      if (!hit || hit.json !== json) draw(data, false);
      return data;
    }).catch(e => { if (!hit) throw e; return hit.data; });
  }
  function dropCache(prefix) { for (const k of [..._getCache.keys()]) if (!prefix || k.startsWith(prefix)) _getCache.delete(k); }

  // Listing photos: the small server-made thumbnail for cards and lists.
  function thumbUrl(path) {
    if (!path) return '';
    return API_BASE + path + (path.includes('?') ? '&' : '?') + 'thumb=1';
  }

  // ------------------------------------------------- live countdowns (v0.9.3)
  // Orders carry seconds_left (computed on the server, so a phone with the
  // wrong clock still counts correctly) and total_seconds. One ticker updates
  // every visible timer once a second.
  addDict('en', {
    cd_pay: 'Pay within', cd_buyer_farmer: 'Farmer must approve within', cd_buyer_driver: 'A driver must accept within',
    cd_farmer_farmer: 'Approve within', cd_farmer_driver: 'A driver must accept within', cd_driver_driver: 'Accept within',
    cd_up: 'Time is up - cancelling and refunding…', cd_hint_farmer: 'Not approved in time = cancelled and the buyer refunded. Reminders come at 10 and 5 minutes left.',
    cd_hint_driver: 'Not accepted in time = cancelled and the buyer refunded.', cd_hint_buyer: 'If time runs out the order is cancelled and you are refunded.',
  });
  addDict('zu', {
    cd_pay: 'Khokha phakathi kwe', cd_buyer_farmer: 'Umlimi kufanele avume phakathi kwe', cd_buyer_driver: 'Umshayeli kufanele amukele phakathi kwe',
    cd_farmer_farmer: 'Vuma phakathi kwe', cd_farmer_driver: 'Umshayeli kufanele amukele phakathi kwe', cd_driver_driver: 'Yamukela phakathi kwe',
    cd_up: 'Isikhathi siphelile - kuyakhanselwa futhi imali iyabuyiselwa…',
  });
  function countdownHtml(o, viewer) {
    if (o == null || o.seconds_left == null || !o.waiting_on) return '';
    const end = (o._at || Date.now()) + o.seconds_left * 1000, total = o.total_seconds || 900, who = o.waiting_on;
    const key = who === 'payment' ? 'cd_pay' : `cd_${viewer}_${who}`;
    const hint = viewer === 'farmer' && who === 'farmer' ? 'cd_hint_farmer' : viewer === 'driver' ? 'cd_hint_driver' : viewer === 'buyer' && who !== 'payment' ? 'cd_hint_buyer' : '';
    return `<div class="cd" data-cd-end="${end}" data-cd-total="${total}" role="timer" aria-live="off">
      <div class="cd-row">${icon('clock', 'sm')}<span class="cd-txt">${esc(t(key))}</span><b class="cd-time">--:--</b></div>
      <div class="cd-bar"><i></i></div>${hint ? `<div class="cd-hint">${esc(t(hint))}</div>` : ''}</div>`;
  }
  function _tickCountdowns() {
    if (document.hidden) return;
    const now = Date.now();
    document.querySelectorAll('.cd[data-cd-end]').forEach(el => {
      const left = Math.max(0, +el.dataset.cdEnd - now), total = (+el.dataset.cdTotal || 900) * 1000;
      const s = Math.ceil(left / 1000), mm = Math.floor(s / 60), ss = s % 60;
      const time = el.querySelector('.cd-time'), bar = el.querySelector('.cd-bar i');
      const label = left > 0 ? `${mm}:${String(ss).padStart(2, '0')}` : '0:00';
      if (time && time.textContent !== label) time.textContent = label;   // unchanged text = no DOM mutation
      if (bar) bar.style.transform = `scaleX(${Math.max(0, Math.min(1, left / total)).toFixed(4)})`;
      el.classList.toggle('warn', left > 0 && left <= 300000 && left > 120000);
      el.classList.toggle('danger', left > 0 && left <= 120000);
      if (left <= 0 && !el.dataset.cdDone) {
        el.dataset.cdDone = '1'; el.classList.add('up');
        const txt = el.querySelector('.cd-txt'); if (txt) txt.textContent = t('cd_up');
        window.dispatchEvent(new CustomEvent('agrilink:deadline'));
      }
    });
  }
  setInterval(_tickCountdowns, 1000);
  // Paint new timers straight away instead of waiting up to a second.
  if (window.MutationObserver) {
    let queued = false;
    new MutationObserver(() => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; _tickCountdowns(); }); } })
      .observe(document.documentElement, { childList: true, subtree: true });
  }

  // ------------------------------------------------------ live weather (v0.9.4)
  // Current conditions for where the person actually is: the browser's location
  // when they allow it, otherwise the centre of their AgriLink zone. Data from
  // Open-Meteo (free, no key); place name from BigDataCloud's free client lookup,
  // falling back to the nearest KZN zone. Refreshed every 10 minutes.
  addDict('en', {
    wx_title: 'Weather', wx_now: 'Right now', wx_feels: 'Feels like', wx_humidity: 'Humidity', wx_wind: 'Wind', wx_rain: 'Rain',
    wx_next_hours: 'Next hours', wx_days: 'Next 3 days', wx_uv: 'UV', wx_updated: 'Updated {t}', wx_refresh: 'Refresh',
    wx_using_gps: 'Using your current location', wx_using_zone: 'Using your zone ({z}) - allow location for weather where you are',
    wx_use_location: 'Use my location', wx_denied: 'Location is blocked for this site - allow it in your browser settings, or we use your zone.',
    wx_offline: 'Weather is unavailable right now (no internet connection).', wx_tip: 'Tip',
    wc_0: 'Clear', wc_1: 'Mostly clear', wc_2: 'Partly cloudy', wc_3: 'Cloudy', wc_45: 'Fog', wc_51: 'Drizzle', wc_61: 'Rain', wc_65: 'Heavy rain',
    wc_80: 'Showers', wc_95: 'Thunderstorm', wc_71: 'Snow',
    tip_farmer_rain: 'Rain expected - harvest and cover produce early, and keep listings stored dry.',
    tip_farmer_hot: 'Hot day - keep harvested produce shaded or cool; freshness drops faster in the heat.',
    tip_farmer_wind: 'Strong wind - secure shade nets and covers.', tip_farmer_ok: 'Good conditions for harvesting and listing fresh produce.',
    tip_driver_rain: 'Rain on the roads - allow extra time and keep produce covered in the vehicle.',
    tip_driver_hot: 'Hot day - keep perishable deliveries shaded and deliver them first.', tip_driver_storm: 'Thunderstorms - drive carefully and check in with buyers if you are delayed.',
    tip_driver_ok: 'Good driving conditions.',
    tip_buyer_hot: 'Hot day - refrigerate fresh produce as soon as it arrives.', tip_buyer_rain: 'Rainy - deliveries may take a little longer.',
    tip_buyer_ok: 'Fresh produce is best stored cool and dry.',
  });
  addDict('zu', {
    wx_title: 'Isimo sezulu', wx_now: 'Manje', wx_feels: 'Kuzwakala sengathi', wx_humidity: 'Umswakama', wx_wind: 'Umoya', wx_rain: 'Imvula',
    wx_next_hours: 'Amahora alandelayo', wx_days: 'Izinsuku ezi-3 ezizayo', wx_use_location: 'Sebenzisa indawo yami', wx_refresh: 'Vuselela',
    wc_0: 'Kusile', wc_1: 'Kusile kakhulu', wc_2: 'Amafu athile', wc_3: 'Kunamafu', wc_45: 'Inkungu', wc_51: 'Ukukhemeza', wc_61: 'Imvula', wc_65: 'Imvula enamandla',
    wc_80: 'Izihlambi', wc_95: 'Isiphepho sokuduma', wc_71: 'Iqhwa',
  });
  P.storm = '<path d="M7 15a4 4 0 0 1-.5-7.97A6 6 0 0 1 18 6.5 4.3 4.3 0 0 1 17.5 15z"/><path d="M12 14l-2 4h3l-2 4"/>';
  P.fog = '<path d="M7 12a4 4 0 0 1-.5-7.97A6 6 0 0 1 18 3.5 4.3 4.3 0 0 1 17.5 12z"/><path d="M4 16h16M6 20h12"/>';
  P.moon = '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>';
  const wcKey = c => c >= 95 ? 95 : c >= 80 ? 80 : c >= 71 && c <= 77 ? 71 : c >= 65 ? 65 : c >= 61 ? 61 : c >= 51 ? 51 : c >= 45 ? 45 : c >= 3 ? 3 : c;
  const wcIcon = (c, day) => c >= 95 ? 'storm' : c >= 51 ? 'rain' : c >= 45 ? 'fog' : c >= 3 ? 'cloud' : c === 2 ? 'cloud' : (day === 0 ? 'moon' : 'sun');
  const LS_GEO = 'agrilink_geo';
  const lsGet = k => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } };
  const lsSet = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } };
  function nearestZone(lat, lng) {
    let best = null, bd = Infinity;
    for (const [z, c] of Object.entries(ZONE_COORDS)) { const d = (c.lat - lat) ** 2 + (c.lng - lng) ** 2; if (d < bd) { bd = d; best = z; } }
    return best;
  }
  function askPosition() {
    return new Promise(res => {
      if (!navigator.geolocation || window.isSecureContext === false) return res({ error: 'unavailable' });
      navigator.geolocation.getCurrentPosition(
        p => res({ lat: p.coords.latitude, lng: p.coords.longitude }),
        e => res({ error: e.code === 1 ? 'denied' : 'unavailable' }),
        { enableHighAccuracy: false, timeout: 9000, maximumAge: 15 * 60000 });
    });
  }
  async function placeName(lat, lng) {
    try {
      const r = await fetch(`https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${lat}&longitude=${lng}&localityLanguage=en`);
      if (r.ok) { const j = await r.json(); const n = j.locality || j.city || j.principalSubdivision; if (n) return n; }
    } catch (e) { /* offline or blocked */ }
    return nearestZone(lat, lng);
  }
  // Where to get weather for: live GPS (if allowed) -> last known GPS -> zone
  async function wxPlace(prompt) {
    const saved = lsGet(LS_GEO);
    const fresh = saved && saved.lat && Date.now() - saved.at < 20 * 60000;
    if (fresh && !prompt) return { ...saved, source: 'gps' };
    if (prompt || !saved || saved.lat) {
      const pos = await askPosition();
      if (!pos.error) {
        const label = (saved && saved.lat && Math.abs(saved.lat - pos.lat) + Math.abs(saved.lng - pos.lng) < 0.02 && saved.label) || await placeName(pos.lat, pos.lng);
        const geo = { lat: pos.lat, lng: pos.lng, label, at: Date.now() }; lsSet(LS_GEO, geo);
        return { ...geo, source: 'gps' };
      }
      if (pos.error === 'denied') lsSet(LS_GEO, { denied: true, at: Date.now() });
      if (saved && saved.lat) return { ...saved, source: 'gps' };
      const zone = (session.user && session.user.zone) || 'Richards Bay', c = ZONE_COORDS[zone] || ZONE_COORDS['Richards Bay'];
      return { lat: c.lat, lng: c.lng, label: zone, source: 'zone', denied: pos.error === 'denied' };
    }
    const zone = (session.user && session.user.zone) || 'Richards Bay', c = ZONE_COORDS[zone] || ZONE_COORDS['Richards Bay'];
    return { lat: c.lat, lng: c.lng, label: zone, source: 'zone', denied: !!(saved && saved.denied) };
  }
  let _wx = null, _wxAt = 0, _wxBusy = null;
  async function liveWeather(force, prompt) {
    if (_wx && !force && Date.now() - _wxAt < 10 * 60000) return _wx;
    if (_wxBusy && !prompt) return _wxBusy;
    _wxBusy = (async () => {
      const place = await wxPlace(prompt);
      const url = `https://api.open-meteo.com/v1/forecast?latitude=${place.lat.toFixed(3)}&longitude=${place.lng.toFixed(3)}` +
        '&current=temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m,is_day' +
        '&hourly=temperature_2m,precipitation_probability,weather_code,is_day&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max' +
        '&timezone=auto&forecast_days=3&wind_speed_unit=kmh';
      const r = await fetch(url); if (!r.ok) throw new Error('weather ' + r.status);
      const j = await r.json(), c = j.current;
      const nowIdx = Math.max(0, j.hourly.time.findIndex(x => x >= c.time.slice(0, 13)));
      _wx = {
        place, at: Date.now(),
        now: { temp: Math.round(c.temperature_2m), feels: Math.round(c.apparent_temperature), humidity: c.relative_humidity_2m, wind: Math.round(c.wind_speed_10m),
               rain: c.precipitation, code: c.weather_code, icon: wcIcon(c.weather_code, c.is_day), text: t('wc_' + wcKey(c.weather_code)) },
        hours: j.hourly.time.slice(nowIdx + 1, nowIdx + 9).map((tm, i) => ({ time: tm.slice(11, 16), temp: Math.round(j.hourly.temperature_2m[nowIdx + 1 + i]),
               pop: j.hourly.precipitation_probability[nowIdx + 1 + i], icon: wcIcon(j.hourly.weather_code[nowIdx + 1 + i], j.hourly.is_day[nowIdx + 1 + i]) })),
        days: j.daily.time.map((d, i) => ({ date: d, max: Math.round(j.daily.temperature_2m_max[i]), min: Math.round(j.daily.temperature_2m_min[i]),
               pop: j.daily.precipitation_probability_max[i], uv: j.daily.uv_index_max[i], icon: wcIcon(j.daily.weather_code[i], 1), text: t('wc_' + wcKey(j.daily.weather_code[i])) })),
      };
      _wxAt = Date.now();
      window.dispatchEvent(new CustomEvent('agrilink:weather', { detail: _wx }));
      return _wx;
    })();
    try { return await _wxBusy; } finally { _wxBusy = null; }
  }
  function wxTip(w, role) {
    const rainSoon = w.now.code >= 51 || w.hours.slice(0, 6).some(h => h.pop >= 60), hot = w.now.temp >= 30 || (w.days[0] && w.days[0].max >= 32);
    const storm = w.now.code >= 95, windy = w.now.wind >= 35;
    if (role === 'farmer') return t(rainSoon ? 'tip_farmer_rain' : hot ? 'tip_farmer_hot' : windy ? 'tip_farmer_wind' : 'tip_farmer_ok');
    if (role === 'transport') return t(storm ? 'tip_driver_storm' : rainSoon ? 'tip_driver_rain' : hot ? 'tip_driver_hot' : 'tip_driver_ok');
    return t(hot ? 'tip_buyer_hot' : rainSoon ? 'tip_buyer_rain' : 'tip_buyer_ok');
  }
  function weatherModal(role) {
    const m = modal({ title: t('wx_title'), html: '<div id="wxm"><div class="skel" style="height:180px"></div></div>', actions: [{ label: t('close') }] });
    const draw = w => {
      const box = m.el.querySelector('#wxm'); if (!box) return;
      const dayName = d => { const dt = new Date(d + 'T12:00:00'), td = new Date(); return dt.toDateString() === td.toDateString() ? t('today') : dt.toDateString() === new Date(td.getTime() + 864e5).toDateString() ? t('tomorrow') : dt.toLocaleDateString('en-ZA', { weekday: 'short' }); };
      box.innerHTML = `<div class="wx-now">${icon(w.now.icon, 'xl')}<div><div class="wx-temp">${w.now.temp}°C</div><div><b>${esc(w.now.text)}</b> · ${t('wx_feels')} ${w.now.feels}°</div>
          <div class="muted">${icon('pin', 'sm')} ${esc(w.place.label || '')}</div></div></div>
        <div class="wx-stats"><div><small>${t('wx_humidity')}</small><b>${w.now.humidity}%</b></div><div><small>${t('wx_wind')}</small><b>${w.now.wind} km/h</b></div><div><small>${t('wx_rain')}</small><b>${w.now.rain} mm</b></div></div>
        <div class="wx-tip">${icon('leaf', 'sm')} ${esc(wxTip(w, role))}</div>
        <div class="lbl" style="margin-top:12px">${t('wx_next_hours')}</div>
        <div class="wx-hours">${w.hours.map(h => `<div><small>${h.time}</small>${icon(h.icon, 'sm')}<b>${h.temp}°</b><small class="pop">${h.pop ?? 0}%</small></div>`).join('')}</div>
        <div class="lbl" style="margin-top:12px">${t('wx_days')}</div>
        ${w.days.map(d => `<div class="wx-day"><span>${dayName(d.date)}</span>${icon(d.icon, 'sm')}<span class="grow">${esc(d.text)}</span><span class="muted">${d.pop ?? 0}% ${t('wx_rain').toLowerCase()}</span><b>${d.max}° / ${d.min}°</b></div>`).join('')}
        <div class="wx-src">${w.place.source === 'gps' ? t('wx_using_gps') : (w.place.denied ? t('wx_denied') : t('wx_using_zone', { z: esc(w.place.label) }))}
          · ${t('wx_updated', { t: new Date(w.at).toLocaleTimeString('en-ZA', { hour: '2-digit', minute: '2-digit' }) })}</div>
        <div class="row" style="margin-top:8px;flex-wrap:wrap">${w.place.source === 'gps' ? '' : `<button class="btn sm" id="wxLoc">${icon('pin', 'sm')} ${t('wx_use_location')}</button>`}<button class="btn sm ghost" id="wxRef">${icon('refresh', 'sm')} ${t('wx_refresh')}</button></div>`;
      const loc = box.querySelector('#wxLoc'); if (loc) loc.onclick = () => { box.innerHTML = '<div class="skel" style="height:180px"></div>'; liveWeather(true, true).then(draw).catch(fail); };
      box.querySelector('#wxRef').onclick = () => { box.innerHTML = '<div class="skel" style="height:180px"></div>'; liveWeather(true).then(draw).catch(fail); };
    };
    const fail = () => { const box = m.el.querySelector('#wxm'); if (box) box.innerHTML = `<p class="muted">${t('wx_offline')}</p>`; };
    liveWeather().then(draw).catch(fail);
  }
  // A small "☀ 24° Eshowe" button in the top bar; tap for details.
  function mountWeather(role) {
    const top = document.querySelector('.main-top'); if (!top) return;
    let chip = document.getElementById('wxChip');
    if (!chip) {
      chip = document.createElement('button'); chip.id = 'wxChip'; chip.className = 'wx-chip'; chip.type = 'button';
      const lang = document.getElementById('langHost'); top.insertBefore(chip, lang || top.lastElementChild);
      const paint = w => { chip.innerHTML = `${icon(w.now.icon, 'sm')}<b>${w.now.temp}°</b><span class="wx-place">${esc(w.place.label || '')}</span>`; chip.title = `${w.now.text} · ${w.place.label}`; };
      window.addEventListener('agrilink:weather', e => paint(e.detail));
      const load = force => liveWeather(force).then(paint).catch(() => { chip.innerHTML = `${icon('cloud', 'sm')}<b>--°</b>`; });
      chip.innerHTML = `${icon('cloud', 'sm')}<b>…</b>`;
      load(false);
      setInterval(() => { if (!document.hidden) load(true); }, 10 * 60000);
      document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - _wxAt > 10 * 60000) load(true); });
    }
    chip.setAttribute('aria-label', t('wx_title'));
    chip.onclick = () => weatherModal(role);
  }

  // ------------------------------------------------------ voice search (v0.9.3)
  addDict('en', {
    voice_search: 'Voice search', voice_listening: 'Listening… say a product, e.g. “tomatoes in Eshowe”', voice_heard: 'You said', voice_stop: 'Stop listening',
    mic_unavailable: 'Voice search isn’t supported in this browser - try Chrome, Edge or Safari, or type instead.',
    mic_https: 'Voice search needs a secure (https://) address or localhost. Open AgriLink on localhost or over HTTPS to use the microphone.',
    mic_denied: 'Microphone access is blocked. Allow the microphone for this site in your browser settings, then try again.',
    mic_nospeech: 'Didn’t catch that - tap the microphone and speak again.', mic_network: 'Voice search needs an internet connection.',
    mic_nomic: 'No microphone was found on this device.',
  });
  addDict('zu', {
    voice_search: 'Sesha ngezwi', voice_listening: 'Ngiyalalela… isho umkhiqizo, isib. “utamatisi e-Eshowe”', voice_heard: 'Uthe',
    mic_unavailable: 'Ukusesha ngezwi akusekelwa yileli bhrawuza - zama i-Chrome, Edge noma i-Safari, noma uthayiphe.',
    mic_https: 'Ukusesha ngezwi kudinga ikheli elivikelekile (https://) noma i-localhost.',
    mic_denied: 'I-microphone ivinjiwe. Vumela i-microphone kulesi siza bese uzama futhi.', mic_nospeech: 'Angizwanga - thepha i-microphone ukhulume futhi.',
    mic_network: 'Ukusesha ngezwi kudinga i-inthanethi.', mic_nomic: 'Ayikho i-microphone kule divayisi.',
  });
  let _activeRec = null;
  function voiceSupported() { return !!(window.SpeechRecognition || window.webkitSpeechRecognition) && window.isSecureContext !== false; }
  // Wire a mic button to an input. onFinal(alternatives[]) gets the recognised
  // phrases, best first. The input shows what is heard while you speak.
  function attachVoice(btn, input, onFinal) {
    if (!btn) return;
    btn.setAttribute('aria-label', t('voice_search')); btn.title = t('voice_search'); btn.setAttribute('aria-pressed', 'false');
    btn.onclick = () => {
      if (_activeRec) { try { _activeRec.stop(); } catch (e) { /* already stopped */ } return; }
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (window.isSecureContext === false) return toast(t('mic_https'), 'bad');
      if (!SR) return toast(t('mic_unavailable'), 'bad');
      const before = input ? input.value : '', ph = input ? input.placeholder : '';
      let triedEnglish = lang !== 'zu', gotFinal = false, safety = null;
      const start = (code) => {
        const r = new SR();
        r.lang = code; r.interimResults = true; r.maxAlternatives = 3; r.continuous = false;
        r.onstart = () => {
          _activeRec = r; btn.classList.add('listening'); btn.setAttribute('aria-pressed', 'true'); btn.title = t('voice_stop');
          if (input) { input.placeholder = t('voice_listening'); input.value = ''; input.classList.add('interim'); }
          safety = setTimeout(() => { try { r.stop(); } catch (e) { /* ignore */ } }, 10000);
        };
        r.onresult = ev => {
          let interim = '';
          for (let i = ev.resultIndex; i < ev.results.length; i++) {
            const res = ev.results[i];
            if (res.isFinal) {
              gotFinal = true;
              const alts = Array.from(res).map(a => (a.transcript || '').trim()).filter(Boolean);
              if (input) { input.value = alts[0] || ''; input.classList.remove('interim'); }
              try { r.stop(); } catch (e) { /* ignore */ }
              if (alts.length) onFinal(alts);
            } else interim += res[0].transcript;
          }
          if (!gotFinal && input) input.value = interim;
        };
        r.onerror = ev => {
          const e = ev.error;
          if (e === 'language-not-supported' && !triedEnglish) { triedEnglish = true; cleanup(); start('en-ZA'); return; }
          const msg = { 'not-allowed': 'mic_denied', 'service-not-allowed': 'mic_denied', 'no-speech': 'mic_nospeech', network: 'mic_network', 'audio-capture': 'mic_nomic' }[e];
          if (msg) toast(t(msg), e === 'no-speech' ? '' : 'bad');
        };
        r.onend = () => { cleanup(); if (!gotFinal && input) input.value = before; };
        try { r.start(); } catch (e) { cleanup(); toast(t('mic_unavailable'), 'bad'); }
      };
      const cleanup = () => {
        clearTimeout(safety); _activeRec = null;
        btn.classList.remove('listening'); btn.setAttribute('aria-pressed', 'false'); btn.title = t('voice_search');
        if (input) { input.placeholder = ph; input.classList.remove('interim'); }
      };
      start(lang === 'zu' ? 'zu-ZA' : 'en-ZA');
    };
  }
  window.addEventListener('hashchange', () => { if (_activeRec) try { _activeRec.abort(); } catch (e) { /* ignore */ } });

  window.AL = {
    API_BASE, ASSETS, ZONES, ZONE_COORDS, icon, LEAF_GLOBE, t, addDict, applyI18n, setLang, onLang, langSelect, langSeg, get lang() { return lang; },
    session, initSession, setSession, updateUser, clearSession, api, esc, safeDataUrl, imageUrl, money, money0, fmtDate, timeAgo, initials, debounce, categoryIconName, topCategory,
    toast, modal, confirm: confirmBox, weather, weatherChip, mountAuth, toggleRow, zoneMap, loadLeaflet, drawer, sideNav, loadNotifications, NOTIF_ICON,
    openChat, trackOrder, startDriverLocation, stopDriverLocation, setup2FA, connectRealtime, startRealtimeNotifications, disconnectRealtime,
    V, flag, fmtDob, verificationBanner, sandboxBanner,
    wxIcon, beginRoute, stale, prepareRoute, markNavigation,
    cachedGet, dropCache, thumbUrl, countdownHtml, attachVoice, voiceSupported,
    liveWeather, mountWeather, weatherModal,
  };
})();
