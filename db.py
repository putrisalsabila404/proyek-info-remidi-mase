# Koneksi database. Aturannya sederhana: buka koneksi -> jalankan query -> tutup.
import logging
import queue
import threading
from contextlib import contextmanager

import psycopg2

import config

log = logging.getLogger("inforemidi")


class AppError(Exception):
    """Error dengan pesan bahasa Indonesia yang aman ditampilkan ke pengguna."""


@contextmanager
def koneksi():
    """Buka koneksi singkat. Otomatis commit kalau sukses, rollback kalau gagal, lalu tutup."""
    if not config.DATABASE_URL:
        raise AppError("Pengaturan database belum diisi. Periksa file .env (lihat README).")
    conn = psycopg2.connect(config.DATABASE_URL, connect_timeout=10)
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def pesan_error(e):
    """Ubah error apa pun menjadi pesan Indonesia yang ramah. Detail teknis hanya masuk log."""
    if isinstance(e, AppError):
        return str(e)
    log.exception("Error database", exc_info=e)
    teks = str(e).lower()
    if "too many" in teks or "remaining connection slots" in teks or "max client" in teks:
        return "Server sedang penuh. Tunggu beberapa detik lalu coba lagi."
    if "password authentication failed" in teks:
        return "Password database di file .env salah. Hubungi guru/pengelola aplikasi."
    if isinstance(e, psycopg2.OperationalError):
        return "Tidak bisa terhubung ke server. Periksa koneksi internet Anda lalu coba lagi."
    return "Terjadi kesalahan. Silakan coba lagi."


def jalankan_di_thread(app, fungsi, callback):
    """Jalankan `fungsi` di thread latar supaya jendela tidak macet.
    Setelah selesai, `callback(ok, hasil)` dipanggil di thread GUI.
    ok=True -> hasil berisi nilai kembalian; ok=False -> hasil berisi pesan error (teks)."""
    antrian = queue.Queue()

    def kerja():
        try:
            antrian.put((True, fungsi()))
        except Exception as e:
            antrian.put((False, pesan_error(e)))

    def cek():
        try:
            ok, hasil = antrian.get_nowait()
        except queue.Empty:
            app.after(100, cek)
            return
        callback(ok, hasil)

    threading.Thread(target=kerja, daemon=True).start()
    app.after(100, cek)

