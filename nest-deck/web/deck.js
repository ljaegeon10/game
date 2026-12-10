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
    minus: '<path d="M5 12h14"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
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
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
    cloud: '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
    cloudSun: '<path d="M12 2v2M4.93 4.93l1.41 1.41M20 12h2M19.07 4.93l-1.41 1.41M15.947 12.65a4 4 0 0 0-5.925-4.128"/><path d="M13 22H7a5 5 0 1 1 4.9-6H13a3 3 0 0 1 0 6Z"/>',
    cloudMoon: '<path d="M13 16a3 3 0 1 1 0 6H7a5 5 0 1 1 4.9-6Z"/><path d="M10.1 9A6 6 0 0 1 16 4a4.24 4.24 0 0 0 6 6 6 6 0 0 1-3 5.197"/>',
    cloudRain: '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M16 14v6M8 14v6M12 16v6"/>',
    cloudDrizzle: '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M8 19v1M8 14v1M16 19v1M16 14v1M12 21v1M12 16v1"/>',
    cloudSnow: '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M8 15h.01M8 19h.01M12 17h.01M12 21h.01M16 15h.01M16 19h.01"/>',
    cloudLightning: '<path d="M6 16.326A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 .5 8.973"/><path d="m13 12-3 5h4l-3 5"/>',
    cloudFog: '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M16 17H7M17 21H9"/>',
    wind: '<path d="M17.7 7.7a2.5 2.5 0 1 1 1.8 4.3H2M9.6 4.6A2 2 0 1 1 11 8H2M12.6 19.4A2 2 0 1 0 14 16H2"/>',
    droplet: '<path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5C6 11.1 5 13 5 15a7 7 0 0 0 7 7z"/>',
    calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    timer: '<path d="M10 2h4M12 14l3-3"/><circle cx="12" cy="14" r="8"/>',
    stopwatch: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2 2M10 2h4M19 6l1.5-1.5"/>',
    flag: '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><path d="M4 22v-7"/>',
    sticky: '<path d="M15.5 3H5a2 2 0 0 0-2 2v14c0 1.1.9 2 2 2h14a2 2 0 0 0 2-2V8.5L15.5 3Z"/><path d="M15 3v6h6"/>',
    home: '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
    palette: '<circle cx="13.5" cy="6.5" r="1.2"/><circle cx="17.5" cy="10.5" r="1.2"/><circle cx="8.5" cy="7.5" r="1.2"/><circle cx="6.5" cy="12.5" r="1.2"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.93 0 1.65-.75 1.65-1.69 0-.44-.18-.84-.44-1.13-.29-.29-.44-.65-.44-1.13a1.64 1.64 0 0 1 1.67-1.67h2c3.05 0 5.55-2.5 5.55-5.55C21.97 6.01 17.46 2 12 2z"/>',
    shuffle: '<path d="m18 14 4 4-4 4M18 2l4 4-4 4"/><path d="M2 18h1.97a4 4 0 0 0 3.3-1.7l5.45-8.6a4 4 0 0 1 3.3-1.7H22"/><path d="M2 6h1.97a4 4 0 0 1 3.3 1.7l.4.63M22 18h-6.03a4 4 0 0 1-3.3-1.7l-.4-.63"/>',
    repeat: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
    repeat1: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/><path d="M11 10h1v4"/>',
    fwd: '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M10 10h1v5M14 10h1v5"/>',
    back: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M10 10h1v5M14 10h1v5"/>',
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
      case 'volume': case 'mute_toggle': case 'audio_device': return '#3fd6c4';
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
      case 'music': case 'music_open': case 'nowplaying': return '#4cd28a';
      case 'clock': return '#e6eaf2';
      case 'calendar': return '#ff7b7b';
      case 'weather': return '#ffc94a';
      case 'timer': return '#ffb84d';
      case 'stopwatch': return '#5ee0c8';
      case 'dday': return '#f06bba';
      case 'note': return '#ffd25e';
      case 'home': return '#9fb7d8';
      case 'theme': return '#b07cf0';
      default: return '#cfd4dc';
    }
  }

  /** size square keys to fill `el` (a .deck-grid) like a Stream Deck */
  function fit(el, cols, rows) {
    const cs = getComputedStyle(el);
    const w = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const h = el.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    const g = parseFloat(cs.getPropertyValue('--gap-ratio')) || 0.2; // gap as a share of a key (theme)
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
      case 'music': {
        const np = st.np || {};
        if (a.op === 'play_pause') return np.title && np.playing ? 'pause' : 'play';
        if (a.op === 'repeat') return np.repeat === 1 ? 'repeat1' : 'repeat';
        if (a.op === 'skip') return Number(a.value) < 0 ? 'back' : 'fwd';
        return { next: 'next', prev: 'prev', shuffle: 'shuffle', play: 'play', pause: 'pause' }[a.op] || 'music';
      }
      case 'audio_device': {
        if (a.mode === 'menu') return 'sliders';
        const cur = a.flow === 'in' ? st.dev_in : st.dev_out;
        if (a.mode === 'set') return KIND_ICON[a.device_kind] || (a.flow === 'in' ? 'mic' : 'vol');
        if (a.mode === 'toggle') return audioSide(a, st) === 'b' ? 'headphones' : 'vol';
        return KIND_ICON[(cur || {}).kind] || 'vol';
      }
      case 'music_open': return 'list';
      case 'home': return 'home';
      case 'theme': return 'palette';
      case 'clock': return 'clock';
      case 'calendar': return 'calendar';
      case 'weather': return 'cloudSun';
      case 'nowplaying': return 'music';
      case 'timer': return 'timer';
      case 'stopwatch': return 'stopwatch';
      case 'dday': return 'flag';
      case 'note': return 'sticky';
      default: return 'app';
    }
  }

  const KIND_ICON = { headphones: 'headphones', speaker: 'vol', monitor: 'monitor', mic: 'mic' };
  /** which side of a speaker/earphone key is in use now: 'a', 'b' or '' (some other device) */
  function audioSide(a, st) {
    const cur = st.dev_out;
    if (!cur) return '';
    if (a.b && cur.id === a.b) return 'b';
    if (a.a && cur.id === a.a) return 'a';
    if (!a.b && cur.kind === 'headphones') return 'b';
    if (!a.a && cur.kind !== 'headphones') return 'a';
    return '';
  }

  /** {alert, active, label, offline} for keys that show live state */
  function liveState(a, st) {
    const obs = st.obs || {};
    const out = {};
    if (a.type === 'audio_device') {
      const cur = (a.flow === 'in' ? st.dev_in : st.dev_out) || null;
      if (a.mode === 'toggle') {
        const side = audioSide(a, st);
        out.label = side === 'b' ? (a.b_label || '이어폰') : side === 'a' ? (a.a_label || '스피커') : (cur ? cur.short : '');
        if (side === 'b') out.active = true;
      } else if (a.mode === 'set') {
        if (cur && a.device && cur.id === a.device) out.active = true;
        out.fallback = a.device_short || '';
      } else if (a.mode === 'cycle' && cur) {
        out.label = cur.short;
      }
    }
    if (a.type === 'mic_toggle' && st.mic_muted) { out.alert = true; out.label = '마이크 꺼짐'; }
    if (a.type === 'mute_toggle' && st.muted) { out.alert = true; out.label = '소리 꺼짐'; }
    if (a.type === 'music') {
      const np = st.np || {};
      if (a.op === 'shuffle' && np.shuffle) { out.active = true; out.label = '셔플 켜짐'; }
      if (a.op === 'repeat' && np.repeat) { out.active = true; out.label = np.repeat === 1 ? '한 곡 반복' : '전체 반복'; }
    }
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

    if (INFO.has(a.type)) {
      const w = infoKey(btn, a, st, ctx);
      el.classList.add('info', 'w-' + a.type, ...(w.cls || []));
      if (w.color && !btn.color) {
        el.style.setProperty('--accent', w.color);
        el.style.setProperty('--tint', w.color + '33');
      }
      el.innerHTML = w.html;
      return;
    }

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
    let label = btn.label || live.fallback || '';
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
  function signature(btn, st, key) {
    if (!btn) return 'empty';
    const a = btn.action || {};
    let live = '';
    if (a.type === 'mic_toggle') live = st.mic_muted;
    else if (a.type === 'volume' || a.type === 'mute_toggle') live = [st.volume, st.muted];
    else if (a.type === 'obs') live = JSON.stringify(liveState(a, st)) + (a.op === 'mute' ? JSON.stringify((st.obs || {}).muted) : '');
    else if (a.type === 'monitor') live = [st.sys && st.sys.t, a.metric];
    else if (a.type === 'audio_device') live = JSON.stringify([(st.dev_out || {}).id, (st.dev_in || {}).id]);
    else if (a.type === 'music') live = JSON.stringify([(st.np || {}).playing, (st.np || {}).title ? 1 : 0, (st.np || {}).shuffle, (st.np || {}).repeat]);
    else if (INFO.has(a.type)) live = infoSig(a, st, key);
    return JSON.stringify(btn) + '|' + live;
  }

  function youtubeEmbed(url) {
    url = String(url);
    const v = url.match(/(?:youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/|live\/)|youtu\.be\/)([\w-]{11})/);
    const list = (url.match(/[?&]list=([\w-]+)/) || [])[1];
    if (!/youtu\.?be/.test(url)) return url;
    if (v) return `https://www.youtube.com/embed/${v[1]}?autoplay=1&playsinline=1${list ? '&list=' + list : ''}`;
    if (list) return `https://www.youtube.com/embed/videoseries?list=${list}&autoplay=1&playsinline=1`;
    return url;
  }

  // ===========================================================================
  // themes
  // ===========================================================================
  const BASE = {
    '--page-bg': '#0b0c0f',
    '--ink': '#eceef2',
    '--ink-dim': '#8b919c',
    '--chrome': 'rgba(255,255,255,.06)',
    '--chrome-on': '#e6e8ec',
    '--chrome-on-ink': '#0b0c0f',
    '--plate-bg': 'radial-gradient(120% 140% at 50% -20%, #1a1c21 0%, #0a0b0d 55%, #050506 100%)',
    '--key-bg': 'linear-gradient(180deg, #17191d 0%, #0c0d10 100%)',
    '--key-empty': 'linear-gradient(180deg, #0e0f12, #08090b)',
    '--key-bezel': '#000',
    '--key-ring': 'rgba(255,255,255,.06)',
    '--key-hi': 'rgba(255,255,255,.14)',
    '--key-fg': '#fff',
    '--key-fg-dim': 'rgba(255,255,255,.66)',
    '--lb-shadow': '0 0 2px #000, 0 0 2px #000, 0 1px 3px #000, 0 0 6px rgba(0,0,0,.8)',
    '--glow': '35%',
    '--ic-filter': 'none',
    '--active-a': '#7d98ff',
    '--active-b': '#3f5fd8',
    '--active-c': '#1b2a6e',
  };
  const THEMES = {
    studio: { name: '스튜디오', vars: {} },
    oled: {
      name: 'OLED 블랙', vars: {
        '--page-bg': '#000', '--plate-bg': '#000', '--key-bg': 'linear-gradient(180deg,#0e0e0e,#050505)',
        '--key-empty': '#030303', '--key-ring': 'rgba(255,255,255,.09)', '--key-hi': 'rgba(255,255,255,.08)', '--glow': '20%',
      },
    },
    midnight: {
      name: '미드나잇', vars: {
        '--page-bg': '#060a17', '--plate-bg': 'radial-gradient(120% 140% at 50% -20%, #1b2850 0%, #0b1127 55%, #050814 100%)',
        '--key-bg': 'linear-gradient(180deg,#18234a 0%,#0b1129 100%)', '--key-empty': 'linear-gradient(180deg,#0c1226,#070b18)',
        '--key-ring': 'rgba(140,170,255,.13)', '--key-hi': 'rgba(170,195,255,.18)', '--ink-dim': '#8d98b8',
        '--active-a': '#8fb0ff', '--active-b': '#4467e0', '--active-c': '#1a2a72',
      },
    },
    neon: {
      name: '네온', vars: {
        '--page-bg': '#07050d', '--plate-bg': 'radial-gradient(120% 140% at 50% -20%, #22113d 0%, #0c0718 55%, #05030a 100%)',
        '--key-bg': 'linear-gradient(180deg,#170d29 0%,#09060f 100%)', '--key-empty': 'linear-gradient(180deg,#0d0818,#06040b)',
        '--key-ring': 'rgba(190,120,255,.28)', '--key-hi': 'rgba(220,170,255,.16)', '--glow': '85%', '--ink-dim': '#9d8fb8',
        '--active-a': '#4df3ff', '--active-b': '#0aa3c2', '--active-c': '#063d5c',
      },
    },
    sunset: {
      name: '선셋', vars: {
        '--page-bg': '#120a08', '--plate-bg': 'radial-gradient(120% 140% at 50% -20%, #2e1912 0%, #150b08 55%, #080403 100%)',
        '--key-bg': 'linear-gradient(180deg,#2b1913 0%,#140b08 100%)', '--key-empty': 'linear-gradient(180deg,#160d0a,#0b0605)',
        '--key-ring': 'rgba(255,170,120,.11)', '--key-hi': 'rgba(255,200,160,.15)', '--ink-dim': '#b09a8d',
        '--active-a': '#ffb070', '--active-b': '#e0662c', '--active-c': '#6e2a0e',
      },
    },
    forest: {
      name: '포레스트', vars: {
        '--page-bg': '#060f0b', '--plate-bg': 'radial-gradient(120% 140% at 50% -20%, #16291f 0%, #0a140f 55%, #040806 100%)',
        '--key-bg': 'linear-gradient(180deg,#15271d 0%,#09130e 100%)', '--key-empty': 'linear-gradient(180deg,#0b150f,#050a07)',
        '--key-ring': 'rgba(120,220,170,.11)', '--key-hi': 'rgba(170,240,200,.14)', '--ink-dim': '#8aa597',
        '--active-a': '#6fe0a8', '--active-b': '#2a9d66', '--active-c': '#0e4a2e',
      },
    },
    paper: {
      name: '화이트', vars: {
        '--page-bg': '#e9e6df', '--ink': '#1c1e22', '--ink-dim': '#6b6f76',
        '--chrome': 'rgba(0,0,0,.06)', '--chrome-on': '#1c1e22', '--chrome-on-ink': '#f4f2ed',
        '--plate-bg': 'radial-gradient(120% 140% at 50% -20%, #f7f5f0 0%, #dedad1 60%, #d2cdc3 100%)',
        '--key-bg': 'linear-gradient(180deg,#fdfcfa 0%,#e8e5de 100%)', '--key-empty': 'linear-gradient(180deg,#eceae4,#e0ddd5)',
        '--key-bezel': '#bdb8ad', '--key-ring': 'rgba(0,0,0,.05)', '--key-hi': 'rgba(255,255,255,.95)',
        '--key-fg': '#1c1e22', '--key-fg-dim': 'rgba(28,30,34,.58)', '--lb-shadow': 'none', '--glow': '0%',
        '--ic-filter': 'saturate(1.25) brightness(.72)',
        '--active-a': '#7d98ff', '--active-b': '#3f5fd8', '--active-c': '#22358a',
      },
    },
  };

  function mixHex(a, b, t) {
    const p = (h) => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map((c) => c + c).join(''); return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)); };
    try {
      const x = p(a), y = p(b);
      return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, '0')).join('');
    } catch (e) { return a; }
  }

  /** apply a theme (config.theme) to `el` and everything inside it */
  function applyTheme(el, t) {
    t = t || {};
    const p = THEMES[t.preset] || THEMES.studio;
    const vars = Object.assign({}, BASE, p.vars);
    if (t.bg) vars['--page-bg'] = t.bg;
    if (/^#[0-9a-f]{6}$/i.test(t.accent || '')) {
      vars['--active-a'] = mixHex(t.accent, '#ffffff', 0.25);
      vars['--active-b'] = t.accent;
      vars['--active-c'] = mixHex(t.accent, '#000000', 0.6);
    }
    vars['--key-radius'] = Math.max(0, Math.min(50, Number(t.key_shape ?? 16))) + '%';
    vars['--gap-ratio'] = String(Math.max(0.04, Math.min(0.5, Number(t.gap ?? 20) / 100)));
    vars['--icon-scale'] = String(Math.max(0.6, Math.min(1.4, Number(t.icon_size || 100) / 100)));
    vars['--bg-image'] = t.bg_image ? `url("${String(t.bg_image).replace(/"/g, '%22')}")` : 'none';
    vars['--bg-dim'] = t.bg_image ? String(Math.max(0, Math.min(90, Number(t.bg_dim ?? 45))) / 100) : '0';
    for (const [k, v] of Object.entries(vars)) el.style.setProperty(k, v);
    el.dataset.theme = THEMES[t.preset] ? t.preset : 'studio';
    el.dataset.ks = t.key_style || 'glass';
    el.dataset.lbs = t.labels || 'normal';
    el.dataset.plate = t.plate === false ? 'off' : 'on';
    el.dataset.fx = t.press_fx === false ? 'off' : 'on';
  }

  // ===========================================================================
  // shared info: time, weather, music
  // ===========================================================================
  const env = { h24: true, weather: null, weatherErr: '', url: (p) => p };
  function setEnv(o) { Object.assign(env, o); }

  const DAYS = ['일', '월', '화', '수', '목', '금', '토'];
  function timeParts(tz) {
    const d = new Date();
    const local = { h: d.getHours(), m: d.getMinutes(), s: d.getSeconds(), y: d.getFullYear(), mo: d.getMonth() + 1, d: d.getDate(), wd: d.getDay() };
    if (!tz) return local;
    try {
      const f = new Intl.DateTimeFormat('en-US', {
        timeZone: tz, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric',
        hour: 'numeric', minute: 'numeric', second: 'numeric', weekday: 'short',
      });
      const o = {};
      for (const x of f.formatToParts(d)) o[x.type] = x.value;
      const wd = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(o.weekday);
      const p = { h: +o.hour % 24, m: +o.minute, s: +o.second, y: +o.year, mo: +o.month, d: +o.day, wd };
      const diff = Math.round((Date.UTC(p.y, p.mo - 1, p.d) - Date.UTC(local.y, local.mo - 1, local.d)) / 86400000);
      p.dayDiff = diff;
      return p;
    } catch (e) { return local; }
  }
  const pad = (n) => String(n).padStart(2, '0');
  function fmtTime(p, h24, seconds) {
    const h = h24 ? p.h : (p.h % 12 || 12);
    return { main: (h24 ? pad(h) : h) + ':' + pad(p.m), sec: pad(p.s), ampm: h24 ? '' : (p.h < 12 ? '오전' : '오후'), seconds };
  }
  function fmtDur(sec) {
    sec = Math.max(0, Math.floor(sec));
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? `${h}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`;
  }

  function analogSVG(p, seconds) {
    const hA = ((p.h % 12) + p.m / 60) * 30, mA = (p.m + p.s / 60) * 6, sA = p.s * 6;
    let ticks = '';
    for (let i = 0; i < 12; i++) ticks += `<line x1="50" y1="${i % 3 ? 8 : 6}" x2="50" y2="${i % 3 ? 12 : 14}" transform="rotate(${i * 30} 50 50)"/>`;
    return `<svg class="analog" viewBox="0 0 100 100"><circle class="face" cx="50" cy="50" r="47"/><g class="ticks">${ticks}</g>`
      + `<line class="hh" x1="50" y1="53" x2="50" y2="28" transform="rotate(${hA} 50 50)"/>`
      + `<line class="mh" x1="50" y1="54" x2="50" y2="15" transform="rotate(${mA} 50 50)"/>`
      + (seconds ? `<line class="sh" x1="50" y1="58" x2="50" y2="12" transform="rotate(${sA} 50 50)"/>` : '')
      + '<circle class="hub" cx="50" cy="50" r="3.2"/></svg>';
  }

  function monthGrid(p) {
    const first = new Date(p.y, p.mo - 1, 1).getDay();
    const days = new Date(p.y, p.mo, 0).getDate();
    let h = DAYS.map((d, i) => `<i class="wd${i === 0 ? ' sun' : i === 6 ? ' sat' : ''}">${d}</i>`).join('');
    for (let i = 0; i < first; i++) h += '<i></i>';
    for (let d = 1; d <= days; d++) {
      const wd = (first + d - 1) % 7;
      h += `<i class="${d === p.d ? 'today' : ''}${wd === 0 ? ' sun' : wd === 6 ? ' sat' : ''}">${d}</i>`;
    }
    return `<div class="mgrid">${h}</div>`;
  }

  function ddayText(date) {
    const m = String(date || '').match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
    if (!m) return { main: 'D-?', diff: null };
    const n = new Date();
    const diff = Math.round((Date.UTC(+m[1], +m[2] - 1, +m[3]) - Date.UTC(n.getFullYear(), n.getMonth(), n.getDate())) / 86400000);
    return { main: diff > 0 ? 'D-' + diff : diff === 0 ? 'D-DAY' : 'D+' + -diff, diff, md: `${+m[2]}/${+m[3]}` };
  }

  // WMO weather codes
  const WMO = [
    [[0], '맑음', 'sun', 'moon', '#ffc94a', '#c9d4ff'],
    [[1], '대체로 맑음', 'cloudSun', 'cloudMoon', '#ffd36b', '#c9d4ff'],
    [[2], '구름 조금', 'cloudSun', 'cloudMoon', '#e9dca0', '#c3cbe6'],
    [[3], '흐림', 'cloud', 'cloud', '#b9c3d6', '#9fa9bd'],
    [[45, 48], '안개', 'cloudFog', 'cloudFog', '#a7b0bd', '#8f98a6'],
    [[51, 53, 55, 56, 57], '이슬비', 'cloudDrizzle', 'cloudDrizzle', '#86c1ff', '#86c1ff'],
    [[61, 63, 66, 80, 81], '비', 'cloudRain', 'cloudRain', '#6ab0ff', '#6ab0ff'],
    [[65, 67, 82], '강한 비', 'cloudRain', 'cloudRain', '#4f9bff', '#4f9bff'],
    [[71, 73, 77, 85], '눈', 'cloudSnow', 'cloudSnow', '#e6f0ff', '#e6f0ff'],
    [[75, 86], '많은 눈', 'cloudSnow', 'cloudSnow', '#ffffff', '#ffffff'],
    [[95, 96, 99], '뇌우', 'cloudLightning', 'cloudLightning', '#c08cff', '#c08cff'],
  ];
  function wmo(code, day) {
    const row = WMO.find((r) => r[0].includes(Number(code))) || WMO[3];
    const night = day === 0;
    return { text: row[1], icon: night ? row[3] : row[2], color: night ? row[5] : row[4] };
  }
  const AIR = [
    { text: '좋음', color: '#5aa9ff' }, { text: '보통', color: '#4cc38a' },
    { text: '나쁨', color: '#ffa25e' }, { text: '매우나쁨', color: '#ff6b70' },
  ];
  const temp = (v) => (v == null ? '—' : Math.round(v) + '°');
  const wicon = (name, color, cls) => `<svg class="wi${cls ? ' ' + cls : ''}" viewBox="0 0 24 24" style="--wc:${color}">${ICONS[name] || ICONS.cloud}</svg>`;

  /** where the song is now: the PC reports it every 1.5 s, the screen moves it along in between */
  function npPos(np, st) {
    if (!np || np.pos == null || !np.dur) return null;
    const p = np.pos + (np.playing && st && st._at ? (Date.now() - st._at) / 1000 : 0);
    return Math.min(np.dur, p);
  }

  function timerView(a, st, key) {
    const t = ((st || {}).timers || {})[key];
    const run = t && t.running;
    const elapsed = t ? t.elapsed + (run && st._at ? (Date.now() - st._at) / 1000 : 0) : 0;
    if (a.type === 'stopwatch') return { text: fmtDur(elapsed), run, paused: !!t && !run && elapsed > 0, frac: null };
    const dur = (Number(a.minutes) || 0) * 60 + (Number(a.seconds) || 0);
    const left = Math.max(0, dur - elapsed);
    const done = !!(t && (t.done || (run && left <= 0)));
    return { text: done ? '끝!' : fmtDur(Math.ceil(left)), run: run && !done, paused: !!t && !run && !done && elapsed > 0, done, frac: dur ? left / dur : 0 };
  }

  // ===========================================================================
  // info keys
  // ===========================================================================
  const INFO = new Set(['clock', 'calendar', 'weather', 'nowplaying', 'timer', 'stopwatch', 'dday', 'note']);

  function infoKey(btn, a, st, ctx) {
    const label = (btn.label || '').trim();
    const L = (t) => `<div class="sm">${esc(t)}</div>`;
    switch (a.type) {
      case 'clock': {
        const p = timeParts(a.tz);
        const t = fmtTime(p, env.h24, a.seconds);
        let sub = label;
        if (!sub) sub = a.tz ? a.tz.split('/').pop().replace(/_/g, ' ') : `${p.mo}/${p.d} (${DAYS[p.wd]})`;
        if (p.dayDiff) sub += p.dayDiff > 0 ? ' · 내일' : ' · 어제';
        if (a.style === 'analog') {
          return { html: `<div class="w w-an${label ? '' : ' solo'}">${analogSVG(p, a.seconds)}</div>${label ? `<div class="lb">${esc(label)}</div>` : ''}` };
        }
        return {
          html: `<div class="w">${t.ampm ? `<div class="xs">${t.ampm}</div>` : ''}<div class="big clk">${t.main}${a.seconds ? `<span class="sec">${t.sec}</span>` : ''}</div>${L(sub)}</div>`,
        };
      }
      case 'calendar': {
        const p = timeParts('');
        if (a.style === 'month') return { html: `<div class="w w-month"><div class="xs acc">${p.y}년 ${p.mo}월</div>${monthGrid(p)}</div>` };
        return {
          html: `<div class="w"><div class="sm acc">${label ? esc(label) + ' · ' : ''}${p.mo}월</div><div class="huge">${p.d}</div><div class="sm">${DAYS[p.wd]}요일</div></div>`,
          cls: p.wd === 0 ? ['sun'] : [],
        };
      }
      case 'weather': {
        const W = env.weather;
        if (!W) return { html: `<div class="w">${wicon('cloud', '#8b919c')}${L(env.weatherErr ? '날씨 없음' : '날씨 불러오는 중')}</div>`, cls: ['dim'] };
        const c = W.current || {};
        const show = a.show || 'now';
        if (show === 'air') {
          const air = W.air;
          if (!air) return { html: `<div class="w">${wicon('wind', '#8b919c')}${L('미세먼지 정보 없음')}</div>` };
          const g = AIR[air.grade] || AIR[1];
          return {
            html: `<div class="w"><div class="sm">${esc(label || '미세먼지')}</div><div class="mid" style="color:${g.color}">${g.text}</div>`
              + `<div class="xs">미세 ${Math.round(air.pm10 ?? 0)} · 초미세 ${Math.round(air.pm25 ?? 0)}</div></div>`,
            color: g.color,
          };
        }
        if (show === 'hourly') {
          const hs = [2, 4, 6].map((i) => W.hourly[i]).filter(Boolean);
          return {
            html: `<div class="w w-hours">${hs.map((h) => { const m = wmo(h.code, h.day); return `<div><div class="xs">${+h.t}시</div>${wicon(m.icon, m.color, 'sm')}<div class="sm b">${temp(h.temp)}</div></div>`; }).join('')}</div>${label ? `<div class="lb">${esc(label)}</div>` : ''}`,
            color: '#6ab0ff',
            cls: label ? ['has-lb'] : [],
          };
        }
        if (show === 'detail') {
          return {
            html: `<div class="w w-rows"><div>${svg('thermometer')}<span>체감</span><b>${temp(c.feels)}</b></div><div>${svg('droplet')}<span>습도</span><b>${c.humidity ?? '—'}%</b></div><div>${svg('wind')}<span>바람</span><b>${c.wind != null ? Math.round(c.wind) : '—'}m/s</b></div></div>`,
            color: '#7fd1ae',
          };
        }
        if (show === 'today' || show === 'tomorrow') {
          const d = W.daily[show === 'today' ? 0 : 1];
          if (!d) return { html: `<div class="w">${L('정보 없음')}</div>` };
          const m = wmo(d.code, 1);
          return {
            html: `<div class="w">${wicon(m.icon, m.color, 'md')}<div class="mid2"><span class="whi">${temp(d.max)}</span><span class="wlo">${temp(d.min)}</span></div>`
              + `${L((label || (show === 'today' ? '오늘' : '내일')) + (d.pop != null ? ` · ${d.pop}%` : ''))}</div>`,
            color: m.color,
          };
        }
        const m = wmo(c.code, c.day);
        return {
          html: `<div class="w">${wicon(m.icon, m.color, 'md')}<div class="mid">${temp(c.temp)}</div>${L(label || m.text)}</div>`,
          color: m.color,
        };
      }
      case 'nowplaying': {
        const np = st.np;
        if (!np || !np.available) return { html: `<div class="w">${wicon('music', '#8b919c', 'md')}<div class="xs">재생 정보 없음</div></div>`, cls: ['dim'] };
        if (!np.title) return { html: `<div class="w">${wicon('music', '#4cd28a', 'md')}<div class="xs">재생 중인 곡 없음</div></div>`, cls: ['idle'] };
        const pos = npPos(np, st);
        const art = np.art ? `<div class="np-art" style="background-image:url('${esc(env.url('/api/np/art?v=' + np.art))}')"></div><div class="np-shade"></div>` : '';
        return {
          html: `${art}${art ? '' : `<div class="np-ic">${wicon('music', '#4cd28a')}</div>`}<div class="np-txt"><div class="np-t">${esc(np.title)}</div><div class="np-a">${esc(np.artist || np.app || '')}</div></div>`
            + (pos != null ? `<div class="meter np-bar"><i style="width:${(pos / np.dur) * 100}%"></i></div>` : '')
            + `<div class="corner">${np.playing ? '<span class="eq"><i></i><i></i><i></i></span>' : svg('pause')}</div>`,
          cls: [art ? 'has-art' : '', np.playing ? 'playing' : 'paused'].filter(Boolean),
        };
      }
      case 'timer':
      case 'stopwatch': {
        const v = timerView(a, st, ctx.key);
        const cls = [];
        if (v.done) cls.push('alert', 'blink');
        else if (v.run) cls.push('running');
        else if (v.paused) cls.push('paused');
        const sub = v.done ? (label || '타이머') : v.paused ? '일시정지' : (label || (a.type === 'timer' ? '타이머' : '스톱워치'));
        return {
          html: `<div class="w"><div class="sm">${esc(sub)}</div><div class="mid tn">${v.text}</div></div>`
            + (v.frac != null && !v.done ? `<div class="meter"><i style="width:${v.frac * 100}%"></i></div>` : ''),
          cls,
        };
      }
      case 'dday': {
        const d = ddayText(a.date);
        return {
          html: `<div class="w"><div class="sm">${esc(label || 'D-day')}</div><div class="mid">${d.main}</div><div class="xs">${d.md ? d.md : '날짜를 정하세요'}</div></div>`,
          cls: d.diff === 0 ? ['active'] : [],
        };
      }
      case 'note': {
        const text = String(a.text || '');
        const n = text.replace(/\s/g, '').length;
        const size = n <= 2 ? 34 : n <= 4 ? 24 : n <= 8 ? 17 : n <= 16 ? 13 : n <= 30 ? 10.5 : 8.5;
        return { html: `<div class="w"><div class="note" style="font-size:${size}cqh">${esc(text)}</div></div>` };
      }
    }
    return { html: '' };
  }

  function infoSig(a, st, key) {
    switch (a.type) {
      case 'clock': { const p = timeParts(a.tz); return [p.h, p.m, a.seconds || a.style === 'analog' ? p.s : 0, p.d, env.h24]; }
      case 'calendar': case 'dday': return new Date().toDateString();
      case 'weather': return [env.weatherRev, env.weatherErr];
      case 'nowplaying': { const np = st.np || {}; const p = npPos(np, st); return [np.title, np.artist, np.playing, np.art, np.available, p == null ? '' : Math.floor(p)]; }
      case 'timer': case 'stopwatch': return JSON.stringify(timerView(a, st, key));
      default: return '';
    }
  }


  window.Deck = {
    ICONS, COLORS, METRICS, THEMES, fit, typeColor, svg, esc, isUrl, renderKey, builtinIcon, signature, metricText,
    spark, rate, KIND_ICON, youtubeEmbed, applyTheme, env, setEnv, wmo, AIR, temp, wicon, timeParts, fmtTime, fmtDur, analogSVG,
    monthGrid, ddayText, npPos, DAYS, timerView, INFO,
  };
})();
