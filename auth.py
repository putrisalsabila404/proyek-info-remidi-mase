# Daftar & masuk. Kata sandi disimpan sebagai hash bcrypt, tidak pernah teks asli.
import bcrypt
import psycopg2.errors

import config
from db import AppError, koneksi


def _hash(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _cocok(password, password_hash):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def register(username, nama, kelas, role, password, konfirmasi, kode_guru=""):
    """Daftarkan akun baru. role: 'siswa' atau 'guru'. Melempar AppError kalau input salah."""
    username = username.strip().lower()
    nama = nama.strip()

    if not nama or not username or not password or not konfirmasi:
        raise AppError("Semua kolom wajib diisi.")
    if len(password) < config.MIN_PASSWORD:
        raise AppError(f"Kata sandi minimal {config.MIN_PASSWORD} karakter.")
    if len(password.encode("utf-8")) > 72:
        raise AppError("Kata sandi terlalu panjang (maksimal 72 karakter).")
    if password != konfirmasi:
        raise AppError("Konfirmasi kata sandi tidak sama.")
    if role == "guru":
        # Kode guru dicek supaya tidak sembarang orang bisa jadi guru
        if not config.KODE_GURU:
            raise AppError("KODE_GURU belum diisi di file .env.")
        if kode_guru.strip() != config.KODE_GURU:
            raise AppError("Kode guru salah.")
        kelas = None
    elif not kelas:
        raise AppError("Pilih kelas terlebih dahulu.")

    try:
        with koneksi() as cur:
            cur.execute(
                "INSERT INTO users (username, full_name, kelas, role, password_hash) "
                "VALUES (%s, %s, %s, %s, %s)",
                (username, nama, kelas, role, _hash(password)),
            )
    except psycopg2.errors.UniqueViolation:
        raise AppError("Username guru sudah dipakai. Coba username lain." if role == "guru" else "Username sudah terdaftar di kelas ini. Coba username lain, atau pilih kelas yang berbeda.")


def login(username, password, role, kelas=None):
    """Cek username, kelas (khusus siswa) & kata sandi. Mengembalikan dict user, atau melempar AppError.
    Username yang sama boleh ada di kelas berbeda, jadi siswa wajib memilih kelasnya."""
    username = username.strip().lower()
    if not username or not password:
        raise AppError("Username dan kata sandi wajib diisi.")
    if role == "siswa" and not kelas:
        raise AppError("Pilih kelas terlebih dahulu.")

    with koneksi() as cur:
        if role == "siswa":
            cur.execute(
                "SELECT id, username, full_name, kelas, role, password_hash FROM users "
                "WHERE username = %s AND role = 'siswa' AND kelas = %s",
                (username, kelas),
            )
        else:
            cur.execute(
                "SELECT id, username, full_name, kelas, role, password_hash FROM users "
                "WHERE username = %s AND role = 'guru'",
                (username,),
            )
        baris = cur.fetchone()

    if baris is None:
        if role == "siswa":
            raise AppError(f"Username tidak ditemukan di kelas {kelas}. Periksa pilihan kelas, atau klik 'Daftar di sini'.")
        raise AppError("Username guru tidak ditemukan. Belum punya akun? Klik 'Daftar di sini'.")
    if not _cocok(password, baris[5]):
        raise AppError("Kata sandi salah.")

    return {"id": baris[0], "username": baris[1], "nama": baris[2], "kelas": baris[3], "role": baris[4]}
