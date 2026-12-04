# Membuat akun demo untuk uji coba (1 guru + 4 siswa). Aman dijalankan berulang.
# HANYA untuk percobaan: jangan dipakai di data penelitian yang sebenarnya.
import psycopg2

import auth
import config

DEMO_PASSWORD = "demo123"

# (username, nama, kelas, role)
AKUN_DEMO = [
    ("guru.demo", "Guru Demo", None, "guru"),
    ("siswa1", "Budi Santoso", "VII-A", "siswa"),
    ("siswa2", "Siti Aminah", "VII-B", "siswa"),
    ("siswa3", "Andi Darmawan", "VIII-A", "siswa"),
    ("siswa4", "Citra Kirana", "IX-A", "siswa"),
]


def main():
    if not config.DATABASE_URL:
        print("GAGAL: DATABASE_URL belum diisi di file .env")
        return
    try:
        with auth.koneksi() as cur:
            for username, nama, kelas, role in AKUN_DEMO:
                cur.execute(
                    "INSERT INTO users (username, full_name, kelas, role, password_hash) "
                    "VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
                    (username, nama, kelas, role, auth._hash(DEMO_PASSWORD)),
                )
                print(f"- {username} ({role})", "dibuat" if cur.rowcount else "sudah ada, dilewati")
    except psycopg2.Error as e:
        print("GAGAL:", str(e).strip())
        return
    print(f"Selesai. Kata sandi semua akun demo: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()

