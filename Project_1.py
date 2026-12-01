"""
EyeCare AI - Aplikasi Desktop Terintegrasi untuk Skrining & Diagnosa Mata Lelah.

Mengkolaborasikan:
1. Skrining Digital Eye Strain (15 Pertanyaan + Triage Tanda Bahaya + Riwayat Lokal)
2. Sistem Pakar Diagnosa Mata Lelah (Metode Forward Chaining 10 Aturan)
"""

import json
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime
from pathlib import Path
import uuid


# ==========================================
# 1. BASIS PENGETAHUAN (KNOWLEDGE BASE)
# ==========================================
GEJALA = {
    "G01": "Mata terasa perih, panas, atau gatal",
    "G02": "Mata berair atau justru terasa sangat kering",
    "G03": "Penglihatan menjadi buram atau ganda sementara",
    "G04": "Mata terasa berat dan sulit fokus saat melihat layar",
    "G05": "Sering menyipitkan mata saat membaca teks di layar",
    "G06": "Sakit kepala di area dahi atau pelipis",
    "G07": "Nyeri pada area leher, bahu, atau punggung atas",
    "G08": "Mata sensitif / silau terhadap cahaya layar",
    "G09": "Menatap layar gadget/laptop > 4 jam tanpa jeda",
    "G10": "Menggunakan layar di ruangan redup atau terlalu silau",
}

FAKTA_ANTARA = {
    "F01": "Iritasi Permukaan Mata",
    "F02": "Gangguan Fokus Lensa (Akomodasi)",
    "F03": "Ketegangan Otot & Saraf Ocular",
    "F04": "Faktor Risiko Kebiasaan & Lingkungan Layar",
}

# Daftar Aturan (Rules) untuk Mesin Inferensi Forward Chaining
RULES = [
    # Aturan Level 1: Gejala -> Fakta Antara
    {
        "id": "R1",
        "if": ["G01", "G02"],
        "then": "F01",
        "ket": "Kombinasi perih dan mata kering/berair memicu iritasi permukaan mata.",
    },
    {
        "id": "R2",
        "if": ["G03", "G04"],
        "then": "F02",
        "ket": "Penglihatan buram dan sulit fokus menandakan kelelahan lensa mata.",
    },
    {
        "id": "R3",
        "if": ["G04", "G05"],
        "then": "F02",
        "ket": "Sering menyipitkan mata karena sulit fokus memicu gangguan akomodasi.",
    },
    {
        "id": "R4",
        "if": ["G06", "G07"],
        "then": "F03",
        "ket": "Sakit kepala disertai nyeri leher/bahu menandakan ketegangan saraf & postur.",
    },
    {
        "id": "R5",
        "if": ["G06", "G08"],
        "then": "F03",
        "ket": "Sakit kepala dan sensitif cahaya menandakan kelelahan saraf optik.",
    },
    {
        "id": "R6",
        "if": ["G09"],
        "then": "F04",
        "ket": "Durasi menatap layar > 4 jam tanpa istirahat merupakan pemicu utama.",
    },
    {
        "id": "R7",
        "if": ["G10"],
        "then": "F04",
        "ket": "Kontras cahaya ruangan yang buruk memaksa pupil bekerja ekstra.",
    },
    # Aturan Level 2: Fakta Antara -> Kesimpulan Diagnosa
    {
        "id": "R8",
        "if": ["F01", "F02", "F03"],
        "then": "D01",
        "ket": "Seluruh aspek iritasi, fokus, dan ketegangan saraf terpenuhi.",
    },
    {
        "id": "R9",
        "if": ["F02", "F04"],
        "then": "D02",
        "ket": "Gangguan fokus lensa yang dipicu oleh kebiasaan menatap layar.",
    },
    {
        "id": "R10",
        "if": ["F01", "F04"],
        "then": "D03",
        "ket": "Iritasi permukaan mata akibat paparan layar berlebih.",
    },
]

DETAIL_DIAGNOSA = {
    "D01": {
        "nama": "Computer Vision Syndrome (CVS) Tingkat Berat",
        "level": "Tinggi",
        "warna": "error",
        "deskripsi": "Mata mengalami kelelahan kompleks yang melibatkan permukaan mata, otot fokus, serta ketegangan saraf kepala dan leher.",
        "solusi": [
            "Hentikan aktivitas di depan layar selama minimal 1–2 jam.",
            "Terapkan metode **20-20-20** secara disiplin (setiap 20 menit, lihat objek sejauh 20 kaki/6 meter selama 20 detik).",
            "Gunakan obat tetes air mata buatan (*artificial tears*) untuk melembapkan mata.",
            "Periksakan ke dokter mata jika penglihatan buram tidak membaik setelah beristirahat.",
        ],
    },
    "D02": {
        "nama": "Asthenopia Akomodatif (Kelelahan Fokus Lensa Mata)",
        "level": "Sedang",
        "warna": "warning",
        "deskripsi": "Otot siliaris mata mengalami kelelahan karena terus-menerus memfokuskan pandangan pada jarak dekat.",
        "solusi": [
            "Atur jarak pandang ideal antara mata dan layar sekitar **50–65 cm**.",
            "Perbesar ukuran font pada laptop/HP agar mata tidak perlu menyipit.",
            "Lakukan senam mata ringan (melirik ke atas, bawah, kiri, kanan tanpa menggerakkan kepala).",
        ],
    },
    "D03": {
        "nama": "Dry Eye Syndrome (Sindrom Mata Kering Digital)",
        "level": "Sedang",
        "warna": "warning",
        "deskripsi": "Frekuensi berkedip berkurang drastis saat menatap layar sehingga lapisan air mata menguap lebih cepat.",
        "solusi": [
            "Biasakan berkedip secara sadar dan penuh saat bekerja di depan komputer.",
            "Turunkan posisi monitor sedikit di bawah sejajar mata (10–15 derajat) agar kelopak mata tidak terbuka terlalu lebar.",
            "Hindari paparan langsung kipas angin atau AC ke arah wajah.",
        ],
    },
    "D04": {
        "nama": "Kelelahan Mata Ringan (Digital Eye Strain Awal)",
        "level": "Rendah",
        "warna": "info",
        "deskripsi": "Muncul gejala awal kelelahan mata akibat durasi atau pencahayaan layar, namun belum masuk tahap sindrom kronis.",
        "solusi": [
            "Aktifkan fitur *Night Light / Blue Light Filter* pada perangkat.",
            "Sesuaikan kecerahan layar agar setara dengan cahaya ruangan sekitar.",
            "Istirahatkan mata selama 5–10 menit setiap 1 jam bekerja.",
        ],
    },
    "D05": {
        "nama": "Kondisi Mata Sehat / Normal",
        "level": "Aman",
        "warna": "success",
        "deskripsi": "Tidak ditemukan indikasi kelelahan mata yang signifikan berdasarkan gejala yang dipilih.",
        "solusi": [
            "Pertahankan pola istirahat mata dan pencahayaan ruangan yang baik.",
            "Tetap konsumsi air putih yang cukup untuk menjaga hidrasi tubuh dan mata.",
        ],
    },
}


# ==========================================
# 2. DATA SKRINING 15 PERTANYAAN
# ==========================================
JUMLAH_PERTANYAAN = 15
SKOR_MAKSIMAL_PER_JAWABAN = 4
SKOR_MAKSIMAL_TOTAL = JUMLAH_PERTANYAAN * SKOR_MAKSIMAL_PER_JAWABAN

PERTANYAAN = [
    ("Seberapa sering mata terasa lelah setelah menggunakan perangkat digital?", "Mata lelah"),
    ("Seberapa sering mata terasa kering?", "Mata kering"),
    ("Seberapa sering mata terasa perih atau terbakar?", "Mata perih atau terbakar"),
    ("Seberapa sering mata terasa gatal?", "Mata gatal"),
    ("Seberapa sering mata terlihat merah?", "Mata merah"),
    ("Seberapa sering mata berair?", "Mata berair"),
    ("Seberapa sering mengalami penglihatan kabur sementara?", "Penglihatan kabur sementara"),
    ("Seberapa sering mengalami kesulitan memfokuskan penglihatan?", "Sulit memfokuskan penglihatan"),
    ("Seberapa sering mengalami sakit kepala setelah menggunakan layar?", "Sakit kepala setelah memakai layar"),
    ("Seberapa sering mengalami sensitivitas terhadap cahaya?", "Sensitif terhadap cahaya"),
    ("Seberapa sering merasakan mata berat atau tegang?", "Mata berat atau tegang"),
    ("Seberapa sering mengalami kesulitan mempertahankan fokus penglihatan?", "Sulit mempertahankan fokus"),
    ("Seberapa sering merasa tidak nyaman saat melihat layar dalam waktu lama?", "Tidak nyaman melihat layar lama"),
    ("Seberapa sering mengalami penglihatan ganda sementara?", "Penglihatan ganda sementara"),
    ("Seberapa sering merasakan ketegangan di sekitar mata setelah menggunakan layar?", "Tegang di sekitar mata"),
]

PILIHAN_JAWABAN = ["Tidak pernah", "Jarang", "Kadang-kadang", "Sering", "Selalu"]

CATEGORY_INFO = {
    "rendah": (
        "Keluhan yang Anda laporkan saat ini tergolong jarang.",
        [
            "Atur kecerahan layar sesuai cahaya ruangan dan jaga jarak pandang yang nyaman.",
            "Istirahatkan mata secara berkala saat memakai layar.",
            "Berkedip secara teratur agar mata tidak mudah kering.",
        ],
    ),
    "sedang": (
        "Keluhan yang Anda laporkan cukup sering muncul.",
        [
            "Kurangi penggunaan layar yang berlebihan.",
            "Terapkan aturan 20-20-20: setiap 20 menit, lihat benda jauh selama 20 detik.",
            "Perhatikan pencahayaan ruangan dan jarak pandang ke layar.",
            "Pertimbangkan pemeriksaan mata jika keluhan menetap.",
        ],
    ),
    "tinggi": (
        "Keluhan yang Anda laporkan sangat sering muncul.",
        [
            "Kurangi aktivitas layar yang memicu keluhan.",
            "Berikan waktu istirahat yang cukup pada mata.",
            "Sebaiknya konsultasi dengan dokter mata jika keluhan terus berlangsung.",
        ],
    ),
}

# Pemetaan otomatis indeks pertanyaan skrining (0..14) -> kode gejala Forward Chaining
# Jika jawaban >= 2 ("Kadang-kadang", "Sering", "Selalu"), gejala dianggap aktif.
SCREENING_TO_GEJALA = {
    "G01": [2, 3],        # perih/terbakar, gatal
    "G02": [1, 5],        # kering, berair
    "G03": [6, 13],       # kabur sementara, ganda sementara
    "G04": [7, 10, 11],   # sulit fokus, mata berat, sulit pertahankan fokus
    "G06": [8],           # sakit kepala
    "G08": [9],           # sensitif cahaya
    "G09": [0, 12],       # lelah setelah perangkat digital, tidak nyaman layar lama
}


def tentukan_kategori(total_skor):
    if total_skor <= 20:
        return "rendah", "Keluhan terlapor rendah"
    if total_skor <= 40:
        return "sedang", "Keluhan terlapor sedang"
    return "tinggi", "Keluhan terlapor tinggi"


def map_answers_to_gejala(answers):
    """Memetakan jawaban skrining (skor >= 2) ke daftar kode gejala G01..G10."""
    terdeteksi = []
    for kode, indices in SCREENING_TO_GEJALA.items():
        if any(answers[idx] is not None and answers[idx] >= 2 for idx in indices):
            terdeteksi.append(kode)
    return terdeteksi


# ==========================================
# 3. MESIN INFERENSI FORWARD CHAINING
# ==========================================
def jalankan_forward_chaining(gejala_terpilih):
    working_memory = set(gejala_terpilih)
    fired_rules = set()
    jejak_penalaran = []

    while True:
        ada_fakta_baru = False
        for rule in RULES:
            if rule["id"] not in fired_rules:
                if all(kondisi in working_memory for kondisi in rule["if"]):
                    fakta_baru = rule["then"]
                    working_memory.add(fakta_baru)
                    fired_rules.add(rule["id"])
                    jejak_penalaran.append(rule)
                    ada_fakta_baru = True

        if not ada_fakta_baru:
            break

    hasil_diagnosa = []
    for kode_diag in ["D01", "D02", "D03"]:
        if kode_diag in working_memory:
            hasil_diagnosa.append(kode_diag)

    if "D01" in hasil_diagnosa:
        hasil_diagnosa = ["D01"]
    elif not hasil_diagnosa:
        if len(gejala_terpilih) >= 2:
            hasil_diagnosa.append("D04")
        else:
            hasil_diagnosa.append("D05")

    return hasil_diagnosa, working_memory, jejak_penalaran


# ==========================================
# 4. TEMA & KOMPONEN GUI TERPADU
# ==========================================
PALETTE = {
    "bg": "#F1F5F9",
    "surface": "#FFFFFF",
    "surface_alt": "#F8FAFC",
    "border": "#DCE8EE",
    "primary": "#0F766E",
    "primary_hover": "#0D9488",
    "primary_dark": "#115E59",
    "primary_soft": "#CCFBF1",
    "primary_tint": "#F0FDFA",
    "text": "#0F172A",
    "text_muted": "#475569",
    "text_subtle": "#64748B",
    "btn_secondary": "#E2E8F0",
    "btn_secondary_hover": "#CBD5E1",
}

RISK_STYLES = {
    "Tinggi": {"fg": "#B91C1C", "bg": "#FEF2F2", "border": "#FECACA", "badge": "#DC2626"},
    "Sedang": {"fg": "#B45309", "bg": "#FFFBEB", "border": "#FDE68A", "badge": "#D97706"},
    "Rendah": {"fg": "#1D4ED8", "bg": "#EFF6FF", "border": "#BFDBFE", "badge": "#2563EB"},
    "Aman": {"fg": "#047857", "bg": "#ECFDF5", "border": "#A7F3D0", "badge": "#059669"},
}


def center_window(win, parent, width, height):
    parent.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
    win.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")


def create_action_button(parent, text, command, variant="primary", padx=18, pady=9):
    if variant == "primary":
        bg = PALETTE["primary"]
        hover_bg = PALETTE["primary_hover"]
        fg = "#FFFFFF"
    elif variant == "ghost":
        bg = PALETTE["surface"]
        hover_bg = PALETTE["primary_tint"]
        fg = PALETTE["primary"]
    else:
        bg = PALETTE["btn_secondary"]
        hover_bg = PALETTE["btn_secondary_hover"]
        fg = PALETTE["text"]

    btn = tk.Button(
        parent,
        text=text,
        command=command,
        font=("Segoe UI", 10, "bold"),
        bg=bg,
        fg=fg,
        activebackground=hover_bg,
        activeforeground=fg,
        relief="flat",
        bd=0,
        padx=padx,
        pady=pady,
        cursor="hand2",
    )
    btn.bind("<Enter>", lambda _e: btn.configure(bg=hover_bg))
    btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
    return btn


class SymptomCard(tk.Frame):
    """Kartu gejala interaktif yang dapat diklik di seluruh area."""

    def __init__(self, parent, kode, deskripsi, variable, on_toggle):
        super().__init__(
            parent,
            bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            padx=12,
            pady=10,
            cursor="hand2",
        )
        self.variable = variable
        self.on_toggle = on_toggle
        self._hovered = False

        self.indicator = tk.Label(
            self,
            text="☐",
            font=("Segoe UI", 13),
            bg=PALETTE["surface"],
            fg=PALETTE["text_subtle"],
            cursor="hand2",
        )
        self.indicator.pack(side="left", anchor="n", padx=(0, 8))

        text_frame = tk.Frame(self, bg=PALETTE["surface"], cursor="hand2")
        text_frame.pack(side="left", fill="both", expand=True)

        self.code_badge = tk.Label(
            text_frame,
            text=kode,
            font=("Segoe UI", 8, "bold"),
            bg=PALETTE["bg"],
            fg=PALETTE["primary"],
            padx=6,
            pady=1,
            cursor="hand2",
        )
        self.code_badge.pack(anchor="w", pady=(0, 3))

        self.desc_label = tk.Label(
            text_frame,
            text=deskripsi,
            font=("Segoe UI", 10),
            bg=PALETTE["surface"],
            fg=PALETTE["text"],
            wraplength=310,
            justify="left",
            anchor="w",
            cursor="hand2",
        )
        self.desc_label.pack(anchor="w", fill="x")

        self.text_frame = text_frame
        for widget in (self, self.indicator, text_frame, self.code_badge, self.desc_label):
            widget.bind("<Button-1>", self._handle_click)
            widget.bind("<Enter>", self._handle_enter)
            widget.bind("<Leave>", self._handle_leave)

        self.refresh_style()

    def _handle_click(self, _event=None):
        self.variable.set(not self.variable.get())
        self.refresh_style()
        self.on_toggle()

    def _handle_enter(self, _event=None):
        self._hovered = True
        self.refresh_style()

    def _handle_leave(self, _event=None):
        self._hovered = False
        self.refresh_style()

    def refresh_style(self):
        selected = self.variable.get()
        if selected:
            bg = PALETTE["primary_tint"]
            border = PALETTE["primary"]
            badge_bg = PALETTE["primary_soft"]
            ind_text = "☑"
            ind_fg = PALETTE["primary"]
        elif self._hovered:
            bg = PALETTE["surface_alt"]
            border = "#94A3B8"
            badge_bg = PALETTE["bg"]
            ind_text = "☐"
            ind_fg = PALETTE["primary"]
        else:
            bg = PALETTE["surface"]
            border = PALETTE["border"]
            badge_bg = PALETTE["bg"]
            ind_text = "☐"
            ind_fg = PALETTE["text_subtle"]

        self.configure(bg=bg, highlightbackground=border, highlightthickness=2 if selected else 1)
        self.indicator.configure(text=ind_text, bg=bg, fg=ind_fg)
        self.text_frame.configure(bg=bg)
        self.code_badge.configure(bg=badge_bg)
        self.desc_label.configure(bg=bg)


def tampilkan_hasil_diagnosa(parent, gejala_terpilih, judul_sumber=None):
    """Menampilkan dialog hasil Forward Chaining lengkap dengan tab Rekomendasi & Jejak Penalaran."""
    if not gejala_terpilih:
        messagebox.showwarning(
            "Gejala Belum Dipilih",
            "Silakan pilih minimal satu gejala terlebih dahulu sebelum memproses diagnosa.",
            parent=parent,
        )
        return None

    diagnosa_akhir, memory_akhir, log_rules = jalankan_forward_chaining(
        gejala_terpilih
    )

    hasil_window = tk.Toplevel(parent)
    hasil_window.title("Hasil Diagnosa Forward Chaining — EyeCare AI")
    hasil_window.configure(bg=PALETTE["bg"])
    hasil_window.resizable(False, False)
    hasil_window.transient(parent)
    hasil_window.grab_set()
    center_window(hasil_window, parent, 680, 580)

    nama_diagnosa = []
    tingkat_risiko = []
    deskripsi = []
    rekomendasi = []
    for kode_d in diagnosa_akhir:
        info = DETAIL_DIAGNOSA[kode_d]
        nama_diagnosa.append(info["nama"])
        tingkat_risiko.append(info["level"])
        deskripsi.append(info["deskripsi"])
        rekomendasi.extend(
            saran.replace("**", "").replace("*", "") for saran in info["solusi"]
        )

    risk_style = RISK_STYLES[tingkat_risiko[0]]

    container = tk.Frame(hasil_window, bg=PALETTE["bg"], padx=20, pady=18)
    container.pack(fill="both", expand=True)

    summary_card = tk.Frame(
        container,
        bg=risk_style["bg"],
        highlightbackground=risk_style["border"],
        highlightthickness=1,
        padx=18,
        pady=14,
    )
    summary_card.pack(fill="x", pady=(0, 14))

    badge_row = tk.Frame(summary_card, bg=risk_style["bg"])
    badge_row.pack(fill="x", pady=(0, 6))

    tk.Label(
        badge_row,
        text=f"TINGKAT RISIKO: {', '.join(tingkat_risiko).upper()}",
        font=("Segoe UI", 9, "bold"),
        bg=risk_style["badge"],
        fg="#FFFFFF",
        padx=10,
        pady=3,
    ).pack(side="left")

    sumber_txt = f"{judul_sumber} • " if judul_sumber else ""
    tk.Label(
        badge_row,
        text=f"{sumber_txt}{len(gejala_terpilih)} gejala dianalisis",
        font=("Segoe UI", 9),
        bg=risk_style["bg"],
        fg=risk_style["fg"],
    ).pack(side="right")

    tk.Label(
        summary_card,
        text="\n".join(nama_diagnosa),
        font=("Segoe UI", 14, "bold"),
        bg=risk_style["bg"],
        fg=PALETTE["text"],
        wraplength=600,
        justify="left",
        anchor="w",
    ).pack(fill="x", pady=(2, 6))

    tk.Label(
        summary_card,
        text="\n\n".join(deskripsi),
        font=("Segoe UI", 10),
        bg=risk_style["bg"],
        fg=PALETTE["text_muted"],
        wraplength=600,
        justify="left",
        anchor="w",
    ).pack(fill="x")

    style = ttk.Style(hasil_window)
    style.configure("Result.TNotebook", background=PALETTE["bg"], borderwidth=0)
    style.configure(
        "Result.TNotebook.Tab",
        font=("Segoe UI", 10, "bold"),
        padding=(14, 7),
    )

    notebook = ttk.Notebook(container, style="Result.TNotebook")
    notebook.pack(fill="both", expand=True)

    tab_rekom = tk.Frame(notebook, bg=PALETTE["surface"], padx=16, pady=14)
    notebook.add(tab_rekom, text="  Rekomendasi Penanganan  ")

    for idx, saran in enumerate(rekomendasi, start=1):
        row = tk.Frame(tab_rekom, bg=PALETTE["surface_alt"], padx=10, pady=8)
        row.pack(fill="x", pady=4)

        tk.Label(
            row,
            text=str(idx),
            font=("Segoe UI", 9, "bold"),
            bg=PALETTE["primary"],
            fg="#FFFFFF",
            width=2,
            pady=1,
        ).pack(side="left", anchor="n", padx=(0, 10))

        tk.Label(
            row,
            text=saran,
            font=("Segoe UI", 10),
            bg=PALETTE["surface_alt"],
            fg=PALETTE["text"],
            wraplength=540,
            justify="left",
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

    tab_jejak = tk.Frame(notebook, bg=PALETTE["surface"])
    notebook.add(tab_jejak, text="  Jejak Penalaran (Forward Chaining)  ")

    trace_box = tk.Text(
        tab_jejak,
        font=("Consolas", 10),
        bg=PALETTE["surface"],
        fg=PALETTE["text"],
        relief="flat",
        bd=0,
        padx=14,
        pady=12,
        wrap="word",
        highlightthickness=0,
    )
    trace_scroll = ttk.Scrollbar(tab_jejak, orient="vertical", command=trace_box.yview)
    trace_box.configure(yscrollcommand=trace_scroll.set)
    trace_scroll.pack(side="right", fill="y")
    trace_box.pack(side="left", fill="both", expand=True)

    trace_box.tag_configure("heading", font=("Segoe UI", 10, "bold"), foreground=PALETTE["primary"])
    trace_box.tag_configure("rule", font=("Consolas", 10, "bold"), foreground=PALETTE["text"])
    trace_box.tag_configure("muted", font=("Segoe UI", 9), foreground=PALETTE["text_muted"])

    trace_box.insert("end", "1. Fakta Awal (Gejala Terpilih)\n", "heading")
    for kode in gejala_terpilih:
        trace_box.insert("end", f"   • [{kode}] {GEJALA[kode]}\n", "muted")

    trace_box.insert("end", "\n2. Aturan yang Terpicu (Inference Trace)\n", "heading")
    if log_rules:
        for rule in log_rules:
            trace_box.insert(
                "end",
                f"   [{rule['id']}] IF ({' AND '.join(rule['if'])}) THEN {rule['then']}\n",
                "rule",
            )
            trace_box.insert("end", f"       ↳ {rule['ket']}\n", "muted")
    else:
        trace_box.insert("end", "   Tidak ada aturan kombinasi khusus yang terpicu.\n", "muted")

    trace_box.insert("end", "\n3. Working Memory Akhir\n", "heading")
    trace_box.insert("end", f"   {', '.join(sorted(memory_akhir))}\n", "muted")
    trace_box.configure(state="disabled")

    footer = tk.Frame(container, bg=PALETTE["bg"])
    footer.pack(fill="x", pady=(14, 0))
    create_action_button(footer, "Tutup", hasil_window.destroy, variant="primary").pack(
        side="right"
    )
    return diagnosa_akhir


# ==========================================
# 5. APLIKASI UTAMA TERINTEGRASI (EyeCareApp)
# ==========================================
class EyeCareApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EyeCare AI — Skrining & Sistem Pakar Diagnosa Mata Lelah")
        self.geometry("940x740")
        self.minsize(860, 660)
        self.configure(bg=PALETTE["bg"])

        self.history_file = Path(__file__).resolve().parent / "eyecare_history.json"
        self.user_name = ""
        self.answers = [None] * JUMLAH_PERTANYAAN
        self.current_question = 0

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self.home_screen()

    def clear_screen(self):
        self.unbind_all("<MouseWheel>")
        for widget in self.winfo_children():
            widget.destroy()

    def _build_navbar(self, active_tab="beranda"):
        header = tk.Frame(self, bg=PALETTE["surface"], height=68,
                          highlightbackground=PALETTE["border"], highlightthickness=1)
        header.pack(fill="x")

        brand = tk.Frame(header, bg=PALETTE["surface"], cursor="hand2")
        brand.pack(side="left", padx=24, pady=12)

        logo = tk.Canvas(brand, width=34, height=34, bg=PALETTE["surface"], highlightthickness=0)
        logo.pack(side="left")
        logo.create_polygon(3, 17, 10, 8, 17, 5, 24, 8, 31, 17, 24, 26, 17, 29, 10, 26,
                            smooth=True, fill=PALETTE["primary_soft"], outline=PALETTE["primary"], width=2)
        logo.create_oval(12, 12, 22, 22, fill=PALETTE["primary"], outline="")
        logo.create_oval(15, 15, 19, 19, fill="#FFFFFF", outline="")

        title_lbl = tk.Label(
            brand, text="EyeCare AI", font=("Segoe UI", 17, "bold"),
            fg=PALETTE["text"], bg=PALETTE["surface"], cursor="hand2"
        )
        title_lbl.pack(side="left", padx=(8, 0))
        for w in (brand, logo, title_lbl):
            w.bind("<Button-1>", lambda _e: self.home_screen())

        nav = tk.Frame(header, bg=PALETTE["surface"])
        nav.pack(side="right", padx=24, pady=12)

        tabs = [
            ("beranda", "Beranda", self.home_screen),
            ("diagnosa", "Diagnosa Cepat", self.diagnosa_cepat_screen),
            ("skrining", "Skrining 15 Pertanyaan", self.name_screen),
            ("riwayat", "Riwayat", self.history_screen),
        ]
        for key, label, cmd in tabs:
            is_active = key == active_tab
            btn = tk.Button(
                nav,
                text=label,
                command=cmd,
                font=("Segoe UI", 9, "bold" if is_active else "normal"),
                bg=PALETTE["primary"] if is_active else PALETTE["surface"],
                fg="#FFFFFF" if is_active else PALETTE["text_muted"],
                activebackground=PALETTE["primary_hover"] if is_active else PALETTE["primary_tint"],
                activeforeground="#FFFFFF" if is_active else PALETTE["primary"],
                relief="flat",
                bd=0,
                padx=12,
                pady=6,
                cursor="hand2",
            )
            btn.pack(side="left", padx=4)

    # ------------------------------------------
    # LAYAR 1: BERANDA TERINTEGRASI
    # ------------------------------------------
    def home_screen(self):
        self.clear_screen()
        self.unbind("<Return>")
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("beranda")

        body = tk.Frame(self, bg=PALETTE["bg"])
        body.pack(fill="both", expand=True, padx=32, pady=(24, 14))
        body.grid_columnconfigure(0, weight=6, uniform="hero")
        body.grid_columnconfigure(1, weight=5, uniform="hero")
        body.grid_rowconfigure(0, weight=1)

        intro = tk.Frame(body, bg=PALETTE["bg"])
        intro.grid(row=0, column=0, sticky="nsew", padx=(0, 24))

        tk.Label(
            intro,
            text="KESEHATAN MATA  •  SKRINING & SISTEM PAKAR",
            font=("Segoe UI", 9, "bold"),
            fg=PALETTE["primary"],
            bg=PALETTE["bg"],
        ).pack(anchor="w", pady=(10, 10))

        tk.Label(
            intro,
            text="Pahami & Diagnosa\nKondisi Mata Anda.",
            font=("Segoe UI", 28, "bold"),
            fg=PALETTE["text"],
            bg=PALETTE["bg"],
            justify="left",
        ).pack(anchor="w")

        tk.Label(
            intro,
            text=(
                "Kolaborasi antara Skrining Digital Eye Strain (15 pertanyaan) dan "
                "Sistem Pakar Forward Chaining untuk mengenali keluhan mata akibat layar."
            ),
            font=("Segoe UI", 10),
            fg=PALETTE["text_muted"],
            bg=PALETTE["bg"],
            wraplength=430,
            justify="left",
        ).pack(anchor="w", pady=(12, 18))

        btn_row = tk.Frame(intro, bg=PALETTE["bg"])
        btn_row.pack(anchor="w")
        create_action_button(
            btn_row, "Mulai Skrining Lengkap →", self.name_screen, variant="primary"
        ).pack(side="left")
        create_action_button(
            btn_row, "Diagnosa Cepat (10 Gejala)", self.diagnosa_cepat_screen, variant="secondary"
        ).pack(side="left", padx=(10, 0))

        steps = tk.Frame(intro, bg=PALETTE["bg"])
        steps.pack(fill="x", anchor="w", pady=(24, 0))
        for number, title, detail in (
            ("01", "Skrining & Tanda Bahaya", "Cek kondisi darurat lalu jawab 15 pertanyaan frekuensi"),
            ("02", "Pemetaan Gejala Otomatis", "Jawaban skrining dipetakan ke fakta gejala (G01–G10)"),
            ("03", "Diagnosa Forward Chaining", "Analisis 10 aturan pakar, saran & simpan riwayat"),
        ):
            step = tk.Frame(steps, bg=PALETTE["bg"])
            step.pack(fill="x", pady=5)
            tk.Label(
                step, text=number, font=("Segoe UI", 9, "bold"),
                fg=PALETTE["primary"], bg=PALETTE["primary_soft"], width=4, height=2
            ).pack(side="left")
            text_col = tk.Frame(step, bg=PALETTE["bg"])
            text_col.pack(side="left", padx=12)
            tk.Label(
                text_col, text=title, font=("Segoe UI", 10, "bold"),
                fg=PALETTE["text"], bg=PALETTE["bg"]
            ).pack(anchor="w")
            tk.Label(
                text_col, text=detail, font=("Segoe UI", 9),
                fg=PALETTE["text_subtle"], bg=PALETTE["bg"]
            ).pack(anchor="w")

        # Kartu Visual Kanan
        visual = tk.Frame(
            body, bg=PALETTE["surface"], highlightthickness=1, highlightbackground=PALETTE["border"]
        )
        visual.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        visual.grid_rowconfigure(0, weight=1)
        visual.grid_columnconfigure(0, weight=1)

        eye = tk.Canvas(visual, height=220, bg=PALETTE["primary_tint"], highlightthickness=0)
        eye.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 12))
        eye.create_oval(72, 22, 286, 192, fill=PALETTE["primary_soft"], outline="")
        eye.create_polygon(
            75, 107, 112, 72, 151, 57, 179, 55, 219, 65, 265, 92, 283, 107,
            258, 130, 219, 149, 182, 158, 148, 152, 111, 138, 75, 107,
            smooth=True, fill="#FFFFFF", outline=PALETTE["primary"], width=3
        )
        eye.create_oval(141, 69, 219, 147, fill="#5EEAD4", outline=PALETTE["primary"], width=2)
        eye.create_oval(158, 86, 202, 130, fill=PALETTE["text"], outline="")
        eye.create_oval(167, 92, 180, 105, fill="#FFFFFF", outline="")
        eye.create_line(98, 107, 258, 107, fill="#99F6E4", width=1, dash=(3, 4))
        eye.create_text(
            179, 184, text="PEMERIKSAAN & INFERENSI MATA",
            fill=PALETTE["primary"], font=("Segoe UI", 8, "bold")
        )

        details = tk.Frame(visual, bg=PALETTE["surface"])
        details.grid(row=1, column=0, sticky="ew", padx=22, pady=(2, 18))
        tk.Label(
            details, text="Evaluasi Terpadu EyeCare AI",
            font=("Segoe UI", 15, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
        ).pack(anchor="w")
        tk.Label(
            details,
            text="Gunakan Skrining Lengkap untuk evaluasi 7 hari terakhir, atau Diagnosa Cepat untuk memilih gejala langsung.",
            font=("Segoe UI", 9), fg=PALETTE["text_muted"], bg=PALETTE["surface"],
            wraplength=350, justify="left"
        ).pack(anchor="w", pady=(4, 14))

        facts = tk.Frame(details, bg=PALETTE["surface"])
        facts.pack(fill="x")
        for value, label in (("15", "Pertanyaan"), ("10", "Aturan Pakar"), ("5", "Tingkat Diagnosa")):
            item = tk.Frame(facts, bg=PALETTE["bg"], padx=10, pady=8)
            item.pack(side="left", expand=True, fill="x", padx=(0, 6))
            tk.Label(
                item, text=value, font=("Segoe UI", 13, "bold"),
                fg=PALETTE["primary"], bg=PALETTE["bg"]
            ).pack()
            tk.Label(
                item, text=label, font=("Segoe UI", 8),
                fg=PALETTE["text_subtle"], bg=PALETTE["bg"]
            ).pack()

        disclaimer = tk.Frame(self, bg=PALETTE["primary_tint"],
                              highlightbackground=PALETTE["primary_soft"], highlightthickness=1)
        disclaimer.pack(fill="x", padx=32, pady=(0, 14))
        tk.Label(
            disclaimer, text="ⓘ", font=("Segoe UI", 12, "bold"),
            fg=PALETTE["primary"], bg=PALETTE["primary_tint"]
        ).pack(side="left", padx=(12, 8), pady=8)
        tk.Label(
            disclaimer,
            text="Skrining & diagnosa ini bersifat edukatif, bukan pengganti pemeriksaan dokter mata profesional.",
            font=("Segoe UI", 9), fg=PALETTE["primary_dark"], bg=PALETTE["primary_tint"]
        ).pack(side="left", pady=8)

    # ------------------------------------------
    # LAYAR 2: DIAGNOSA CEPAT (FORWARD CHAINING)
    # ------------------------------------------
    def diagnosa_cepat_screen(self, preselected_codes=None):
        self.clear_screen()
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("diagnosa")

        preselected = set(preselected_codes or [])

        # Sub-header dengan Counter
        subheader = tk.Frame(self, bg=PALETTE["primary"], padx=24, pady=12)
        subheader.pack(fill="x")

        sub_left = tk.Frame(subheader, bg=PALETTE["primary"])
        sub_left.pack(side="left", fill="x", expand=True)
        tk.Label(
            sub_left,
            text="Diagnosa Cepat — Forward Chaining",
            font=("Segoe UI", 14, "bold"),
            bg=PALETTE["primary"],
            fg="#FFFFFF",
        ).pack(anchor="w")
        tk.Label(
            sub_left,
            text="Pilih gejala yang Anda rasakan untuk ditelusuri dengan 10 aturan sistem pakar.",
            font=("Segoe UI", 9),
            bg=PALETTE["primary"],
            fg=PALETTE["primary_soft"],
        ).pack(anchor="w")

        counter_pill = tk.Label(
            subheader,
            text="0 / 10 Gejala Dipilih",
            font=("Segoe UI", 10, "bold"),
            bg=PALETTE["primary_dark"],
            fg="#FFFFFF",
            padx=14,
            pady=6,
        )
        counter_pill.pack(side="right", anchor="center")

        # Scrollable Content
        body_wrapper = tk.Frame(self, bg=PALETTE["bg"])
        body_wrapper.pack(fill="both", expand=True)

        canvas = tk.Canvas(body_wrapper, bg=PALETTE["bg"], highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(body_wrapper, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=PALETTE["bg"], padx=24, pady=16)

        scroll_window = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        scroll_frame.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(scroll_window, width=e.width))
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

        pilihan_gejala = {}
        symptom_cards = []

        def update_counter():
            jumlah = sum(1 for var in pilihan_gejala.values() if var.get())
            counter_pill.configure(text=f"{jumlah} / {len(GEJALA)} Gejala Dipilih")

        def build_section(title, subtitle, codes):
            section = tk.Frame(scroll_frame, bg=PALETTE["bg"])
            section.pack(fill="x", pady=(0, 14))
            tk.Label(section, text=title, font=("Segoe UI", 12, "bold"),
                     bg=PALETTE["bg"], fg=PALETTE["text"]).pack(anchor="w")
            tk.Label(section, text=subtitle, font=("Segoe UI", 9),
                     bg=PALETTE["bg"], fg=PALETTE["text_subtle"]).pack(anchor="w", pady=(1, 8))

            grid = tk.Frame(section, bg=PALETTE["bg"])
            grid.pack(fill="x")
            grid.columnconfigure(0, weight=1, uniform="col")
            grid.columnconfigure(1, weight=1, uniform="col")

            for idx, kode in enumerate(codes):
                pilihan_gejala[kode] = tk.BooleanVar(master=self, value=(kode in preselected))
                card = SymptomCard(
                    grid, kode=kode, deskripsi=GEJALA[kode],
                    variable=pilihan_gejala[kode], on_toggle=update_counter
                )
                r, c = divmod(idx, 2)
                card.grid(row=r, column=c, sticky="nsew",
                          padx=(0 if c == 0 else 6, 6 if c == 0 else 0), pady=5)
                symptom_cards.append(card)

        build_section(
            "A. Gejala Fisik pada Mata & Kepala",
            "Klik kartu gejala yang sesuai dengan kondisi yang Anda rasakan saat ini.",
            ["G01", "G02", "G03", "G04", "G05", "G06", "G07", "G08"],
        )
        build_section(
            "B. Kebiasaan & Lingkungan Penggunaan Layar",
            "Pilih faktor pemicu kebiasaan atau pencahayaan ruangan Anda.",
            ["G09", "G10"],
        )

        info_card = tk.Frame(
            scroll_frame, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1, padx=14, pady=12
        )
        info_card.pack(fill="x", pady=(2, 4))
        tk.Label(
            info_card,
            text="Alur Inferensi Forward Chaining (10 Aturan → 4 Fakta Antara → Diagnosa)",
            font=("Segoe UI", 10, "bold"), bg=PALETTE["surface"], fg=PALETTE["text"]
        ).pack(anchor="w", pady=(0, 6))

        pills_frame = tk.Frame(info_card, bg=PALETTE["surface"])
        pills_frame.pack(fill="x")
        for idx, (kode, nama) in enumerate(FAKTA_ANTARA.items()):
            r, c = divmod(idx, 2)
            pills_frame.columnconfigure(c, weight=1)
            tk.Label(
                pills_frame, text=f"• {kode}: {nama}", font=("Segoe UI", 9),
                bg=PALETTE["surface"], fg=PALETTE["text_muted"], anchor="w"
            ).grid(row=r, column=c, sticky="w", pady=1, padx=(0, 10))

        update_counter()

        # Footer Bar
        footer = tk.Frame(
            self, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1, padx=24, pady=12
        )
        footer.pack(fill="x", side="bottom")

        def proses_diagnosa():
            terpilih = [kode for kode, var in pilihan_gejala.items() if var.get()]
            diagnosa = tampilkan_hasil_diagnosa(self, terpilih, judul_sumber="Diagnosa Cepat")
            if diagnosa:
                kode_utama = diagnosa[0]
                info_diag = DETAIL_DIAGNOSA[kode_utama]
                record = {
                    "id": str(uuid.uuid4()),
                    "name": self.user_name or "Pengguna (Diagnosa Cepat)",
                    "date": datetime.now().isoformat(timespec="minutes"),
                    "mode": "Diagnosa Cepat",
                    "score": None,
                    "category": info_diag["nama"],
                    "categoryKey": kode_utama,
                    "gejala": terpilih,
                }
                history = self.load_history()
                if history is not None:
                    history.insert(0, record)
                    self.save_history(history)

        def bersihkan_pilihan():
            for var in pilihan_gejala.values():
                var.set(False)
            for card in symptom_cards:
                card.refresh_style()
            update_counter()

        create_action_button(footer, "Proses Diagnosa", proses_diagnosa, variant="primary").pack(side="left")
        create_action_button(footer, "Bersihkan Pilihan", bersihkan_pilihan, variant="secondary").pack(side="left", padx=(10, 0))
        tk.Label(
            footer, text="Tips: Klik di mana saja pada kartu untuk memilih gejala",
            font=("Segoe UI", 9), bg=PALETTE["surface"], fg=PALETTE["text_subtle"]
        ).pack(side="right")

    # ------------------------------------------
    # LAYAR 3: SKRINING 15 PERTANYAAN
    # ------------------------------------------
    def name_screen(self):
        self.clear_screen()
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("skrining")

        card = self._card(520, 340)
        tk.Label(
            card, text="Siapa nama Anda?", font=("Segoe UI", 20, "bold"),
            fg=PALETTE["text"], bg=PALETTE["surface"]
        ).pack(pady=(34, 8))
        tk.Label(
            card, text="Masukkan nama atau nama panggilan untuk catatan riwayat.",
            font=("Segoe UI", 10), fg=PALETTE["text_muted"], bg=PALETTE["surface"]
        ).pack()

        name_entry = tk.Entry(
            card, font=("Segoe UI", 12), relief="solid", borderwidth=1,
            highlightthickness=1, highlightcolor=PALETTE["primary"]
        )
        name_entry.insert(0, self.user_name)
        name_entry.pack(fill="x", padx=70, pady=(26, 20), ipady=7)
        name_entry.focus_set()

        def continue_screen(_event=None):
            name = name_entry.get().strip()
            if not 2 <= len(name) <= 30:
                messagebox.showwarning("Nama", "Nama harus 2–30 karakter.", parent=self)
                return
            self.user_name = name
            self.red_flag_screen()

        self.bind("<Return>", continue_screen)

        actions = tk.Frame(card, bg=PALETTE["surface"])
        actions.pack(pady=(6, 0))
        create_action_button(actions, "Batal", self.home_screen, variant="secondary").pack(side="left", padx=8)
        create_action_button(actions, "Lanjut →", continue_screen, variant="primary").pack(side="left", padx=8)

    def red_flag_screen(self):
        self.clear_screen()
        self.unbind("<Return>")
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("skrining")

        card = self._card(640, 440)
        tk.Label(
            card, text="PEMERIKSAAN TANDA BAHAYA", font=("Segoe UI", 9, "bold"),
            fg=PALETTE["primary"], bg=PALETTE["surface"]
        ).pack(pady=(24, 4))
        tk.Label(
            card, text="Apakah Anda mengalami salah satu kondisi berikut?",
            font=("Segoe UI", 15, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
        ).pack(pady=(0, 16))

        choices = [
            ("Kehilangan penglihatan secara mendadak", "vision_loss"),
            ("Nyeri mata yang berat atau muncul mendadak", "pain"),
            ("Cedera mata fisik", "injury"),
            ("Mata terkena bahan kimia", "chemical"),
        ]
        variables = []
        for label, value in choices:
            var = tk.BooleanVar(value=False)
            variables.append((var, value))
            tk.Checkbutton(
                card, text=label, variable=var, bg=PALETTE["surface"],
                activebackground=PALETTE["surface"], fg=PALETTE["text"],
                anchor="w", font=("Segoe UI", 11), padx=8, cursor="hand2"
            ).pack(fill="x", padx=75, pady=6)

        tk.Label(
            card,
            text="Jika tidak mengalami kondisi di atas, biarkan kosong dan klik Lanjutkan.",
            font=("Segoe UI", 9), fg=PALETTE["text_subtle"], bg=PALETTE["surface"]
        ).pack(pady=(14, 0))

        def continue_screen():
            selected = [value for var, value in variables if var.get()]
            if not selected:
                self.answers = [None] * JUMLAH_PERTANYAAN
                self.current_question = 0
                self.quiz_screen()
                return
            advice = (
                "Segera ke dokter mata atau Instalasi Gawat Darurat (IGD). "
                "Pemeriksaan skrining tidak dilanjutkan."
            )
            if "chemical" in selected:
                advice += "\nJika mata terkena bahan kimia, segera bilas mata dengan air bersih."
            messagebox.showwarning("Segera Cari Pertolongan Medis", advice, parent=self)
            self.home_screen()

        actions = tk.Frame(card, bg=PALETTE["surface"])
        actions.pack(pady=(22, 0))
        create_action_button(actions, "Batal", self.home_screen, variant="secondary").pack(side="left", padx=8)
        create_action_button(actions, "Lanjutkan →", continue_screen, variant="primary").pack(side="left", padx=8)

    def quiz_screen(self):
        self.clear_screen()
        self.unbind("<Return>")
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("skrining")

        card = self._card(720, 490)

        counter = tk.Label(
            card, text=f"Pertanyaan {self.current_question + 1} dari {JUMLAH_PERTANYAAN}",
            font=("Segoe UI", 10, "bold"), fg=PALETTE["primary"], bg=PALETTE["surface"]
        )
        counter.pack(pady=(22, 8))

        progress_bg = tk.Frame(card, bg=PALETTE["bg"], height=8)
        progress_bg.pack(fill="x", padx=50)
        progress = tk.Frame(progress_bg, bg=PALETTE["primary"], height=8)
        progress.place(x=0, y=0, relwidth=(self.current_question + 1) / JUMLAH_PERTANYAAN)

        question_text, _ = PERTANYAAN[self.current_question]
        tk.Label(
            card, text="Selama 7 hari terakhir, saat atau setelah memakai perangkat digital:",
            font=("Segoe UI", 10), fg=PALETTE["text_subtle"], bg=PALETTE["surface"]
        ).pack(pady=(20, 6))
        tk.Label(
            card, text=question_text, font=("Segoe UI", 15, "bold"),
            fg=PALETTE["text"], bg=PALETTE["surface"], wraplength=620, justify="center"
        ).pack(pady=(4, 18))

        selected = tk.IntVar(
            value=-1 if self.answers[self.current_question] is None else self.answers[self.current_question]
        )
        options = tk.Frame(card, bg=PALETTE["surface"])
        options.pack(pady=4)
        for score, label in enumerate(PILIHAN_JAWABAN):
            tk.Radiobutton(
                options, text=label, variable=selected, value=score,
                font=("Segoe UI", 11), bg=PALETTE["surface"],
                activebackground=PALETTE["surface"], selectcolor=PALETTE["surface"],
                fg=PALETTE["text"], padx=10, pady=5, cursor="hand2"
            ).pack(anchor="w")

        error_label = tk.Label(
            card, text="", font=("Segoe UI", 9, "bold"),
            fg="#DC2626", bg=PALETTE["surface"]
        )
        error_label.pack(pady=(8, 0))

        def next_question():
            if selected.get() == -1:
                error_label.config(text="Pilih salah satu jawaban sebelum melanjutkan.")
                return
            self.answers[self.current_question] = selected.get()
            if self.current_question < JUMLAH_PERTANYAAN - 1:
                self.current_question += 1
                self.quiz_screen()
            else:
                self.finish_screen()

        def previous_question():
            if self.current_question > 0:
                self.answers[self.current_question] = selected.get() if selected.get() != -1 else None
                self.current_question -= 1
                self.quiz_screen()

        actions = tk.Frame(card, bg=PALETTE["surface"])
        actions.pack(side="bottom", pady=20)
        if self.current_question > 0:
            create_action_button(actions, "← Kembali", previous_question, variant="secondary").pack(side="left", padx=8)
        btn_label = "Selesai & Analisis" if self.current_question == JUMLAH_PERTANYAAN - 1 else "Selanjutnya →"
        create_action_button(actions, btn_label, next_question, variant="primary").pack(side="left", padx=8)

    def finish_screen(self):
        if any(answer is None for answer in self.answers):
            messagebox.showwarning("Jawaban", "Masih ada pertanyaan yang belum dijawab.", parent=self)
            return

        total = sum(self.answers)
        category_key, label = tentukan_kategori(total)
        mapped_gejala = map_answers_to_gejala(self.answers)
        diagnosa_kode, _, _ = jalankan_forward_chaining(mapped_gejala)

        record = {
            "id": str(uuid.uuid4()),
            "name": self.user_name,
            "date": datetime.now().isoformat(timespec="minutes"),
            "mode": "Skrining Lengkap",
            "score": total,
            "category": label,
            "categoryKey": category_key,
            "answers": self.answers.copy(),
            "gejala": mapped_gejala,
            "diagnosa": diagnosa_kode[0],
        }
        history = self.load_history()
        if history is None:
            return
        history.insert(0, record)
        if not self.save_history(history):
            return
        self.result_screen(record)

    def result_screen(self, record):
        self.clear_screen()
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("skrining")

        card = self._card(780, 560)

        top = tk.Frame(card, bg=PALETTE["surface"])
        top.pack(fill="x", padx=30, pady=(20, 10))
        tk.Label(
            top, text=f"Nama: {record['name']}",
            font=("Segoe UI", 12, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
        ).pack(anchor="w")
        tk.Label(
            top, text=f"Waktu: {record['date']}  •  Mode: Skrining Lengkap + Forward Chaining",
            font=("Segoe UI", 9), fg=PALETTE["text_subtle"], bg=PALETTE["surface"]
        ).pack(anchor="w")
        tk.Label(
            top, text=f"{record['score']} / {SKOR_MAKSIMAL_TOTAL}",
            font=("Segoe UI", 26, "bold"), fg=PALETTE["primary"], bg=PALETTE["surface"]
        ).place(relx=1.0, rely=0.0, anchor="ne")

        # Dua Kolom Hasil Kolaborasi: Skor Skrining + Diagnosa Forward Chaining
        cols = tk.Frame(card, bg=PALETTE["surface"])
        cols.pack(fill="x", padx=30, pady=(6, 10))
        cols.columnconfigure(0, weight=1, uniform="res")
        cols.columnconfigure(1, weight=1, uniform="res")

        # Kiri: Hasil Skrining
        cat_key = record["categoryKey"]
        desc_skrining, rekom_skrining = CATEGORY_INFO[cat_key]
        left_box = tk.Frame(
            cols, bg=PALETTE["primary_tint"],
            highlightbackground=PALETTE["primary_soft"], highlightthickness=1, padx=14, pady=12
        )
        left_box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(
            left_box, text="HASIL SKRINING 15 PERTANYAAN", font=("Segoe UI", 8, "bold"),
            fg=PALETTE["primary"], bg=PALETTE["primary_tint"]
        ).pack(anchor="w")
        tk.Label(
            left_box, text=record["category"], font=("Segoe UI", 12, "bold"),
            fg=PALETTE["text"], bg=PALETTE["primary_tint"]
        ).pack(anchor="w", pady=(4, 4))
        tk.Label(
            left_box, text=desc_skrining, font=("Segoe UI", 9),
            fg=PALETTE["text_muted"], bg=PALETTE["primary_tint"], wraplength=320, justify="left"
        ).pack(anchor="w")

        # Kanan: Hasil Forward Chaining
        diag_code = record.get("diagnosa", "D05")
        diag_info = DETAIL_DIAGNOSA[diag_code]
        r_style = RISK_STYLES[diag_info["level"]]
        mapped_gejala = record.get("gejala", [])

        right_box = tk.Frame(
            cols, bg=r_style["bg"],
            highlightbackground=r_style["border"], highlightthickness=1, padx=14, pady=12
        )
        right_box.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        tk.Label(
            right_box,
            text=f"DIAGNOSA FORWARD CHAINING (RISIKO {diag_info['level'].upper()})",
            font=("Segoe UI", 8, "bold"), fg=r_style["fg"], bg=r_style["bg"]
        ).pack(anchor="w")
        tk.Label(
            right_box, text=diag_info["nama"], font=("Segoe UI", 11, "bold"),
            fg=PALETTE["text"], bg=r_style["bg"], wraplength=320, justify="left"
        ).pack(anchor="w", pady=(4, 4))
        gejala_str = ", ".join(mapped_gejala) if mapped_gejala else "Tidak ada gejala dominan"
        tk.Label(
            right_box, text=f"Gejala terpetakan otomatis: {gejala_str}",
            font=("Segoe UI", 9), fg=PALETTE["text_muted"], bg=r_style["bg"],
            wraplength=320, justify="left"
        ).pack(anchor="w")

        # Rekomendasi Terpadu
        rekom_frame = tk.Frame(card, bg=PALETTE["surface"])
        rekom_frame.pack(fill="both", expand=True, padx=30, pady=(4, 6))
        tk.Label(
            rekom_frame, text="Rekomendasi Penanganan Terpadu",
            font=("Segoe UI", 11, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
        ).pack(anchor="w", pady=(0, 4))

        gabungan_saran = []
        for s in diag_info["solusi"][:2]:
            gabungan_saran.append(s.replace("**", "").replace("*", ""))
        for s in rekom_skrining[:2]:
            if s not in gabungan_saran:
                gabungan_saran.append(s)

        for saran in gabungan_saran:
            tk.Label(
                rekom_frame, text=f"• {saran}", font=("Segoe UI", 9),
                fg=PALETTE["text_muted"], bg=PALETTE["surface"], wraplength=700, justify="left"
            ).pack(anchor="w", padx=6, pady=2)

        actions = tk.Frame(card, bg=PALETTE["surface"])
        actions.pack(side="bottom", pady=16)

        if mapped_gejala:
            create_action_button(
                actions,
                "Lihat Jejak Penalaran",
                lambda: tampilkan_hasil_diagnosa(self, mapped_gejala, judul_sumber=f"Skrining {record['name']}"),
                variant="primary",
            ).pack(side="left", padx=6)
        create_action_button(
            actions,
            "Sesuaikan di Diagnosa Cepat",
            lambda: self.diagnosa_cepat_screen(preselected_codes=mapped_gejala),
            variant="secondary",
        ).pack(side="left", padx=6)
        create_action_button(actions, "Riwayat", self.history_screen, variant="secondary").pack(side="left", padx=6)
        create_action_button(actions, "Beranda", self.home_screen, variant="secondary").pack(side="left", padx=6)

    # ------------------------------------------
    # LAYAR 4: RIWAYAT TERPADU
    # ------------------------------------------
    def history_screen(self):
        self.clear_screen()
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("riwayat")

        card = self._card(800, 520)
        tk.Label(
            card, text="Riwayat Pemeriksaan & Diagnosa",
            font=("Segoe UI", 15, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
        ).pack(anchor="w", padx=28, pady=(20, 10))

        history = self.load_history()
        if history is None:
            self.home_screen()
            return

        if not history:
            tk.Label(
                card, text="Belum ada riwayat pemeriksaan atau diagnosa.",
                font=("Segoe UI", 12), fg=PALETTE["text_subtle"], bg=PALETTE["surface"]
            ).pack(pady=(140, 18))
        else:
            list_frame = tk.Frame(card, bg=PALETTE["surface"])
            list_frame.pack(fill="both", expand=True, padx=28, pady=6)
            for record in history[:7]:
                row = tk.Frame(
                    list_frame, bg=PALETTE["surface_alt"],
                    highlightbackground=PALETTE["border"], highlightthickness=1
                )
                row.pack(fill="x", pady=4)

                mode = record.get("mode", "Skrining Lengkap")
                score_txt = f"{record['score']}/{SKOR_MAKSIMAL_TOTAL}" if record.get("score") is not None else "Pakar"

                tk.Label(
                    row, text=record.get("name", "Pengguna"), font=("Segoe UI", 10, "bold"),
                    fg=PALETTE["text"], bg=PALETTE["surface_alt"], width=18, anchor="w"
                ).pack(side="left", padx=(12, 6), pady=10)

                tk.Label(
                    row, text=mode, font=("Segoe UI", 8, "bold"),
                    fg=PALETTE["primary"], bg=PALETTE["primary_soft"], padx=8, pady=2
                ).pack(side="left", padx=6)

                tk.Label(
                    row, text=score_txt, font=("Segoe UI", 10, "bold"),
                    fg=PALETTE["primary"], bg=PALETTE["surface_alt"], width=7
                ).pack(side="left", padx=4)

                tk.Label(
                    row, text=record.get("category", "-"), font=("Segoe UI", 9),
                    fg=PALETTE["text_muted"], bg=PALETTE["surface_alt"], width=28, anchor="w"
                ).pack(side="left", padx=4)

                tk.Label(
                    row, text=record.get("date", ""), font=("Segoe UI", 9),
                    fg=PALETTE["text_subtle"], bg=PALETTE["surface_alt"]
                ).pack(side="right", padx=12)

        actions = tk.Frame(card, bg=PALETTE["surface"])
        actions.pack(side="bottom", pady=18)
        if history:
            create_action_button(actions, "Hapus Semua", self.clear_history, variant="secondary").pack(side="left", padx=8)
        create_action_button(actions, "Beranda", self.home_screen, variant="primary").pack(side="left", padx=8)

    def clear_history(self):
        if messagebox.askyesno("Hapus Riwayat", "Hapus semua riwayat pemeriksaan?", parent=self):
            if self.save_history([]):
                self.history_screen()

    def load_history(self):
        if not self.history_file.exists():
            return []
        try:
            data = json.loads(self.history_file.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                raise ValueError("Format file riwayat harus berupa daftar.")
            return data
        except (json.JSONDecodeError, OSError, ValueError) as error:
            messagebox.showerror("Gagal membaca riwayat", str(error), parent=self)
            return None

    def save_history(self, history):
        try:
            self.history_file.write_text(
                json.dumps(history, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return True
        except OSError as error:
            messagebox.showerror("Gagal menyimpan", str(error), parent=self)
            return False

    def _card(self, width, height):
        card = tk.Frame(
            self, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1
        )
        card.place(relx=0.5, rely=0.54, anchor="center", width=width, height=height)
        return card


def main():
    EyeCareApp().mainloop()


if __name__ == "__main__":
    main()
