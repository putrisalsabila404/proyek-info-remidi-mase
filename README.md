# INFO REMIDI MASE

Aplikasi komputer (desktop) untuk tes diagnostik dan remedial matematika siswa SMP kelas VII–IX. Siswa mendaftar, masuk, mengerjakan tes, lalu hasilnya otomatis tersimpan di internet (database Supabase). Guru bisa melihat semua hasil siswa dari komputer mana pun dan mengunduhnya sebagai file CSV untuk Excel/SPSS.

---

## 1. Membuat akun Supabase (gratis)

1. Buka https://supabase.com lalu klik **Start your project** dan daftar (bisa dengan akun Google/GitHub).
2. Klik **New project**. Isi:
   - **Name**: bebas, misalnya `info-remidi-mase`
   - **Database Password**: buat password yang kuat, lalu **CATAT**. Anda akan membutuhkannya.
   - **Region**: pilih yang terdekat (misalnya Singapore).
3. Klik **Create new project** dan tunggu 1–2 menit sampai selesai.

## 2. Mengambil connection string (alamat database)

1. Di halaman project, klik tombol **Connect** (bagian atas).
2. Pilih **Transaction pooler** (port **6543**). Jangan pilih *Direct connection*.
3. Salin teks yang mirip seperti ini:
   `postgresql://postgres.abcdefgh:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres`
4. Ganti tulisan `[YOUR-PASSWORD]` dengan password database dari langkah 1 (tanpa tanda kurung siku).

> Tampilan Supabase bisa berubah. Intinya: cari "Connection string" jenis **pooler**.

## 3. Mengisi file `.env`

1. Di folder aplikasi, salin file `.env.example` menjadi `.env` (nama persis `.env`).
2. Buka `.env` dengan Notepad, lalu isi:
   ```
   DATABASE_URL=(connection string dari langkah 2)
   KODE_GURU=(kode rahasia buatan Anda, misalnya guru2026)
   ```
3. Simpan. **Jangan** mengirim file `.env` ke orang lain atau mengunggahnya ke internet.

## 4. Memasang Python dan paket yang dibutuhkan

1. Unduh Python dari https://www.python.org/downloads/ lalu instal. **Centang "Add Python to PATH"** di layar pertama.
2. Buka folder aplikasi, klik kolom alamat folder, ketik `cmd`, lalu Enter.
3. Ketik perintah berikut, lalu Enter:
   ```
   pip install -r requirements.txt
   ```

## 5. Membuat tabel dan data contoh

Di jendela `cmd` yang sama:

```
python migrate.py
```
Jika berhasil muncul tulisan `BERHASIL dijalankan`. Perintah ini aman diulang (yang sudah ada dilewati).

Opsional, untuk uji coba, buat akun demo:
```
python seed.py
```
Akun demo (kata sandi semuanya `demo123`): guru `guru.demo`, siswa `siswa1` sampai `siswa4`.
**Jangan jalankan seed pada data penelitian sebenarnya.**

## 6. Menjalankan aplikasi

```
python strukturdata.py
```

- **Siswa**: klik *Daftar di sini*, isi data, lalu masuk. Setelah tes selesai, klik **Kumpulkan Jawaban**.
- **Guru**: di halaman Daftar pilih **Guru**, isi **Kode Guru** sesuai `KODE_GURU` di `.env`. Kode ini hanya untuk guru.
- Aplikasi bisa dijalankan di banyak komputer sekaligus. Setiap komputer memakai file `.env` yang sama.

## 7. Guru mengekspor data ke Excel / SPSS

1. Masuk sebagai guru.
2. (Opsional) pilih kelas di menu filter.
3. Klik **⬇ Ekspor CSV** di sisi kiri, pilih lokasi simpan.
4. Buka file `.csv` dengan Excel. Satu baris berisi satu sub-subbab (nama, kelas, bab, subbab, tanggal, nilai, status). SPSS bisa mengimpor CSV lewat *File > Import Data > CSV*.

## 8. Mengatasi masalah

| Pesan / masalah | Penyebab dan solusi |
|---|---|
| "Kata sandi salah" | Periksa huruf besar/kecil. Belum punya akun? Daftar dulu. Lupa kata sandi: hubungi guru (tombol "Lupa Kata Sandi" belum berfungsi). |
| "Tidak bisa terhubung ke server" | Internet mati. Hasil tes **tidak hilang**: tetap ada di aplikasi, lalu klik **Coba Kirim Lagi** di halaman Riwayat saat internet kembali. Jangan tutup aplikasi sebelum terkirim. |
| `connection refused` / gagal terhubung saat `migrate.py` | Alamat di `DATABASE_URL` salah ketik, atau project Supabase sedang dijeda (lihat bagian 9). Buka dashboard Supabase dan klik **Restore/Resume**. |
| "Password database di file .env salah" | Password di `DATABASE_URL` tidak sesuai. Di Supabase: *Project Settings > Database > Reset database password*, lalu perbarui `.env`. |
| "Server sedang penuh" / too many connections | Terlalu banyak yang menekan tombol bersamaan. Tunggu beberapa detik lalu coba lagi. Pastikan memakai alamat **pooler** (port 6543). |
| "Pengaturan database belum diisi" | File `.env` belum dibuat atau namanya salah (jangan `.env.txt`). |
| `pip` / `python` tidak dikenali | Python belum dipasang dengan "Add Python to PATH". Pasang ulang. |

## 9. Apakah Supabase gratis cukup untuk 50 siswa?

**Ya, cukup untuk uji coba/penelitian 50 siswa.** Alasannya: aplikasi hanya membuka koneksi sebentar (login, simpan hasil, lalu tutup), dan data tiap tes sangat kecil. Hasil uji beban lokal: 50 login dan simpan bersamaan selesai tanpa gagal (uji pada PostgreSQL lokal, bukan Supabase).

Batas paket gratis (angka per saat penulisan, bisa berubah, cek https://supabase.com/pricing):
- **Database 500 MB**: sangat cukup. Ribuan hasil tes hanya memakai beberapa MB.
- **Project dijeda otomatis setelah 1 minggu tanpa aktivitas**: buka dashboard dan klik Resume. **Buka aplikasi atau dashboard minimal seminggu sekali selama penelitian.**
- **Koneksi**: sekitar 200 klien ke pooler, tetapi hanya belasan koneksi aktif ke database sekaligus. Cukup karena koneksi singkat. Jika sering muncul "Server sedang penuh", minta siswa mengumpulkan jawaban bergantian beberapa detik.
- Paket gratis **tidak punya backup otomatis harian**. Ekspor CSV secara berkala.

## 10. Keamanan: baca ini

Aplikasi ini membawa alamat dan password database di file `.env` pada setiap komputer. **Siapa pun yang bisa membuka file itu bisa membaca atau menghapus seluruh data.** Itu risiko bawaan aplikasi desktop yang langsung terhubung ke database.

Pendekatan paling sederhana untuk uji coba skripsi:
- Pakai project Supabase **khusus penelitian ini** (jangan dipakai untuk hal lain).
- Pasang `.env` hanya di komputer lab yang dipercaya, jangan dibagikan ke siswa.
- Ekspor CSV secara berkala sebagai cadangan.
- **Setelah penelitian selesai, ganti password database** (atau hapus project).
- Data yang disimpan hanya nama, kelas, dan nilai. Kata sandi akun disimpan terenkripsi (bcrypt), tidak pernah berupa teks asli.

Kekurangannya: tidak ada pembatasan hak akses di tingkat database. Untuk penggunaan luas (sekolah sungguhan/publik), dibutuhkan server perantara (API), yang di luar cakupan aplikasi ini.

## 11. Membuat file .exe untuk komputer lab (singkat)

```
pip install pyinstaller
pyinstaller --onefile --windowed --collect-all customtkinter --add-data "logo.png;." strukturdata.py
```
Hasilnya ada di folder `dist`. Letakkan file `.env` **di sebelah** file `.exe` (satu folder) pada setiap komputer. Catatan: file .exe belum diuji oleh pembuat README ini.

## Future improvements (belum dikerjakan)

- Reset kata sandi oleh guru.
- Soal dipindah ke database agar guru bisa mengedit tanpa mengubah kode.
- Tombol "Ingat Saya" dan "Lupa Kata Sandi" saat ini hanya tampilan.
- Pengacakan soal, timer, dan analisis butir soal.
- Server perantara (API) agar password database tidak ada di komputer siswa.
- Cadangan data otomatis.

