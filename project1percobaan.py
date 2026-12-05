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
import cv2
import numpy as np
from PIL import Image, ImageTk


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
# 3B. BASIS PENGETAHUAN & ANALISIS KAMERA (OpenCV)
# ==========================================
KAMERA_KONDISI_MATA = {
    "K01": {
        "nama": "1. Diabetes (Retinopati Diabetik)",
        "level": "Tinggi",
        "ciri": "Penglihatan kabur dan sulit fokus; lensa/pupil dapat tampak keruh keabuan.",
        "penyebab": "Gula darah tinggi yang merusak lensa dan pembuluh darah retina.",
        "solusi": [
            "Segera periksa kadar gula darah dan konsultasikan ke dokter mata.",
            "Hindari memaksakan mata menatap layar saat penglihatan sedang kabur.",
            "Kontrol pola makan serta jalani pemeriksaan retina secara berkala.",
        ],
    },
    "K02": {
        "nama": "2. Tekanan Darah Tinggi (Hipertensi)",
        "level": "Tinggi",
        "ciri": "Mata merah tajam dan pembuluh darah halus tampak pecah (Perdarahan Subkonjungtiva).",
        "penyebab": "Tekanan darah tinggi membebani pembuluh darah halus pada mata.",
        "solusi": [
            "Segera ukur tekanan darah dan periksakan kondisi mata ke dokter.",
            "Hentikan aktivitas berat maupun menatap layar terlalu lama.",
            "Kurangi asupan garam dan kelola stres untuk menstabilkan tekanan darah.",
        ],
    },
    "K03": {
        "nama": "3. Alergi Mata",
        "level": "Sedang",
        "ciri": "Mata terasa gatal, berair, dan kemerahan ringan hingga sedang.",
        "penyebab": "Paparan pemicu alergi (debu, serbuk, asap) yang memicu pelepasan histamin.",
        "solusi": [
            "Hindari mengucek mata agar iritasi tidak semakin parah.",
            "Kompres dingin area mata dan jauhi sumber alergen (debu/asap).",
            "Gunakan tetes mata khusus alergi atau air mata buatan sesuai anjuran dokter.",
        ],
    },
    "K04": {
        "nama": "4. Hipotiroid",
        "level": "Sedang",
        "ciri": "Area kelopak/sekitar mata tampak bengkak dan mata mudah terasa kering.",
        "penyebab": "Gangguan kelenjar tiroid memengaruhi jaringan sekitar mata (retensi cairan & produksi air mata berkurang).",
        "solusi": [
            "Konsultasikan ke dokter untuk pemeriksaan fungsi tiroid (TSH/FT4).",
            "Gunakan kompres sejuk untuk membantu mengurangi pembengkakan kelopak mata.",
            "Gunakan pelumas mata (artificial tears) bila mata terasa kering.",
        ],
    },
    "K05": {
        "nama": "5. Konjungtivitis",
        "level": "Tinggi",
        "ciri": "Mata sangat merah, keluar cairan/kotoran ('belekan'), iritasi, dan sensitif terhadap cahaya.",
        "penyebab": "Infeksi virus atau bakteri pada selaput konjungtiva mata.",
        "solusi": [
            "Segera periksa ke dokter/puskesmas untuk mendapatkan obat tetes atau salep yang tepat.",
            "Jangan menyentuh atau mengucek mata, dan rajin mencuci tangan.",
            "Pisahkan handuk atau bantal agar infeksi tidak menular.",
        ],
    },
    "K06": {
        "nama": "6. Penyakit Hati (Jaundice)",
        "level": "Tinggi",
        "ciri": "Bagian putih mata (sklera) dan kulit sekitar tampak menguning.",
        "penyebab": "Penumpukan bilirubin akibat fungsi hati terganggu.",
        "solusi": [
            "Segera lakukan pemeriksaan medis dan tes fungsi hati ke dokter.",
            "Perbanyak istirahat serta hindari konsumsi obat atau suplemen sembarangan.",
            "Catat apakah disertai keluhan mual, lemas, atau perubahan warna kulit.",
        ],
    },
    "K07": {
        "nama": "7. Defisiensi Vitamin A",
        "level": "Sedang",
        "ciri": "Kesulitan melihat di tempat gelap (rabun malam) dan permukaan mata tampak kering/kusam.",
        "penyebab": "Kekurangan Vitamin A yang mengganggu fungsi sel retina.",
        "solusi": [
            "Perbanyak konsumsi makanan kaya Vitamin A (wortel, bayam, ubi, hati, telur).",
            "Pastikan pencahayaan ruangan cukup terang saat membaca atau memakai layar.",
            "Konsultasikan ke dokter untuk evaluasi suplementasi Vitamin A.",
        ],
    },
    "K08": {
        "nama": "8. Stres (Miokimia & Mata Lelah)",
        "level": "Rendah",
        "ciri": "Mata berkedut, tampak sayu, dan cepat terasa lelah.",
        "penyebab": "Ketegangan saraf dan otot kelopak mata akibat kurang istirahat atau stres.",
        "solusi": [
            "Penuhi waktu tidur (7–8 jam) dan kurangi konsumsi kafein berlebih.",
            "Terapkan aturan 20-20-20 saat bekerja di depan layar.",
            "Lakukan relaksasi atau kompres hangat ringan pada kelopak mata.",
        ],
    },
    "K09": {
        "nama": "9. Dehidrasi",
        "level": "Rendah",
        "ciri": "Mata terasa kering, terbakar, tidak nyaman, dan tampak kemerahan ringan/kurang kilap.",
        "penyebab": "Kurangnya cairan tubuh sehingga menurunkan volume produksi air mata.",
        "solusi": [
            "Segera minum air putih yang cukup (minimal 8 gelas per hari).",
            "Biasakan berkedip secara sadar dan hindari paparan AC langsung ke wajah.",
            "Gunakan tetes air mata buatan bila rasa perih berlanjut.",
        ],
    },
    "K10": {
        "nama": "10. Kolesterol Tinggi (Arcus Senilis)",
        "level": "Sedang",
        "ciri": "Muncul bintik atau cincin keputihan/kebiruan di sekitar tepi kornea mata.",
        "penyebab": "Penumpukan lemak dalam darah yang membentuk cincin putih di tepi kornea.",
        "solusi": [
            "Lakukan cek profil lipid / kadar kolesterol darah di fasilitas kesehatan.",
            "Kurangi makanan tinggi lemak jenuh dan perbanyak aktivitas fisik rutin.",
            "Konsultasikan hasil pemeriksaan ke dokter mata atau penyakit dalam.",
        ],
    },
    "K_LELAH": {
        "nama": "Mata Lelah (Digital Eye Strain)",
        "level": "Rendah",
        "ciri": "Kemerahan ringan pada sklera, mata tampak sayu, atau pencahayaan sekitar layar kurang ideal.",
        "penyebab": "Paparan layar digital berkepanjangan tanpa jeda istirahat.",
        "solusi": [
            "Istirahatkan mata 10–15 menit dari layar dan terapkan aturan 20-20-20.",
            "Sesuaikan kecerahan layar agar setara dengan cahaya ruangan.",
            "Lanjutkan pemeriksaan di menu Skrining 15 Pertanyaan untuk evaluasi menyeluruh.",
        ],
    },
    "K_NORMAL": {
        "nama": "Kondisi Mata Tampak Normal",
        "level": "Aman",
        "ciri": "Tidak terdeteksi kemerahan berlebih, sklera menguning, maupun kekeruhan signifikan pada citra.",
        "penyebab": "Kondisi visual permukaan mata berada dalam rentang wajar saat pengambilan gambar.",
        "solusi": [
            "Pertahankan pola istirahat mata (20-20-20) dan pencahayaan ruangan yang baik.",
            "Jaga hidrasi tubuh dan lakukan pemeriksaan rutin bila muncul keluhan baru.",
        ],
    },
}

KAMERA_GEJALA_TAMBAHAN = [
    ("kabur", "Penglihatan kabur & sulit fokus (indikasi Diabetes / Mata Lelah)"),
    ("gatal_berair", "Mata gatal dan berair (indikasi Alergi)"),
    ("belekan", "Keluar cairan / 'belekan' & sensitif cahaya (indikasi Konjungtivitis)"),
    ("bengkak_kering", "Kelopak terasa bengkak & mudah kering (indikasi Hipotiroid)"),
    ("rabun_malam", "Sulit melihat di tempat gelap / redup (indikasi Defisiensi Vit. A)"),
    ("berkedut", "Mata sering berkedut & cepat lelah (indikasi Stres / Miokimia)"),
    ("kering_terbakar", "Mata terasa kering, panas, & terbakar (indikasi Dehidrasi)"),
]


def deteksi_wajah_dan_mata_cv2(frame_bgr, face_cascade=None, eye_cascade=None):
    """Mendeteksi area wajah & mata. Mendukung OpenCV 4 (Haar) dan OpenCV 5 (YCrCb + kontur iris)."""
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    h_img, w_img = gray.shape[:2]
    faces_out = []
    eyes_out = []

    # Jalur 1: Gunakan Haar Cascade jika tersedia (OpenCV 4.x)
    if face_cascade is not None and eye_cascade is not None:
        faces = face_cascade.detectMultiScale(gray, 1.2, 5, minSize=(80, 80))
        for (fx, fy, fw, fh) in faces[:1]:
            faces_out.append((int(fx), int(fy), int(fw), int(fh)))
            roi_gray = gray[fy:fy + int(fh * 0.65), fx:fx + fw]
            eyes = eye_cascade.detectMultiScale(roi_gray, 1.15, 4, minSize=(24, 24))
            for (ex, ey, ew, eh) in eyes[:2]:
                eyes_out.append((int(fx + ex), int(fy + ey), int(ew), int(eh)))
        if not eyes_out:
            eyes_direct = eye_cascade.detectMultiScale(gray, 1.15, 4, minSize=(30, 30))
            for (ex, ey, ew, eh) in eyes_direct[:2]:
                eyes_out.append((int(ex), int(ey), int(ew), int(eh)))
        return faces_out, eyes_out

    # Jalur 2: Deteksi wajah & mata berbasis segmentasi kulit (YCrCb) + kontur gelap iris (OpenCV 5.x)
    ycrcb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2YCrCb)
    skin_mask = cv2.inRange(ycrcb, np.array([0, 133, 77]), np.array([255, 173, 127]))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel)
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(skin_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best_face = None
    max_area = (w_img * h_img) * 0.04
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > max_area:
            x, y, w, h = cv2.boundingRect(cnt)
            if 0.6 <= (w / max(h, 1)) <= 1.5:
                max_area = area
                best_face = (x, y, w, h)

    if best_face is not None:
        fx, fy, fw, fh = best_face
        faces_out.append((fx, fy, fw, fh))
        # Zona pita mata berada pada ~22% s.d. 50% tinggi wajah
        band_y1 = fy + int(fh * 0.20)
        band_y2 = fy + int(fh * 0.52)
        band_x1 = fx + int(fw * 0.12)
        band_x2 = fx + int(fw * 0.88)

        # Cari iris kiri & kanan di dalam pita mata
        for side_x1, side_x2 in (
            (band_x1, fx + fw // 2),
            (fx + fw // 2, band_x2),
        ):
            sub = gray[band_y1:band_y2, side_x1:side_x2]
            if sub.size == 0:
                continue
            blur = cv2.GaussianBlur(sub, (5, 5), 0)
            thresh_val = max(int(np.percentile(blur, 22)), 20)
            _, dark_mask = cv2.threshold(blur, thresh_val, 255, cv2.THRESH_BINARY_INV)
            eye_cnts, _ = cv2.findContours(dark_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            best_eye = None
            best_score = 0
            for ec in eye_cnts:
                ea = cv2.contourArea(ec)
                if ea < 20:
                    continue
                ex, ey, ew, eh = cv2.boundingRect(ec)
                if ew < 6 or eh < 5:
                    continue
                # Perluas kotak di sekitar iris agar mencakup sklera (bagian putih mata)
                pad_x = max(int(ew * 0.9), 12)
                pad_y = max(int(eh * 0.7), 8)
                rx = max(side_x1 + ex - pad_x, band_x1)
                ry = max(band_y1 + ey - pad_y, band_y1)
                rw = min(ew + 2 * pad_x, side_x2 - rx)
                rh = min(eh + 2 * pad_y, band_y2 - ry)
                if ea > best_score and rw > 16 and rh > 12:
                    best_score = ea
                    best_eye = (rx, ry, rw, rh)
            if best_eye is not None:
                eyes_out.append(best_eye)

    return faces_out, eyes_out


def analisis_kondisi_mata_cv2(frame_bgr, eye_boxes, gejala_tambahan):
    """Menganalisis fitur warna, kecerahan, dan kekeruhan citra mata menggunakan OpenCV."""
    h_img, w_img = frame_bgr.shape[:2]
    rois = []
    sumber_roi = "Deteksi Mata Otomatis (OpenCV)"

    for (ex, ey, ew, eh) in eye_boxes[:2]:
        if ew > 12 and eh > 12:
            rois.append(frame_bgr[ey:ey + eh, ex:ex + ew])

    if not rois:
        sumber_roi = "Area Tengah Kamera (Close-up)"
        y1, y2 = int(h_img * 0.25), int(h_img * 0.75)
        x1, x2 = int(w_img * 0.25), int(w_img * 0.75)
        rois = [frame_bgr[y1:y2, x1:x2]]

    red_ratios = []
    yellow_ratios = []
    white_ring_ratios = []
    haze_ratios = []
    brightness_vals = []
    edge_densities = []

    for roi in rois:
        if roi.size == 0:
            continue
        roi_resized = cv2.resize(roi, (160, 110))
        hsv = cv2.cvtColor(roi_resized, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(roi_resized, cv2.COLOR_BGR2GRAY)

        b_ch, g_ch, r_ch = cv2.split(roi_resized)
        h_ch, s_ch, v_ch = cv2.split(hsv)

        total_px = float(roi_resized.shape[0] * roi_resized.shape[1])

        # 1. Kemerahan (Redness Index): merah dominan & saturasi cukup
        red_mask = (
            ((h_ch <= 12) | (h_ch >= 165))
            & (s_ch >= 55)
            & (v_ch >= 50)
            & (r_ch.astype(np.int16) - g_ch.astype(np.int16) > 18)
        )
        red_ratios.append(float(np.count_nonzero(red_mask)) / total_px * 100.0)

        # 2. Kekuningan (Jaundice Index): hue kuning 15..36 pada area terang
        yellow_mask = (h_ch >= 15) & (h_ch <= 36) & (s_ch >= 45) & (v_ch >= 90)
        yellow_ratios.append(float(np.count_nonzero(yellow_mask)) / total_px * 100.0)

        # 3. Cincin/Bintik Putih sekitar kornea (Arcus Senilis) vs Kekeruhan Tengah
        ring_zone = np.zeros_like(gray, dtype=bool)
        cy, cx = 55, 80
        yy, xx = np.ogrid[:110, :160]
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        ring_zone = (dist >= 18) & (dist <= 36)
        center_zone = dist < 18

        white_ring_mask = ring_zone & (s_ch < 38) & (v_ch > 185)
        white_ring_ratios.append(
            float(np.count_nonzero(white_ring_mask)) / max(float(np.count_nonzero(ring_zone)), 1.0) * 100.0
        )

        # Kekeruhan pada area tengah pupil/lensa (tidak gelap pekat & saturasi rendah)
        haze_mask = center_zone & (s_ch < 45) & (v_ch >= 115) & (v_ch <= 215)
        haze_ratios.append(
            float(np.count_nonzero(haze_mask)) / max(float(np.count_nonzero(center_zone)), 1.0) * 100.0
        )

        # 4. Kecerahan rata-rata & ketajaman tepi (tekstur sembab/sayu)
        brightness_vals.append(float(np.mean(v_ch)))
        lap = cv2.Laplacian(gray, cv2.CV_64F)
        edge_densities.append(float(np.var(lap)))

    metrik = {
        "sumber_roi": sumber_roi,
        "kemerahan": round(float(np.mean(red_ratios)), 1),
        "kekuningan": round(float(np.mean(yellow_ratios)), 1),
        "cincin_putih": round(float(np.mean(white_ring_ratios)), 1),
        "kekeruhan_lensa": round(float(np.mean(haze_ratios)), 1),
        "kecerahan": round(float(np.mean(brightness_vals)), 1),
        "ketajaman": round(float(np.mean(edge_densities)), 1),
    }

    # Sistem skoring gabungan: fitur visual OpenCV + checklist gejala tambahan
    skor = {k: 0 for k in KAMERA_KONDISI_MATA if k not in ("K_NORMAL",)}
    alasan = {k: [] for k in skor}

    if metrik["kemerahan"] >= 22.0:
        skor["K02"] += 45
        skor["K05"] += 35
        alasan["K02"].append(f"Kemerahan tinggi terdeteksi ({metrik['kemerahan']}%)")
        alasan["K05"].append(f"Kemerahan selaput mata tinggi ({metrik['kemerahan']}%)")
    elif metrik["kemerahan"] >= 11.0:
        skor["K03"] += 30
        skor["K09"] += 25
        skor["K_LELAH"] += 30
        alasan["K03"].append(f"Kemerahan ringan-sedang ({metrik['kemerahan']}%)")
        alasan["K09"].append(f"Kemerahan ringan indikasi iritasi/kering ({metrik['kemerahan']}%)")
        alasan["K_LELAH"].append(f"Kemerahan ringan pada mata ({metrik['kemerahan']}%)")

    if metrik["kekuningan"] >= 16.0:
        skor["K06"] += 55
        alasan["K06"].append(f"Dominasi rona kuning pada sklera/sekitar mata ({metrik['kekuningan']}%)")

    if metrik["cincin_putih"] >= 28.0:
        skor["K10"] += 45
        alasan["K10"].append(f"Area putih terang di tepi kornea ({metrik['cincin_putih']}%)")

    if metrik["kekeruhan_lensa"] >= 38.0:
        skor["K01"] += 35
        alasan["K01"].append(f"Kekeruhan/kontras rendah di area tengah pupil ({metrik['kekeruhan_lensa']}%)")

    if metrik["kecerahan"] < 75.0:
        skor["K07"] += 25
        skor["K_LELAH"] += 20
        alasan["K07"].append(f"Pencahayaan sekitar gelap/redup (V={metrik['kecerahan']})")
        alasan["K_LELAH"].append("Pencahayaan redup memicu mata cepat lelah")

    if metrik["ketajaman"] < 90.0:
        skor["K04"] += 20
        skor["K_LELAH"] += 20
        alasan["K04"].append(f"Kontras tekstur sekitar mata rendah/sembab (var={metrik['ketajaman']})")
        alasan["K_LELAH"].append("Tekstur kelopak tampak sayu/lelah")

    # Pemetaan gejala tambahan dari pengguna agar seluruh 10 kondisi di foto terwakili akurat
    peta_gejala = {
        "kabur": ("K01", 50, "Keluhan penglihatan kabur & sulit fokus"),
        "gatal_berair": ("K03", 50, "Keluhan mata gatal dan berair"),
        "belekan": ("K05", 55, "Keluhan keluar cairan/'belekan' & sensitif cahaya"),
        "bengkak_kering": ("K04", 55, "Keluhan kelopak bengkak & mudah kering"),
        "rabun_malam": ("K07", 55, "Keluhan sulit melihat di tempat gelap"),
        "berkedut": ("K08", 60, "Keluhan mata berkedut (miokimia) & cepat lelah"),
        "kering_terbakar": ("K09", 55, "Keluhan mata kering, panas, & terbakar"),
    }
    for g_key in gejala_tambahan:
        if g_key in peta_gejala:
            kode_k, bobot, teks = peta_gejala[g_key]
            skor[kode_k] += bobot
            alasan[kode_k].append(teks)

    if "kabur" in gejala_tambahan:
        skor["K_LELAH"] += 25
        alasan["K_LELAH"].append("Penglihatan kabur sementara juga umum pada mata lelah")

    kandidat = [(k, s) for k, s in skor.items() if s >= 30]
    kandidat.sort(key=lambda item: item[1], reverse=True)

    if not kandidat:
        return "K_NORMAL", [("K_NORMAL", 100, ["Metrik visual kamera dalam batas wajar & tanpa keluhan dominan"])], metrik

    utama = kandidat[0][0]
    ringkasan_kandidat = [(k, min(s, 99), alasan[k]) for k, s in kandidat[:3]]
    return utama, ringkasan_kandidat, metrik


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
        self.active_record_id = None
        self.preselected_gejala = []

        # State Kamera OpenCV
        self.cap = None
        self.camera_running = False
        self.camera_after_id = None
        self.last_frame_bgr = None
        self.last_eye_boxes = []
        self.camera_photo = None
        self.snapshot_photo = None

        self.face_cascade = None
        self.eye_cascade = None
        if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
            cascade_dir = getattr(cv2.data, "haarcascades", "")
            fc_path = cascade_dir + "haarcascade_frontalface_default.xml"
            ec_path = cascade_dir + "haarcascade_eye.xml"
            if Path(fc_path).exists() and Path(ec_path).exists():
                fc = cv2.CascadeClassifier(fc_path)
                ec = cv2.CascadeClassifier(ec_path)
                if not fc.empty() and not ec.empty():
                    self.face_cascade = fc
                    self.eye_cascade = ec

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.home_screen()

    def _on_close(self):
        self.stop_camera()
        self.destroy()

    def clear_screen(self):
        self.stop_camera()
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
            ("skrining", "1. Skrining 15 Pertanyaan", self.name_screen),
            ("diagnosa", "2. Diagnosa (Kamera / Cepat)", self.diagnosa_hub_screen),
            ("riwayat", "3. Riwayat Pasien", self.history_screen),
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
            btn_row, "Mulai Pemeriksaan Pasien →", self.name_screen, variant="primary", padx=22, pady=11
        ).pack(side="left")

        steps = tk.Frame(intro, bg=PALETTE["bg"])
        steps.pack(fill="x", anchor="w", pady=(26, 0))
        for number, title, detail in (
            ("01", "Skrining 15 Pertanyaan & Nama Pasien", "Isi nama pasien, cek tanda bahaya, lalu jawab 15 pertanyaan"),
            ("02", "Diagnosa Kamera / Diagnosa Cepat", "Deteksi ciri mata via kamera (cv2) atau pilih 10 gejala langsung"),
            ("03", "Riwayat Pasien & Rekomendasi", "Lihat penyakit yang diderita pasien beserta rekomendasi penanganannya"),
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
            text="Alur pemeriksaan berurutan: Skrining Pasien → Diagnosa Kamera / Cepat → Riwayat & Rekomendasi Penanganan.",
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

    def _extract_record_details(self, record):
        """Mengambil nama penyakit, level risiko, deskripsi, gejala, dan rekomendasi penanganan."""
        penyakit = record.get("penyakit")
        risk_level = record.get("risk_level")
        deskripsi = record.get("deskripsi")
        rekomendasi = list(record.get("rekomendasi") or [])

        cat_key = record.get("categoryKey", "")
        diag_code = record.get("diagnosa", "")

        if not penyakit:
            if cat_key in KAMERA_KONDISI_MATA:
                info = KAMERA_KONDISI_MATA[cat_key]
                penyakit = info["nama"]
                risk_level = risk_level or info["level"]
                deskripsi = deskripsi or info["ciri"]
            elif cat_key in DETAIL_DIAGNOSA:
                info = DETAIL_DIAGNOSA[cat_key]
                penyakit = info["nama"]
                risk_level = risk_level or info["level"]
                deskripsi = deskripsi or info["deskripsi"]
            elif diag_code in DETAIL_DIAGNOSA:
                info = DETAIL_DIAGNOSA[diag_code]
                penyakit = f"{info['nama']} ({record.get('category', '-')})"
                risk_level = risk_level or info["level"]
                deskripsi = deskripsi or info["deskripsi"]
            else:
                penyakit = record.get("category", "-")

        if not risk_level:
            if cat_key == "tinggi":
                risk_level = "Tinggi"
            elif cat_key == "sedang":
                risk_level = "Sedang"
            elif cat_key == "rendah":
                risk_level = "Rendah"
            else:
                risk_level = "Aman"

        if not deskripsi:
            if cat_key in CATEGORY_INFO:
                deskripsi = CATEGORY_INFO[cat_key][0]
            else:
                deskripsi = "Hasil evaluasi kondisi mata pasien."

        if not rekomendasi:
            if cat_key in KAMERA_KONDISI_MATA:
                rekomendasi.extend(KAMERA_KONDISI_MATA[cat_key]["solusi"])
            if diag_code in DETAIL_DIAGNOSA:
                for s in DETAIL_DIAGNOSA[diag_code]["solusi"]:
                    clean = s.replace("**", "").replace("*", "")
                    if clean not in rekomendasi:
                        rekomendasi.append(clean)
            elif cat_key in DETAIL_DIAGNOSA:
                for s in DETAIL_DIAGNOSA[cat_key]["solusi"]:
                    clean = s.replace("**", "").replace("*", "")
                    if clean not in rekomendasi:
                        rekomendasi.append(clean)
            if cat_key in CATEGORY_INFO:
                for s in CATEGORY_INFO[cat_key][1]:
                    if s not in rekomendasi:
                        rekomendasi.append(s)

        return penyakit, risk_level, deskripsi, rekomendasi

    def _save_or_update_patient_record(
        self, mode_label, penyakit, risk_level, deskripsi, rekomendasi, category_key, gejala=None, metrik=None
    ):
        """Menyimpan record baru atau memperbarui record pasien aktif dari Tahap 1."""
        history = self.load_history()
        if history is None:
            return None

        target = None
        if self.active_record_id:
            for rec in history:
                if rec.get("id") == self.active_record_id:
                    target = rec
                    break

        if target is not None:
            if target.get("score") is not None:
                target["mode"] = f"Skrining + {mode_label}"
                prev_rek = list(target.get("rekomendasi") or [])
                gabungan = []
                for s in rekomendasi + prev_rek:
                    if s not in gabungan:
                        gabungan.append(s)
                target["rekomendasi"] = gabungan
                target["category"] = f"{penyakit} (Skor {target['score']}/{SKOR_MAKSIMAL_TOTAL})"
            else:
                target["mode"] = mode_label
                target["rekomendasi"] = list(rekomendasi)
                target["category"] = penyakit

            target["penyakit"] = penyakit
            target["risk_level"] = risk_level
            target["deskripsi"] = deskripsi
            target["categoryKey"] = category_key
            target["date"] = datetime.now().isoformat(timespec="minutes")
            if gejala is not None:
                target["gejala"] = gejala
            if metrik is not None:
                target["metrik"] = metrik
            saved_record = target
        else:
            saved_record = {
                "id": str(uuid.uuid4()),
                "name": self.user_name or "Pasien (Tanpa Skrining)",
                "date": datetime.now().isoformat(timespec="minutes"),
                "mode": mode_label,
                "score": None,
                "category": penyakit,
                "categoryKey": category_key,
                "penyakit": penyakit,
                "risk_level": risk_level,
                "deskripsi": deskripsi,
                "rekomendasi": list(rekomendasi),
                "gejala": gejala or [],
                "metrik": metrik,
            }
            history.insert(0, saved_record)
            self.active_record_id = saved_record["id"]

        if self.save_history(history):
            return saved_record
        return None

    # ------------------------------------------
    # LAYAR 2: DIAGNOSA TERPADU (KAMERA + CEPAT)
    # ------------------------------------------
    def diagnosa_cepat_screen(self, preselected_codes=None):
        self.diagnosa_hub_screen(initial_tab="cepat", preselected_codes=preselected_codes)

    def kamera_screen(self):
        self.diagnosa_hub_screen(initial_tab="kamera")

    def diagnosa_hub_screen(self, initial_tab="kamera", preselected_codes=None):
        self.clear_screen()
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("diagnosa")

        active_codes = set(preselected_codes if preselected_codes is not None else self.preselected_gejala)

        # Sub-header terpadu dengan pengalih mode Kamera / Diagnosa Cepat
        subheader = tk.Frame(self, bg=PALETTE["primary"], padx=24, pady=12)
        subheader.pack(fill="x")

        sub_left = tk.Frame(subheader, bg=PALETTE["primary"])
        sub_left.pack(side="left", fill="x", expand=True)
        pasien_label = self.user_name if self.user_name else "Pasien Umum"
        tk.Label(
            sub_left,
            text=f"Tahap 2: Diagnosa Mata — Pasien: {pasien_label}",
            font=("Segoe UI", 14, "bold"),
            bg=PALETTE["primary"],
            fg="#FFFFFF",
        ).pack(anchor="w")
        tk.Label(
            sub_left,
            text="Gunakan Diagnosa Kamera (cv2) untuk cek ciri mata, atau pindah ke Diagnosa Cepat (10 Gejala) bila tidak memakai kamera.",
            font=("Segoe UI", 9),
            bg=PALETTE["primary"],
            fg=PALETTE["primary_soft"],
        ).pack(anchor="w")

        switcher = tk.Frame(subheader, bg=PALETTE["primary"])
        switcher.pack(side="right", anchor="center")

        btn_tab_cam = tk.Button(
            switcher, text="Diagnosa Kamera (cv2)", cursor="hand2",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0, padx=12, pady=6
        )
        btn_tab_cam.pack(side="left", padx=(0, 6))

        btn_tab_fast = tk.Button(
            switcher, text="Diagnosa Cepat (10 Gejala)", cursor="hand2",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0, padx=12, pady=6
        )
        btn_tab_fast.pack(side="left")

        mode_container = tk.Frame(self, bg=PALETTE["bg"])
        mode_container.pack(fill="both", expand=True)

        def update_switcher_style(active_mode):
            if active_mode == "kamera":
                btn_tab_cam.configure(bg="#FFFFFF", fg=PALETTE["primary"])
                btn_tab_fast.configure(bg=PALETTE["primary_dark"], fg="#FFFFFF")
            else:
                btn_tab_fast.configure(bg="#FFFFFF", fg=PALETTE["primary"])
                btn_tab_cam.configure(bg=PALETTE["primary_dark"], fg="#FFFFFF")

        def show_kamera_mode():
            self.stop_camera()
            self.unbind_all("<MouseWheel>")
            for w in mode_container.winfo_children():
                w.destroy()
            update_switcher_style("kamera")
            self._build_kamera_content(mode_container)

        def show_cepat_mode():
            self.stop_camera()
            self.unbind_all("<MouseWheel>")
            for w in mode_container.winfo_children():
                w.destroy()
            update_switcher_style("cepat")
            self._build_cepat_content(mode_container, active_codes)

        btn_tab_cam.configure(command=show_kamera_mode)
        btn_tab_fast.configure(command=show_cepat_mode)

        if initial_tab == "cepat":
            show_cepat_mode()
        else:
            show_kamera_mode()

    def _build_cepat_content(self, parent_frame, preselected):
        # Bar info counter
        info_bar = tk.Frame(parent_frame, bg=PALETTE["surface"],
                            highlightbackground=PALETTE["border"], highlightthickness=1, padx=24, pady=8)
        info_bar.pack(fill="x")
        tk.Label(
            info_bar,
            text="Alternatif tanpa kamera: pilih gejala yang dirasakan untuk dianalisis 10 aturan Forward Chaining.",
            font=("Segoe UI", 9), bg=PALETTE["surface"], fg=PALETTE["text_muted"]
        ).pack(side="left")

        counter_pill = tk.Label(
            info_bar, text="0 / 10 Gejala Dipilih", font=("Segoe UI", 9, "bold"),
            bg=PALETTE["primary_soft"], fg=PALETTE["primary"], padx=10, pady=3
        )
        counter_pill.pack(side="right")

        # Scrollable Content
        body_wrapper = tk.Frame(parent_frame, bg=PALETTE["bg"])
        body_wrapper.pack(fill="both", expand=True)

        canvas = tk.Canvas(body_wrapper, bg=PALETTE["bg"], highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(body_wrapper, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=PALETTE["bg"], padx=24, pady=14)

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
            section.pack(fill="x", pady=(0, 12))
            tk.Label(section, text=title, font=("Segoe UI", 11, "bold"),
                     bg=PALETTE["bg"], fg=PALETTE["text"]).pack(anchor="w")
            tk.Label(section, text=subtitle, font=("Segoe UI", 9),
                     bg=PALETTE["bg"], fg=PALETTE["text_subtle"]).pack(anchor="w", pady=(1, 6))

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
                          padx=(0 if c == 0 else 6, 6 if c == 0 else 0), pady=4)
                symptom_cards.append(card)

        build_section(
            "A. Gejala Fisik pada Mata & Kepala",
            "Klik kartu gejala yang sesuai dengan kondisi yang dirasakan pasien saat ini.",
            ["G01", "G02", "G03", "G04", "G05", "G06", "G07", "G08"],
        )
        build_section(
            "B. Kebiasaan & Lingkungan Penggunaan Layar",
            "Pilih faktor pemicu kebiasaan atau pencahayaan ruangan.",
            ["G09", "G10"],
        )

        update_counter()

        # Footer Bar
        footer = tk.Frame(
            parent_frame, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1, padx=24, pady=10
        )
        footer.pack(fill="x", side="bottom")

        def proses_diagnosa():
            terpilih = [kode for kode, var in pilihan_gejala.items() if var.get()]
            diagnosa = tampilkan_hasil_diagnosa(self, terpilih, judul_sumber="Diagnosa Cepat")
            if diagnosa:
                kode_utama = diagnosa[0]
                info_diag = DETAIL_DIAGNOSA[kode_utama]
                rekom = [s.replace("**", "").replace("*", "") for s in info_diag["solusi"]]
                self._save_or_update_patient_record(
                    mode_label="Diagnosa Cepat",
                    penyakit=info_diag["nama"],
                    risk_level=info_diag["level"],
                    deskripsi=info_diag["deskripsi"],
                    rekomendasi=rekom,
                    category_key=kode_utama,
                    gejala=terpilih,
                )

        def bersihkan_pilihan():
            for var in pilihan_gejala.values():
                var.set(False)
            for card in symptom_cards:
                card.refresh_style()
            update_counter()

        create_action_button(footer, "Proses & Simpan Diagnosa", proses_diagnosa, variant="primary").pack(side="left")
        create_action_button(footer, "Bersihkan Pilihan", bersihkan_pilihan, variant="secondary").pack(side="left", padx=(10, 0))
        create_action_button(footer, "Lanjut ke 3. Riwayat Pasien →", self.history_screen, variant="ghost").pack(side="right")

    # ------------------------------------------
    # KONTEN KAMERA OPENCV (DI DALAM TAHAP 2)
    # ------------------------------------------
    def stop_camera(self):
        self.camera_running = False
        if self.camera_after_id is not None:
            try:
                self.after_cancel(self.camera_after_id)
            except tk.TclError:
                pass
            self.camera_after_id = None
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

    def _build_kamera_content(self, parent_frame):
        # Bar status kamera
        status_bar = tk.Frame(parent_frame, bg=PALETTE["surface"],
                              highlightbackground=PALETTE["border"], highlightthickness=1, padx=24, pady=8)
        status_bar.pack(fill="x")
        tk.Label(
            status_bar,
            text="Deteksi ciri mata (kemerahan, kekuningan, cincin putih, kekeruhan, & kelelahan) berdasarkan 10 kondisi referensi.",
            font=("Segoe UI", 9), bg=PALETTE["surface"], fg=PALETTE["text_muted"]
        ).pack(side="left")

        status_pill = tk.Label(
            status_bar,
            text="Kamera Nonaktif",
            font=("Segoe UI", 9, "bold"),
            bg=PALETTE["primary_soft"],
            fg=PALETTE["primary"],
            padx=10,
            pady=3,
        )
        status_pill.pack(side="right")

        # Konten utama 2 kolom
        content = tk.Frame(parent_frame, bg=PALETTE["bg"], padx=20, pady=12)
        content.pack(fill="both", expand=True)
        content.grid_columnconfigure(0, weight=5, uniform="cam")
        content.grid_columnconfigure(1, weight=5, uniform="cam")
        content.grid_rowconfigure(0, weight=1)

        # Kolom Kiri: Preview Kamera + Kontrol + Gejala Pendukung
        left_panel = tk.Frame(
            content, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1, padx=14, pady=10
        )
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        preview_box = tk.Frame(left_panel, bg="#0F172A", height=220)
        preview_box.pack(fill="x")
        preview_box.pack_propagate(False)

        preview_lbl = tk.Label(
            preview_box,
            text="Klik 'Buka Kamera' untuk memulai pratinjau webcam.\nPastikan pencahayaan cukup dan mata terlihat jelas.",
            font=("Segoe UI", 10),
            bg="#0F172A",
            fg="#CBD5E1",
            justify="center",
        )
        preview_lbl.pack(fill="both", expand=True)

        cam_btns = tk.Frame(left_panel, bg=PALETTE["surface"])
        cam_btns.pack(fill="x", pady=(8, 6))

        tk.Label(
            left_panel,
            text="Ciri / Keluhan Pendukung (Opsional, klik jika dirasakan):",
            font=("Segoe UI", 9, "bold"),
            bg=PALETTE["surface"],
            fg=PALETTE["text"],
        ).pack(anchor="w", pady=(2, 4))

        gejala_vars = {}
        chk_frame = tk.Frame(left_panel, bg=PALETTE["surface_alt"], padx=8, pady=5,
                             highlightbackground=PALETTE["border"], highlightthickness=1)
        chk_frame.pack(fill="both", expand=True)
        for key, text_label in KAMERA_GEJALA_TAMBAHAN:
            var = tk.BooleanVar(value=False)
            gejala_vars[key] = var
            tk.Checkbutton(
                chk_frame, text=text_label, variable=var,
                font=("Segoe UI", 8), bg=PALETTE["surface_alt"],
                activebackground=PALETTE["surface_alt"], fg=PALETTE["text_muted"],
                anchor="w", cursor="hand2"
            ).pack(fill="x", pady=1)

        # Kolom Kanan: Hasil Analisis & Referensi 10 Kondisi
        right_panel = tk.Frame(
            content, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1, padx=14, pady=10
        )
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        style = ttk.Style(self)
        style.configure("Cam.TNotebook", background=PALETTE["surface"], borderwidth=0)
        style.configure("Cam.TNotebook.Tab", font=("Segoe UI", 9, "bold"), padding=(10, 5))

        notebook = ttk.Notebook(right_panel, style="Cam.TNotebook")
        notebook.pack(fill="both", expand=True)

        tab_hasil = tk.Frame(notebook, bg=PALETTE["surface"], padx=8, pady=8)
        tab_ref = tk.Frame(notebook, bg=PALETTE["surface"], padx=6, pady=6)
        notebook.add(tab_hasil, text="  Hasil Analisis Kamera  ")
        notebook.add(tab_ref, text="  Referensi 10 Kondisi  ")

        ref_canvas = tk.Canvas(tab_ref, bg=PALETTE["surface"], highlightthickness=0)
        ref_scroll = ttk.Scrollbar(tab_ref, orient="vertical", command=ref_canvas.yview)
        ref_inner = tk.Frame(ref_canvas, bg=PALETTE["surface"])
        ref_win = ref_canvas.create_window((0, 0), window=ref_inner, anchor="nw")
        ref_canvas.configure(yscrollcommand=ref_scroll.set)
        ref_scroll.pack(side="right", fill="y")
        ref_canvas.pack(side="left", fill="both", expand=True)
        ref_inner.bind("<Configure>", lambda _e: ref_canvas.configure(scrollregion=ref_canvas.bbox("all")))
        ref_canvas.bind("<Configure>", lambda e: ref_canvas.itemconfigure(ref_win, width=e.width))

        for kode in [f"K{i:02d}" for i in range(1, 11)]:
            info = KAMERA_KONDISI_MATA[kode]
            r_style = RISK_STYLES[info["level"]]
            item = tk.Frame(
                ref_inner, bg=PALETTE["surface_alt"],
                highlightbackground=PALETTE["border"], highlightthickness=1, padx=10, pady=7
            )
            item.pack(fill="x", pady=4)
            head = tk.Frame(item, bg=PALETTE["surface_alt"])
            head.pack(fill="x")
            tk.Label(
                head, text=info["nama"], font=("Segoe UI", 9, "bold"),
                bg=PALETTE["surface_alt"], fg=PALETTE["text"]
            ).pack(side="left")
            tk.Label(
                head, text=info["level"], font=("Segoe UI", 8, "bold"),
                bg=r_style["badge"], fg="#FFFFFF", padx=6, pady=1
            ).pack(side="right")
            tk.Label(
                item, text=f"Ciri: {info['ciri']}", font=("Segoe UI", 8),
                bg=PALETTE["surface_alt"], fg=PALETTE["text_muted"], wraplength=350, justify="left"
            ).pack(anchor="w", pady=(2, 0))
            tk.Label(
                item, text=f"Penyebab: {info['penyebab']}", font=("Segoe UI", 8),
                bg=PALETTE["surface_alt"], fg=PALETTE["text_subtle"], wraplength=350, justify="left"
            ).pack(anchor="w")

        result_holder = tk.Frame(tab_hasil, bg=PALETTE["surface"])
        result_holder.pack(fill="both", expand=True)

        def show_initial_result():
            for w in result_holder.winfo_children():
                w.destroy()
            tk.Label(
                result_holder,
                text="Belum Ada Hasil Analisis",
                font=("Segoe UI", 12, "bold"),
                bg=PALETTE["surface"],
                fg=PALETTE["text"],
            ).pack(pady=(44, 6))
            tk.Label(
                result_holder,
                text=(
                    "1. Klik 'Buka Kamera' dan posisikan mata di depan kamera.\n"
                    "2. Centang keluhan pendukung bila ada.\n"
                    "3. Klik 'Ambil & Analisis' untuk melihat indikasi kondisi mata.\n\n"
                    "Atau klik tab 'Diagnosa Cepat (10 Gejala)' di kanan atas\n"
                    "jika tidak ingin menggunakan kamera."
                ),
                font=("Segoe UI", 9),
                bg=PALETTE["surface"],
                fg=PALETTE["text_muted"],
                justify="left",
            ).pack(padx=16)

        show_initial_result()

        def update_frame():
            if not self.camera_running or self.cap is None:
                return
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.flip(frame, 1)
                self.last_frame_bgr = frame.copy()
                display = frame.copy()

                faces, detected_eyes = deteksi_wajah_dan_mata_cv2(
                    frame, self.face_cascade, self.eye_cascade
                )
                for (fx, fy, fw, fh) in faces:
                    cv2.rectangle(display, (fx, fy), (fx + fw, fy + fh), (15, 118, 110), 2)
                for (ex, ey, ew, eh) in detected_eyes:
                    cv2.rectangle(display, (ex, ey), (ex + ew, ey + eh), (13, 148, 136), 2)

                self.last_eye_boxes = detected_eyes
                if detected_eyes:
                    status_pill.configure(
                        text=f"Mata Terdeteksi ({len(detected_eyes)})",
                        bg="#DCFCE7", fg="#047857"
                    )
                else:
                    h_d, w_d = display.shape[:2]
                    cv2.rectangle(
                        display,
                        (int(w_d * 0.25), int(h_d * 0.25)),
                        (int(w_d * 0.75), int(h_d * 0.75)),
                        (148, 163, 184),
                        1,
                    )
                    status_pill.configure(
                        text="Kamera Aktif (Arahkan Mata)",
                        bg=PALETTE["primary_soft"], fg=PALETTE["primary"]
                    )

                rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(rgb)
                img.thumbnail((420, 216))
                self.camera_photo = ImageTk.PhotoImage(img)
                preview_lbl.configure(image=self.camera_photo, text="")

            if self.camera_running:
                self.camera_after_id = self.after(35, update_frame)

        def start_camera():
            if self.camera_running:
                return
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not self.cap or not self.cap.isOpened():
                if self.cap:
                    self.cap.release()
                self.cap = cv2.VideoCapture(0)
            if not self.cap or not self.cap.isOpened():
                self.cap = None
                messagebox.showerror(
                    "Kamera Tidak Tersedia",
                    "Webcam tidak dapat diakses. Anda dapat menggunakan tab 'Diagnosa Cepat (10 Gejala)' di kanan atas sebagai alternatif.",
                    parent=self,
                )
                return
            self.camera_running = True
            status_pill.configure(text="Kamera Aktif", bg=PALETTE["primary_soft"], fg=PALETTE["primary"])
            update_frame()

        def stop_cam_btn():
            self.stop_camera()
            status_pill.configure(text="Kamera Dihentikan", bg=PALETTE["btn_secondary"], fg=PALETTE["text_muted"])

        def save_cam_result(utama_kode, metrik, go_history=False):
            info = KAMERA_KONDISI_MATA[utama_kode]
            saved = self._save_or_update_patient_record(
                mode_label="Diagnosa Kamera",
                penyakit=info["nama"],
                risk_level=info["level"],
                deskripsi=info["ciri"],
                rekomendasi=info["solusi"],
                category_key=utama_kode,
                metrik=metrik,
            )
            if saved is not None:
                if go_history:
                    self.history_screen()
                else:
                    messagebox.showinfo(
                        "Tersimpan",
                        "Hasil diagnosa kamera dan rekomendasi penanganan telah disimpan ke Riwayat Pasien.",
                        parent=self,
                    )

        def capture_and_analyze():
            if self.last_frame_bgr is None:
                messagebox.showwarning(
                    "Belum Ada Gambar",
                    "Silakan klik 'Buka Kamera' terlebih dahulu sebelum mengambil gambar.",
                    parent=self,
                )
                return

            selected_gejala = [k for k, v in gejala_vars.items() if v.get()]
            utama, kandidat, metrik = analisis_kondisi_mata_cv2(
                self.last_frame_bgr, self.last_eye_boxes, selected_gejala
            )
            notebook.select(0)

            for w in result_holder.winfo_children():
                w.destroy()

            info_utama = KAMERA_KONDISI_MATA[utama]
            r_style = RISK_STYLES[info_utama["level"]]

            card = tk.Frame(
                result_holder, bg=r_style["bg"],
                highlightbackground=r_style["border"], highlightthickness=1, padx=12, pady=9
            )
            card.pack(fill="x", pady=(0, 7))

            top_row = tk.Frame(card, bg=r_style["bg"])
            top_row.pack(fill="x")
            tk.Label(
                top_row, text=f"INDIKASI: {info_utama['level'].upper()}",
                font=("Segoe UI", 8, "bold"), bg=r_style["badge"], fg="#FFFFFF", padx=8, pady=2
            ).pack(side="left")
            tk.Label(
                top_row, text=metrik["sumber_roi"], font=("Segoe UI", 8),
                bg=r_style["bg"], fg=r_style["fg"]
            ).pack(side="right")

            tk.Label(
                card, text=info_utama["nama"], font=("Segoe UI", 11, "bold"),
                bg=r_style["bg"], fg=PALETTE["text"], wraplength=370, justify="left"
            ).pack(anchor="w", pady=(5, 2))
            tk.Label(
                card, text=f"Ciri: {info_utama['ciri']}", font=("Segoe UI", 8),
                bg=r_style["bg"], fg=PALETTE["text_muted"], wraplength=370, justify="left"
            ).pack(anchor="w")

            met_box = tk.Frame(
                result_holder, bg=PALETTE["surface_alt"],
                highlightbackground=PALETTE["border"], highlightthickness=1, padx=10, pady=7
            )
            met_box.pack(fill="x", pady=(0, 7))
            tk.Label(
                met_box, text="Metrik Citra OpenCV (HSV / BGR / Laplacian)",
                font=("Segoe UI", 8, "bold"), bg=PALETTE["surface_alt"], fg=PALETTE["primary"]
            ).pack(anchor="w")
            tk.Label(
                met_box,
                text=(
                    f"Kemerahan: {metrik['kemerahan']}%   |   Kekuningan: {metrik['kekuningan']}%\n"
                    f"Cincin Putih: {metrik['cincin_putih']}%   |   Kekeruhan Tengah: {metrik['kekeruhan_lensa']}%\n"
                    f"Kecerahan (V): {metrik['kecerahan']}   |   Ketajaman Tepi: {metrik['ketajaman']}"
                ),
                font=("Consolas", 8),
                bg=PALETTE["surface_alt"],
                fg=PALETTE["text_muted"],
                justify="left",
            ).pack(anchor="w", pady=(2, 0))

            alasan_box = tk.Frame(result_holder, bg=PALETTE["surface"])
            alasan_box.pack(fill="both", expand=True)
            tk.Label(
                alasan_box, text="Kemungkinan Kondisi & Rekomendasi Penanganan:",
                font=("Segoe UI", 9, "bold"), bg=PALETTE["surface"], fg=PALETTE["text"]
            ).pack(anchor="w")

            for k_code, k_score, k_reasons in kandidat:
                k_name = KAMERA_KONDISI_MATA[k_code]["nama"]
                reason_str = "; ".join(k_reasons)
                tk.Label(
                    alasan_box,
                    text=f"• {k_name} (Skor indikasi: {k_score}) — {reason_str}",
                    font=("Segoe UI", 8),
                    bg=PALETTE["surface"],
                    fg=PALETTE["text_muted"],
                    wraplength=380,
                    justify="left",
                ).pack(anchor="w", pady=1)

            for s_idx, saran in enumerate(info_utama["solusi"][:2], start=1):
                tk.Label(
                    alasan_box,
                    text=f"  Saran {s_idx}: {saran}",
                    font=("Segoe UI", 8),
                    bg=PALETTE["surface"],
                    fg=PALETTE["primary_dark"],
                    wraplength=380,
                    justify="left",
                ).pack(anchor="w", pady=1)

            act_res = tk.Frame(result_holder, bg=PALETTE["surface"])
            act_res.pack(fill="x", pady=(6, 0))
            create_action_button(
                act_res, "Simpan & Lihat Riwayat →", lambda: save_cam_result(utama, metrik, go_history=True),
                variant="primary", padx=12, pady=6
            ).pack(side="left")
            create_action_button(
                act_res, "Simpan Saja", lambda: save_cam_result(utama, metrik, go_history=False),
                variant="secondary", padx=10, pady=6
            ).pack(side="left", padx=(6, 0))
            create_action_button(
                act_res, "Reset", show_initial_result,
                variant="ghost", padx=10, pady=6
            ).pack(side="left", padx=(6, 0))

        create_action_button(cam_btns, "Buka Kamera", start_camera, variant="primary", padx=12, pady=7).pack(side="left")
        create_action_button(cam_btns, "Ambil & Analisis", capture_and_analyze, variant="ghost", padx=12, pady=7).pack(side="left", padx=6)
        create_action_button(cam_btns, "Stop", stop_cam_btn, variant="secondary", padx=10, pady=7).pack(side="left")
        create_action_button(cam_btns, "Riwayat →", self.history_screen, variant="secondary", padx=10, pady=7).pack(side="right")

    # ------------------------------------------
    # LAYAR 1: SKRINING 15 PERTANYAAN & NAMA PASIEN
    # ------------------------------------------
    def name_screen(self):
        self.clear_screen()
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("skrining")
        self.active_record_id = None
        self.preselected_gejala = []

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
        diag_info = DETAIL_DIAGNOSA[diagnosa_kode[0]]
        _, rekom_skrining = CATEGORY_INFO[category_key]

        rekomendasi_awal = [s.replace("**", "").replace("*", "") for s in diag_info["solusi"]]
        for s in rekom_skrining:
            if s not in rekomendasi_awal:
                rekomendasi_awal.append(s)

        record = {
            "id": str(uuid.uuid4()),
            "name": self.user_name,
            "date": datetime.now().isoformat(timespec="minutes"),
            "mode": "Skrining 15 Pertanyaan",
            "score": total,
            "category": label,
            "categoryKey": category_key,
            "answers": self.answers.copy(),
            "gejala": mapped_gejala,
            "diagnosa": diagnosa_kode[0],
            "penyakit": diag_info["nama"],
            "risk_level": diag_info["level"],
            "deskripsi": diag_info["deskripsi"],
            "rekomendasi": rekomendasi_awal,
        }
        history = self.load_history()
        if history is None:
            return
        history.insert(0, record)
        if not self.save_history(history):
            return
        self.active_record_id = record["id"]
        self.preselected_gejala = mapped_gejala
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

        create_action_button(
            actions,
            "Lanjut ke 2. Diagnosa (Kamera / Cepat) →",
            lambda: self.diagnosa_hub_screen(initial_tab="kamera", preselected_codes=mapped_gejala),
            variant="primary",
        ).pack(side="left", padx=5)
        if mapped_gejala:
            create_action_button(
                actions,
                "Lihat Jejak Penalaran",
                lambda: tampilkan_hasil_diagnosa(self, mapped_gejala, judul_sumber=f"Skrining {record['name']}"),
                variant="secondary",
            ).pack(side="left", padx=5)
        create_action_button(
            actions,
            "3. Riwayat Pasien",
            self.history_screen,
            variant="secondary",
        ).pack(side="left", padx=5)

    # ------------------------------------------
    # LAYAR 3: RIWAYAT PASIEN & REKOMENDASI PENANGANAN
    # ------------------------------------------
    def history_screen(self):
        self.clear_screen()
        self.configure(bg=PALETTE["bg"])
        self._build_navbar("riwayat")

        # Sub-header
        subheader = tk.Frame(self, bg=PALETTE["primary"], padx=24, pady=12)
        subheader.pack(fill="x")
        sub_left = tk.Frame(subheader, bg=PALETTE["primary"])
        sub_left.pack(side="left", fill="x", expand=True)
        tk.Label(
            sub_left,
            text="Tahap 3: Riwayat Pasien, Penyakit & Rekomendasi Penanganan",
            font=("Segoe UI", 14, "bold"),
            bg=PALETTE["primary"],
            fg="#FFFFFF",
        ).pack(anchor="w")
        tk.Label(
            sub_left,
            text="Klik nama pasien di sebelah kiri untuk melihat penyakit yang diderita beserta rekomendasi penanganannya.",
            font=("Segoe UI", 9),
            bg=PALETTE["primary"],
            fg=PALETTE["primary_soft"],
        ).pack(anchor="w")

        history = self.load_history()
        if history is None:
            self.home_screen()
            return

        if not history:
            card = self._card(640, 320)
            tk.Label(
                card, text="Belum ada riwayat pemeriksaan pasien.",
                font=("Segoe UI", 13, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
            ).pack(pady=(90, 8))
            tk.Label(
                card, text="Mulai pemeriksaan pasien dari Tahap 1 (Skrining 15 Pertanyaan).",
                font=("Segoe UI", 10), fg=PALETTE["text_subtle"], bg=PALETTE["surface"]
            ).pack(pady=(0, 20))
            create_action_button(card, "Mulai Pemeriksaan Pasien →", self.name_screen, variant="primary").pack()
            return

        content = tk.Frame(self, bg=PALETTE["bg"], padx=20, pady=14)
        content.pack(fill="both", expand=True)
        content.grid_columnconfigure(0, weight=5, uniform="hist")
        content.grid_columnconfigure(1, weight=6, uniform="hist")
        content.grid_rowconfigure(0, weight=1)

        # Panel Kiri: Daftar Pasien (Scrollable)
        left_panel = tk.Frame(
            content, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1, padx=12, pady=12
        )
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tk.Label(
            left_panel, text=f"Daftar Pasien ({len(history)} Catatan)",
            font=("Segoe UI", 11, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
        ).pack(anchor="w", pady=(0, 8))

        list_wrap = tk.Frame(left_panel, bg=PALETTE["surface"])
        list_wrap.pack(fill="both", expand=True)

        l_canvas = tk.Canvas(list_wrap, bg=PALETTE["surface"], highlightthickness=0)
        l_scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=l_canvas.yview)
        l_inner = tk.Frame(l_canvas, bg=PALETTE["surface"])
        l_win = l_canvas.create_window((0, 0), window=l_inner, anchor="nw")
        l_canvas.configure(yscrollcommand=l_scroll.set)
        l_scroll.pack(side="right", fill="y")
        l_canvas.pack(side="left", fill="both", expand=True)
        l_inner.bind("<Configure>", lambda _e: l_canvas.configure(scrollregion=l_canvas.bbox("all")))
        l_canvas.bind("<Configure>", lambda e: l_canvas.itemconfigure(l_win, width=e.width))

        # Panel Kanan: Detail Penyakit & Rekomendasi Penanganan
        right_panel = tk.Frame(
            content, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1, padx=16, pady=14
        )
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        detail_holder = tk.Frame(right_panel, bg=PALETTE["surface"])
        detail_holder.pack(fill="both", expand=True)

        row_widgets = []

        def show_patient_detail(selected_idx):
            for idx, (rw, labels) in enumerate(row_widgets):
                is_sel = idx == selected_idx
                bg_c = PALETTE["primary_tint"] if is_sel else PALETTE["surface_alt"]
                bd_c = PALETTE["primary"] if is_sel else PALETTE["border"]
                rw.configure(bg=bg_c, highlightbackground=bd_c, highlightthickness=2 if is_sel else 1)
                for lbl in labels:
                    if getattr(lbl, "_keep_bg", False):
                        continue
                    lbl.configure(bg=bg_c)

            rec = history[selected_idx]
            penyakit, risk_level, deskripsi, rekomendasi = self._extract_record_details(rec)
            r_style = RISK_STYLES.get(risk_level, RISK_STYLES["Aman"])

            for w in detail_holder.winfo_children():
                w.destroy()

            # Header Pasien
            hdr = tk.Frame(detail_holder, bg=PALETTE["surface"])
            hdr.pack(fill="x", pady=(0, 8))
            tk.Label(
                hdr, text=rec.get("name", "Pasien"),
                font=("Segoe UI", 14, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
            ).pack(anchor="w")
            skor_info = f"  •  Skor Skrining: {rec['score']}/{SKOR_MAKSIMAL_TOTAL}" if rec.get("score") is not None else ""
            tk.Label(
                hdr, text=f"{rec.get('date', '-')}  •  Mode: {rec.get('mode', '-')}{skor_info}",
                font=("Segoe UI", 8), fg=PALETTE["text_subtle"], bg=PALETTE["surface"]
            ).pack(anchor="w", pady=(2, 0))

            # Kartu Penyakit yang Diderita
            diag_card = tk.Frame(
                detail_holder, bg=r_style["bg"],
                highlightbackground=r_style["border"], highlightthickness=1, padx=12, pady=10
            )
            diag_card.pack(fill="x", pady=(0, 10))

            badge_line = tk.Frame(diag_card, bg=r_style["bg"])
            badge_line.pack(fill="x")
            tk.Label(
                badge_line, text="PENYAKIT / KONDISI YANG DIDERITA",
                font=("Segoe UI", 8, "bold"), fg=r_style["fg"], bg=r_style["bg"]
            ).pack(side="left")
            tk.Label(
                badge_line, text=f"RISIKO: {risk_level.upper()}",
                font=("Segoe UI", 8, "bold"), bg=r_style["badge"], fg="#FFFFFF", padx=7, pady=1
            ).pack(side="right")

            tk.Label(
                diag_card, text=penyakit, font=("Segoe UI", 12, "bold"),
                fg=PALETTE["text"], bg=r_style["bg"], wraplength=410, justify="left"
            ).pack(anchor="w", pady=(5, 3))
            tk.Label(
                diag_card, text=deskripsi, font=("Segoe UI", 9),
                fg=PALETTE["text_muted"], bg=r_style["bg"], wraplength=410, justify="left"
            ).pack(anchor="w")

            gejala_list = rec.get("gejala") or []
            if gejala_list:
                tk.Label(
                    diag_card, text=f"Gejala tercatat: {', '.join(gejala_list)}",
                    font=("Segoe UI", 8, "bold"), fg=r_style["fg"], bg=r_style["bg"],
                    wraplength=410, justify="left"
                ).pack(anchor="w", pady=(4, 0))

            # Rekomendasi Penanganan Pasien
            tk.Label(
                detail_holder, text="Rekomendasi Penanganan Pasien:",
                font=("Segoe UI", 10, "bold"), fg=PALETTE["text"], bg=PALETTE["surface"]
            ).pack(anchor="w", pady=(0, 6))

            rekom_scroll_wrap = tk.Frame(detail_holder, bg=PALETTE["surface"])
            rekom_scroll_wrap.pack(fill="both", expand=True)

            if not rekomendasi:
                rekomendasi = ["Istirahatkan mata secara berkala dan konsultasikan ke dokter mata bila keluhan berlanjut."]

            for idx, saran in enumerate(rekomendasi, start=1):
                s_row = tk.Frame(rekom_scroll_wrap, bg=PALETTE["surface_alt"], padx=10, pady=6)
                s_row.pack(fill="x", pady=3)
                tk.Label(
                    s_row, text=str(idx), font=("Segoe UI", 8, "bold"),
                    bg=PALETTE["primary"], fg="#FFFFFF", width=2, pady=1
                ).pack(side="left", anchor="n", padx=(0, 8))
                tk.Label(
                    s_row, text=saran, font=("Segoe UI", 9),
                    bg=PALETTE["surface_alt"], fg=PALETTE["text"],
                    wraplength=375, justify="left", anchor="w"
                ).pack(side="left", fill="x", expand=True)

        for idx, rec in enumerate(history):
            penyakit, risk_level, _, _ = self._extract_record_details(rec)
            r_style = RISK_STYLES.get(risk_level, RISK_STYLES["Aman"])

            row = tk.Frame(
                l_inner, bg=PALETTE["surface_alt"],
                highlightbackground=PALETTE["border"], highlightthickness=1,
                padx=10, pady=8, cursor="hand2"
            )
            row.pack(fill="x", pady=3)

            top_r = tk.Frame(row, bg=PALETTE["surface_alt"], cursor="hand2")
            top_r.pack(fill="x")
            lbl_name = tk.Label(
                top_r, text=rec.get("name", "Pasien"), font=("Segoe UI", 10, "bold"),
                fg=PALETTE["text"], bg=PALETTE["surface_alt"], anchor="w", cursor="hand2"
            )
            lbl_name.pack(side="left")
            lbl_badge = tk.Label(
                top_r, text=risk_level, font=("Segoe UI", 7, "bold"),
                bg=r_style["badge"], fg="#FFFFFF", padx=6, pady=1, cursor="hand2"
            )
            lbl_badge._keep_bg = True
            lbl_badge.pack(side="right")

            lbl_diag = tk.Label(
                row, text=penyakit, font=("Segoe UI", 9),
                fg=PALETTE["primary_dark"], bg=PALETTE["surface_alt"],
                wraplength=320, justify="left", anchor="w", cursor="hand2"
            )
            lbl_diag.pack(anchor="w", pady=(2, 1))

            lbl_meta = tk.Label(
                row, text=f"{rec.get('mode', '-')}  •  {rec.get('date', '')}",
                font=("Segoe UI", 8), fg=PALETTE["text_subtle"],
                bg=PALETTE["surface_alt"], anchor="w", cursor="hand2"
            )
            lbl_meta.pack(anchor="w")

            labels_in_row = [top_r, lbl_name, lbl_badge, lbl_diag, lbl_meta]
            row_widgets.append((row, labels_in_row))

            for w in [row] + labels_in_row:
                w.bind("<Button-1>", lambda _e, i=idx: show_patient_detail(i))

        show_patient_detail(0)

        # Footer Bar Riwayat
        footer = tk.Frame(
            self, bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"], highlightthickness=1, padx=24, pady=10
        )
        footer.pack(fill="x", side="bottom")
        create_action_button(footer, "Pemeriksaan Baru (Tahap 1)", self.name_screen, variant="primary").pack(side="left")
        create_action_button(footer, "Hapus Semua Riwayat", self.clear_history, variant="secondary").pack(side="left", padx=(10, 0))
        create_action_button(footer, "Beranda", self.home_screen, variant="ghost").pack(side="right")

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
