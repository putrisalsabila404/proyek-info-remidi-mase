-- Tabel awal INFO REMIDI MASE. Aman dijalankan berulang (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS users (
    id            BIGSERIAL PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    full_name     TEXT NOT NULL,
    kelas         TEXT,                                   -- kosong untuk guru
    role          TEXT NOT NULL CHECK (role IN ('siswa', 'guru')),
    password_hash TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS hasil_tes (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bab        TEXT NOT NULL,
    subbab     TEXT NOT NULL,
    tanggal    DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS hasil_diagnosis (
    id           BIGSERIAL PRIMARY KEY,
    hasil_tes_id BIGINT NOT NULL REFERENCES hasil_tes(id) ON DELETE CASCADE,
    sub_subbab   TEXT NOT NULL,
    nilai        INTEGER NOT NULL CHECK (nilai BETWEEN 0 AND 100),
    status       TEXT NOT NULL CHECK (status IN ('Tuntas', 'Perlu Remedial'))
);

CREATE INDEX IF NOT EXISTS idx_hasil_tes_user ON hasil_tes(user_id);
CREATE INDEX IF NOT EXISTS idx_hasil_diagnosis_tes ON hasil_diagnosis(hasil_tes_id);

