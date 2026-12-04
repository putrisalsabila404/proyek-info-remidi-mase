import os
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image, ImageTk
from datetime import datetime

import auth
import config
import hasil as hasildb
import soal as bank
import diagnosis   # modul fungsi, pengulangan, dan percabangan untuk diagnosis
from db import jalankan_di_thread, pesan_error

FOLDER = os.path.dirname(os.path.abspath(__file__))
LOGO = next((os.path.join(FOLDER, n) for n in ("logo.png", "logo.jpg")
             if os.path.exists(os.path.join(FOLDER, n))), os.path.join(FOLDER, "logo.png"))

OPSI_KELAS = ["VII-A", "VII-B", "VII-C", "VIII-A", "VIII-B", "VIII-C", "IX-A", "IX-B", "IX-C"]
PILIH_KELAS = "🏫  Pilih Kelas"

ctk.set_appearance_mode("light")  
ctk.set_default_color_theme("blue")

def create_gradient(width, height, color1, color2):
    base = Image.new('RGB', (width, height), color1)
    top = Image.new('RGB', (width, height), color2)
    mask = Image.new('L', (width, height))
    mask_data = []
    for y in range(height):
        mask_data.extend([int(255 * (y / height))] * width)
    mask.putdata(mask_data)
    base.paste(top, (0, 0), mask)
    return base

def show_popup_info(parent, title, message, color="#1d3557"):
    popup = ctk.CTkToplevel(parent)
    popup.title(title)
    popup.geometry("360x180")
    popup.resizable(False, False)
    popup.attributes("-topmost", True)
    popup.grab_set()
    
    ctk.CTkLabel(popup, text=title, font=("Arial", 14, "bold"), text_color=color).pack(pady=(20, 5))
    ctk.CTkLabel(popup, text=message, font=("Arial", 10), text_color="gray", wraplength=300).pack(pady=(0, 20))
    ctk.CTkButton(popup, text="OK", width=100, fg_color=color, command=popup.destroy).pack()

def ringkasan_skor(data):
    """(total benar, total soal) dari semua sub-subbab; None untuk data lama yang belum menyimpan jumlah soal."""
    diag = data.get('diagnosis_rinci', [])
    if not diag or any(d.get('total') is None or d.get('benar') is None for d in diag):
        return None
    return sum(d['benar'] for d in diag), sum(d['total'] for d in diag)


def teks_ringkasan(data):
    r = ringkasan_skor(data)
    if not r:
        return ""
    benar, total = r
    persen = round(benar / total * 100) if total else 0
    return f"Total soal: {total}   •   Jawaban benar: {benar}   •   Benar/Soal: {benar}/{total} ({persen}%)"


def teks_rasio(diag):
    """'4/5' untuk satu sub-subbab, atau '-' kalau data lama."""
    if diag.get('total') is None or diag.get('benar') is None:
        return "-"
    return f"{diag['benar']}/{diag['total']}"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("INFO REMIDI MASE")
        self.geometry("950x650")
        self.resizable(True, True)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.current_username = "Siswa"
        self.current_kelas = "VII-A"
        self.current_user_id = None
        self.global_riwayat_tes = []
        self.global_subbab_selesai = set()
        self.belum_tersimpan = []   # hasil tes yang gagal dikirim tetap aman di memori
        self.pesan_simpan = ""      # alasan gagal kirim terakhir
        self.pesan_muat = ""        # alasan gagal memuat riwayat
        self.sedang_kirim = False

        self.frames = {}

        for F in (LoginWindow, RegisterWindow, StudentDashboardWindow, HistoryWindow, GuideWindow, DiagnosticTestWindow, TeacherDashboardWindow):
            page_name = F.__name__
            frame = F(parent=self, controller=self)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("LoginWindow")

    def show_frame(self, page_name):
        frame = self.frames[page_name]
        if hasattr(frame, 'refresh_data'):
            frame.refresh_data()
        frame.tkraise()

    def login_user(self, user):
        """user = dict dari auth.login: id, username, nama, kelas, role."""
        nama = user["nama"]
        kelas = user["kelas"] or "-"
        self.current_user_id = user["id"]
        self.current_username = nama
        self.current_kelas = kelas

        self.global_riwayat_tes = []
        self.global_subbab_selesai = set()
        self.pesan_muat = ""

        for frame_name, frame in self.frames.items():
            if hasattr(frame, 'update_user'):
                frame.update_user(nama, kelas)

        if user["role"] == "guru":
            self.show_frame("TeacherDashboardWindow")
        else:
            self.show_frame("StudentDashboardWindow")
            self.muat_riwayat()

    def belum_tersimpan_user(self):
        return [d for d in self.belum_tersimpan if d.get("user_id") == self.current_user_id]

    def muat_riwayat(self):
        """Ambil riwayat siswa dari database (thread latar), lalu segarkan halaman."""
        user_id = self.current_user_id
        self.pesan_muat = ""

        def selesai(ok, hasil):
            if user_id != self.current_user_id:
                return  # sudah ganti akun
            if ok:
                self.global_riwayat_tes = hasil + self.belum_tersimpan_user()
                self.global_subbab_selesai = {d["subbab_id"] for d in self.global_riwayat_tes if d.get("subbab_id")}
                self.pesan_muat = ""
            else:
                self.pesan_muat = hasil
            for nama in ("StudentDashboardWindow", "HistoryWindow"):
                self.frames[nama].refresh_data()

        jalankan_di_thread(self, lambda: hasildb.ambil_riwayat_siswa(user_id), selesai)

    def tambah_riwayat(self, data_tes):
        data_tes["user_id"] = self.current_user_id
        self.global_riwayat_tes.append(data_tes)
        if data_tes.get('subbab_id'):
            self.global_subbab_selesai.add(data_tes['subbab_id'])
        self.belum_tersimpan.append(data_tes)

    def kirim_belum_tersimpan(self):
        """Kirim semua hasil yang belum tersimpan ke database (thread latar)."""
        if self.sedang_kirim or not self.belum_tersimpan:
            return
        antrian = list(self.belum_tersimpan)
        self.sedang_kirim = True
        self.pesan_simpan = "Sedang mengirim..."
        self.frames["HistoryWindow"].perbarui_banner()

        def kerja():
            tersimpan = []
            try:
                for d in antrian:
                    hasildb.simpan_hasil(d["user_id"], d)
                    tersimpan.append(d)
            except Exception as e:
                return tersimpan, pesan_error(e)
            return tersimpan, None

        def selesai(ok, hasil):
            tersimpan, error = hasil if ok else ([], hasil)
            self.belum_tersimpan = [d for d in self.belum_tersimpan if not any(d is t for t in tersimpan)]
            self.sedang_kirim = False
            self.pesan_simpan = f"{error} Hasil Anda aman di aplikasi, klik Coba Kirim Lagi." if error else ""
            self.frames["HistoryWindow"].perbarui_banner()

        jalankan_di_thread(self, kerja, selesai)

    def coba_lagi(self):
        self.kirim_belum_tersimpan()
        if self.pesan_muat and self.current_user_id:
            self.muat_riwayat()

    def get_tingkat(self, kelas):
        # 'IX-A' -> 'IX'
        return kelas.split('-')[0].strip() if kelas and '-' in kelas else ''

    def ambil_materi(self, kelas):
        # Daftar Bab & Subbab sesuai jenjang kelas, dibaca dari bank_soal.json
        return bank.daftar_materi(self.get_tingkat(kelas))


# ==========================================
# 1. HALAMAN LOGIN
# ==========================================
class LoginWindow(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        gradient_img = create_gradient(950, 650, "#cd8a48", "#b1c065")
        self.bg_image = ctk.CTkImage(light_image=gradient_img, size=(950, 650))
        self.bg_label = ctk.CTkLabel(self, image=self.bg_image, text="")
        self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        self.main_frame = ctk.CTkFrame(self, fg_color="white", corner_radius=20, width=450, height=590)
        self.main_frame.place(relx=0.5, rely=0.5, anchor="center")
        self.main_frame.pack_propagate(False)

        try:
            my_logo = ctk.CTkImage(light_image=Image.open(LOGO), size=(100, 85))
            ctk.CTkLabel(self.main_frame, image=my_logo, text="").pack(pady=(12, 0))
        except:
            pass 

        self.title_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.title_frame.pack(pady=(2, 0))
        ctk.CTkLabel(self.title_frame, text="INFO REMIDI ", font=("Arial", 16, "bold"), text_color="#1d3557").pack(side="left")
        ctk.CTkLabel(self.title_frame, text="MASE", font=("Arial", 16, "bold"), text_color="#fca311").pack(side="left")

        ctk.CTkLabel(self.main_frame, text="APLIKASI DIAGNOSIS & REMEDIAL MATEMATIKA", font=("Arial", 9), text_color="gray").pack(pady=(0, 6))
        ctk.CTkLabel(self.main_frame, text="Masuk ke Akun Anda", font=("Arial", 12, "bold"), text_color="#1d3557").pack(pady=(0, 6))

        self.username_entry = ctk.CTkEntry(self.main_frame, placeholder_text="👤  Username / NIS", width=300, height=34, border_color="gray", corner_radius=8)
        self.username_entry.pack(pady=(0, 6))

        self.combo_kelas = ctk.CTkComboBox(self.main_frame, values=OPSI_KELAS, state="readonly", width=300, height=34, fg_color="white", text_color="black", button_color="#1d3557", border_color="gray", corner_radius=8)
        self.combo_kelas.pack(pady=(0, 6))
        self.combo_kelas.set(PILIH_KELAS)

        self.password_entry = ctk.CTkEntry(self.main_frame, placeholder_text="🔒  Kata Sandi", show="*", width=300, height=34, border_color="gray", corner_radius=8)
        self.password_entry.pack(pady=(0, 6))

        self.role_var = ctk.StringVar(value="Siswa")
        self.seg_role = ctk.CTkSegmentedButton(self.main_frame, values=["Siswa", "Guru"], variable=self.role_var, width=300, height=28, selected_color="#62738A", command=self.on_role_change)
        self.seg_role.pack(pady=(0, 6))

        self.options_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent", width=300)
        self.options_frame.pack(pady=(0, 6))
        ctk.CTkButton(self.options_frame, text="Lupa Kata Sandi?", font=("Arial", 10), fg_color="transparent", text_color="gray", hover_color="#f0f2f5",
                      command=lambda: show_popup_info(self, "Lupa Kata Sandi", "Hubungi guru Anda untuk bantuan mengatur ulang kata sandi.", "#1d3557")).pack()

        self.btn_masuk = ctk.CTkButton(self.main_frame, text="Masuk", font=("Arial", 12, "bold"), fg_color="#fca311", text_color="black", hover_color="#e08e0b", width=300, height=35, corner_radius=8, command=self.do_login)
        self.btn_masuk.pack(pady=(0, 6))

        self.lbl_pesan = ctk.CTkLabel(self.main_frame, text="", font=("Arial", 10), text_color="#d90429", wraplength=300)
        self.lbl_pesan.pack(pady=(0, 4))

        self.register_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.register_frame.pack(pady=(0, 5))
        ctk.CTkLabel(self.register_frame, text="Belum punya akun? ", font=("Arial", 10), text_color="black").pack(side="left")
        self.register_link = ctk.CTkLabel(self.register_frame, text="Daftar di sini", font=("Arial", 10, "bold", "underline"), text_color="blue", cursor="hand2")
        self.register_link.pack(side="left")
        self.register_link.bind("<Button-1>", lambda e: controller.show_frame("RegisterWindow"))

    def on_role_change(self, value):
        if value == "Guru":
            self.combo_kelas.pack_forget()
            self.username_entry.configure(placeholder_text="👤  Username / NIP")
        else:
            self.combo_kelas.pack(before=self.password_entry, pady=(0, 6))
            self.username_entry.configure(placeholder_text="👤  Username / NIS")

    def do_login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        role = self.role_var.get().lower()
        kelas = None
        if role == "siswa":
            kelas = self.combo_kelas.get()
            if kelas not in OPSI_KELAS:
                self.lbl_pesan.configure(text="Pilih kelas terlebih dahulu.", text_color="#d90429")
                return

        self.btn_masuk.configure(state="disabled", text="Memeriksa...")
        self.lbl_pesan.configure(text="")

        def selesai(ok, hasil):
            self.btn_masuk.configure(state="normal", text="Masuk")
            if not ok:
                self.lbl_pesan.configure(text=hasil, text_color="#d90429")
                return
            self.controller.login_user(hasil)

        jalankan_di_thread(self.controller, lambda: auth.login(username, password, role, kelas), selesai)

    def refresh_data(self):
        # Kosongkan kata sandi & pesan setiap kali halaman login ditampilkan
        self.password_entry.delete(0, "end")
        self.lbl_pesan.configure(text="")
        self.role_var.set("Siswa")
        self.on_role_change("Siswa")


# ==========================================
# 2. HALAMAN REGISTER
# ==========================================
class RegisterWindow(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        gradient_img = create_gradient(950, 650, "#cd8a48", "#b1c065")
        self.bg_image = ctk.CTkImage(light_image=gradient_img, size=(950, 650))
        self.bg_label = ctk.CTkLabel(self, image=self.bg_image, text="")
        self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        self.main_frame = ctk.CTkFrame(self, fg_color="white", corner_radius=20, width=440, height=640)
        self.main_frame.place(relx=0.5, rely=0.5, anchor="center")
        self.main_frame.pack_propagate(False)

        ctk.CTkLabel(self.main_frame, text="INFO REMIDI MASE", font=("Arial", 15, "bold"), text_color="#1d3557").pack(pady=(20, 2))
        ctk.CTkLabel(self.main_frame, text="Silahkan lengkapi data diri Anda untuk mendaftar.", font=("Arial", 10), text_color="gray").pack(pady=(0, 12))

        self.nama_entry = ctk.CTkEntry(self.main_frame, placeholder_text="👤  Nama Lengkap", width=340, height=35)
        self.nama_entry.pack(pady=(0, 8))
        
        self.role_var = ctk.StringVar(value="Siswa")
        self.seg_role = ctk.CTkSegmentedButton(self.main_frame, values=["Siswa", "Guru"], variable=self.role_var, width=340, height=28, selected_color="#62738A", command=self.on_role_change)
        self.seg_role.pack(pady=(0, 8))

        self.id_entry = ctk.CTkEntry(self.main_frame, placeholder_text="🪪  NIS / Username", width=340, height=35)
        self.id_entry.pack(pady=(0, 8))

        opsi_kelas = ["VII-A", "VII-B", "VII-C", "VIII-A", "VIII-B", "VIII-C", "IX-A", "IX-B", "IX-C"]
        self.combo_kelas = ctk.CTkComboBox(self.main_frame, values=OPSI_KELAS, state="readonly", width=340, height=35, fg_color="white", text_color="black", button_color="#1d3557")
        self.combo_kelas.pack(pady=(0, 8))
        self.combo_kelas.set(PILIH_KELAS)

        self.kode_guru_entry = ctk.CTkEntry(self.main_frame, placeholder_text="🔑  Kode Guru", show="*", width=340, height=35)

        self.pass_entry = ctk.CTkEntry(self.main_frame, placeholder_text="🔒  Kata Sandi", show="*", width=340, height=35)
        self.pass_entry.pack(pady=(0, 8))
        
        self.confirm_pass_entry = ctk.CTkEntry(self.main_frame, placeholder_text="🔒  Konfirmasi Kata Sandi", show="*", width=340, height=35)
        self.confirm_pass_entry.pack(pady=(0, 12))

        self.lbl_pesan = ctk.CTkLabel(self.main_frame, text="", font=("Arial", 10), text_color="#d90429", wraplength=340)
        self.lbl_pesan.pack(pady=(0, 4))

        self.btn_daftar = ctk.CTkButton(self.main_frame, text="Daftar Sekarang", font=("Arial", 12, "bold"), fg_color="#fca311", text_color="black", hover_color="#e08e0b", width=340, height=38, command=self.do_register)
        self.btn_daftar.pack(pady=(0, 8))

        self.login_link = ctk.CTkLabel(self.main_frame, text="Sudah punya akun? Masuk di sini", font=("Arial", 10, "underline"), text_color="blue", cursor="hand2")
        self.login_link.pack(pady=(0, 5))
        self.login_link.bind("<Button-1>", lambda e: controller.show_frame("LoginWindow"))

    def on_role_change(self, value):
        if value == "Guru":
            self.combo_kelas.pack_forget()
            self.kode_guru_entry.pack(before=self.pass_entry, pady=(0, 8))
            self.id_entry.configure(placeholder_text="🪪  NIP / Username")
        else:
            self.kode_guru_entry.pack_forget()
            self.combo_kelas.pack(before=self.pass_entry, pady=(0, 8))
            self.id_entry.configure(placeholder_text="🪪  NIS / Username")

    def refresh_data(self):
        self.lbl_pesan.configure(text="")

    def do_register(self):
        role = self.role_var.get().lower()
        kelas = self.combo_kelas.get()
        if role == "siswa" and kelas not in OPSI_KELAS:
            self.lbl_pesan.configure(text="Pilih kelas terlebih dahulu.", text_color="#d90429")
            return
        data = (self.id_entry.get(), self.nama_entry.get(), kelas if kelas in OPSI_KELAS else "", role,
                self.pass_entry.get(), self.confirm_pass_entry.get(), self.kode_guru_entry.get())

        self.btn_daftar.configure(state="disabled", text="Mendaftar...")
        self.lbl_pesan.configure(text="")

        def selesai(ok, hasil):
            self.btn_daftar.configure(state="normal", text="Daftar Sekarang")
            if not ok:
                self.lbl_pesan.configure(text=hasil, text_color="#d90429")
                return
            for e in (self.nama_entry, self.id_entry, self.pass_entry, self.confirm_pass_entry, self.kode_guru_entry):
                e.delete(0, "end")
            self.combo_kelas.set(PILIH_KELAS)
            login = self.controller.frames["LoginWindow"]
            login.username_entry.delete(0, "end")
            login.username_entry.insert(0, data[0].strip().lower())
            login.role_var.set(role.capitalize())
            login.on_role_change(role.capitalize())
            if role == "siswa":
                login.combo_kelas.set(data[2])
            self.controller.show_frame("LoginWindow")
            login.lbl_pesan.configure(text="Pendaftaran berhasil. Silakan masuk.", text_color="green")

        jalankan_di_thread(self.controller, lambda: auth.register(*data), selesai)


# ==========================================
# 3. DASHBOARD GURU
# ==========================================
class TeacherDashboardWindow(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.configure(fg_color="#f4f6f9")
        self.controller = controller

        # Pemetaan Bab dan Subbab untuk Filter Guru
        self.pemetaan_materi = {"Semua Bab": ["Semua Subbab"]}
        self.permintaan = 0      # nomor permintaan terakhir ke database
        self.semua_data = []     # semua hasil dari database (sesuai filter kelas)
        self.data_tampil = []    # hasil setelah filter bab/subbab (dipakai ekspor CSV)

        self.sidebar = ctk.CTkFrame(self, fg_color="#466984", width=220, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        try:
            side_logo = ctk.CTkImage(light_image=Image.open(LOGO), size=(60, 50))
            ctk.CTkLabel(self.sidebar, image=side_logo, text="").pack(pady=(20, 2))
        except:
            pass
        ctk.CTkLabel(self.sidebar, text="INFO REMIDI MASE", font=("Arial", 11, "bold"), text_color="white").pack(pady=(0, 10))

        self.profile_box = ctk.CTkFrame(self.sidebar, fg_color="#1d3557", corner_radius=8, width=190, height=55)
        self.profile_box.pack(pady=(0, 10), padx=10, fill="x")
        self.profile_box.pack_propagate(False)
        self.profile_label = ctk.CTkLabel(self.profile_box, text="👤  Guru\n      Pengajar Matematika", font=("Arial", 10), text_color="white", justify="left")
        self.profile_label.pack(padx=10, pady=8, anchor="w")

        ctk.CTkButton(self.sidebar, text="📊  Pantau Siswa", fg_color="#fca311", text_color="black", hover_color="#e08e0b", anchor="w", font=("Arial", 11, "bold")).pack(pady=(2, 6), padx=15, fill="x")
        
        # 1. Filter Kelas
        ctk.CTkLabel(self.sidebar, text="Filter Kelas:", font=("Arial", 9, "bold"), text_color="white", anchor="w").pack(pady=(2, 0), padx=15, fill="x")
        opsi_filter = ["Semua Kelas", "VII-A", "VII-B", "VII-C", "VIII-A", "VIII-B", "VIII-C", "IX-A", "IX-B", "IX-C"]
        self.combo_filter_kelas = ctk.CTkComboBox(self.sidebar, values=opsi_filter, fg_color="white", text_color="black", button_color="#1d3557", command=self.on_kelas_filter_change)
        self.combo_filter_kelas.pack(pady=(2, 6), padx=15, fill="x")

        # 2. Filter Bab (Baru)
        ctk.CTkLabel(self.sidebar, text="Filter Bab:", font=("Arial", 9, "bold"), text_color="white", anchor="w").pack(pady=(2, 0), padx=15, fill="x")
        self.combo_filter_bab = ctk.CTkComboBox(self.sidebar, values=list(self.pemetaan_materi.keys()), fg_color="white", text_color="black", button_color="#1d3557", command=self.on_bab_filter_change)
        self.combo_filter_bab.pack(pady=(2, 6), padx=15, fill="x")

        # 3. Filter Subbab (Baru)
        ctk.CTkLabel(self.sidebar, text="Filter Subbab:", font=("Arial", 9, "bold"), text_color="white", anchor="w").pack(pady=(2, 0), padx=15, fill="x")
        self.combo_filter_subbab = ctk.CTkComboBox(self.sidebar, values=["Semua Subbab"], fg_color="white", text_color="black", button_color="#1d3557", command=lambda e: self.gambar_daftar())
        self.combo_filter_subbab.pack(pady=(2, 10), padx=15, fill="x")

        ctk.CTkButton(self.sidebar, text="🔄  Muat Ulang", fg_color="transparent", text_color="white", hover_color="#5a7d99", anchor="w", font=("Arial", 11, "bold"), command=self.muat_dari_database).pack(pady=(0, 2), padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="⬇  Ekspor CSV", fg_color="transparent", text_color="white", hover_color="#5a7d99", anchor="w", font=("Arial", 11, "bold"), command=self.ekspor_csv).pack(pady=(0, 5), padx=15, fill="x")

        ctk.CTkButton(self.sidebar, text="🚪  Keluar", fg_color="#1d3557", text_color="#ffcc00", hover_color="#13243b", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("LoginWindow")).pack(side="bottom", pady=20, padx=15, fill="x")

        self.main_content = ctk.CTkFrame(self, fg_color="#f4f6f9")
        self.main_content.pack(side="right", fill="both", expand=True, padx=25, pady=20)

        self.header_frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.header_frame.pack(fill="x", pady=(0, 10))
        self.greeting_label = ctk.CTkLabel(self.header_frame, text="Selamat Datang, Bapak/Ibu Guru!", font=("Arial", 20, "bold"), text_color="#1d3557")
        self.greeting_label.pack(side="left")
        ctk.CTkLabel(self.header_frame, text=datetime.now().strftime("%d %b %Y"), font=("Arial", 11), text_color="gray").pack(side="right", pady=5)
        ctk.CTkLabel(self.main_content, text="Panel pemantauan hasil diagnosis dan remedial siswa.", font=("Arial", 11), text_color="gray").pack(anchor="w", pady=(0, 5))

        self.lbl_status_muat = ctk.CTkLabel(self.main_content, text="", font=("Arial", 10), wraplength=600, justify="left")
        self.lbl_status_muat.pack(anchor="w", pady=(0, 10))

        self.stats_frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.stats_frame.pack(fill="x", pady=(0, 15))
        
        self.lbl_total_siswa = self.create_stat_card(self.stats_frame, "Total Siswa Aktif", "0 Siswa", "#1d3557")
        self.lbl_remedial = self.create_stat_card(self.stats_frame, "Siswa Perlu Remedial", "0 Siswa", "#d90429")
        self.lbl_rata_rata = self.create_stat_card(self.stats_frame, "Rata-rata Nilai Kelas", "0", "green")

        self.panel_frame = ctk.CTkFrame(self.main_content, fg_color="white", corner_radius=12)
        self.panel_frame.pack(fill="both", expand=True)

        ctk.CTkLabel(self.panel_frame, text="Daftar Hasil Diagnosis Siswa Terakhir", font=("Arial", 13, "bold"), text_color="#1d3557").pack(anchor="w", padx=20, pady=(15, 10))

        self.table_header = ctk.CTkFrame(self.panel_frame, fg_color="#e9ecef", corner_radius=8, height=30)
        self.table_header.pack(fill="x", padx=15, pady=(0, 5))
        ctk.CTkLabel(self.table_header, text="Nama Siswa", font=("Arial", 10, "bold"), width=150, anchor="w").pack(side="left", padx=10)
        ctk.CTkLabel(self.table_header, text="Topik Ujian", font=("Arial", 10, "bold"), width=180, anchor="w").pack(side="left")
        
        ctk.CTkLabel(self.table_header, text="Aksi", font=("Arial", 10, "bold"), width=80, anchor="center").pack(side="right", padx=15)
        ctk.CTkLabel(self.table_header, text="Status", font=("Arial", 10, "bold"), width=100, anchor="w").pack(side="right", padx=10)
        ctk.CTkLabel(self.table_header, text="Rata-rata", font=("Arial", 10, "bold"), width=60, anchor="w").pack(side="right", padx=5)

        self.scroll_siswa = ctk.CTkScrollableFrame(self.panel_frame, fg_color="transparent")
        self.scroll_siswa.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def create_stat_card(self, parent, title, initial_val, color):
        card = ctk.CTkFrame(parent, fg_color="white", corner_radius=8, width=200, height=80)
        card.pack(side="left", fill="x", expand=True, padx=5)
        card.pack_propagate(False)
        ctk.CTkLabel(card, text=title, font=("Arial", 10), text_color="gray").pack(anchor="w", padx=15, pady=(15, 0))
        val_lbl = ctk.CTkLabel(card, text=initial_val, font=("Arial", 18, "bold"), text_color=color)
        val_lbl.pack(anchor="w", padx=15)
        return val_lbl

    def on_kelas_filter_change(self, kelas_terpilih):
        # Daftar Bab & Subbab di filter mengikuti jenjang kelas yang dipilih
        self.pemetaan_materi = {"Semua Bab": ["Semua Subbab"]}
        if kelas_terpilih != "Semua Kelas":
            for b in self.controller.ambil_materi(kelas_terpilih):
                self.pemetaan_materi[b['judul']] = ["Semua Subbab"] + [s['judul'] for s in b['subbab']]
        self.combo_filter_bab.configure(values=list(self.pemetaan_materi.keys()))
        self.combo_filter_bab.set("Semua Bab")
        self.combo_filter_subbab.configure(values=["Semua Subbab"])
        self.combo_filter_subbab.set("Semua Subbab")
        self.muat_dari_database()

    def on_bab_filter_change(self, bab_terpilih):
        daftar_subbab = self.pemetaan_materi.get(bab_terpilih, ["Semua Subbab"])
        self.combo_filter_subbab.configure(values=daftar_subbab)
        self.combo_filter_subbab.set(daftar_subbab[0])
        self.gambar_daftar()

    def refresh_data(self):
        self.muat_dari_database()

    def muat_dari_database(self):
        """Ambil data asli dari database di thread latar, lalu gambar daftarnya."""
        kelas = self.combo_filter_kelas.get()
        kelas_db = None if kelas == "Semua Kelas" else kelas
        self.lbl_status_muat.configure(text="Memuat data...", text_color="gray")
        self.permintaan += 1
        nomor = self.permintaan

        def kerja():
            return hasildb.ambil_semua_hasil(kelas_db), hasildb.hitung_siswa(kelas_db)

        def selesai(ok, hasil):
            if nomor != self.permintaan:
                return  # ada permintaan yang lebih baru (filter diganti)
            if not ok:
                self.lbl_status_muat.configure(text=f"{hasil} Klik Muat Ulang untuk mencoba lagi.", text_color="#d90429")
                return
            self.lbl_status_muat.configure(text="")
            self.semua_data, total_siswa = hasil
            self.lbl_total_siswa.configure(text=f"{total_siswa} Siswa")
            self.gambar_daftar()

        jalankan_di_thread(self.controller, kerja, selesai)

    @staticmethod
    def _rata(data):
        diag = data['diagnosis_rinci']
        return int(sum(d['nilai'] for d in diag) / len(diag)) if diag else 0

    def gambar_daftar(self):
        for widget in self.scroll_siswa.winfo_children():
            widget.destroy()
        self.lbl_status_muat.configure(text="")

        bab_terpilih = self.combo_filter_bab.get()
        subbab_terpilih = self.combo_filter_subbab.get()

        # Filter bab & subbab dilakukan di aplikasi; filter kelas sudah dilakukan di database
        filtered = [
            d for d in self.semua_data
            if (bab_terpilih == "Semua Bab" or d.get('bab') == bab_terpilih)
            and (subbab_terpilih == "Semua Subbab" or d.get('subbab') == subbab_terpilih)
        ]
        self.data_tampil = filtered

        rata_list = [self._rata(d) for d in filtered]
        remedial = {(d['nama'], d['kelas']) for d, r in zip(filtered, rata_list) if r < config.NILAI_TUNTAS}
        rata_kelas = round(sum(rata_list) / len(rata_list), 1) if rata_list else 0
        self.lbl_remedial.configure(text=f"{len(remedial)} Siswa")
        self.lbl_rata_rata.configure(text=f"{rata_kelas}")

        BATAS = 150  # batasi baris yang digambar agar aplikasi tetap lancar
        for data, avg in list(zip(filtered, rata_list))[:BATAS]:
            tuntas = avg >= config.NILAI_TUNTAS
            status_umum = "Tuntas (✔)" if tuntas else "Perlu Remedial (!)"
            warna_umum = "green" if tuntas else "#d90429"

            row = ctk.CTkFrame(self.scroll_siswa, fg_color="#f8f9fa", corner_radius=8, height=45)
            row.pack(fill="x", pady=4)

            ctk.CTkLabel(row, text=f"{data.get('nama', 'Siswa')}\n{data['kelas']}", font=("Arial", 10, "bold"), width=150, anchor="w", justify="left", text_color="#1d3557").pack(side="left", padx=10, pady=5)
            ctk.CTkLabel(row, text=f"{data['bab']}\n{data['subbab']}", font=("Arial", 9), width=180, anchor="w", justify="left").pack(side="left")

            ctk.CTkButton(row, text="Detail", fg_color="#e9ecef", text_color="#1d3557", hover_color="#dee2e6", font=("Arial", 10, "bold"), width=70, height=24, command=lambda d=data: self.tampilkan_popup_detail(d)).pack(side="right", padx=15)
            ctk.CTkLabel(row, text=status_umum, font=("Arial", 10, "bold"), text_color=warna_umum, width=100, anchor="w").pack(side="right", padx=10)
            ctk.CTkLabel(row, text=str(avg), font=("Arial", 11, "bold"), width=60, anchor="w").pack(side="right", padx=5)

        if len(filtered) > BATAS:
            self.lbl_status_muat.configure(text=f"Menampilkan {BATAS} dari {len(filtered)} hasil terbaru. Ekspor CSV memuat semuanya.", text_color="gray")

    def ekspor_csv(self):
        if not self.data_tampil:
            self.lbl_status_muat.configure(text="Belum ada data untuk diekspor.", text_color="#d90429")
            return
        nama_default = f"hasil_siswa_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=nama_default, filetypes=[("File CSV", "*.csv")])
        if not path:
            return
        try:
            hasildb.ekspor_csv(self.data_tampil, path)
            self.lbl_status_muat.configure(text=f"Berhasil disimpan: {path}", text_color="green")
        except OSError:
            self.lbl_status_muat.configure(text="Gagal menyimpan file. Tutup file tersebut jika sedang dibuka di Excel.", text_color="#d90429")

    def tampilkan_popup_detail(self, data):
        popup = ctk.CTkToplevel(self)
        popup.title(f"Detail Diagnosis - {data.get('nama', 'Siswa')}")
        popup.geometry("620x560")
        popup.resizable(False, False)
        popup.configure(fg_color="#f4f6f9")
        
        popup.attributes("-topmost", True)
        popup.grab_set() 

        header_frame = ctk.CTkFrame(popup, fg_color="#1d3557", corner_radius=0, height=60)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        ctk.CTkLabel(header_frame, text=f"Diagnosis: {data.get('nama', 'Siswa')}", font=("Arial", 14, "bold"), text_color="white").pack(side="left", padx=15)
        ctk.CTkLabel(header_frame, text=f"Kelas {data['kelas']}", font=("Arial", 12), text_color="#fca311").pack(side="right", padx=15)

        content_frame = ctk.CTkFrame(popup, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=15)

        ctk.CTkLabel(content_frame, text=f"Materi: {data['bab']}\nSubbab: {data['subbab']}", font=("Arial", 12, "bold"), text_color="#1d3557", justify="left").pack(anchor="w", pady=(0, 10))
        ctk.CTkLabel(content_frame, text=f"Tanggal Ujian: {data['tanggal']}", font=("Arial", 10), text_color="gray").pack(anchor="w", pady=(0, 5))
        ringkasan = teks_ringkasan(data)
        if ringkasan:
            ctk.CTkLabel(content_frame, text=ringkasan, font=("Arial", 10, "bold"), text_color="#466984").pack(anchor="w", pady=(0, 10))

        scroll_detail = ctk.CTkScrollableFrame(content_frame, fg_color="white", corner_radius=8, width=520, height=220)
        scroll_detail.pack(fill="both", expand=True)

        for diag in data['diagnosis_rinci']:
            row_frame = ctk.CTkFrame(scroll_detail, fg_color="#f8f9fa", corner_radius=5)
            row_frame.pack(fill="x", padx=10, pady=5)

            ctk.CTkLabel(row_frame, text=f"• {diag['sub_subbab']}", font=("Arial", 11),
                         justify="left", anchor="w", wraplength=230,
                         text_color="#1d3557").pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(row_frame, text=diag['status'], font=("Arial", 11, "bold"),
                         text_color=diag['warna']).pack(side="right", padx=10)
            predikat, _ = diagnosis.tentukan_predikat(diag['nilai'])
            ctk.CTkLabel(row_frame, text=f"Nilai: {diag['nilai']} ({predikat})", font=("Arial", 11, "bold"),
                         width=150).pack(side="right", padx=5)
            ctk.CTkLabel(row_frame, text=f"Benar: {teks_rasio(diag)}", font=("Arial", 11),
                         width=80).pack(side="right", padx=5)

        ctk.CTkLabel(content_frame, text=diagnosis.teks_prioritas(data['diagnosis_rinci']), font=("Arial", 10, "bold"),
                     text_color="#856404", wraplength=520, justify="left").pack(anchor="w", pady=(8, 0))

        ctk.CTkButton(popup, text="Tutup", fg_color="#d90429", hover_color="#b3001f", font=("Arial", 11, "bold"), command=popup.destroy).pack(pady=10)

    def update_user(self, username, kelas):
        self.profile_label.configure(text=f"👤  {username}\n      Pengajar Matematika")
        self.greeting_label.configure(text="Selamat Datang, Bapak/Ibu Guru!")


# ==========================================
# 4. DASHBOARD SISWA
# ==========================================
class StudentDashboardWindow(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.configure(fg_color="#f4f6f9")
        self.controller = controller

        # Diisi otomatis sesuai jenjang kelas siswa saat login (lihat muat_materi_kelas)
        self.pemetaan_materi = {"Memuat materi...": ["Memuat materi..."]}
        self.id_materi = {}
        self.bab_subbab_ids = {}

        self.sidebar = ctk.CTkFrame(self, fg_color="#cd8a48", width=220, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        try:
            side_logo = ctk.CTkImage(light_image=Image.open(LOGO), size=(60, 50))
            ctk.CTkLabel(self.sidebar, image=side_logo, text="").pack(pady=(20, 2))
        except:
            pass
        ctk.CTkLabel(self.sidebar, text="INFO REMIDI MASE", font=("Arial", 11, "bold"), text_color="#1d3557").pack(pady=(0, 15))

        self.profile_box = ctk.CTkFrame(self.sidebar, fg_color="#1d3557", corner_radius=8, width=190, height=55)
        self.profile_box.pack(pady=(0, 15), padx=10, fill="x")
        self.profile_box.pack_propagate(False)
        self.profile_label = ctk.CTkLabel(self.profile_box, text="👤  Siswa\n      Kelas VII-A", font=("Arial", 10), text_color="white", justify="left")
        self.profile_label.pack(padx=10, pady=8, anchor="w")

        ctk.CTkButton(self.sidebar, text="🏠  Beranda", fg_color="#fca311", text_color="black", hover_color="#e08e0b", anchor="w", font=("Arial", 11, "bold")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="📜  Riwayat Tes", fg_color="transparent", text_color="#1d3557", hover_color="#ffffff", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("HistoryWindow")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="📖  Panduan", fg_color="transparent", text_color="#1d3557", hover_color="#ffffff", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("GuideWindow")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="🚪  Keluar", fg_color="#1d3557", text_color="#ffcc00", hover_color="#13243b", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("LoginWindow")).pack(side="bottom", pady=20, padx=15, fill="x")

        self.main_content = ctk.CTkFrame(self, fg_color="#f4f6f9")
        self.main_content.pack(side="right", fill="both", expand=True, padx=25, pady=20)

        self.header_frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.header_frame.pack(fill="x", pady=(0, 10))
        self.greeting_label = ctk.CTkLabel(self.header_frame, text="Selamat Datang, Siswa!", font=("Arial", 20, "bold"), text_color="#1d3557")
        self.greeting_label.pack(side="left")
        ctk.CTkLabel(self.header_frame, text=datetime.now().strftime("%d %b %Y"), font=("Arial", 11), text_color="gray").pack(side="right", pady=5)
        ctk.CTkLabel(self.main_content, text="Mari tingkatkan kemampuan matematika kamu hari ini.", font=("Arial", 11), text_color="gray").pack(anchor="w", pady=(0, 10))

        self.test_box = ctk.CTkFrame(self.main_content, fg_color="white", corner_radius=12, height=150)
        self.test_box.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(self.test_box, text="Mulai Tes Baru", font=("Arial", 13, "bold"), text_color="#1d3557").pack(anchor="w", padx=20, pady=(12, 2))
        ctk.CTkLabel(self.test_box, text="Pilih Materi Belajar & Tes", font=("Arial", 10), text_color="gray").pack(anchor="w", padx=20, pady=(0, 8))

        self.dropdown_frame = ctk.CTkFrame(self.test_box, fg_color="transparent")
        self.dropdown_frame.pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkLabel(self.dropdown_frame, text="Pilih Bab", font=("Arial", 10, "bold"), text_color="black").grid(row=0, column=0, sticky="w", padx=(0, 20))
        ctk.CTkLabel(self.dropdown_frame, text="Pilih Subbab (Pokok Ujian)", font=("Arial", 10, "bold"), text_color="black").grid(row=0, column=1, sticky="w")

        daftar_bab = list(self.pemetaan_materi.keys())
        self.cb_bab = ctk.CTkComboBox(self.dropdown_frame, values=daftar_bab, width=270, height=30, command=self.update_subbab_dropdown)
        self.cb_bab.grid(row=1, column=0, sticky="w", padx=(0, 20), pady=4)
        
        self.cb_subbab = ctk.CTkComboBox(self.dropdown_frame, values=[], width=270, height=30)
        self.cb_subbab.grid(row=1, column=1, sticky="w", pady=4)
        
        self.cb_bab.set(daftar_bab[0])
        self.update_subbab_dropdown(daftar_bab[0])

        ctk.CTkButton(self.test_box, text="Mulai Tes Diagnostik ➔", fg_color="#fca311", text_color="black", hover_color="#e08e0b", font=("Arial", 11, "bold"), width=560, height=35, corner_radius=8, command=self.mulai_tes_baru).pack(pady=(0, 12), padx=20)

        self.bottom_grid = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.bottom_grid.pack(fill="both", expand=True)

        self.summary_card = ctk.CTkFrame(self.bottom_grid, fg_color="white", corner_radius=12)
        self.summary_card.pack(side="left", fill="both", expand=True, padx=(0, 8))
        ctk.CTkLabel(self.summary_card, text="Ringkasan Hasil Belajar", font=("Arial", 12, "bold"), text_color="#1d3557").pack(anchor="w", padx=15, pady=10)
        
        self.progress_indicator = ctk.CTkFrame(self.summary_card, fg_color="#e9ecef", width=85, height=85, corner_radius=42)
        self.progress_indicator.pack(pady=5)
        self.lbl_persen = ctk.CTkLabel(self.progress_indicator, text="0%", font=("Arial", 15, "bold"), text_color="#1d3557")
        self.lbl_persen.place(relx=0.5, rely=0.4, anchor="center")
        ctk.CTkLabel(self.progress_indicator, text="Bab Selesai", font=("Arial", 8), text_color="gray").place(relx=0.5, rely=0.68, anchor="center")
        
        self.lbl_bab_info = ctk.CTkLabel(self.summary_card, text="0 dari 3 Bab diselesaikan", font=("Arial", 9), text_color="gray")
        self.lbl_bab_info.pack(pady=2)

        self.activity_card = ctk.CTkFrame(self.bottom_grid, fg_color="white", corner_radius=12)
        self.activity_card.pack(side="right", fill="both", expand=True, padx=(8, 0))
        ctk.CTkLabel(self.activity_card, text="Aktivitas Terakhir", font=("Arial", 12, "bold"), text_color="#1d3557").pack(anchor="w", padx=15, pady=10)

        self.frame_hist_dinamis = ctk.CTkFrame(self.activity_card, fg_color="transparent")
        self.frame_hist_dinamis.pack(fill="both", expand=True, padx=0, pady=0)
        self.lbl_no_hist = ctk.CTkLabel(self.frame_hist_dinamis, text="Belum ada aktivitas tes.", font=("Arial", 11), text_color="gray")
        self.lbl_no_hist.pack(pady=30)

        ctk.CTkLabel(self.main_content, text="Dikembangkan oleh Kelompok 9", font=("Arial", 9), text_color="gray").pack(anchor="e", pady=(5, 0))

    def update_subbab_dropdown(self, bab_terpilih):
        daftar_subbab = self.pemetaan_materi.get(bab_terpilih, ["Tidak ada data"])
        self.cb_subbab.configure(values=daftar_subbab)
        self.cb_subbab.set(daftar_subbab[0])

    def mulai_tes_baru(self):
        bab_terpilih = self.cb_bab.get()
        subbab_terpilih = self.cb_subbab.get()
        tes_window = self.controller.frames["DiagnosticTestWindow"]
        ids = self.id_materi.get((bab_terpilih, subbab_terpilih))
        if not ids:
            show_popup_info(self, "Materi Belum Tersedia", "Materi untuk kelasmu belum bisa dimuat. Pastikan file bank_soal.json ada di folder aplikasi.", "#d90429")
            return
        tes_window.persiapkan_tes(bab_terpilih, subbab_terpilih, ids[0], ids[1])
        self.controller.show_frame("DiagnosticTestWindow")

    def refresh_data(self):
        total_bab = len(self.bab_subbab_ids)
        jumlah_bab_tuntas = sum(
            1 for ids in self.bab_subbab_ids.values()
            if ids and all(i in self.controller.global_subbab_selesai for i in ids)
        )
        persentase = int((jumlah_bab_tuntas / total_bab) * 100) if total_bab else 0
        self.lbl_persen.configure(text=f"{persentase}%")
        self.lbl_bab_info.configure(text=f"{jumlah_bab_tuntas} dari {total_bab} Bab diselesaikan")

        for widget in self.frame_hist_dinamis.winfo_children():
            widget.destroy() 

        riwayat_list = self.controller.global_riwayat_tes
        if not riwayat_list:
            self.lbl_no_hist = ctk.CTkLabel(self.frame_hist_dinamis, text=self.controller.pesan_muat or "Belum ada aktivitas tes.", font=("Arial", 11), text_color="gray", wraplength=250)
            self.lbl_no_hist.pack(pady=30)
        else:
            for data in reversed(riwayat_list[-2:]):
                hist = ctk.CTkFrame(self.frame_hist_dinamis, fg_color="#f8f9fa", corner_radius=8, height=45)
                hist.pack(fill="x", padx=12, pady=4)
                ctk.CTkLabel(hist, text=f"{data['bab']}\n{data['subbab']}", font=("Arial", 9), justify="left").pack(side="left", padx=8, pady=5)
                ctk.CTkButton(hist, text="Lihat Detail", fg_color="#e9ecef", text_color="#1d3557", hover_color="#dee2e6", font=("Arial", 8, "bold"), width=80, height=22, command=lambda data=data: 
                              self.controller.show_frame("HistoryWindow")).pack(side="right", padx=8)

    def update_user(self, username, kelas):
        self.profile_label.configure(text=f"👤  {username}\n      Kelas {kelas}")
        self.greeting_label.configure(text=f"Selamat Datang, {username}!")
        self.muat_materi_kelas(kelas)

    def muat_materi_kelas(self, kelas):
        # Muat Bab/Subbab hanya untuk jenjang kelas siswa (VII / VIII / IX)
        materi = self.controller.ambil_materi(kelas)
        self.pemetaan_materi = {}
        self.id_materi = {}
        self.bab_subbab_ids = {}
        for b in materi:
            self.pemetaan_materi[b['judul']] = [s['judul'] for s in b['subbab']]
            self.bab_subbab_ids[b['judul']] = [s['id'] for s in b['subbab']]
            for s in b['subbab']:
                self.id_materi[(b['judul'], s['judul'])] = (b['id'], s['id'])
        daftar = list(self.pemetaan_materi.keys()) or ["Materi tidak tersedia"]
        self.cb_bab.configure(values=daftar)
        self.cb_bab.set(daftar[0])
        self.update_subbab_dropdown(daftar[0])


# ==========================================
# 5. HALAMAN RIWAYAT TES
# ==========================================
class HistoryWindow(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.configure(fg_color="#f4f6f9")
        self.controller = controller

        self.sidebar = ctk.CTkFrame(self, fg_color="#cd8a48", width=220, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        try:
            side_logo = ctk.CTkImage(light_image=Image.open(LOGO), size=(60, 50))
            ctk.CTkLabel(self.sidebar, image=side_logo, text="").pack(pady=(20, 2))
        except:
            pass
        ctk.CTkLabel(self.sidebar, text="INFO REMIDI MASE", font=("Arial", 11, "bold"), text_color="#1d3557").pack(pady=(0, 15))
        
        self.profile_box = ctk.CTkFrame(self.sidebar, fg_color="#1d3557", corner_radius=8, width=190, height=55)
        self.profile_box.pack(pady=(0, 15), padx=10, fill="x")
        self.profile_box.pack_propagate(False)
        self.profile_label = ctk.CTkLabel(self.profile_box, text="👤  Siswa\n      Kelas VII-A", font=("Arial", 10), text_color="white", justify="left")
        self.profile_label.pack(padx=10, pady=8, anchor="w")

        ctk.CTkButton(self.sidebar, text="🏠  Beranda", fg_color="transparent", text_color="#1d3557", hover_color="#ffffff", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("StudentDashboardWindow")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="📜  Riwayat Tes", fg_color="#fca311", text_color="black", hover_color="#e08e0b", anchor="w", font=("Arial", 11, "bold")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="📖  Panduan", fg_color="transparent", text_color="#1d3557", hover_color="#ffffff", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("GuideWindow")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="🚪  Keluar", fg_color="#1d3557", text_color="#ffcc00", hover_color="#13243b", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("LoginWindow")).pack(side="bottom", pady=20, padx=15, fill="x")

        self.main_content = ctk.CTkFrame(self, fg_color="#f4f6f9")
        self.main_content.pack(side="right", fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(self.main_content, text="Riwayat Tes Lengkap", font=("Arial", 20, "bold"), text_color="#1d3557").pack(anchor="w", pady=(0, 5))
        ctk.CTkLabel(self.main_content, text="Daftar seluruh hasil ujian dan status diagnosis per sub-subbab Anda.", font=("Arial", 11), text_color="gray").pack(anchor="w", pady=(0, 15))

        # Banner peringatan + tombol coba lagi, hanya tampil kalau ada hasil yang belum tersimpan
        self.banner_slot = tk.Frame(self.main_content, bg="#f4f6f9", height=1)
        self.banner_slot.pack(fill="x")
        self.banner = ctk.CTkFrame(self.banner_slot, fg_color="#fff3cd", corner_radius=8)
        self.lbl_banner = ctk.CTkLabel(self.banner, text="", font=("Arial", 10, "bold"), text_color="#856404", justify="left", wraplength=430)
        self.lbl_banner.pack(side="left", padx=12, pady=8)
        self.btn_retry = ctk.CTkButton(self.banner, text="Coba Kirim Lagi", fg_color="#fca311", text_color="black", hover_color="#e08e0b", font=("Arial", 10, "bold"), width=120, command=controller.coba_lagi)
        self.btn_retry.pack(side="right", padx=12, pady=8)

        self.scroll_history = ctk.CTkScrollableFrame(self.main_content, fg_color="white", corner_radius=12, width=600, height=400)
        self.scroll_history.pack(fill="both", expand=True, pady=(0, 10))

    def perbarui_banner(self):
        jumlah = len(self.controller.belum_tersimpan_user())
        if jumlah == 0 and not self.controller.pesan_muat:
            self.banner.pack_forget()
            return
        if jumlah:
            teks = f"{jumlah} hasil tes belum tersimpan ke server. {self.controller.pesan_simpan or 'Menyimpan...'}"
        else:
            teks = f"Riwayat belum bisa dimuat dari server. {self.controller.pesan_muat}"
        self.lbl_banner.configure(text=teks)
        self.btn_retry.configure(state="disabled" if self.controller.sedang_kirim else "normal")
        self.banner.pack(fill="x", pady=(0, 10))

    def refresh_data(self):
        self.perbarui_banner()
        for widget in self.scroll_history.winfo_children():
            widget.destroy()

        riwayat_list = self.controller.global_riwayat_tes
        if not riwayat_list:
            ctk.CTkLabel(self.scroll_history, text="Anda belum pernah mengambil tes.", font=("Arial", 12), text_color="gray").pack(pady=50)
            return

        for data in reversed(riwayat_list): 
            card_main = ctk.CTkFrame(self.scroll_history, fg_color="#f8f9fa", corner_radius=8)
            card_main.pack(fill="x", padx=10, pady=10)
            
            header_frame = ctk.CTkFrame(card_main, fg_color="transparent")
            header_frame.pack(fill="x", padx=15, pady=(10, 5))
            
            ctk.CTkLabel(header_frame, text=f"{data['bab']}\nSubbab: {data['subbab']}", font=("Arial", 12, "bold"), justify="left", text_color="#1d3557").pack(side="left")
            ctk.CTkLabel(header_frame, text=f"Tanggal: {data['tanggal']}", font=("Arial", 10), text_color="gray").pack(side="right")
            
            ctk.CTkFrame(card_main, fg_color="#e9ecef", height=2).pack(fill="x", padx=15, pady=5)

            ringkasan = teks_ringkasan(data)
            if ringkasan:
                ctk.CTkLabel(card_main, text=ringkasan, font=("Arial", 10, "bold"), text_color="#466984").pack(anchor="w", padx=25, pady=(0, 4))
            
            for diag in data['diagnosis_rinci']:
                row_frame = ctk.CTkFrame(card_main, fg_color="transparent")
                row_frame.pack(fill="x", padx=25, pady=5)
                
                ctk.CTkLabel(row_frame, text=f"• {diag['sub_subbab']}", font=("Arial", 11), justify="left", text_color="#1d3557").pack(side="left")
                predikat, warna_predikat = diagnosis.tentukan_predikat(diag['nilai'])
                ctk.CTkLabel(row_frame, text=f"Benar/Soal: {teks_rasio(diag)}   Nilai: {diag['nilai']}", font=("Arial", 11, "bold")).pack(side="left", padx=(40, 8))
                ctk.CTkLabel(row_frame, text=predikat, font=("Arial", 10, "bold"), text_color=warna_predikat).pack(side="left")
                ctk.CTkLabel(row_frame, text=diag['status'], font=("Arial", 11, "bold"), text_color=diag['warna']).pack(side="right")
                if diag.get('rekomendasi'):
                    ctk.CTkLabel(card_main, text=f"   ➜ {diag['rekomendasi']}", font=("Arial", 9), text_color="#6c757d", wraplength=520, justify="left").pack(anchor="w", padx=40)
                
            # Kotak prioritas remedial (hasil fungsi prioritas_remedial di diagnosis.py)
            semua_tuntas = not diagnosis.prioritas_remedial(data['diagnosis_rinci'])
            kotak = ctk.CTkFrame(card_main, fg_color="#e8f5e9" if semua_tuntas else "#fff3cd", corner_radius=6)
            kotak.pack(fill="x", padx=25, pady=(8, 4))
            ctk.CTkLabel(kotak, text=diagnosis.teks_prioritas(data['diagnosis_rinci']), font=("Arial", 10, "bold"),
                         text_color="green" if semua_tuntas else "#856404", wraplength=540, justify="left").pack(anchor="w", padx=10, pady=6)

            ctk.CTkFrame(card_main, fg_color="transparent", height=5).pack()

    def update_user(self, username, kelas):
        self.profile_label.configure(text=f"👤  {username}\n      Kelas {kelas}")


# ==========================================
# 6. HALAMAN PANDUAN
# ==========================================
class GuideWindow(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.configure(fg_color="#f4f6f9")
        self.controller = controller
        
        self.sidebar = ctk.CTkFrame(self, fg_color="#cd8a48", width=220, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        try:
            side_logo = ctk.CTkImage(light_image=Image.open(LOGO), size=(60, 50))
            ctk.CTkLabel(self.sidebar, image=side_logo, text="").pack(pady=(20, 2))
        except:
            pass
        ctk.CTkLabel(self.sidebar, text="INFO REMIDI MASE", font=("Arial", 11, "bold"), text_color="#1d3557").pack(pady=(0, 15))
        
        self.profile_box = ctk.CTkFrame(self.sidebar, fg_color="#1d3557", corner_radius=8, width=190, height=55)
        self.profile_box.pack(pady=(0, 15), padx=10, fill="x")
        self.profile_box.pack_propagate(False)
        self.profile_label = ctk.CTkLabel(self.profile_box, text="👤  Siswa\n      Kelas VII-A", font=("Arial", 10), text_color="white", justify="left")
        self.profile_label.pack(padx=10, pady=8, anchor="w")

        ctk.CTkButton(self.sidebar, text="🏠  Beranda", fg_color="transparent", text_color="#1d3557", hover_color="#ffffff", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("StudentDashboardWindow")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="📜  Riwayat Tes", fg_color="transparent", text_color="#1d3557", hover_color="#ffffff", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("HistoryWindow")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="📖  Panduan", fg_color="#fca311", text_color="black", hover_color="#e08e0b", anchor="w", font=("Arial", 11, "bold")).pack(pady=4, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="🚪  Keluar", fg_color="#1d3557", text_color="#ffcc00", hover_color="#13243b", anchor="w", font=("Arial", 11, "bold"), command=lambda: controller.show_frame("LoginWindow")).pack(side="bottom", pady=20, padx=15, fill="x")

        self.main_content = ctk.CTkFrame(self, fg_color="#f4f6f9")
        self.main_content.pack(side="right", fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(self.main_content, text="Panduan Penggunaan Aplikasi", font=("Arial", 20, "bold"), text_color="#1d3557").pack(anchor="w", pady=(0, 5))
        ctk.CTkLabel(self.main_content, text="Petunjuk ringkas cara menggunakan INFO REMIDI MASE.", font=("Arial", 11), text_color="gray").pack(anchor="w", pady=(0, 15))

        self.scroll_guide = ctk.CTkScrollableFrame(self.main_content, fg_color="white", corner_radius=12, width=600, height=400)
        self.scroll_guide.pack(fill="both", expand=True, pady=(0, 10))

        guides = [
            ("1. Memilih Materi & Tes Diagnostik", "Masuk ke menu Beranda, pilih Bab matematika dan Subbab yang ingin diuji melalui kotak pilihan dropdown, lalu klik tombol 'Mulai Tes Diagnostik'."),
            ("2. Mengetahui Status Remedial", "Setelah menyelesaikan tes, sistem akan mendiagnosis tingkat pemahaman Anda. Jika nilai di bawah KKM atau terdapat sub-bab yang belum tuntas, Anda akan diarahkan ke modul materi remedial."),
            ("3. Memeriksa Riwayat Belajar", "Anda dapat melihat kembali rekam jejak nilai serta progres bab yang telah diselesaikan melalui menu 'Riwayat Tes' di panel navigasi samping.")
        ]

        for judul, isi in guides:
            card = ctk.CTkFrame(self.scroll_guide, fg_color="#f8f9fa", corner_radius=8)
            card.pack(fill="x", padx=10, pady=8)
            ctk.CTkLabel(card, text=judul, font=("Arial", 11, "bold"), text_color="#1d3557").pack(anchor="w", padx=15, pady=(10, 2))
            ctk.CTkLabel(card, text=isi, font=("Arial", 10), text_color="gray", wraplength=530, justify="left").pack(anchor="w", padx=15, pady=(0, 10))

    def update_user(self, username, kelas):
        self.profile_label.configure(text=f"👤  {username}\n      Kelas {kelas}")


# ==========================================
# 7. TES DIAGNOSTIK
# ==========================================
class DiagnosticTestWindow(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.configure(fg_color="#f4f6f9")
        self.controller = controller
        
        self.bab_saat_ini = ""
        self.subbab_saat_ini = ""
        self.bank_soal = []

        self.jawaban_user = {}
        self.ragu_ragu_set = set()
        self.indeks_sekarang = 0 

        self.sidebar = ctk.CTkFrame(self, fg_color="#cd8a48", width=220, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        try:
            side_logo = ctk.CTkImage(light_image=Image.open(LOGO), size=(60, 50))
            ctk.CTkLabel(self.sidebar, image=side_logo, text="").pack(pady=(20, 2))
        except:
            pass
            
        ctk.CTkLabel(self.sidebar, text="INFO REMIDI MASE", font=("Arial", 11, "bold"), text_color="#1d3557").pack(pady=(0, 15))

        self.nav_card = ctk.CTkFrame(self.sidebar, fg_color="white", corner_radius=12)
        self.nav_card.pack(padx=12, pady=5, fill="x")

        ctk.CTkLabel(self.nav_card, text="Navigasi Soal", font=("Arial", 12, "bold"), text_color="#1d3557").pack(pady=(12, 2))
        ctk.CTkLabel(self.nav_card, text="Pilih nomor soal", font=("Arial", 9), text_color="gray").pack(pady=(0, 10))

        self.grid_num_frame = ctk.CTkFrame(self.nav_card, fg_color="transparent")
        self.grid_num_frame.pack(pady=(0, 15), padx=10)
        self.nav_buttons = []

        ctk.CTkLabel(self.sidebar, text="v1.0 • Info Remidi Mase", font=("Arial", 8), text_color="#1d3557").pack(side="bottom", pady=10)

        self.main_content = ctk.CTkFrame(self, fg_color="#f4f6f9")
        self.main_content.pack(side="right", fill="both", expand=True)

        self.top_header = ctk.CTkFrame(self.main_content, fg_color="#466984", corner_radius=0, height=110)
        self.top_header.pack(fill="x")
        self.top_header.pack_propagate(False)

        self.header_left = ctk.CTkFrame(self.top_header, fg_color="transparent")
        self.header_left.pack(side="left", padx=20, pady=10)

        self.lbl_judul_bab = ctk.CTkLabel(self.header_left, text="Bab Ujian", font=("Arial", 20, "bold"), text_color="#1d3557")
        self.lbl_judul_bab.pack(anchor="w")
        self.lbl_subbab_teks = ctk.CTkLabel(self.header_left, text="Subbab", font=("Arial", 10), text_color="#d0d7de")
        self.lbl_subbab_teks.pack(anchor="w")

        self.header_right = ctk.CTkFrame(self.top_header, fg_color="transparent")
        self.header_right.pack(side="right", padx=20, pady=10)

        ctk.CTkButton(self.header_right, text="Keluar Tes", fg_color="white", text_color="#d90429",
                      border_color="#d90429", border_width=1.5, hover_color="#ffe5e5",
                      corner_radius=20, font=("Arial", 11, "bold"), width=100, height=30,
                      command=lambda: controller.show_frame("StudentDashboardWindow")).pack(side="right", padx=(15, 0))

        self.progress_frame = ctk.CTkFrame(self.top_header, fg_color="transparent")
        self.progress_frame.pack(fill="x", padx=20, side="bottom", pady=(0, 12))
        ctk.CTkLabel(self.progress_frame, text="Progres Tes", font=("Arial", 10, "bold"), text_color="#1d3557").pack(side="left", padx=(0, 10))
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, width=380, height=14, progress_color="#fca311", fg_color="#1d3557")
        self.progress_bar.pack(side="left")
        self.lbl_progress_text = ctk.CTkLabel(self.progress_frame, text="(0 dari 0 soal)", font=("Arial", 9), text_color="#d0d7de")
        self.lbl_progress_text.pack(side="right")

        self.question_card = ctk.CTkFrame(self.main_content, fg_color="white", corner_radius=15, border_color="#1d3557", border_width=2)
        self.question_card.pack(fill="both", expand=True, padx=20, pady=(20, 10))

        self.lbl_no_soal = ctk.CTkLabel(self.question_card, text="Soal Nomor 1:", font=("Arial", 16, "bold"), text_color="black")
        self.lbl_no_soal.pack(anchor="w", padx=25, pady=(20, 5))
        
        self.lbl_teks_soal = ctk.CTkLabel(self.question_card, text="Pertanyaan...", font=("Arial", 13), text_color="#1d3557", wraplength=620, justify="left")
        self.lbl_teks_soal.pack(anchor="w", padx=25, pady=(0, 20))

        self.selected_option = ctk.StringVar(value="")
        self.radio_frame = ctk.CTkFrame(self.question_card, fg_color="transparent")
        self.radio_frame.pack(anchor="w", padx=25, fill="x")

        self.radio_buttons = []
        for i in range(4):
            rb = ctk.CTkRadioButton(self.radio_frame, text="", value="", variable=self.selected_option,
                                   font=("Arial", 12), text_color="black", fg_color="#1d3557",
                                   hover_color="#2a4d7a", radiobutton_width=20, radiobutton_height=20,
                                   command=self.simpan_jawaban)
            rb.pack(anchor="w", pady=10)
            self.radio_buttons.append(rb)

        self.bottom_nav_card = ctk.CTkFrame(self.question_card, fg_color="transparent")
        self.bottom_nav_card.pack(fill="x", side="bottom", padx=25, pady=20)

        self.btn_sebelumnya = ctk.CTkButton(self.bottom_nav_card, text="Sebelumnya", fg_color="white", text_color="black", border_color="gray", border_width=1, hover_color="#f0f2f5", width=110, height=35, corner_radius=8, font=("Arial", 11), command=self.soal_sebelumnya)
        self.btn_sebelumnya.pack(side="left", padx=(0, 10))

        self.btn_selanjutnya = ctk.CTkButton(self.bottom_nav_card, text="Selanjutnya", fg_color="#1d3557", text_color="white", hover_color="#2a4d7a", width=110, height=35, corner_radius=8, font=("Arial", 11, "bold"), command=self.soal_selanjutnya)
        self.btn_selanjutnya.pack(side="left")

        ctk.CTkButton(self.bottom_nav_card, text="Ragu-Ragu", fg_color="#fff8eb", text_color="black", border_color="#fca311", border_width=1.5, hover_color="#ffeacc", width=110, height=35, corner_radius=8, font=("Arial", 11), command=self.tandai_ragu_ragu).pack(side="right")

        self.bottom_bar = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.bottom_bar.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkLabel(self.bottom_bar, text="Dikembangkan oleh Kelompok 9", font=("Arial", 9), text_color="gray").pack(side="left", padx=50)
        ctk.CTkButton(self.bottom_bar, text="Kumpulkan Jawaban ✔", fg_color="#fca311", text_color="black", hover_color="#e08e0b", font=("Arial", 12, "bold"), width=170, height=38, corner_radius=8, command=self.selesaikan_ujian).pack(side="right")

    def persiapkan_tes(self, bab_nama, subbab_nama, bab_id="", subbab_id=""):
        self.bab_saat_ini = bab_nama
        self.subbab_saat_ini = subbab_nama
        self.bab_id_saat_ini = bab_id
        self.subbab_id_saat_ini = subbab_id
        tingkat = self.controller.get_tingkat(self.controller.current_kelas)
        self.lbl_judul_bab.configure(text=self.bab_saat_ini)
        self.lbl_subbab_teks.configure(text=self.subbab_saat_ini)
        
        self.bank_soal = bank.ambil_soal(tingkat, subbab_id)
        
        for widget in self.grid_num_frame.winfo_children():
            widget.destroy()

        self.nav_buttons = []
        row, col = 0, 0
        for i in range(len(self.bank_soal)):
            btn = ctk.CTkButton(self.grid_num_frame, text=str(i+1), width=42, height=42, corner_radius=8,
                                font=("Arial", 11, "bold"), command=lambda idx=i: self.lompat_ke_soal(idx))
            btn.grid(row=row, column=col, padx=4, pady=4)
            self.nav_buttons.append(btn)
            col += 1
            if col > 2:
                col = 0; row += 1
        
        self.jawaban_user = {}
        self.ragu_ragu_set = set()
        self.indeks_sekarang = 0
        self.selected_option.set("")
        if self.bank_soal:
            self.muat_soal()

    def muat_soal(self):
        data_soal = self.bank_soal[self.indeks_sekarang]
        self.lbl_no_soal.configure(text=f"Soal Nomor {data_soal['no']}:")
        self.lbl_teks_soal.configure(text=data_soal['pertanyaan'])
        
        for i, (val, teks) in enumerate(data_soal['opsi']):
            self.radio_buttons[i].configure(text=teks, value=val)

        jawaban_tersimpan = self.jawaban_user.get(self.indeks_sekarang, "")
        self.selected_option.set(jawaban_tersimpan)
        
        if self.indeks_sekarang == len(self.bank_soal) - 1:
            self.btn_selanjutnya.pack_forget()
        else:
            if not self.btn_selanjutnya.winfo_ismapped():
                self.btn_selanjutnya.pack(side="left", before=self.bottom_nav_card.winfo_children()[2])

        self.perbarui_tampilan_navigasi()

    def simpan_jawaban(self):
        jawaban = self.selected_option.get()
        if jawaban:
            self.jawaban_user[self.indeks_sekarang] = jawaban
            if self.indeks_sekarang in self.ragu_ragu_set:
                self.ragu_ragu_set.remove(self.indeks_sekarang)
            self.perbarui_tampilan_navigasi()

    def tandai_ragu_ragu(self):
        self.ragu_ragu_set.add(self.indeks_sekarang)
        self.perbarui_tampilan_navigasi()

    def soal_selanjutnya(self):
        if self.indeks_sekarang < len(self.bank_soal) - 1:
            self.indeks_sekarang += 1
            self.muat_soal()

    def soal_sebelumnya(self):
        if self.indeks_sekarang > 0:
            self.indeks_sekarang -= 1
            self.muat_soal()

    def lompat_ke_soal(self, indeks):
        self.indeks_sekarang = indeks
        self.muat_soal()

    def perbarui_tampilan_navigasi(self):
        jumlah_terjawab = len(self.jawaban_user)
        total_soal = len(self.bank_soal)
        self.progress_bar.set(jumlah_terjawab / total_soal if total_soal > 0 else 0)
        self.lbl_progress_text.configure(text=f"({jumlah_terjawab} dari {total_soal} soal)")

        for i, btn in enumerate(self.nav_buttons):
            if i == self.indeks_sekarang:
                btn.configure(fg_color="white", text_color="#1d3557", border_color="#fca311", border_width=2, hover_color="#fff8eb")
            elif i in self.ragu_ragu_set:
                btn.configure(fg_color="#fff3cd", text_color="#856404", border_color="#ffeeba", border_width=1, hover_color="#ffe8a1")
            elif i in self.jawaban_user:
                btn.configure(fg_color="#1d3557", text_color="white", border_width=0, hover_color="#2a4d7a")
            else:
                btn.configure(fg_color="#e9ecef", text_color="gray", border_width=0, hover_color="#dee2e6")

    def selesaikan_ujian(self):
        if not self.bank_soal:
            show_popup_info(self, "Soal Kosong", "Tidak ada soal pada subbab ini.", "#d90429")
            return
        belum = len(self.bank_soal) - len(self.jawaban_user)
        if belum > 0 and not messagebox.askyesno("Kumpulkan Jawaban", f"Masih ada {belum} soal yang belum dijawab. Tetap kumpulkan?"):
            return

        # Koreksi jawaban & diagnosis per sub-subbab memakai fungsi di diagnosis.py
        # (di dalamnya ada pengulangan for dan percabangan if/elif/else)
        hasil_diagnosis_list = diagnosis.koreksi_per_sub_subbab(self.bank_soal, self.jawaban_user)

        tgl_sekarang = datetime.now().strftime("%d %b %Y")
        
        data_hasil_tes = {
            "nama": self.controller.current_username,
            "kelas": self.controller.current_kelas,
            "bab": self.bab_saat_ini,
            "subbab": self.subbab_saat_ini,
            "tingkat": self.controller.get_tingkat(self.controller.current_kelas),
            "bab_id": self.bab_id_saat_ini,
            "subbab_id": self.subbab_id_saat_ini,
            "tanggal": tgl_sekarang,
            "diagnosis_rinci": hasil_diagnosis_list
        }
        
        # Simpan di memori dulu supaya tidak hilang, lalu kirim ke database di latar belakang
        self.controller.tambah_riwayat(data_hasil_tes)
        self.controller.kirim_belum_tersimpan()
        self.controller.show_frame("HistoryWindow")

if __name__ == "__main__":
    app = App()
    app.mainloop()