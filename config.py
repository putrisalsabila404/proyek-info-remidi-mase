# Membaca pengaturan dari file .env (jangan isi rahasia langsung di kode)
import os
from dotenv import load_dotenv

# .env dicari di folder yang sama dengan file ini
FOLDER = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(FOLDER, ".env"))

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
KODE_GURU = os.getenv("KODE_GURU", "").strip()

MIN_PASSWORD = 6      # panjang minimal kata sandi
NILAI_TUNTAS = 70     # nilai >= 70 dianggap Tuntas

