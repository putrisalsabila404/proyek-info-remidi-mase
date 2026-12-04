# Simpan & ambil hasil tes dari database, plus ekspor CSV.
import csv
from datetime import date, datetime

import config
import diagnosis
from db import koneksi

FORMAT_TANGGAL = "%d %b %Y"   # sama dengan tampilan yang sudah ada di GUI


def status_dari_nilai(nilai):
    return "Tuntas" if nilai >= config.NILAI_TUNTAS else "Perlu Remedial"


def simpan_hasil(user_id, data):
    """Simpan satu hasil tes (data = dict dari selesaikan_ujian). Dua tabel disimpan dalam satu transaksi."""
    with koneksi() as cur:
        cur.execute(
            "INSERT INTO hasil_tes (user_id, bab, subbab, tanggal, bab_id, subbab_id) "
            "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (user_id, data["bab"], data["subbab"], date.today(),
             data.get("bab_id") or None, data.get("subbab_id") or None),
        )
        tes_id = cur.fetchone()[0]
        for d in data["diagnosis_rinci"]:
            cur.execute(
                "INSERT INTO hasil_diagnosis (hasil_tes_id, sub_subbab, nilai, status, jumlah_benar, jumlah_soal) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (tes_id, d["sub_subbab"], d["nilai"], status_dari_nilai(d["nilai"]),
                 d.get("benar"), d.get("total")),
            )
    return tes_id


def _bentuk_diag(sub_subbab, nilai, status, warna_remedial, benar=None, total=None):
    # Teks & warna dibuat sama seperti tampilan GUI sebelumnya
    tuntas = status == "Tuntas"
    return {
        "sub_subbab": sub_subbab,
        "nilai": nilai,
        "status": "Tuntas (✔)" if tuntas else "Perlu Remedial (!)",
        "warna": "green" if tuntas else warna_remedial,
        "benar": benar,
        "total": total,
        "rekomendasi": diagnosis.buat_rekomendasi(sub_subbab, nilai),
    }


def _kelompokkan(baris, warna_remedial):
    """Gabungkan baris (satu per sub-subbab) menjadi satu dict per tes."""
    hasil, urut = {}, []
    for tes_id, bab, subbab, tgl, nama, kelas, bab_id, subbab_id, ss, nilai, status, benar, total in baris:
        if tes_id not in hasil:
            hasil[tes_id] = {
                "nama": nama, "kelas": kelas, "bab": bab, "subbab": subbab,
                "bab_id": bab_id, "subbab_id": subbab_id,
                "tanggal": tgl.strftime(FORMAT_TANGGAL), "diagnosis_rinci": [],
            }
            urut.append(tes_id)
        hasil[tes_id]["diagnosis_rinci"].append(_bentuk_diag(ss, nilai, status, warna_remedial, benar, total))
    return [hasil[i] for i in urut]


_SELECT = (
    "SELECT t.id, t.bab, t.subbab, t.tanggal, u.full_name, u.kelas, t.bab_id, t.subbab_id, "
    "d.sub_subbab, d.nilai, d.status, d.jumlah_benar, d.jumlah_soal "
    "FROM hasil_tes t JOIN users u ON u.id = t.user_id "
    "JOIN hasil_diagnosis d ON d.hasil_tes_id = t.id "
)


def ambil_riwayat_siswa(user_id):
    """Riwayat milik satu siswa, urut dari yang terlama (GUI membaliknya sendiri)."""
    with koneksi() as cur:
        cur.execute(_SELECT + "WHERE t.user_id = %s ORDER BY t.created_at, t.id, d.id", (user_id,))
        return _kelompokkan(cur.fetchall(), "#fca311")


def ambil_semua_hasil(kelas=None):
    """Semua hasil siswa untuk Dashboard Guru. kelas=None berarti semua kelas. Terbaru di atas."""
    with koneksi() as cur:
        if kelas:
            cur.execute(_SELECT + "WHERE u.kelas = %s ORDER BY t.created_at DESC, t.id DESC, d.id", (kelas,))
        else:
            cur.execute(_SELECT + "ORDER BY t.created_at DESC, t.id DESC, d.id")
        return _kelompokkan(cur.fetchall(), "#d90429")


def hitung_siswa(kelas=None):
    """Jumlah siswa terdaftar (semua kelas, atau satu kelas)."""
    with koneksi() as cur:
        if kelas:
            cur.execute("SELECT COUNT(*) FROM users WHERE role = 'siswa' AND kelas = %s", (kelas,))
        else:
            cur.execute("SELECT COUNT(*) FROM users WHERE role = 'siswa'")
        return cur.fetchone()[0]


def ekspor_csv(data_list, path):
    """Tulis data ke CSV (satu baris per sub-subbab). utf-8-sig supaya Excel membaca dengan benar."""
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Nama", "Kelas", "Bab", "Subbab", "Tanggal", "Sub-subbab", "Jumlah Soal", "Jawaban Benar", "Benar/Soal", "Nilai", "Predikat", "Status", "Rekomendasi"])
        for t in data_list:
            for d in t["diagnosis_rinci"]:
                status = "Tuntas" if diagnosis.sudah_tuntas(d["nilai"]) else "Perlu Remedial"
                predikat, _ = diagnosis.tentukan_predikat(d["nilai"])
                benar, total = d.get("benar"), d.get("total")
                rasio = f"{benar}/{total}" if total else ""
                w.writerow([t["nama"], t["kelas"], t["bab"], t["subbab"], t["tanggal"],
                            d["sub_subbab"], total if total is not None else "",
                            benar if benar is not None else "", rasio,
                            d["nilai"], predikat, status, d.get("rekomendasi", "")])

