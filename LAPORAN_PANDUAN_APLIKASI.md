# LAPORAN PANDUAN PENGGUNAAN APLIKASI
## Concert Ticket App

---

### **IDENTITAS PENULIS**
- **Nama**: Rohman Hermawan
- **NIM**: 32602400051
- **Mata Kuliah**: Cloud Computing B
- **Tanggal**: Mei 2026

---

## **DAFTAR ISI**
1. Pendahuluan
2. Persyaratan Sistem
3. Panduan Instalasi
4. Panduan Penggunaan
5. Fitur Utama Aplikasi

---

## **1. PENDAHULUAN**

Concert Ticket App adalah aplikasi web berbasis Flask yang dirancang untuk mengelola penjualan tiket konser secara digital. Aplikasi ini menyediakan platform bagi administrator untuk mengelola data konser, upload poster, dan generate QRIS, serta memberikan kemudahan bagi pengguna untuk melihat konser, melakukan pemesanan tiket, dan mengunduh struk pembayaran dalam format PDF.

Aplikasi mengintegrasikan layanan cloud AWS (Amazon S3 untuk penyimpanan file dan DynamoDB untuk database), sehingga data dapat diakses dari berbagai perangkat dengan skalabilitas yang baik.

---

## **2. PERSYARATAN SISTEM**

### **Hardware Minimum:**
- Processor: Dual Core 2 GHz
- RAM: 2 GB
- Storage: 500 MB (untuk instalasi dan dependencies)
- Koneksi Internet: Stabil (untuk komunikasi dengan AWS)

### **Software yang Harus Diinstal:**
- **Python 3.8 atau lebih tinggi**
- **Docker dan Docker Compose** (untuk menjalankan LocalStack)
- **pip** (Python Package Manager)
- **Git** (opsional, untuk clone repository)
- **Browser Modern** (Chrome, Firefox, Edge, Safari)

### **Akun Cloud:**
- **AWS Account** (untuk S3 bucket dan DynamoDB)
- **LocalStack** (untuk development/testing tanpa biaya AWS)

---

## **3. PANDUAN INSTALASI LENGKAP**

### **Langkah 1: Persiapan Environment**

#### 3.1.1 Install Python
- **Windows**: Download dari https://www.python.org/downloads/
  - Pastikan centang "Add Python to PATH" saat instalasi
  - Verifikasi: Buka Command Prompt, ketik `python --version`

- **Linux/Mac**: Gunakan package manager
  ```bash
  sudo apt install python3 python3-pip    # Ubuntu/Debian
  brew install python3                     # macOS
  ```

#### 3.1.2 Install Docker
- **Windows**: Download Docker Desktop dari https://www.docker.com/products/docker-desktop
- **Linux**: 
  ```bash
  sudo apt update && sudo apt install docker.io docker-compose
  ```
- Verifikasi: `docker --version` dan `docker-compose --version`

### **Langkah 2: Download dan Setup Aplikasi**

#### 3.2.1 Clone atau Download Project
```bash
# Jika menggunakan Git
git clone <repository-url>
cd concert-ticket-app

# Atau extract jika sudah di-download
cd concert-ticket-app
```

#### 3.2.2 Buat Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```
Pastikan terminal menampilkan `(venv)` di depan prompt.

#### 3.2.3 Instalasi Dependencies
```bash
pip install -r requirements.txt
```
Dependencies yang akan diinstal:
- Flask (web framework)
- boto3 (AWS SDK)
- pdfkit (generate PDF)
- qrcode (generate QRIS)
- Pillow (image processing)

### **Langkah 3: Konfigurasi AWS/LocalStack**

#### 3.3.1 Untuk Development (Menggunakan LocalStack)
```bash
# Jalankan Docker Compose
docker-compose up -d

# Verifikasi LocalStack berjalan
docker-compose logs
```

#### 3.3.2 Untuk Production (Menggunakan AWS Real)
- Buat AWS Account dan dapatkan Access Key ID & Secret Access Key
- Buat S3 bucket: `concert-ticket-app-posters` dan `concert-ticket-app-qris`
- Setup environment variables:
  ```bash
  # Windows (Command Prompt)
  set AWS_ACCESS_KEY_ID=your_access_key
  set AWS_SECRET_ACCESS_KEY=your_secret_key
  set AWS_REGION=ap-southeast-1
  
  # Linux/Mac
  export AWS_ACCESS_KEY_ID=your_access_key
  export AWS_SECRET_ACCESS_KEY=your_secret_key
  export AWS_REGION=ap-southeast-1
  ```

### **Langkah 4: Jalankan Aplikasi**

```bash
# Pastikan virtual environment sudah aktif
python app.py
```

**Output yang diharapkan:**
```
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

**Akses aplikasi:**
- Buka browser dan kunjungi: `http://localhost:5000`

### **Langkah 5: Seeding Data (Opsional)**

Untuk menambahkan data konser sample:
```bash
python seed_posters.py
```

---

## **4. PANDUAN PENGGUNAAN APLIKASI**

### **4.1 Akses Awal**

1. Buka `http://localhost:5000` di browser
2. Halaman utama menampilkan daftar konser yang tersedia
3. Pengguna dapat mendaftar atau login untuk membuat pemesanan

### **4.2 Alur Pengguna (User Member)**

**Registrasi:**
- Klik "Register" di halaman login
- Isi form dengan email, password, dan data diri
- Sistem otomatis assign role sebagai "member"

**Melihat Konser:**
- Di halaman utama, scroll untuk melihat semua konser
- Klik detail konser untuk melihat informasi lengkap

**Pemesanan Tiket:**
- Pilih konser yang diminati
- Klik "Pesan Tiket"
- Pilih jumlah tiket dan tanggal pembelian
- Sistem akan generate QRIS untuk pembayaran
- Download PDF struk/invoice

**Riwayat Transaksi:**
- Login dan akses menu "Tiket Saya"
- Lihat daftar tiket yang sudah dibeli
- Dapat men-download atau men-scan QRIS

### **4.3 Alur Administrator**

**Login Admin:**
- Email dan password khusus admin (setup awal)
- Akses Dashboard Admin setelah login

**Mengelola Konser:**
- **Tambah Konser**: Input nama, tanggal, lokasi, harga, upload poster
- **Edit Konser**: Update informasi konser yang sudah ada
- **Hapus Konser**: Remove konser dari sistem
- **Upload Foto**: Poster otomatis tersimpan di AWS S3

**Generate QRIS:**
- Sistem otomatis generate QRIS setiap pemesanan
- QRIS dapat di-scan pengguna untuk validasi tiket

**Cetak Struk PDF:**
- Admin dapat generate laporan penjualan dalam PDF
- Tersimpan di device atau bisa di-download

**Promosi & Diskon:**
- Admin dapat menambah promo konser
- Member akan melihat promo saat browsing

---

## **5. FITUR UTAMA APLIKASI**

| No | Fitur | User | Admin | Keterangan |
|---|---|---|---|---|
| 1 | Lihat Daftar Konser | ✓ | ✓ | Tampil di homepage |
| 2 | Detail Konser | ✓ | ✓ | Info lengkap konser |
| 3 | Pesan Tiket | ✓ | - | Buat pemesanan baru |
| 4 | Generate QRIS | - | ✓ | Untuk setiap pemesanan |
| 5 | Download PDF Struk | ✓ | ✓ | Invoice pembelian |
| 6 | Upload Foto Konser | - | ✓ | Ke AWS S3 |
| 7 | CRUD Konser | - | ✓ | Manage data konser |
| 8 | Riwayat Transaksi | ✓ | - | Tracking pemesanan |
| 9 | Profil Member | ✓ | - | Update data pribadi |
| 10 | Laporan Penjualan | - | ✓ | Export data transaksi |

---

## **TROUBLESHOOTING**

| Masalah | Solusi |
|---|---|
| Port 5000 sudah terpakai | Ubah port di app.py atau kill process yang menggunakan port 5000 |
| Error koneksi AWS/LocalStack | Pastikan Docker running, cek `docker-compose logs` |
| Module tidak ditemukan | Jalankan `pip install -r requirements.txt` ulang |
| Browser tidak bisa akses localhost:5000 | Pastikan Flask app running, check terminal untuk error |

---

## **KESIMPULAN**

Concert Ticket App telah dirancang untuk memberikan kemudahan dalam pengelolaan tiket konser secara digital dengan memanfaatkan teknologi cloud AWS. Dengan mengikuti panduan instalasi dan penggunaan di atas, aplikasi dapat dijalankan di berbagai perangkat dengan setup yang konsisten.

Aplikasi ini mengimplementasikan best practice dalam web development termasuk autentikasi pengguna, integrasi cloud storage, dan data persistence menggunakan database NoSQL.

Untuk pengembangan lebih lanjut, dapat ditambahkan fitur seperti payment gateway integration, notification system, dan analytics dashboard.

---

**Selesai | Dokumen ini berisi 3 halaman informasi lengkap instalasi dan penggunaan**

