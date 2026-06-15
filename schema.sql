-- ============================================================
-- E-Pos PeTIK - Database Schema
-- Sistem Penerimaan Tamu - Pos Keamanan
-- ============================================================

CREATE DATABASE IF NOT EXISTS epos_petik
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE epos_petik;

-- ------------------------------------------------------------
-- TABEL: users
-- Akun login aplikasi (admin & petugas jaga)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password      VARCHAR(255) NOT NULL,
    nama_lengkap  VARCHAR(100) NOT NULL,
    role          ENUM('admin', 'petugas') NOT NULL DEFAULT 'petugas',
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- TABEL: staf
-- Daftar staf/karyawan internal yang dapat dikunjungi tamu
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS staf (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    nama          VARCHAR(100) NOT NULL,
    jabatan       VARCHAR(100) DEFAULT NULL,
    no_whatsapp  VARCHAR(30)  DEFAULT NULL,
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;


-- ------------------------------------------------------------
-- TABEL: kunjungan
-- Catatan kunjungan tamu
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kunjungan (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    no_ktp      VARCHAR(16)  NOT NULL,
    nama_tamu   VARCHAR(100) NOT NULL,
    foto        VARCHAR(255) DEFAULT NULL,
    keperluan   ENUM('Lembaga', 'Pribadi') NOT NULL,
    staf_id     INT DEFAULT NULL,
    jam_masuk   DATETIME NOT NULL,
    jam_keluar  DATETIME DEFAULT NULL,
    keterangan  TEXT,
    status      ENUM('Masih di dalam', 'Sudah Keluar') NOT NULL DEFAULT 'Masih di dalam',
    petugas_id  INT DEFAULT NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_no_ktp (no_ktp),
    INDEX idx_jam_masuk (jam_masuk),
    INDEX idx_status (status),

    CONSTRAINT fk_kunjungan_staf
        FOREIGN KEY (staf_id) REFERENCES staf(id)
        ON DELETE SET NULL ON UPDATE CASCADE,

    CONSTRAINT fk_kunjungan_petugas
        FOREIGN KEY (petugas_id) REFERENCES users(id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- SEED DATA
-- Sesuai permintaan: data awal masih kosong,
-- hanya tersedia 1 akun admin.
--
--   Username : admin
--   Password : adminpetik123
--
-- Password di bawah ini sudah di-hash menggunakan
-- werkzeug.security.generate_password_hash (metode scrypt).
-- ------------------------------------------------------------
INSERT INTO users (username, password, nama_lengkap, role, is_active)
VALUES (
    'admin',
    'scrypt:32768:8:1$Jq93HCSTNjdYfaqX$a5ff81a847aaeeea73d665f226087b10e6d9bc6d798a9ec7ed0f2d76fcc07cf9db2d2d056e97b08c8b8ec727bdb0e712a17c200f17d2b467a8a70b7d30e2e89b',
    'Administrator',
    'admin',
    1
);

-- Catatan:
-- - Tabel `staf` dan `kunjungan` dibiarkan kosong sesuai permintaan.
-- - Daftar staf ("Bertemu Dengan Siapa") dapat ditambahkan oleh admin
--   melalui menu "Data Staf" setelah login.
