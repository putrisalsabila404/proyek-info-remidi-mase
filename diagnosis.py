# ============================================================
# diagnosis.py
# Modul diagnosis hasil belajar dan rekomendasi remedial.
# Berisi penerapan tiga konsep dasar pemrograman:
#   1. FUNGSI       -> setiap tugas dipisah menjadi def ...()
#   2. PERCABANGAN  -> if / elif / else untuk menentukan keputusan
#   3. PENGULANGAN  -> for untuk memproses banyak soal / sub-subbab
# ============================================================
import config

KKM = config.NILAI_TUNTAS   # Kriteria Ketuntasan Minimal (dari config.py)


# ------------------------------------------------------------
# FUNGSI: menghitung nilai 0-100 dari jumlah benar dan jumlah soal
# ------------------------------------------------------------
def hitung_nilai(benar, total):
    # PERCABANGAN: mencegah pembagian dengan nol
    if total <= 0:
        return 0
    return int(benar / total * 100)


# ------------------------------------------------------------
# FUNGSI: menentukan apakah nilai sudah mencapai KKM
# ------------------------------------------------------------
def sudah_tuntas(nilai):
    return nilai >= KKM


# ------------------------------------------------------------
# FUNGSI + PERCABANGAN BERTINGKAT (if / elif / else)
# Menentukan predikat dan warna tampilan berdasarkan nilai.
# ------------------------------------------------------------
def tentukan_predikat(nilai):
    if not sudah_tuntas(nilai):          # di bawah KKM
        if nilai < 40:
            return "Sangat Kurang", "#d90429"
        else:
            return "Kurang", "#fca311"
    elif nilai >= 90:
        return "Sangat Baik", "#2a9d8f"
    elif nilai >= 80:
        return "Baik", "green"
    else:
        return "Cukup", "#466984"


# ------------------------------------------------------------
# FUNGSI + PERCABANGAN: rekomendasi belajar sesuai tingkat nilai
# ------------------------------------------------------------
def buat_rekomendasi(sub_subbab, nilai):
    if nilai == 100:
        return ""                                    # sempurna, tidak perlu saran
    elif sudah_tuntas(nilai):
        return f"Sudah tuntas. Kerjakan soal pengayaan materi {sub_subbab} agar makin mantap."
    elif nilai >= 40:
        return f"Remedial ringan: pelajari ulang bagian yang salah pada materi {sub_subbab}, lalu ulangi latihan soalnya."
    else:
        return f"Remedial penuh: pelajari kembali konsep dasar {sub_subbab} dari awal bersama guru, lalu ulangi latihan soalnya."


# ------------------------------------------------------------
# FUNGSI + PENGULANGAN + PERCABANGAN
# Mengoreksi jawaban siswa dan mengelompokkan hasil per sub-subbab.
#   daftar_soal  : list soal (punya 'sub_subbab' dan 'kunci')
#   jawaban_user : dict {indeks_soal: "A"/"B"/"C"/"D"}
# ------------------------------------------------------------
def koreksi_per_sub_subbab(daftar_soal, jawaban_user):
    rekap = {}
    # PENGULANGAN: memeriksa setiap soal satu per satu
    for i, soal in enumerate(daftar_soal):
        ss = soal["sub_subbab"]
        # PERCABANGAN: buat wadah baru kalau sub-subbab belum ada
        if ss not in rekap:
            rekap[ss] = {"benar": 0, "total": 0}
        rekap[ss]["total"] += 1
        # PERCABANGAN: tambah skor kalau jawaban sama dengan kunci
        if jawaban_user.get(i, "") == soal["kunci"]:
            rekap[ss]["benar"] += 1

    hasil = []
    # PENGULANGAN: mengubah rekap menjadi data diagnosis lengkap
    for ss, data in rekap.items():
        nilai = hitung_nilai(data["benar"], data["total"])
        tuntas = sudah_tuntas(nilai)
        hasil.append({
            "sub_subbab": ss,
            "nilai": nilai,
            "benar": data["benar"],
            "total": data["total"],
            "status": "Tuntas (✔)" if tuntas else "Perlu Remedial (!)",
            "warna": "green" if tuntas else "#fca311",
            "rekomendasi": buat_rekomendasi(ss, nilai),
        })
    return hasil


# ------------------------------------------------------------
# FUNGSI + PENGULANGAN + PERCABANGAN
# Mengambil sub-subbab yang belum tuntas, diurutkan dari nilai terendah,
# supaya siswa tahu materi mana yang harus diremedial lebih dulu.
# ------------------------------------------------------------
def prioritas_remedial(diagnosis_rinci):
    perlu = []
    for d in diagnosis_rinci:                 # PENGULANGAN
        if not sudah_tuntas(d["nilai"]):      # PERCABANGAN
            perlu.append(d)
    perlu.sort(key=lambda d: d["nilai"])      # nilai terendah di urutan pertama
    return perlu


# ------------------------------------------------------------
# FUNGSI + PERCABANGAN: kalimat ringkasan prioritas untuk ditampilkan
# ------------------------------------------------------------
def teks_prioritas(diagnosis_rinci):
    perlu = prioritas_remedial(diagnosis_rinci)
    if not perlu:
        return "Selamat, semua sub-subbab sudah tuntas."
    elif len(perlu) == 1:
        return f"Prioritas remedial: {perlu[0]['sub_subbab']} (nilai {perlu[0]['nilai']})."
    else:
        urutan = ", ".join(f"{i}. {d['sub_subbab']} ({d['nilai']})" for i, d in enumerate(perlu, 1))
        return f"Urutan prioritas remedial: {urutan}"
