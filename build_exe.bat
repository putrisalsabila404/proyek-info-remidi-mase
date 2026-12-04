@echo off
REM Jalankan file ini dari folder proyek (yang berisi strukturdata.py)
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller
python -c "from PIL import Image; Image.open('logo.png').save('logo.ico', sizes=[(256,256),(64,64),(32,32),(16,16)])" 2>nul
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
pyinstaller --noconfirm InfoRemidiMase.spec
if not exist dist\InfoRemidiMase.exe (
    echo BUILD GAGAL. Lihat pesan error di atas.
    pause
    exit /b 1
)
REM Salin juga file pendukung ke samping exe (cadangan bila config.py membaca dari folder exe)
copy /y bank_soal.json dist\ >nul
copy /y logo.png dist\ >nul
if exist .env copy /y .env dist\ >nul
echo.
echo SELESAI. Bagikan isi folder dist ke laptop siswa.
pause
