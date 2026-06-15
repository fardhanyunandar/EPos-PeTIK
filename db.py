"""
db.py
=====
Lapisan akses database (Data Access Layer) untuk aplikasi E-Pos PeTIK.

Berisi:
- Konfigurasi koneksi MySQL (PyMySQL)
- Fungsi-fungsi CRUD untuk tabel: users, staf, kunjungan
- Fungsi-fungsi agregasi untuk kebutuhan dashboard

Catatan:
- Setiap fungsi membuka & menutup koneksinya sendiri agar aman
  digunakan pada aplikasi Flask yang multi-thread / multi-worker.
- Sesuaikan DB_CONFIG dengan kredensial MySQL pada server Anda.
"""

import pymysql
from pymysql.cursors import DictCursor

# ------------------------------------------------------------
# KONFIGURASI DATABASE
# ------------------------------------------------------------
DB_CONFIG = {
    "host": "localhost",
    "port": 3307,
    "user": "root",
    "password": "",
    "database": "epos_petik",
    "charset": "utf8mb4",
    "cursorclass": DictCursor,
    "autocommit": True,
}


def get_connection():
    """Membuka koneksi baru ke MySQL."""
    return pymysql.connect(**DB_CONFIG)


# ==============================================================
# USERS
# ==============================================================

def get_user_by_username(username):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username=%s", (username,))
            return cur.fetchone()
    finally:
        conn.close()


def get_user_by_id(user_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id=%s", (user_id,))
            return cur.fetchone()
    finally:
        conn.close()


def get_all_users():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, nama_lengkap, role, is_active, created_at "
                "FROM users ORDER BY id ASC"
            )
            return cur.fetchall()
    finally:
        conn.close()


def create_user(username, password_hash, nama_lengkap, role):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (username, password, nama_lengkap, role) "
                "VALUES (%s, %s, %s, %s)",
                (username, password_hash, nama_lengkap, role),
            )
            return cur.lastrowid
    finally:
        conn.close()


def update_user(user_id, nama_lengkap, role):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET nama_lengkap=%s, role=%s WHERE id=%s",
                (nama_lengkap, role, user_id),
            )
    finally:
        conn.close()


def update_user_password(user_id, password_hash):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET password=%s WHERE id=%s",
                (password_hash, user_id),
            )
    finally:
        conn.close()


def toggle_user_active(user_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET is_active = NOT is_active WHERE id=%s",
                (user_id,),
            )
    finally:
        conn.close()


def delete_user(user_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE id=%s", (user_id,))
    finally:
        conn.close()


def username_exists(username, exclude_id=None):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if exclude_id:
                cur.execute(
                    "SELECT id FROM users WHERE username=%s AND id<>%s",
                    (username, exclude_id),
                )
            else:
                cur.execute("SELECT id FROM users WHERE username=%s", (username,))
            return cur.fetchone() is not None
    finally:
        conn.close()


# ==============================================================
# STAF (target "bertemu dengan siapa")
# ==============================================================

def get_all_staf(active_only=False):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if active_only:
                cur.execute("SELECT * FROM staf WHERE is_active=1 ORDER BY nama ASC")
            else:
                cur.execute("SELECT * FROM staf ORDER BY nama ASC")
            return cur.fetchall()
    finally:
        conn.close()


def get_staf_by_id(staf_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM staf WHERE id=%s", (staf_id,))
            return cur.fetchone()
    finally:
        conn.close()


def create_staf(nama, jabatan, no_whatsapp=None):

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO staf (nama, jabatan, no_whatsapp) VALUES (%s, %s, %s)",
                (nama, jabatan, no_whatsapp),
            )
            return cur.lastrowid
    finally:
        conn.close()



def update_staf(staf_id, nama, jabatan, no_whatsapp=None):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE staf SET nama=%s, jabatan=%s, no_whatsapp=%s WHERE id=%s",
                (nama, jabatan, no_whatsapp, staf_id),
            )
    finally:
        conn.close()



def toggle_staf_active(staf_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE staf SET is_active = NOT is_active WHERE id=%s",
                (staf_id,),
            )
    finally:
        conn.close()


def delete_staf(staf_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM staf WHERE id=%s", (staf_id,))
    finally:
        conn.close()


# ==============================================================
# KUNJUNGAN TAMU
# ==============================================================

def create_kunjungan(no_ktp, nama_tamu, foto, keperluan, staf_id, keterangan, petugas_id):

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO kunjungan
                       (no_ktp, nama_tamu, foto, keperluan, staf_id,
                        jam_masuk, keterangan, status, petugas_id)
                   VALUES (%s, %s, %s, %s, %s, NOW(), %s, 'Masih di dalam', %s)""",
                (no_ktp, nama_tamu, foto, keperluan, staf_id, keterangan, petugas_id),
            )
            return cur.lastrowid
    finally:
        conn.close()


def checkout_kunjungan(kunjungan_id):
    """Checkout tamu. Mengembalikan jumlah baris yang diubah (0 jika sudah checkout/tidak ada)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE kunjungan SET jam_keluar=NOW(), status='Sudah Keluar' "
                "WHERE id=%s AND status='Masih di dalam'",
                (kunjungan_id,),
            )
            return cur.rowcount
    finally:
        conn.close()


def get_kunjungan_by_id(kunjungan_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT k.*, s.nama AS staf_nama, s.jabatan AS staf_jabatan,
                          u.nama_lengkap AS petugas_nama
                   FROM kunjungan k
                   LEFT JOIN staf s ON k.staf_id = s.id
                   LEFT JOIN users u ON k.petugas_id = u.id
                   WHERE k.id=%s""",
                (kunjungan_id,),
            )
            return cur.fetchone()
    finally:
        conn.close()


def get_kunjungan_list(search=None, status=None, keperluan=None, staf_id=None,
                        date_from=None, date_to=None, limit=None, offset=0):
    """Mengambil daftar kunjungan dengan filter opsional."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            sql = """
                SELECT k.*, s.nama AS staf_nama, s.jabatan AS staf_jabatan
                FROM kunjungan k
                LEFT JOIN staf s ON k.staf_id = s.id
                WHERE 1=1
            """
            params = []

            if search:
                sql += " AND (k.nama_tamu LIKE %s OR k.no_ktp LIKE %s OR s.nama LIKE %s)"
                like = f"%{search}%"
                params += [like, like, like]

            if status and status != "all":
                sql += " AND k.status=%s"
                params.append(status)

            if keperluan and keperluan != "all":
                sql += " AND k.keperluan=%s"
                params.append(keperluan)

            if staf_id and staf_id != "all":
                sql += " AND k.staf_id=%s"
                params.append(staf_id)

            if date_from:
                sql += " AND k.jam_masuk >= %s"
                params.append(date_from + " 00:00:00")

            if date_to:
                sql += " AND k.jam_masuk <= %s"
                params.append(date_to + " 23:59:59")

            sql += " ORDER BY k.jam_masuk DESC"

            if limit:
                sql += " LIMIT %s OFFSET %s"
                params += [limit, offset]

            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def get_kunjungan_by_ktp(no_ktp):
    """Riwayat seluruh kunjungan untuk satu nomor KTP tertentu."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT k.*, s.nama AS staf_nama, s.jabatan AS staf_jabatan
                   FROM kunjungan k
                   LEFT JOIN staf s ON k.staf_id = s.id
                   WHERE k.no_ktp=%s
                   ORDER BY k.jam_masuk DESC""",
                (no_ktp,),
            )
            return cur.fetchall()
    finally:
        conn.close()


def ktp_suggestions(query):
    """Saran nomor KTP yang sudah pernah terdaftar (untuk autocomplete)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT no_ktp, nama_tamu, MAX(foto) AS foto, MAX(jam_masuk) AS terakhir
                   FROM kunjungan
                   WHERE no_ktp LIKE %s
                   GROUP BY no_ktp, nama_tamu
                   ORDER BY terakhir DESC
                   LIMIT 10""",
                (f"{query}%",),
            )
            return cur.fetchall()
    finally:
        conn.close()


# ==============================================================
# DASHBOARD / STATISTIK
# ==============================================================

def get_dashboard_summary():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT
                       COALESCE(SUM(CASE WHEN DATE(jam_masuk)=CURDATE() THEN 1 ELSE 0 END), 0) AS today_count,
                       COALESCE(SUM(CASE WHEN YEAR(jam_masuk)=YEAR(CURDATE())
                                          AND MONTH(jam_masuk)=MONTH(CURDATE()) THEN 1 ELSE 0 END), 0) AS month_count,
                       COALESCE(SUM(CASE WHEN status='Masih di dalam' THEN 1 ELSE 0 END), 0) AS active_count,
                       COALESCE(SUM(CASE WHEN DATE(jam_masuk)=CURDATE()
                                          AND keperluan='Lembaga' THEN 1 ELSE 0 END), 0) AS lembaga_today,
                       COUNT(*) AS total_count
                   FROM kunjungan"""
            )
            return cur.fetchone()
    finally:
        conn.close()


def _period_where(period):
    if period == "today":
        return "DATE(jam_masuk) = CURDATE()"
    elif period == "month":
        return ("YEAR(jam_masuk)=YEAR(CURDATE()) "
                "AND MONTH(jam_masuk)=MONTH(CURDATE())")
    elif period == "week":
        return "YEARWEEK(jam_masuk, 1) = YEARWEEK(CURDATE(), 1)"
    else:
        return "1=1"


def get_keperluan_chart(period="today"):
    """Jumlah kunjungan per klasifikasi keperluan (Lembaga / Pribadi)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            where = _period_where(period)
            cur.execute(
                f"""SELECT keperluan, COUNT(*) AS jumlah
                    FROM kunjungan
                    WHERE {where}
                    GROUP BY keperluan"""
            )
            return cur.fetchall()
    finally:
        conn.close()


def get_staf_chart(period="today", limit=5):
    """Staf yang paling sering dikunjungi pada periode tertentu."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            where = _period_where(period)
            cur.execute(
                f"""SELECT s.id, s.nama, s.jabatan, COUNT(*) AS jumlah
                    FROM kunjungan k
                    JOIN staf s ON k.staf_id = s.id
                    WHERE {where}
                    GROUP BY k.staf_id, s.nama, s.jabatan
                    ORDER BY jumlah DESC
                    LIMIT %s""",
                (limit,),
            )
            return cur.fetchall()
    finally:
        conn.close()


def get_monthly_trend(months=6):
    """Tren jumlah kunjungan per bulan, untuk N bulan terakhir."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT DATE_FORMAT(jam_masuk, '%%Y-%%m') AS bulan, COUNT(*) AS jumlah
                   FROM kunjungan
                   WHERE jam_masuk >= DATE_SUB(DATE_FORMAT(CURDATE(), '%%Y-%%m-01'), INTERVAL %s MONTH)
                   GROUP BY bulan
                   ORDER BY bulan ASC""",
                (months - 1,),
            )
            return cur.fetchall()
    finally:
        conn.close()


def get_recent_activity(limit=5):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT k.*, s.nama AS staf_nama
                   FROM kunjungan k
                   LEFT JOIN staf s ON k.staf_id = s.id
                   ORDER BY k.jam_masuk DESC, k.id DESC
                   LIMIT %s""",
                (limit,),
            )
            return cur.fetchall()
    finally:
        conn.close()
