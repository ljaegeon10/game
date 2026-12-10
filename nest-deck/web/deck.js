/* Shared by the hub panel and the PC editor: how one key looks. */
(function () {
  const SPEAKER = '<path d="M11 5 6 9H2v6h4l5 4V5z"/>';
  const ICONS = {
    mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
    micOff: '<path d="M2 2l20 20"/><path d="M18.89 13.23A7.1 7.1 0 0 0 19 12v-2"/><path d="M5 10v2a7 7 0 0 0 12 5"/><path d="M15 9.34V5a3 3 0 0 0-5.68-1.33"/><path d="M9 9v3a3 3 0 0 0 5.12 2.12"/><path d="M12 19v3"/>',
    volUp: SPEAKER + '<path d="M16 12h6"/><path d="M19 9v6"/>',
    volDown: SPEAKER + '<path d="M16 12h6"/>',
    vol: SPEAKER + '<path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>',
    volX: SPEAKER + '<path d="M22 9l-6 6"/><path d="M16 9l6 6"/>',
    playPause: '<path d="M4 5l9 7-9 7z"/><path d="M17 5v14"/><path d="M21 5v14"/>',
    next: '<path d="M5 4l10 8-10 8z"/><path d="M19 5v14"/>',
    prev: '<path d="M19 20 9 12l10-8z"/><path d="M5 19V5"/>',
    stop: '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    keyboard: '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01M6 13h.01M18 13h.01M10 13h4M8 16h8"/>',
    globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    folder: '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>',
    app: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 9h18"/><path d="M7 6h.01M10 6h.01"/>',
    layers: '<path d="M12 2 2 7l10 5 10-5z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    moon: '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
    plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
  };

  const COLORS = {
    red: '#ff6b70', orange: '#ff8f45', yellow: '#ffd25e', green: '#4cc38a',
    teal: '#2fc8b5', blue: '#6e8fff', purple: '#b07cf0', pink: '#f06bba',
  };

  // what each action type is called and which fields it has (editor uses this too)
  const TYPES = {
    mic_toggle: { name: '마이크 켜기/끄기' },
    mic_mute: { name: '마이크 끄기' },
    mic_unmute: { name: '마이크 켜기' },
    volume: { name: '볼륨 조절' },
    mute_toggle: { name: '소리 끄기/켜기' },
    media: { name: '미디어 키' },
    open: { name: '앱 · 파일 · 웹사이트 열기' },
    hotkey: { name: '단축키 누르기' },
    page: { name: '페이지 이동' },
    pause_cast: { name: '허브에서 덱 숨기기' },
  };

  const svg = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  function isUrl(t) { return /^[a-z][a-z0-9+.-]*:\/\//i.test(t || ''); }

  function builtinIcon(a, st) {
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
        if (isUrl(t)) return 'globe';
        if (!/\.[a-z0-9]{2,4}$/i.test(t) || /\\$/.test(t)) return /\.exe$/i.test(t) ? 'app' : (/[\\/]/.test(t) ? 'folder' : 'app');
        return 'app';
      }
      case 'page': return 'layers';
      case 'pause_cast': return 'moon';
      default: return 'app';
    }
  }

  /**
   * Fill `el` (a .key element) for `btn`.
   * ctx: { state, iconUrl(target) -> url }
   */
  function renderKey(el, btn, ctx) {
    const st = (ctx && ctx.state) || {};
    el.className = 'key';
    el.style.removeProperty('--accent');
    el.style.removeProperty('--tint');
    if (!btn) {
      el.classList.add('empty');
      el.innerHTML = ctx && ctx.emptyHTML ? ctx.emptyHTML : '';
      return;
    }
    const a = btn.action || {};
    const color = COLORS[btn.color] || (btn.color && btn.color.startsWith('#') ? btn.color : null);
    if (color) {
      el.style.setProperty('--accent', color);
      el.style.setProperty('--tint', color + '22');
    }

    let label = btn.label || '';
    let alert = false;
    if (a.type === 'mic_toggle' && st.mic_muted) { alert = true; label = btn.label_on || '마이크 꺼짐'; }
    if (a.type === 'mute_toggle' && st.muted) { alert = true; label = btn.label_on || '소리 꺼짐'; }
    if (alert) el.classList.add('alert');

    let icon;
    const ic = (btn.icon || '').trim();
    if (ic === 'auto' && a.type === 'open' && ctx && ctx.iconUrl && !isUrl(a.target)) {
      const fallback = esc((label || '?').trim().charAt(0).toUpperCase());
      icon = `<img alt="" src="${esc(ctx.iconUrl(a.target))}" data-fallback="${fallback}">`;
    } else if (/^(https?:)?\/\//i.test(ic) || ic.startsWith('/')) {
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

    el.innerHTML = `<div class="ic">${icon}</div>${label ? `<div class="lb">${esc(label)}</div>` : ''}${extra}`;
    const img = el.querySelector('img[data-fallback]');
    if (img) {
      img.addEventListener('error', () => {
        img.replaceWith(Object.assign(document.createElement('span'), { className: 'letter', textContent: img.dataset.fallback }));
      }, { once: true });
    }
  }

  window.Deck = { ICONS, COLORS, TYPES, svg, esc, renderKey, isUrl };
})();
