-- Menyimpan id bab & subbab pada setiap hasil tes, supaya progres siswa
-- dan filter guru (bab/subbab) akurat. Aman dijalankan berulang.
ALTER TABLE hasil_tes ADD COLUMN IF NOT EXISTS bab_id TEXT;
ALTER TABLE hasil_tes ADD COLUMN IF NOT EXISTS subbab_id TEXT;
CREATE INDEX IF NOT EXISTS idx_hasil_tes_user_subbab ON hasil_tes (user_id, subbab_id);
