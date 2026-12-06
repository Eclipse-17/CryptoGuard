"""Uji end-to-end: browser nyata (Chromium/Playwright) menjalankan halaman Stitch terhadap backend sungguhan.

Dilewati otomatis bila Playwright belum terpasang. CDN (Tailwind/Lucide/Google Fonts) di-stub supaya
uji tidak butuh internet; yang diuji adalah perilaku tombol/form -> API -> hasil di DOM.
"""
import hashlib
import io
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
import httpx  # noqa: E402
from PIL import Image  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]
PASSWORD = "VaultMasterKey#2026"


@pytest.fixture(scope="module")
def server():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    tmp = tempfile.mkdtemp(prefix="cg-e2e-")
    env = {**os.environ, "CRYPTOGUARD_DB": str(Path(tmp) / "e2e.db")}
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(port), "--log-level", "warning"],
                            cwd=BACKEND, env=env)
    base = f"http://127.0.0.1:{port}"
    for _ in range(60):
        try:
            if httpx.get(base + "/api/health", timeout=1).status_code == 200:
                break
        except Exception:
            time.sleep(0.25)
    else:
        proc.kill()
        pytest.fail("server tidak start")
    yield base
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser, server):
    ctx = browser.new_context(accept_downloads=True, permissions=["clipboard-read", "clipboard-write"])
    ctx.add_init_script("window.CRYPTOGUARD_API_BASE = '';")
    ctx.route(re.compile(r"https://(cdn\.tailwindcss\.com|unpkg\.com|fonts\.googleapis\.com|fonts\.gstatic\.com).*"),
              lambda r: r.fulfill(status=200, content_type="text/javascript", body=""))
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.errors = errors
    yield pg
    ctx.close()


def png_bytes(color=(10, 120, 200), size=(80, 60)):
    b = io.BytesIO()
    Image.effect_noise(size, 90).convert("RGB").save(b, "PNG")
    return b.getvalue()


def banner(page):
    return page.locator("#status-message").inner_text()


def test_navigation_links_resolve(page, server):
    pages = ["landing/LandingPage.html", "dashboard/Dashboard.html", "text-crypto/TextCryptography.html",
             "image-crypto/MultimediaCryptography.html", "algorithm-info/AlgorithmInfo.html"]
    for p in pages:
        page.goto(f"{server}/{p}")
        hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
        for h in set(hrefs):
            if h.startswith(server) and "#" not in h:
                assert httpx.get(h).status_code == 200, f"{p} -> {h}"
        assert not page.errors, page.errors


def test_text_encrypt_decrypt_flow(page, server):
    page.goto(f"{server}/text-crypto/TextCryptography.html")
    # tidak ada data demo palsu
    assert page.input_value("#text-input") == "" and page.input_value("#text-output") == ""
    page.wait_for_function("document.getElementById('engine-text').textContent.includes('Siap')")

    # validasi form kosong
    page.click("#btn-execute")
    assert "Masukkan teks dan frasa sandi" in banner(page)

    secret = "Rahasia UTS 🔐 — Kriptografi"
    page.fill("#text-input", secret)
    page.fill("#passphrase-input", PASSWORD)
    page.click("#btn-execute")
    page.wait_for_function("document.getElementById('text-output').value.startsWith('CG1:')")
    token = page.input_value("#text-output")
    assert "AES-256-GCM" in banner(page)
    assert int(page.inner_text("#meta-bytes").split()[0]) >= 28 + 16
    assert secret not in token

    page.click("#btn-copy")
    assert page.evaluate("navigator.clipboard.readText()") == token

    # ke Decrypt Mode: ciphertext otomatis jadi input
    page.click("#mode-decrypt")
    assert page.input_value("#text-input") == token
    assert page.inner_text("#exec-label") == "Dekripsi Teks"

    page.fill("#passphrase-input", "password-salah-123")
    page.click("#btn-execute")
    page.wait_for_function("document.getElementById('status-message').textContent.includes('frasa sandi salah')")
    assert page.input_value("#text-output") == ""
    assert page.inner_text("#meta-tag") == "GAGAL"

    page.fill("#passphrase-input", PASSWORD)
    page.click("#btn-execute")
    page.wait_for_function("document.getElementById('text-output').value.length > 0")
    assert page.input_value("#text-output") == secret
    assert "terverifikasi" in banner(page)

    # ciphertext dimodifikasi
    chars = list(token)
    chars[-6] = "A" if chars[-6] != "A" else "B"
    page.fill("#text-input", "".join(chars))
    page.click("#btn-execute")
    page.wait_for_function("document.getElementById('status-message').textContent.includes('Dekripsi gagal')")
    assert page.input_value("#text-output") == ""

    # input sampah & Clear
    page.fill("#text-input", "bukan ciphertext!!")
    page.click("#btn-execute")
    page.wait_for_function("document.getElementById('status-message').textContent.includes('Format data tidak valid')")
    page.click("#btn-clear")
    assert page.input_value("#text-input") == ""
    assert not page.errors, page.errors


def test_text_short_password_and_busy_state(page, server):
    page.goto(f"{server}/text-crypto/TextCryptography.html")
    page.fill("#text-input", "halo")
    page.fill("#passphrase-input", "abc")
    page.click("#btn-execute")
    page.wait_for_function("document.getElementById('status-message').textContent.includes('Masukan tidak valid')")
    # loading state: tombol nonaktif selama request
    page.route("**/api/text/encrypt", lambda r: (time.sleep(0.6), r.continue_()))
    page.fill("#passphrase-input", PASSWORD)
    page.click("#btn-execute")
    assert page.is_disabled("#btn-execute") and page.inner_text("#exec-label") == "Mengenkripsi…"
    page.wait_for_function("document.getElementById('text-output').value.startsWith('CG1:')")
    assert not page.is_disabled("#btn-execute") and page.inner_text("#exec-label") == "Enkripsi Teks"


def test_image_full_flow(page, server, tmp_path):
    original = png_bytes()
    src = tmp_path / "foto uji.png"
    src.write_bytes(original)

    page.goto(f"{server}/image-crypto/MultimediaCryptography.html")
    assert page.is_disabled("#btn-dl-enc")
    assert "sample" not in page.inner_text("#selected-file-label").lower()

    # tanpa file / tanpa password
    page.click("#btn-encrypt-img")
    assert "Pilih gambar" in banner(page)

    page.set_input_files("#file-input", str(src))
    page.wait_for_function("!document.getElementById('preview-before').classList.contains('hidden')")
    assert "foto uji.png" in page.inner_text("#selected-file-label")
    assert "80 × 60" in page.inner_text("#preview-meta")
    page.fill("#img-passphrase", "")
    page.click("#btn-encrypt-img")
    assert "frasa sandi" in banner(page)

    # ENKRIPSI
    page.fill("#img-passphrase", PASSWORD)
    page.click("#btn-encrypt-img")
    page.wait_for_function("document.getElementById('img-status-badge').textContent.includes('TERENKRIPSI')")
    assert not page.is_disabled("#btn-dl-enc") and page.inner_text("#dl-label") == "Unduh Hasil Enkripsi"
    assert re.match(r"Entropi: 7\.\d+ bit/byte", page.inner_text("#enc-entropy"))
    assert page.inner_text("#enc-hex").startswith("43 47 45 4e 43 31")          # "CGENC1"
    assert page.inner_text("#enc-tag").startswith("TAG: 0x")
    with page.expect_download() as dl:
        page.click("#btn-dl-enc")
    enc_path = tmp_path / "hasil.cgenc"
    dl.value.save_as(enc_path)
    assert dl.value.suggested_filename == "foto uji.png.cgenc"
    container = enc_path.read_bytes()
    assert container.startswith(b"CGENC1") and original[:16] not in container
    with pytest.raises(Exception):
        Image.open(io.BytesIO(container)).verify()

    # DEKRIPSI dari file .cgenc yang diunggah ulang: password salah dulu
    page.set_input_files("#file-input", str(enc_path))
    page.wait_for_function("document.getElementById('img-status-badge').textContent.includes('KONTAINER')")
    page.fill("#img-passphrase", "salah-total-123")
    page.click("#btn-decrypt-img")
    page.wait_for_function("document.getElementById('img-status-badge').textContent.includes('TAG MISMATCH')")
    assert "frasa sandi salah" in banner(page)

    page.fill("#img-passphrase", PASSWORD)
    page.click("#btn-decrypt-img")
    page.wait_for_function("document.getElementById('img-status-badge').textContent.includes('TERDEKRIPSI')")
    assert page.inner_text("#dl-label") == "Unduh Hasil Dekripsi"
    assert page.eval_on_selector("#preview-before", "i => i.naturalWidth") == 80          # gambar benar-benar ter-render
    with page.expect_download() as dl2:
        page.click("#btn-dl-enc")
    out = tmp_path / "pulih.png"
    dl2.value.save_as(out)
    assert dl2.value.suggested_filename == "foto uji.png"
    assert hashlib.sha256(out.read_bytes()).digest() == hashlib.sha256(original).digest()   # identik bit-per-bit

    # file .cgenc dimodifikasi 1 byte
    bad = bytearray(container)
    bad[len(bad) // 2] ^= 0xFF
    badp = tmp_path / "rusak.cgenc"
    badp.write_bytes(bytes(bad))
    page.set_input_files("#file-input", str(badp))
    page.click("#btn-decrypt-img")
    page.wait_for_function("document.getElementById('img-status-badge').textContent.includes('TAG MISMATCH')")
    assert not page.errors, page.errors


def test_image_roundtrip_same_page_and_invalid_files(page, server, tmp_path):
    img = tmp_path / "a.jpg"
    Image.effect_noise((50, 50), 90).convert("RGB").save(img, "JPEG")
    page.goto(f"{server}/image-crypto/MultimediaCryptography.html")
    page.fill("#img-passphrase", PASSWORD)

    # Decrypt sebelum encrypt dengan gambar biasa -> pesan jelas
    page.set_input_files("#file-input", str(img))
    page.click("#btn-decrypt-img")
    assert "Pilih berkas .cgenc terenkripsi" in banner(page)
    # Encrypt lalu Decrypt tanpa unggah ulang
    page.click("#btn-encrypt-img")
    page.wait_for_function("document.getElementById('img-status-badge').textContent.includes('TERENKRIPSI')")
    page.click("#btn-decrypt-img")
    page.wait_for_function("document.getElementById('img-status-badge').textContent.includes('TERDEKRIPSI')")

    # ekstensi tidak didukung (ditolak di klien)
    gif = tmp_path / "x.gif"
    Image.new("RGB", (5, 5)).save(gif, "GIF")
    page.set_input_files("#file-input", str(gif))
    assert "Jenis berkas tidak didukung" in banner(page)
    # file palsu berekstensi .png (ditolak server)
    fake = tmp_path / "fake.png"
    fake.write_text("bukan gambar")
    page.set_input_files("#file-input", str(fake))
    page.click("#btn-encrypt-img")
    page.wait_for_function("document.getElementById('img-status-badge').textContent.includes('GAGAL')")
    assert "Format berkas tidak didukung" in banner(page)
    # file kosong
    empty = tmp_path / "kosong.png"
    empty.write_bytes(b"")
    page.set_input_files("#file-input", str(empty))
    assert "Berkas yang dipilih kosong" in banner(page)
    # terlalu besar (batas default 10 MB)
    big = tmp_path / "besar.png"
    big.write_bytes(b"\x89PNG" + b"\0" * (11 * 1024 * 1024))
    page.set_input_files("#file-input", str(big))
    assert "Ukuran berkas terlalu besar" in banner(page)
    assert not page.errors, page.errors


def test_drag_and_drop_upload(page, server, tmp_path):
    page.goto(f"{server}/image-crypto/MultimediaCryptography.html")
    data = list(png_bytes())
    page.evaluate("""(arr) => {
        const dt = new DataTransfer();
        dt.items.add(new File([new Uint8Array(arr)], 'drop.png', {type: 'image/png'}));
        document.getElementById('drop-zone').dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true}));
    }""", data)
    page.wait_for_function("document.getElementById('selected-file-label').textContent.includes('drop.png')")
    page.wait_for_function("!document.getElementById('preview-before').classList.contains('hidden')")


def test_dashboard_shows_real_activity(page, server):
    # data dari uji sebelumnya (DB e2e yang sama) -> dashboard menampilkan angka nyata, bukan angka demo
    page.goto(f"{server}/dashboard/Dashboard.html")
    page.wait_for_function("document.getElementById('activity-count').textContent !== 'Menampilkan 0 dari 0'")
    assert "API Python · Siap" in page.inner_text("#engine-text")
    assert int(page.inner_text("#stat-text").replace(",", "")) >= 1
    assert int(page.inner_text("#stat-image").replace(",", "")) >= 1
    assert page.inner_text("#stat-text") != "1,428" and page.inner_text("#stat-image") != "384"
    rows = page.locator("#activity-list > div")
    assert rows.count() == 4
    txt = page.inner_text("#activity-list")
    assert "Gagal" in txt or "Terverifikasi" in txt
    assert "prod_db_credentials" not in txt
    assert re.search(r"\d+ ms", page.inner_text("#stat-latency"))
    heights = page.eval_on_selector_all("[data-bar]", "els => els.map(e => e.style.height)")
    assert len(heights) == 7 and heights[-1] == "100%"          # hari ini = batang tertinggi
    assert not page.errors, page.errors


def test_engine_indicator_offline(page, server):
    page.route("**/api/health", lambda r: r.abort())
    page.goto(f"{server}/algorithm-info/AlgorithmInfo.html")
    page.wait_for_function("document.getElementById('engine-text').textContent.includes('Luring')")
    assert "bg-dark-error" in page.get_attribute("#engine-dot", "class")
