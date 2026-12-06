# CryptoGuard

Aplikasi web untuk mengamankan **teks** dan **file gambar** dengan **AES-256-GCM**.
Frontend: desain Stitch (HTML + Tailwind, tidak diubah tampilannya). Backend: Python **FastAPI**.

```
CryptoGuard/
├── backend/
│   ├── main.py               # aplikasi FastAPI, error handler, menyajikan frontend
│   ├── config.py             # konstanta & batas (iterasi PBKDF2, ukuran maks, dll.)
│   ├── requirements.txt
│   ├── routes/               # text_routes.py, image_routes.py, history_routes.py
│   ├── services/             # text_crypto.py, image_crypto.py, key_manager.py, history_store.py, errors.py
│   ├── utils/                # file_handler.py, validator.py
│   └── tests/                # 29 uji API + 8 uji browser end-to-end
├── frontend/                 # halaman Stitch + shared/api.js (klien fetch)
│   ├── landing/  dashboard/  text-crypto/  image-crypto/  algorithm-info/
│   └── DESIGN_SYSTEM.md
├── start.sh / start.bat      # jalankan semuanya dengan satu perintah
└── README.md
```

## Instalasi & menjalankan (lokal)

Prasyarat: **Python 3.10+** dan koneksi internet (halaman Stitch memuat Tailwind, ikon Lucide, dan font dari CDN).
Node.js **tidak** diperlukan: frontend adalah HTML statis yang disajikan langsung oleh backend.

```bash
cd CryptoGuard/backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Buka **http://127.0.0.1:8000** — backend menyajikan frontend dari origin yang sama, jadi tidak ada masalah CORS.
Dokumentasi API interaktif: http://127.0.0.1:8000/docs.
Pintasan: `./start.sh` (Linux/macOS) atau `start.bat` (Windows) membuat venv, memasang dependensi, dan menjalankan server.

Frontend juga bisa disajikan terpisah (mis. `python -m http.server 5173` di folder `frontend/`); `shared/api.js`
otomatis mengarahkan request ke `http://127.0.0.1:8000` (CORS sudah mengizinkan `localhost`/`127.0.0.1`).
Untuk backend di alamat lain, set `window.CRYPTOGUARD_API_BASE = 'https://host'` sebelum memuat `api.js`.

### Variabel lingkungan (opsional)
| Variabel | Default | Fungsi |
|---|---|---|
| `CRYPTOGUARD_MAX_IMAGE_MB` | `10` | batas ukuran upload gambar |
| `CRYPTOGUARD_DB` | `backend/data/cryptoguard.db` | lokasi database riwayat (SQLite) |
| `CRYPTOGUARD_CORS_REGEX` | localhost/127.0.0.1 | origin yang diizinkan bila frontend dipisah |

## Fitur & pemetaan ke frontend

| Halaman | Elemen | Endpoint |
|---|---|---|
| Text Cryptography | Encrypt Mode / Decrypt Mode, *Encrypt/Decrypt Text*, *Copy Result*, *Clear*, show/hide passphrase | `POST /api/text/encrypt`, `POST /api/text/decrypt` |
| Multimedia Vault | drag-drop / browse, preview, *Encrypt Image*, *Decrypt Image*, *Download Encrypted/Decrypted* | `POST /api/image/encrypt`, `POST /api/image/decrypt` |
| Dashboard | kartu statistik, grafik 7 hari, *Recent Encryption Activity* (riwayat) | `GET /api/history`, `GET /api/history/stats` |
| Semua halaman workspace | indikator "AES-256-GCM Engine" di sidebar | `GET /api/health` |

Contoh `curl`:
```bash
curl -s localhost:8000/api/text/encrypt -H 'Content-Type: application/json' \
     -d '{"text":"halo","password":"password-kuat-123"}'
curl -s localhost:8000/api/image/encrypt -F file=@foto.png -F password=password-kuat-123 -o foto.png.cgenc
curl -s localhost:8000/api/image/decrypt -F file=@foto.png.cgenc -F password=password-kuat-123 -o foto_pulih.png
```

Format error seragam: `{"detail": {"code": "authentication_failed", "message": "..."}}`
(kode: `validation_error` 422, `invalid_format` 400, `authentication_failed` 400, `payload_too_large` 413, `unsupported_media_type` 415).

## Desain kriptografi

* **Algoritma**: AES-256-GCM (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`) — tidak ada algoritma buatan sendiri.
* **Kunci**: PBKDF2-HMAC-SHA256, **600.000 iterasi** (rekomendasi OWASP), salt acak 16 byte → kunci 32 byte (256 bit).
  Password tidak pernah disimpan; kunci hanya ada di memori selama satu operasi.
* **Salt & nonce**: dibuat baru dengan `os.urandom` pada **setiap** enkripsi (salt 16 B, nonce 12 B / 96 bit).
* **Teks** — `CG1:` + Base64( `salt[16] ‖ nonce[12] ‖ ciphertext ‖ tag[16]` ). Prefiks `CG1` ikut diautentikasi (AAD).
* **Gambar** — file `.cgenc`: `"CGENC1" ‖ salt[16] ‖ nonce[12] ‖ ciphertext ‖ tag[16]` (magic diautentikasi sebagai AAD).
  Isi terenkripsi = nama file asli + MIME + byte gambar asli, jadi nama file pun tidak bocor. Gambar **tidak** di-encode ulang:
  hasil dekripsi identik bit-per-bit dengan file asli (diuji dengan SHA-256).
* **Integritas**: password salah *atau* data berubah satu bit pun (salt, nonce, ciphertext, tag, header) → tag GCM gagal → dekripsi
  ditolak tanpa mengeluarkan plaintext. Keduanya sengaja memberi pesan yang sama (GCM memang tidak bisa membedakannya).
* **Validasi gambar** (Pillow): isi file diperiksa (bukan hanya ekstensi), format PNG/JPG/JPEG/WEBP, maks 10 MB, batas piksel
  (anti decompression-bomb), file kosong/rusak/palsu ditolak. Nama file disanitasi (anti path traversal).
* **Riwayat (SQLite)**: hanya waktu, jenis, operasi, status, nama file gambar, ukuran, 4 byte pertama nonce, durasi, kode error.
  **Tidak** ada password, kunci, plaintext, atau ciphertext (diverifikasi oleh uji yang memindai seluruh isi database).
* Respons validasi 422 tidak memantulkan input (password tidak ikut ter-echo); request body tidak di-log.

## Pengujian

```bash
cd backend
pip install -r requirements.txt
python -m pytest -v                       # 29 uji API/kripto + 8 uji browser
python -m playwright install chromium     # hanya jika ingin menjalankan uji browser (dilewati otomatis bila tidak ada)
```

Cakupan: roundtrip teks & gambar (PNG/JPG/JPEG/WEBP), verifikasi independen format AES-256-GCM, salt/nonce unik, password salah,
modifikasi tiap bagian ciphertext (salt/nonce/isi/tag), data terpotong, file tidak valid/kosong/terlalu besar/ekstensi palsu,
riwayat tanpa rahasia, dan uji end-to-end di Chromium: setiap tombol/form (encrypt, decrypt, copy, clear, ganti mode, upload,
drag-drop, preview, download, dashboard, indikator engine) terhadap backend sungguhan.

## Perubahan pada frontend Stitch (tanpa mengubah desain)

Layout, warna, animasi, dan komponen visual tidak diubah. Perubahan hanya pada perilaku & konten data:

* Enkripsi WebCrypto di browser diganti pemanggilan API backend (`shared/api.js`); tambah loading state & pesan error.
* Data contoh palsu (password terisi, ciphertext/foto contoh, statistik 1.428/384, daftar aktivitas contoh) diganti data nyata
  atau *empty state*. Dashboard kini membaca riwayat & statistik dari backend.
* Halaman Multimedia: `accept` menambahkan `.cgenc` (agar file terenkripsi bisa dipilih), drag-and-drop diaktifkan, dan ditambah
  satu notifikasi status (pola sama dengan halaman Text). Tombol download yang ada dipakai untuk hasil enkripsi *maupun* dekripsi.
* Teks yang tidak lagi benar disesuaikan: "WebCrypto/locally in your browser" → Python API; PBKDF2 "100,000" → "600,000 iterations".
* Struktur folder mengikuti tautan relatif bawaan Stitch (`landing/`, `dashboard/`, `text-crypto/`, `image-crypto/`, `algorithm-info/`).
* Frontend yang dilampirkan berupa HTML statis (bukan proyek React), jadi tidak dikonversi; pola `fetch` dipakai.
* WEBP didukung (ditampilkan di badge frontend) selain PNG/JPG/JPEG.

## Batasan yang perlu diketahui

* Password dikirim ke server; gunakan **HTTPS** bila dideploy di luar localhost.
* Belum ada rate limiting/autentikasi akun (di luar lingkup tugas). Riwayat bersifat global untuk instalasi ini.
* Ukuran per operasi dibatasi (teks 1 MB, gambar 10 MB) karena data diproses penuh di memori.
