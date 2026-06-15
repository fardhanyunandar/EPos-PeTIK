# TODO — Upgrade WhatsApp & CRUD Staff

- [x] Update database schema: tambah kolom `staf.no_whatsapp`.

- [x] Update `db.py`: CRUD staf + query dashboard/registrasi agar ikut mengembalikan `no_whatsapp`.
- [x] Update `app.py`:
  - [x] admin CRUD staff: create/edit ambil `no_whatsapp`.
  - [x] ambil data `no_whatsapp` untuk registrasi.
  - [x] buat route kirim WhatsApp setelah kunjungan tersimpan: `/whatsapp/kirim/<kunjungan_id>`.

- [x] Update `templates/staf.html`:

  - [x] Tambah input `No WhatsApp` di modal tambah dan edit.
  - [x] Tampilkan `No WhatsApp` di tabel staf.

- [x] Update `templates/registrasi.html`:
  - [x] Tambah field read-only `No WhatsApp Staff` (auto terisi saat pilih staf).
  - [x] Pastikan redirect setelah submit menuju halaman kirim WhatsApp.

- [x] Buat template baru `templates/kirim_whatsapp.html`:

- [x] Menampilkan tombol/link `wa.me` dengan pesan lengkap + tautan foto (static/uploads/...)
- [x] Handle staf tanpa no_whatsapp.

- [ ] (Opsional) Tambah tombol “Kirim WhatsApp” di `templates/riwayat.html` / `riwayat_detail.html`.
- [ ] Testing end-to-end:
  - [ ] Admin tambah staff dengan no whatsapp.
  - [ ] Petugas registrasi tamu + foto.
  - [ ] Redirect muncul tombol WhatsApp; pesan terisi lengkap.

