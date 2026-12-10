/* Shared by the hub panel and the PC editor: how one key looks. */
(function () {
  const SPEAKER = '<path d="M11 5 6 9H2v6h4l5 4V5z"/>';
  const MONITOR = '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>';
  const ICONS = {
    mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
    micOff: '<path d="M2 2l20 20"/><path d="M18.89 13.23A7.1 7.1 0 0 0 19 12v-2"/><path d="M5 10v2a7 7 0 0 0 12 5"/><path d="M15 9.34V5a3 3 0 0 0-5.68-1.33"/><path d="M9 9v3a3 3 0 0 0 5.12 2.12"/><path d="M12 19v3"/>',
    volUp: SPEAKER + '<path d="M16 12h6"/><path d="M19 9v6"/>',
    volDown: SPEAKER + '<path d="M16 12h6"/>',
    vol: SPEAKER + '<path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>',
    volX: SPEAKER + '<path d="M22 9l-6 6"/><path d="M16 9l6 6"/>',
    playPause: '<path d="M4 5l9 7-9 7z"/><path d="M17 5v14"/><path d="M21 5v14"/>',
    play: '<path d="M6 4l14 8-14 8z"/>',
    next: '<path d="M5 4l10 8-10 8z"/><path d="M19 5v14"/>',
    prev: '<path d="M19 20 9 12l10-8z"/><path d="M5 19V5"/>',
    stop: '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    pause: '<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/>',
    keyboard: '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01M6 13h.01M18 13h.01M10 13h4M8 16h8"/>',
    globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    folder: '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>',
    app: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 9h18"/><path d="M7 6h.01M10 6h.01"/>',
    layers: '<path d="M12 2 2 7l10 5 10-5z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    moon: '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
    plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
    list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    eyeOff: '<path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"/><path d="M10.73 5.08A10.4 10.4 0 0 1 12 5c6.5 0 10 7 10 7a13.2 13.2 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.5 13.5 0 0 0 2 12s3.5 7 10 7a9.7 9.7 0 0 0 5.39-1.61"/><path d="M2 2l20 20"/>',
    monitor: MONITOR,
    monitorOff: MONITOR + '<path d="M2 2l20 20"/>',
    screenShare: MONITOR + '<path d="m9 10 3-3 3 3M12 7v6"/>',
    scissors: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.12 15.88M14.47 14.48 20 20M8.12 8.12 12 12"/>',
    activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    clipboard: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
    smile: '<circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/>',
    arrowLeft: '<path d="M19 12H5M12 19l-7-7 7-7"/>',
    arrowRight: '<path d="M5 12h14M12 5l7 7-7 7"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.6 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.6a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    sliders: '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
    type: '<path d="M4 7V4h16v3M9 20h6M12 4v16"/>',
    terminal: '<path d="m4 17 6-6-6-6M12 19h8"/>',
    lock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    headphones: '<path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/>',
    phoneOff: '<path d="M10.68 13.31a16 16 0 0 0 3.41 2.6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7 2 2 0 0 1 1.72 2v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.42 19.42 0 0 1-3.33-2.67m-2.67-3.34a19.79 19.79 0 0 1-3.07-8.63A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91"/><path d="M22 2 2 22"/>',
    hash: '<path d="M4 9h16M4 15h16M10 3 8 21M16 3l-2 18"/>',
    record: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4" fill="currentColor"/>',
    broadcast: '<circle cx="12" cy="12" r="2"/><path d="M16.24 7.76a6 6 0 0 1 0 8.49M7.76 16.24a6 6 0 0 1 0-8.49M19.07 4.93a10 10 0 0 1 0 14.14M4.93 19.07a10 10 0 0 1 0-14.14"/>',
    scene: '<path d="M4 11v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8H4z"/><path d="m4 11-.88-2.87a2 2 0 0 1 1.33-2.5l11.48-3.5a2 2 0 0 1 2.5 1.32l.87 2.87L4 11.01z"/><path d="m6.6 4.99 3.38 4.2M11.86 3.38l3.38 4.2"/>',
    rewind: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    camera: '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/>',
    video: '<path d="m22 8-6 4 6 4V8z"/><rect x="2" y="6" width="14" height="12" rx="2"/>',
    zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.09-3.09a2 2 0 0 0-2.82 0L6 21"/>',
    gamepad: '<path d="M6 12h4M8 10v4M15 13h.01M18 11h.01"/><rect x="2" y="6" width="20" height="12" rx="4"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    hand: '<path d="M18 11V6a2 2 0 0 0-4 0v5M14 10V4a2 2 0 0 0-4 0v6M10 10.5V6a2 2 0 0 0-4 0v8"/><path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15"/>',
    music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
    cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
    memory: '<path d="M6 19v-3M10 19v-3M14 19v-3M18 19v-3M8 11V9M16 11V9M12 11V9M2 15h20"/><path d="M2 7a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v1.1a2 2 0 0 0 0 3.84V17a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-5.06a2 2 0 0 0 0-3.84Z"/>',
    thermometer: '<path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
    hardDrive: '<path d="M22 12H2M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><path d="M6 16h.01M10 16h.01"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    chevron: '<path d="m9 18 6-6-6-6"/>',
    trash: '<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
    arrowUp: '<path d="M12 19V5M5 12l7-7 7 7"/>',
    arrowDown: '<path d="M12 5v14M19 12l-7 7-7-7"/>',
  };

  const COLORS = {
    red: '#ff6b70', orange: '#ff8f45', yellow: '#ffd25e', green: '#4cc38a',
    teal: '#2fc8b5', blue: '#6e8fff', purple: '#b07cf0', pink: '#f06bba',
  };

  const METRICS = {
    cpu: { name: 'CPU', icon: 'cpu', unit: '%' },
    ram: { name: 'RAM', icon: 'memory', unit: '%' },
    gpu: { name: 'GPU', icon: 'zap', unit: '%' },
    gpu_temp: { name: 'GPU 온도', icon: 'thermometer', unit: '°', max: 100 },
    vram: { name: 'VRAM', icon: 'memory', unit: '%' },
    net_down: { name: '다운로드', icon: 'download', unit: 'rate' },
    net_up: { name: '업로드', icon: 'upload', unit: 'rate' },
    disk: { name: 'C:', icon: 'hardDrive', unit: '%' },
  };

  // a default glyph colour per kind of action, so a deck reads at a glance
  function typeColor(a) {
    switch (a.type) {
      case 'mic_toggle': case 'mic_mute': case 'mic_unmute': return '#5ee0a0';
      case 'volume': case 'mute_toggle': return '#3fd6c4';
      case 'media': return '#ffa25e';
      case 'open': return /^steam:/i.test(a.target || '') ? '#9fb7d8' : '#7f9cff';
      case 'hotkey': return '#b9c3d6';
      case 'text': case 'command': return '#c9a6ff';
      case 'system': case 'focus': return '#9fb7d8';
      case 'discord_channel': return '#8c96ff';
      case 'obs': return ({ record_toggle: '#ff6b70', stream_toggle: '#ff6b70', scene: '#7f9cff' })[a.op] || '#d7dbe2';
      case 'multi': return '#ffd25e';
      case 'folder': return '#ffd25e';
      case 'monitor': return '#7fd1ae';
      case 'hub_web': return '#7f9cff';
      default: return '#cfd4dc';
    }
  }

  /** size square keys to fill `el` (a .deck-grid) like a Stream Deck */
  function fit(el, cols, rows) {
    const cs = getComputedStyle(el);
    const w = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const h = el.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    const g = 0.2; // gap as a share of a key
    const k = Math.max(24, Math.floor(Math.min(w / (cols + (cols - 1) * g), h / (rows + (rows - 1) * g))));
    el.style.setProperty('--k', k + 'px');
    el.style.setProperty('--gap', Math.round(k * g) + 'px');
    el.style.setProperty('--cols', cols);
    el.style.setProperty('--rows', rows);
  }

  const svg = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ICONS.app}</svg>`;
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const isUrl = (t) => /^[a-z][a-z0-9+.-]*:\/\//i.test(t || '');

  function rate(bps) {
    if (bps == null) return '—';
    if (bps >= 1048576) return (bps / 1048576).toFixed(bps >= 10485760 ? 0 : 1) + ' MB/s';
    if (bps >= 1024) return Math.round(bps / 1024) + ' KB/s';
    return Math.round(bps) + ' B/s';
  }

  function metricText(metric, sys) {
    const m = METRICS[metric] || {};
    const v = sys ? sys[metric] : undefined;
    if (v === undefined || v === null) {
      return { main: '—', sub: /gpu|vram/.test(metric) ? 'NVIDIA 없음' : '' };
    }
    if (m.unit === 'rate') return { main: rate(v), sub: '' };
    let sub = '';
    if (metric === 'ram' && sys.ram_total) sub = `${sys.ram_used.toFixed(1)} / ${sys.ram_total.toFixed(0)} GB`;
    if (metric === 'vram' && sys.vram_total) sub = `${sys.vram_used.toFixed(1)} / ${sys.vram_total.toFixed(0)} GB`;
    if (metric === 'disk' && sys.disk_free != null) sub = `${sys.disk_free.toFixed(0)} GB 남음`;
    if (metric === 'gpu' && sys.gpu_temp != null) sub = `${Math.round(sys.gpu_temp)}°C`;
    return { main: Math.round(v) + m.unit, sub };
  }

  function spark(values, max) {
    const vals = (values || []).filter((v) => typeof v === 'number');
    if (vals.length < 2) return '';
    const top = max || Math.max(1, ...vals) * 1.15;
    const n = vals.length;
    const pts = vals.map((v, i) => `${(i / (n - 1)) * 100},${40 - Math.min(1, v / top) * 38}`).join(' ');
    return `<svg class="spark" viewBox="0 0 100 40" preserveAspectRatio="none"><polygon points="0,40 ${pts} 100,40"/><polyline points="${pts}"/></svg>`;
  }

  function builtinIcon(a, st) {
    const obs = st.obs || {};
    switch (a.type) {
      case 'mic_toggle': return st.mic_muted ? 'micOff' : 'mic';
      case 'mic_mute': return 'micOff';
      case 'mic_unmute': return 'mic';
      case 'volume':
        if (a.set !== undefined && a.set !== '' && a.set !== null) return 'vol';
        return Number(a.step) < 0 ? 'volDown' : 'volUp';
      case 'mute_toggle': return st.muted ? 'volX' : 'vol';
      case 'media': return { play_pause: 'playPause', next: 'next', prev: 'prev', stop: 'stop' }[a.key] || 'playPause';
      case 'hotkey': return 'keyboard';
      case 'open': {
        const t = a.target || '';
        if (/^ms-settings:/i.test(t)) return 'settings';
        if (isUrl(t)) return /^steam:/i.test(t) ? 'gamepad' : 'globe';
        if (/[\\/]$/.test(t) || (/[\\/]/.test(t) && !/\.[a-z0-9]{2,4}$/i.test(t))) return 'folder';
        return 'app';
      }
      case 'text': return 'type';
      case 'command': return 'terminal';
      case 'system': return { lock: 'lock', sleep: 'moon', monitor_off: 'monitorOff' }[a.op] || 'monitor';
      case 'focus': return 'app';
      case 'discord_channel': return 'hash';
      case 'obs': return {
        record_toggle: 'record', record_pause: 'pause', stream_toggle: 'broadcast', scene: 'scene',
        mute: obs.muted && obs.muted[a.input] ? 'volX' : 'vol', source: 'eye', replay_save: 'rewind',
        replay_toggle: 'rewind', vcam_toggle: 'camera',
      }[a.op] || 'record';
      case 'multi': return 'list';
      case 'delay': return 'clock';
      case 'folder': return 'folder';
      case 'page': return 'layers';
      case 'pause_cast': return 'eyeOff';
      case 'hub_web': return 'globe';
      case 'monitor': return (METRICS[a.metric] || {}).icon || 'activity';
      default: return 'app';
    }
  }

  /** {alert, active, label, offline} for keys that show live state */
  function liveState(a, st) {
    const obs = st.obs || {};
    const out = {};
    if (a.type === 'mic_toggle' && st.mic_muted) { out.alert = true; out.label = '마이크 꺼짐'; }
    if (a.type === 'mute_toggle' && st.muted) { out.alert = true; out.label = '소리 꺼짐'; }
    if (a.type === 'obs') {
      if (!obs.connected) { out.offline = true; return out; }
      if (a.op === 'record_toggle' && obs.recording) { out.alert = true; out.label = obs.rec_paused ? '녹화 일시정지' : '녹화 중'; }
      if (a.op === 'record_pause' && obs.rec_paused) out.active = true;
      if (a.op === 'stream_toggle' && obs.streaming) { out.alert = true; out.label = '방송 중'; }
      if (a.op === 'scene' && a.scene && obs.scene === a.scene) out.active = true;
      if (a.op === 'mute' && obs.muted && obs.muted[a.input]) { out.alert = true; }
      if (a.op === 'source' && obs.visible && obs.visible[a.item] === false) out.dim = true;
      if (a.op === 'replay_toggle' && obs.replay) out.active = true;
      if (a.op === 'vcam_toggle' && obs.vcam) out.active = true;
    }
    return out;
  }

  /**
   * Fill `el` (a .key element) for `btn`.
   * ctx: { state, iconUrl(query) -> url, history: {metric: [..]}, emptyHTML }
   */
  function renderKey(el, btn, ctx) {
    ctx = ctx || {};
    const st = ctx.state || {};
    el.className = 'key';
    el.style.removeProperty('--accent');
    el.style.removeProperty('--tint');
    if (!btn) {
      el.classList.add('empty');
      el.innerHTML = ctx.emptyHTML || '';
      return;
    }
    const a = btn.action || {};
    const color = COLORS[btn.color] || (btn.color && btn.color.startsWith('#') ? btn.color : null) || typeColor(a);
    el.style.setProperty('--accent', color);
    el.style.setProperty('--tint', color + (btn.color ? '55' : '2e'));

    if (a.type === 'monitor') {
      const m = METRICS[a.metric] || { name: a.metric };
      const t = metricText(a.metric, st.sys);
      el.classList.add('mon');
      el.innerHTML = `${spark(ctx.history && ctx.history[a.metric], a.metric.startsWith('net') ? 0 : (m.max || 100))}`
        + `<div class="mon-top">${svg(m.icon || 'activity')}<span>${esc(btn.label || m.name)}</span></div>`
        + `<div class="mon-val">${esc(t.main)}</div>${t.sub ? `<div class="mon-sub">${esc(t.sub)}</div>` : ''}`;
      const v = st.sys && st.sys[a.metric];
      if (typeof v === 'number' && ((a.metric === 'gpu_temp' && v >= 80) || (!a.metric.startsWith('net') && a.metric !== 'gpu_temp' && v >= 90))) el.classList.add('alert');
      return;
    }

    const live = liveState(a, st);
    let label = btn.label || '';
    if (live.label) label = live.label;
    if (live.alert) el.classList.add('alert');
    if (live.active) el.classList.add('active');
    if (live.offline) el.classList.add('offline');
    if (live.dim) el.classList.add('dim');

    let icon;
    const ic = (btn.icon || '').trim();
    const fallback = esc((btn.label || '?').trim().charAt(0).toUpperCase() || '?');
    const img = (src) => `<img alt="" src="${esc(src)}" data-fallback="${fallback}">`;
    if (ic.startsWith('svg:')) {
      icon = svg(ic.slice(4));
    } else if (ic.startsWith('auto:') && ctx.iconUrl) {
      icon = img(ctx.iconUrl('t=' + encodeURIComponent(ic.slice(5))));
    } else if (ic.startsWith('steam:') && ctx.iconUrl) {
      icon = img(ctx.iconUrl('steam=' + encodeURIComponent(ic.slice(6))));
    } else if (ic === 'auto' && a.type === 'open' && ctx.iconUrl && !isUrl(a.target) && !/^ms-settings:/i.test(a.target || '')) {
      icon = img(ctx.iconUrl('t=' + encodeURIComponent(a.target)));
    } else if (/^(https?:)?\/\//i.test(ic) || ic.startsWith('/') || ic.startsWith('data:')) {
      icon = `<img alt="" src="${esc(ic)}">`;
    } else if (ic && ic !== 'auto') {
      icon = `<span class="glyph">${esc(ic)}</span>`;
    } else {
      icon = svg(builtinIcon(a, st));
    }

    let extra = '';
    const isVolume = a.type === 'volume' || a.type === 'mute_toggle';
    if (isVolume && typeof st.volume === 'number') {
      el.classList.add('has-meter');
      extra = `<div class="meter"><i style="width:${st.muted ? 0 : st.volume}%"></i></div>`
        + `<div class="badge">${st.muted ? '꺼짐' : st.volume}</div>`;
    }
    if (a.type === 'folder') extra += '<div class="corner">' + svg('chevron') + '</div>';
    if (a.type === 'multi') extra += `<div class="corner">${(a.steps || []).filter((s) => s.type !== 'delay').length}</div>`;
    if (a.hold) extra += '<div class="corner hold">HOLD</div>';

    if (!label) el.classList.add('nolabel');
    el.innerHTML = `<div class="ic">${icon}</div>${label ? `<div class="lb">${esc(label)}</div>` : ''}${extra}`;
    el.querySelectorAll('img[data-fallback]').forEach((im) => {
      im.addEventListener('error', () => {
        im.replaceWith(Object.assign(document.createElement('span'), { className: 'letter', textContent: im.dataset.fallback }));
      }, { once: true });
    });
  }

  /** what a key's look depends on, so a panel only redraws keys that changed */
  function signature(btn, st, history) {
    if (!btn) return 'empty';
    const a = btn.action || {};
    let live = '';
    if (a.type === 'mic_toggle') live = st.mic_muted;
    else if (a.type === 'volume' || a.type === 'mute_toggle') live = [st.volume, st.muted];
    else if (a.type === 'obs') live = JSON.stringify(liveState(a, st)) + (a.op === 'mute' ? JSON.stringify((st.obs || {}).muted) : '');
    else if (a.type === 'monitor') live = [st.sys && st.sys.t, a.metric];
    return JSON.stringify(btn) + '|' + live;
  }

  function youtubeEmbed(url) {
    const m = String(url).match(/(?:youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/|live\/)|youtu\.be\/)([\w-]{11})/);
    return m ? `https://www.youtube.com/embed/${m[1]}?autoplay=1&playsinline=1` : url;
  }

  window.Deck = { ICONS, COLORS, METRICS, fit, typeColor, svg, esc, isUrl, renderKey, builtinIcon, signature, metricText, spark, rate, youtubeEmbed };
})();
