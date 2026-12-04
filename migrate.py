# Menjalankan semua file SQL di folder migrations/ yang belum pernah dijalankan.
# Aman dijalankan berulang kali.
import os
import sys

import psycopg2

import config


def main():
    if not config.DATABASE_URL:
        print("GAGAL: DATABASE_URL belum diisi di file .env")
        sys.exit(1)

    folder = os.path.join(config.FOLDER, "migrations")
    file_sql = sorted(f for f in os.listdir(folder) if f.endswith(".sql"))

    try:
        conn = psycopg2.connect(config.DATABASE_URL, connect_timeout=10)
    except psycopg2.OperationalError as e:
        print("GAGAL terhubung ke database. Periksa DATABASE_URL dan internet Anda.")
        print("Detail:", str(e).strip())
        sys.exit(1)

    try:
        with conn, conn.cursor() as cur:
            cur.execute("CREATE TABLE IF NOT EXISTS schema_migrations (nama TEXT PRIMARY KEY)")
            cur.execute("SELECT nama FROM schema_migrations")
            sudah = {r[0] for r in cur.fetchall()}
            for nama in file_sql:
                if nama in sudah:
                    print(f"- {nama}: sudah pernah dijalankan, dilewati")
                    continue
                with open(os.path.join(folder, nama), encoding="utf-8") as f:
                    cur.execute(f.read())
                cur.execute("INSERT INTO schema_migrations (nama) VALUES (%s)", (nama,))
                print(f"- {nama}: BERHASIL dijalankan")
    finally:
        conn.close()
    print("Selesai.")


if __name__ == "__main__":
    main()

