# Bank soal lokal: membaca bank_soal.json (jenjang VII, VIII, IX).
# Pengganti endpoint /materi dan /soal pada server.py, jadi tidak perlu server Flask.
import json
import os

import config

FILE_SOAL = os.path.join(config.FOLDER, "bank_soal.json")
_cache = None


def _bank():
    global _cache
    if _cache is None:
        with open(FILE_SOAL, "r", encoding="utf-8") as f:
            _cache = json.load(f)
    return _cache


def ambil_tingkat(kelas_atau_tingkat):
    """'IX-A' -> 'IX', 'ix' -> 'IX'"""
    return (kelas_atau_tingkat or "").split("-")[0].strip().upper()


def daftar_materi(kelas_atau_tingkat):
    """Daftar bab & subbab untuk satu jenjang. Kosong kalau file/jenjang tidak ada."""
    try:
        data = _bank().get(ambil_tingkat(kelas_atau_tingkat))
    except (OSError, ValueError):
        return []
    if not data:
        return []
    return [
        {
            "id": b["id"],
            "judul": f"Bab {b['no']} - {b['judul']}",
            "subbab": [
                {"id": s["id"], "judul": f"Subbab {s['no']} - {s['judul']}"}
                for s in b["subbab"]
            ],
        }
        for b in data["bab"]
    ]


def ambil_soal(kelas_atau_tingkat, subbab_id):
    """Semua soal satu subbab, diberi nomor urut 1..N."""
    try:
        data = _bank().get(ambil_tingkat(kelas_atau_tingkat))
    except (OSError, ValueError):
        return []
    if not data:
        return []
    for b in data["bab"]:
        for s in b["subbab"]:
            if s["id"] != subbab_id:
                continue
            daftar, nomor = [], 1
            for ss in s["sub_subbab"]:
                for q in ss["soal"]:
                    daftar.append({
                        "id": q["id"],
                        "no": nomor,
                        "sub_subbab": f"{ss['kode']} {ss['judul']}",
                        "kunci": q["kunci"],
                        "pertanyaan": q["pertanyaan"],
                        "opsi": q["opsi"],
                    })
                    nomor += 1
            return daftar
    return []
