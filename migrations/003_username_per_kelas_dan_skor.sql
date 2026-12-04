-- 1) Username boleh sama di kelas berbeda (unik per username + kelas).
--    Guru tidak punya kelas, jadi username guru tetap unik di antara guru.
DO $$
DECLARE r RECORD;
BEGIN
  -- hapus constraint UNIQUE yang hanya berlaku pada kolom username
  FOR r IN
    SELECT c.conname
    FROM pg_constraint c
    WHERE c.conrelid = 'public.users'::regclass
      AND c.contype = 'u'
      AND array_length(c.conkey, 1) = 1
      AND (SELECT a.attname FROM pg_attribute a
           WHERE a.attrelid = c.conrelid AND a.attnum = c.conkey[1]) = 'username'
  LOOP
    EXECUTE format('ALTER TABLE public.users DROP CONSTRAINT %I', r.conname);
  END LOOP;

  -- hapus unique index tunggal pada username (yang bukan bagian constraint)
  FOR r IN
    SELECT i.relname
    FROM pg_index x
    JOIN pg_class i ON i.oid = x.indexrelid
    WHERE x.indrelid = 'public.users'::regclass
      AND x.indisunique AND NOT x.indisprimary
      AND x.indnatts = 1 AND x.indexprs IS NULL
      AND (SELECT a.attname FROM pg_attribute a
           WHERE a.attrelid = x.indrelid AND a.attnum = x.indkey[0]) = 'username'
  LOOP
    EXECUTE format('DROP INDEX public.%I', r.relname);
  END LOOP;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS users_username_kelas_uq
  ON public.users (username, COALESCE(kelas, ''));

-- 2) Simpan jumlah soal & jawaban benar per sub-subbab.
ALTER TABLE hasil_diagnosis ADD COLUMN IF NOT EXISTS jumlah_benar INTEGER;
ALTER TABLE hasil_diagnosis ADD COLUMN IF NOT EXISTS jumlah_soal INTEGER;
