/* CryptoGuard — klien REST API (fetch). Dipakai bersama oleh semua halaman. */
(function () {
  // Disajikan oleh backend (origin sama) -> path relatif. Dibuka dari server statis lain -> arahkan ke :8000.
  const SAME_ORIGIN_PORTS = ['8000', ''];
  const BASE = window.CRYPTOGUARD_API_BASE !== undefined
    ? window.CRYPTOGUARD_API_BASE
    : (SAME_ORIGIN_PORTS.includes(location.port) && location.protocol !== 'file:' ? '' : 'http://127.0.0.1:8000');

  class ApiError extends Error {
    constructor(message, code, status) { super(message); this.code = code; this.status = status; }
  }

  async function request(path, options = {}) {
    let res;
    try {
      res = await fetch(BASE + path, options);
    } catch (_) {
      throw new ApiError('Tidak dapat terhubung ke API CryptoGuard. Pastikan backend sedang berjalan.', 'network_error', 0);
    }
    if (!res.ok) {
      let detail = {};
      try { detail = (await res.json()).detail || {}; } catch (_) { /* bukan JSON */ }
      throw new ApiError(detail.message || `Permintaan gagal (HTTP ${res.status}).`, detail.code || 'http_error', res.status);
    }
    return res;
  }

  const json = (body) => ({
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });

  function filenameFrom(res, fallback) {
    const cd = res.headers.get('Content-Disposition') || '';
    const star = /filename\*=UTF-8''([^;]+)/i.exec(cd);
    if (star) { try { return decodeURIComponent(star[1]); } catch (_) { /* lanjut */ } }
    const plain = /filename="([^"]+)"/i.exec(cd);
    return plain ? plain[1] : fallback;
  }

  async function fileResult(res, fallbackName) {
    const h = (k) => res.headers.get(k);
    return {
      blob: await res.blob(),
      filename: filenameFrom(res, fallbackName),
      meta: {
        originalName: h('X-CG-Original-Name') ? decodeURIComponent(h('X-CG-Original-Name')) : fallbackName,
        originalSize: Number(h('X-CG-Original-Size')),
        outputSize: Number(h('X-CG-Output-Size')),
        width: Number(h('X-CG-Width')), height: Number(h('X-CG-Height')),
        mode: h('X-CG-Mode'), format: h('X-CG-Format'),
      },
    };
  }

  function imageForm(file, password) {
    const fd = new FormData();
    fd.append('file', file, file.name);
    fd.append('password', password);
    return { method: 'POST', body: fd };
  }

  const CG = {
    ApiError,
    health: async () => (await request('/api/health')).json(),
    textEncrypt: async (text, password) => (await request('/api/text/encrypt', json({ text, password }))).json(),
    textDecrypt: async (ciphertext, password) => (await request('/api/text/decrypt', json({ ciphertext, password }))).json(),
    imageEncrypt: async (file, password) =>
      fileResult(await request('/api/image/encrypt', imageForm(file, password)), file.name + '.cgenc'),
    imageDecrypt: async (file, password) =>
      fileResult(await request('/api/image/decrypt', imageForm(file, password)), 'decrypted-image'),
    history: async (limit = 20) => (await request(`/api/history?limit=${limit}`)).json(),
    stats: async () => (await request(`/api/history/stats?tz_offset=${-new Date().getTimezoneOffset()}`)).json(),

    // ---- helper tampilan ----
    escapeHtml: (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])),
    formatBytes(n) {
      if (!Number.isFinite(n)) return '—';
      if (n < 1024) return `${n} B`;
      if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`;
      if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(2)} MB`;
      return `${(n / 1024 ** 3).toFixed(2)} GB`;
    },
    timeAgo(iso) {
      const s = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000));
      if (s < 60) return 'baru saja';
      if (s < 3600) return `${Math.floor(s / 60)} menit lalu`;
      if (s < 86400) return `${Math.floor(s / 3600)} jam lalu`;
      return `${Math.floor(s / 86400)} hari lalu`;
    },
    errorMessage(error) {
      const messages = {
        network_error: 'Tidak dapat terhubung ke API CryptoGuard. Pastikan backend sedang berjalan.',
        authentication_failed: 'Dekripsi gagal: frasa sandi salah atau data telah diubah.',
        invalid_format: 'Format data tidak valid atau rusak.',
        unsupported_media_type: 'Format berkas tidak didukung, tidak valid, atau rusak.',
        payload_too_large: 'Ukuran berkas melebihi batas yang diizinkan.',
        validation_error: 'Masukan tidak valid atau belum lengkap. Periksa kembali data Anda.',
        internal_error: 'Terjadi kesalahan internal. Silakan coba lagi.',
        bad_request: 'Permintaan tidak dapat diproses.',
        http_error: 'Permintaan gagal. Silakan coba lagi.',
      };
      return messages[error.code] || 'Terjadi kesalahan. Silakan coba lagi.';
    },
    download(blob, filename) {
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = filename;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    },

    /* Indikator "AES-256-GCM Engine" di sidebar = status nyata dari GET /api/health */
    async watchEngine() {
      const dot = document.getElementById('engine-dot');
      const label = document.getElementById('engine-text');
      if (!dot || !label) return;
      const ON = ['bg-success', 'shadow-[0_0_8px_rgba(52,211,153,0.8)]'];
      const OFF = ['bg-dark-error', 'shadow-[0_0_8px_rgba(255,180,171,0.8)]'];
      const set = (ok, text) => {
        dot.classList.remove(...(ok ? OFF : ON)); dot.classList.add(...(ok ? ON : OFF));
        dot.setAttribute('aria-label', ok ? 'Mesin kriptografi daring' : 'Mesin kriptografi luring');
        label.textContent = text;
      };
      try { const h = await CG.health(); set(h.status === 'ok', h.status === 'ok' ? 'API Python · Siap' : 'API Python · Terganggu'); }
      catch (_) { set(false, 'API Python · Luring'); }
    },
  };

  window.CG = CG;
  document.addEventListener('DOMContentLoaded', () => CG.watchEngine());
})();
