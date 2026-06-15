# E-Pos PeTIK — Sistem Penerimaan Tamu (Flask + MySQL)

Aplikasi web untuk pos keamanan dalam mencatat kunjungan tamu, lengkap dengan
dashboard, riwayat kunjungan, checkout, manajemen user, dan manajemen data staf.

## Struktur Proyek

```
epos_petik/
├── app.py              # Aplikasi Flask (routing, autentikasi, logika bisnis)
├── db.py               # Lapisan akses database (MySQL via PyMySQL)
├── schema.sql          # Skema database + seed akun admin
├── requirements.txt    # Dependensi Python
├── templates/          # Template Jinja2 (Tailwind CSS)
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── registrasi.html
│   ├── riwayat.html
│   ├── riwayat_detail.html
│   ├── monitoring.html
│   ├── users.html
│   ├── staf.html
│   └── error.html
└── static/
    └── uploads/         # Foto tamu hasil capture kamera disimpan di sini
```

## Persiapan

### 1. Buat database MySQL

```bash
mysql -u root -p < schema.sql
```

Script ini akan:
- Membuat database `epos_petik`
- Membuat tabel `users`, `staf`, `kunjungan`
- Membuat satu akun **admin** awal:
  - Username: `admin`
  - Password: `adminpetik123`

Tabel `staf` dan `kunjungan` sengaja dibiarkan **kosong** sesuai permintaan
(data dimulai dari nol).

### 2. Sesuaikan konfigurasi database

Edit `DB_CONFIG` pada `db.py` sesuai kredensial MySQL Anda:

```python
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "password_anda",
    "database": "epos_petik",
    ...
}
```

### 3. Install dependensi

```bash
pip install -r requirements.txt
```

### 4. Jalankan aplikasi

```bash
python app.py
```

Aplikasi berjalan di `http://localhost:5000`.

> ⚠️ **Penting untuk produksi**: ganti `app.secret_key` di `app.py` dengan
> string acak & rahasia, matikan `debug=True`, dan jalankan di belakang
> WSGI server (gunicorn/uwsgi) + reverse proxy (nginx) dengan HTTPS.

## Alur Penggunaan

### Login awal
- Masuk dengan `admin` / `adminpetik123`.
- Karena data masih kosong, langkah pertama yang disarankan:
  1. Buka **Data Staf** → tambahkan daftar staf/karyawan yang bisa
     dikunjungi tamu (field "Bertemu Dengan" pada formulir registrasi
     akan kosong jika belum ada data staf).
  2. Buka **Manajemen User** → tambahkan akun **Petugas Jaga**
     (role `petugas`) untuk operator pos keamanan.

### Role: Petugas Jaga
1. **Dashboard** — ringkasan kunjungan hari ini/bulan ini, tamu yang masih
   di dalam, klasifikasi keperluan, staf yang paling sering dikunjungi,
   tren bulanan, dan aktivitas terbaru.
2. **Registrasi Tamu**
   - Input No. KTP (16 digit) — saat mengetik, sistem menampilkan saran
     KTP yang pernah terdaftar beserta nama & foto; memilih saran akan
     mengisi otomatis nama tamu.
   - Input nama, klasifikasi keperluan (Lembaga / Pribadi), staf yang
     dituju (dari Data Staf), dan keterangan opsional.
   - **Ambil foto tamu** menggunakan kamera (mendukung kamera eksternal —
     dropdown daftar kamera diisi otomatis dari perangkat yang terdeteksi
     oleh browser via `getUserMedia`/`enumerateDevices`).
   - Jam masuk otomatis tercatat saat data disimpan.
3. **Riwayat Kunjungan**
   - Daftar seluruh kunjungan, dengan filter pencarian (nama/NIK/staf),
     status, klasifikasi keperluan, staf, dan rentang tanggal.
   - Klik nama tamu / tombol **Detail** untuk melihat **riwayat lengkap
     kunjungan tamu tersebut** (semua kunjungan dengan NIK yang sama).
   - Tombol **Checkout** untuk tamu yang masih di dalam — mencatat jam
     keluar dan mengubah status menjadi "Sudah Keluar".

### Role: Admin
1. **Dashboard** — sama seperti petugas (harian, bulanan, per klasifikasi
   keperluan, dan per staf yang dikunjungi).
2. **Monitoring Tamu** — tampilan read-only seluruh data kunjungan dengan
   filter yang sama seperti riwayat (tanpa aksi checkout).
3. **Manajemen User** — tambah/edit/nonaktifkan/hapus akun admin & petugas,
   serta reset password.
4. **Data Staf** — tambah/edit/nonaktifkan/hapus daftar staf yang menjadi
   pilihan "Bertemu Dengan" pada formulir registrasi tamu.

## Catatan Teknis

- Password disimpan dengan hashing (`werkzeug.security`), tidak pernah
  disimpan dalam bentuk teks biasa.
- Foto tamu dikirim dari browser sebagai data URL (base64) hasil capture
  kamera, lalu disimpan sebagai file gambar di `static/uploads/` dan
  path-nya disimpan di kolom `foto` pada tabel `kunjungan`.
- Akses kamera (`getUserMedia`) memerlukan konteks aman: `https://` atau
  `http://localhost`. Pastikan aplikasi diakses melalui salah satu dari itu
  agar fitur kamera berfungsi di browser.
- Tabel `kunjungan` memiliki foreign key ke `staf` dan `users`, dengan
  `ON DELETE SET NULL` sehingga riwayat tetap utuh meskipun data staf/user
  terkait dihapus.
