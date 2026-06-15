"""
app.py
======
Aplikasi E-Pos PeTIK - Sistem Penerimaan Tamu (Security Post)

Role:
- admin    : memantau dashboard kunjungan, monitoring tamu,
             manajemen user, dan manajemen data staf.
- petugas  : registrasi tamu, riwayat kunjungan, checkout tamu,
             dan dashboard kunjungan.

Jalankan:
    pip install -r requirements.txt
    python app.py
"""

import os
import base64
import uuid
import urllib.parse
from datetime import datetime  # ← DIPERBAIKI: import class datetime langsung

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify, abort
)
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

import db

# ------------------------------------------------------------
# KONFIGURASI APLIKASI
# ------------------------------------------------------------
app = Flask(__name__)

# PENTING: ganti dengan secret key acak & rahasia saat deployment
app.secret_key = "ganti-dengan-secret-key-yang-acak-dan-rahasia"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB


# ------------------------------------------------------------
# DECORATOR AUTENTIKASI & OTORISASI
# ------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def role_required(*roles):
    """Membatasi akses route hanya untuk role tertentu."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator


@app.context_processor
def inject_user_context():
    """Membuat data user yang sedang login tersedia di semua template."""
    return dict(
        current_user_name=session.get("nama_lengkap"),
        current_user_role=session.get("role"),
        current_username=session.get("username"),
    )


# ------------------------------------------------------------
# UTILITAS
# ------------------------------------------------------------
def save_base64_image(data_url):
    """Menyimpan gambar dari data URL (hasil capture kamera) ke folder uploads.

    Mengembalikan nama file yang disimpan, atau None jika data tidak valid.
    """
    try:
        header, encoded = data_url.split(",", 1)
    except ValueError:
        return None

    ext = "jpg"
    if "image/png" in header:
        ext = "png"
    elif "image/webp" in header:
        ext = "webp"

    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    try:
        with open(filepath, "wb") as f:
            f.write(base64.b64decode(encoded))
    except Exception:
        return None

    return filename


def format_jam_masuk(jam_masuk_input):
    """Format jam masuk dari berbagai tipe data ke format yang rapi.

    Args:
        jam_masuk_input: Bisa berupa string, datetime object, atau None

    Returns:
        String terformat: "15 Juni 2026, 10:30 WIB"
    """
    from datetime import datetime as dt_class

    # Jika None atau kosong, return waktu sekarang
    if not jam_masuk_input:
        return dt_class.now().strftime("%d %B %Y, %H:%M WIB")

    # Jika sudah berupa datetime object, langsung format
    if isinstance(jam_masuk_input, dt_class):
        return jam_masuk_input.strftime("%d %B %Y, %H:%M WIB")

    # Jika berupa date object (tanpa time), konversi ke datetime dulu
    if hasattr(jam_masuk_input, 'strftime'):
        return jam_masuk_input.strftime("%d %B %Y, %H:%M WIB")

    # Jika berupa string, coba parse dengan berbagai format
    if isinstance(jam_masuk_input, str):
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%d-%m-%Y %H:%M:%S",
            "%d/%m/%Y %H:%M:%S",
        ]

        for fmt in formats:
            try:
                dt = dt_class.strptime(jam_masuk_input, fmt)
                return dt.strftime("%d %B %Y, %H:%M WIB")
            except ValueError:
                continue

        # Fallback: return string apa adanya
        return jam_masuk_input

    # Fallback terakhir: konversi ke string
    return str(jam_masuk_input)


# ------------------------------------------------------------
# ROUTE: AUTENTIKASI
# ------------------------------------------------------------
@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        user = db.get_user_by_username(username)

        if not user or not check_password_hash(user["password"], password):
            flash("Username atau password salah.", "error")
            return render_template("login.html")

        if not user["is_active"]:
            flash("Akun Anda tidak aktif. Silakan hubungi administrator.", "error")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        session["nama_lengkap"] = user["nama_lengkap"]

        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah logout.", "success")
    return redirect(url_for("login"))


# ------------------------------------------------------------
# ROUTE: DASHBOARD (admin & petugas)
# ------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    summary = db.get_dashboard_summary()
    keperluan_today = db.get_keperluan_chart("today")
    staf_today = db.get_staf_chart("today", limit=5)
    recent = db.get_recent_activity(6)
    monthly_trend = db.get_monthly_trend(6)

    return render_template(
        "dashboard.html",
        summary=summary,
        keperluan_today=keperluan_today,
        staf_today=staf_today,
        recent=recent,
        monthly_trend=monthly_trend,
    )


@app.route("/api/dashboard-chart")
@login_required
def api_dashboard_chart():
    """Endpoint AJAX untuk mengganti periode chart dashboard (hari ini/bulan ini)."""
    period = request.args.get("period", "today")
    if period not in ("today", "week", "month", "all"):
        period = "today"

    keperluan = db.get_keperluan_chart(period)
    staf = db.get_staf_chart(period, limit=5)

    return jsonify({
        "keperluan": [dict(r) for r in keperluan],
        "staf": [dict(r) for r in staf],
    })


# ------------------------------------------------------------
# ROUTE: REGISTRASI TAMU (petugas)
# ------------------------------------------------------------
@app.route("/registrasi", methods=["GET", "POST"])
@role_required("petugas")
def registrasi():
    staf_list = db.get_all_staf(active_only=True)

    if request.method == "POST":
        no_ktp = request.form.get("no_ktp", "").strip()
        nama_tamu = request.form.get("nama_tamu", "").strip()
        keperluan = request.form.get("keperluan", "")
        staf_id = request.form.get("staf_id", "")
        keterangan = request.form.get("keterangan", "").strip()
        foto_data = request.form.get("foto_data", "")

        errors = []
        if not no_ktp.isdigit() or len(no_ktp) != 16:
            errors.append("Nomor KTP harus berupa 16 digit angka.")
        if not nama_tamu:
            errors.append("Nama tamu wajib diisi.")
        if keperluan not in ("Lembaga", "Pribadi"):
            errors.append("Klasifikasi keperluan tidak valid.")
        if not staf_id:
            errors.append("Staf yang dituju wajib dipilih.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "registrasi.html",
                staf_list=staf_list,
                form_data=request.form,
            )

        foto_filename = None
        if foto_data.startswith("data:image"):
            foto_filename = save_base64_image(foto_data)

        # Simpan kunjungan dan dapatkan ID-nya
        kunjungan_id = db.create_kunjungan(
            no_ktp=no_ktp,
            nama_tamu=nama_tamu,
            foto=foto_filename,
            keperluan=keperluan,
            staf_id=int(staf_id),
            keterangan=keterangan,
            petugas_id=session["user_id"],
        )

        flash(f"Kunjungan atas nama {nama_tamu} berhasil disimpan.", "success")

        # Redirect ke halaman kirim WhatsApp
        if kunjungan_id:
            return redirect(url_for("whatsapp_kirim", kunjungan_id=kunjungan_id))
        return redirect(url_for("riwayat"))

    return render_template("registrasi.html", staf_list=staf_list, form_data={})


@app.route("/api/ktp-suggest")
@role_required("petugas")
def api_ktp_suggest():
    """Saran No. KTP yang pernah terdaftar (untuk auto-suggest saat input)."""
    q = request.args.get("q", "").strip()
    if len(q) < 3 or not q.isdigit():
        return jsonify([])

    results = db.ktp_suggestions(q)
    data = []
    for r in results:
        foto_url = None
        if r.get("foto"):
            foto_url = url_for("static", filename=f"uploads/{r['foto']}")
        data.append({
            "no_ktp": r["no_ktp"],
            "nama_tamu": r["nama_tamu"],
            "foto": foto_url,
        })
    return jsonify(data)


# ------------------------------------------------------------
# ROUTE: KIRIM WHATSAPP (petugas -> staff)
# ------------------------------------------------------------
@app.route("/whatsapp/kirim/<int:kunjungan_id>")
@role_required("petugas")
def whatsapp_kirim(kunjungan_id):
    kunjungan = db.get_kunjungan_by_id(kunjungan_id)
    if not kunjungan:
        abort(404)

    staf = db.get_staf_by_id(kunjungan.get("staf_id")) if kunjungan.get("staf_id") else None
    no_whatsapp = (staf or {}).get("no_whatsapp") if staf else None

    # URL foto (external agar bisa diakses staff)
    foto_url = None
    if kunjungan.get("foto"):
        foto_url = url_for("static", filename=f"uploads/{kunjungan['foto']}", _external=True)

    # Format waktu yang rapi menggunakan helper function
    jam_masuk = format_jam_masuk(kunjungan.get("jam_masuk"))

    # Waktu sekarang untuk preview chat di template
    now_time = datetime.now().strftime("%H:%M")

    nama_staff = (staf or {}).get("nama") or "-"
    jabatan_staff = (staf or {}).get("jabatan") or ""

    # ============================================================
    # FORMAT PESAN WHATSAPP - TANPA EMOJI, RAPI & PROFESIONAL
    # ============================================================
    separator = "━━━━━━━━"
    thin_sep  = "────────"

    pesan_lines = [
        separator,
        "*ASSALAMUALAIKUM WR. WB.*",
        separator,
        "",
        f"Yth. *{nama_staff}*",
    ]

    if jabatan_staff:
        pesan_lines.append(jabatan_staff)

    pesan_lines.extend([
        "",
        "Berikut informasi kunjungan yang menunggu Anda:",
        "",
        thin_sep,
        "*Nama Tamu*",
        kunjungan.get("nama_tamu", "-"),
        "",
        "*NIK*",
        f"`{kunjungan.get('no_ktp', '-')}`",
        "",
        "*Keperluan*",
        kunjungan.get("keperluan", "-"),
        "",
        "*Waktu Kedatangan*",
        jam_masuk,
        "",
        "*Petugas Pencatat*",
        session.get("nama_lengkap", "Petugas Security"),
        thin_sep,
    ])

    # Keterangan (opsional)
    if kunjungan.get("keterangan"):
        pesan_lines.extend([
            "",
            "*Catatan Tambahan*",
            f"_{kunjungan['keterangan']}_",
        ])

    # Footer
    pesan_lines.extend([
        "",
        separator,
        "*E-Pos PeTIK* - Sistem Penerimaan Tamu",
    ])

    # Filter None values dan gabungkan
    pesan_lines = [line for line in pesan_lines if line is not None]
    pesan = "\n".join(pesan_lines).strip()

    # ============================================================
    # GENERATE WA.ME LINK (dengan URL encoding yang benar)
    # ============================================================
    wa_link = None
    if no_whatsapp:
        # Normalisasi nomor: hanya angka, konversi 0xxx -> 62xxx
        sanitized = "".join(ch for ch in str(no_whatsapp) if ch.isdigit())
        if sanitized.startswith("0"):
            sanitized = "62" + sanitized[1:]
        elif sanitized.startswith("8") and len(sanitized) >= 9:
            sanitized = "62" + sanitized

        if sanitized:
            # URL encode pesan dengan benar
            encoded_pesan = urllib.parse.quote(pesan, safe='')
            wa_link = f"https://wa.me/{sanitized}?text={encoded_pesan}"

    return render_template(
        "kirim_whatsapp.html",
        kunjungan=kunjungan,
        staf=staf,
        no_whatsapp=no_whatsapp,
        pesan=pesan,
        wa_link=wa_link,
        foto_url=foto_url,
        now_time=now_time,  # ← TAMBAHAN: untuk preview chat
    )


# ------------------------------------------------------------
# ROUTE: RIWAYAT KUNJUNGAN (petugas)
# ------------------------------------------------------------
@app.route("/riwayat")
@role_required("petugas")
def riwayat():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "all")
    keperluan = request.args.get("keperluan", "all")
    staf_id = request.args.get("staf", "all")
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    data = db.get_kunjungan_list(
        search=search or None,
        status=status,
        keperluan=keperluan,
        staf_id=staf_id,
        date_from=date_from or None,
        date_to=date_to or None,
    )

    staf_list = db.get_all_staf()
    active_count = sum(1 for d in data if d["status"] == "Masih di dalam")

    return render_template(
        "riwayat.html",
        data=data,
        staf_list=staf_list,
        search=search,
        status=status,
        keperluan=keperluan,
        staf_id=staf_id,
        date_from=date_from,
        date_to=date_to,
        active_count=active_count,
        total_count=len(data),
    )


@app.route("/riwayat/tamu/<no_ktp>")
@role_required("petugas")
def riwayat_tamu(no_ktp):
    """Riwayat lengkap seluruh kunjungan untuk satu nomor KTP."""
    data = db.get_kunjungan_by_ktp(no_ktp)
    if not data:
        abort(404)

    total_visit = len(data)
    last_visit = data[0]

    return render_template(
        "riwayat_detail.html",
        data=data,
        no_ktp=no_ktp,
        total_visit=total_visit,
        last_visit=last_visit,
    )


@app.route("/checkout/<int:kunjungan_id>", methods=["POST"])
@role_required("petugas")
def checkout(kunjungan_id):
    rows = db.checkout_kunjungan(kunjungan_id)
    if rows:
        flash("Tamu berhasil di-checkout.", "success")
    else:
        flash("Data kunjungan tidak ditemukan atau sudah checkout sebelumnya.", "error")

    return redirect(request.referrer or url_for("riwayat"))


# ------------------------------------------------------------
# ROUTE: ADMIN - MONITORING TAMU (read-only)
# ------------------------------------------------------------
@app.route("/admin/monitoring")
@role_required("admin")
def admin_monitoring():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "all")
    keperluan = request.args.get("keperluan", "all")
    staf_id = request.args.get("staf", "all")
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    data = db.get_kunjungan_list(
        search=search or None,
        status=status,
        keperluan=keperluan,
        staf_id=staf_id,
        date_from=date_from or None,
        date_to=date_to or None,
    )
    staf_list = db.get_all_staf()
    active_count = sum(1 for d in data if d["status"] == "Masih di dalam")

    return render_template(
        "monitoring.html",
        data=data,
        staf_list=staf_list,
        search=search,
        status=status,
        keperluan=keperluan,
        staf_id=staf_id,
        date_from=date_from,
        date_to=date_to,
        active_count=active_count,
        total_count=len(data),
    )


# ------------------------------------------------------------
# ROUTE: ADMIN - MANAJEMEN USER
# ------------------------------------------------------------
@app.route("/admin/users")
@role_required("admin")
def admin_users():
    users = db.get_all_users()
    return render_template("users.html", users=users)


@app.route("/admin/users/add", methods=["POST"])
@role_required("admin")
def admin_users_add():
    username = request.form.get("username", "").strip().lower()
    nama_lengkap = request.form.get("nama_lengkap", "").strip()
    role = request.form.get("role", "")
    password = request.form.get("password", "")

    if not username or not nama_lengkap or not password:
        flash("Semua field wajib diisi.", "error")
    elif role not in ("admin", "petugas"):
        flash("Role tidak valid.", "error")
    elif len(password) < 6:
        flash("Password minimal 6 karakter.", "error")
    elif db.username_exists(username):
        flash("Username sudah digunakan, silakan pilih username lain.", "error")
    else:
        db.create_user(username, generate_password_hash(password), nama_lengkap, role)
        flash(f"User '{username}' berhasil ditambahkan.", "success")

    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/edit", methods=["POST"])
@role_required("admin")
def admin_users_edit(user_id):
    nama_lengkap = request.form.get("nama_lengkap", "").strip()
    role = request.form.get("role", "")

    if not nama_lengkap or role not in ("admin", "petugas"):
        flash("Data tidak valid.", "error")
    else:
        db.update_user(user_id, nama_lengkap, role)
        flash("Data user berhasil diperbarui.", "success")

    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/reset-password", methods=["POST"])
@role_required("admin")
def admin_users_reset_password(user_id):
    new_password = request.form.get("new_password", "")

    if len(new_password) < 6:
        flash("Password baru minimal 6 karakter.", "error")
    else:
        db.update_user_password(user_id, generate_password_hash(new_password))
        flash("Password user berhasil direset.", "success")

    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def admin_users_toggle(user_id):
    if user_id == session.get("user_id"):
        flash("Anda tidak dapat menonaktifkan akun Anda sendiri.", "error")
    else:
        db.toggle_user_active(user_id)
        flash("Status user berhasil diubah.", "success")

    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/delete", methods=["POST"])
@role_required("admin")
def admin_users_delete(user_id):
    if user_id == session.get("user_id"):
        flash("Anda tidak dapat menghapus akun Anda sendiri.", "error")
    else:
        db.delete_user(user_id)
        flash("User berhasil dihapus.", "success")

    return redirect(url_for("admin_users"))


# ------------------------------------------------------------
# ROUTE: ADMIN - DATA STAF (untuk pilihan "Bertemu Dengan")
# ------------------------------------------------------------
@app.route("/admin/staf")
@role_required("admin")
def admin_staf():
    staf_list = db.get_all_staf()
    return render_template("staf.html", staf_list=staf_list)


@app.route("/admin/staf/add", methods=["POST"])
@role_required("admin")
def admin_staf_add():
    nama = request.form.get("nama", "").strip()
    jabatan = request.form.get("jabatan", "").strip()
    no_whatsapp = request.form.get("no_whatsapp", "").strip()

    if not nama:
        flash("Nama staf wajib diisi.", "error")
    else:
        db.create_staf(nama, jabatan or None, no_whatsapp or None)
        flash(f"Staf '{nama}' berhasil ditambahkan.", "success")

    return redirect(url_for("admin_staf"))


@app.route("/admin/staf/<int:staf_id>/edit", methods=["POST"])
@role_required("admin")
def admin_staf_edit(staf_id):
    nama = request.form.get("nama", "").strip()
    jabatan = request.form.get("jabatan", "").strip()
    no_whatsapp = request.form.get("no_whatsapp", "").strip()

    if not nama:
        flash("Nama staf wajib diisi.", "error")
    else:
        db.update_staf(staf_id, nama, jabatan or None, no_whatsapp or None)
        flash("Data staf berhasil diperbarui.", "success")

    return redirect(url_for("admin_staf"))


@app.route("/admin/staf/<int:staf_id>/toggle", methods=["POST"])
@role_required("admin")
def admin_staf_toggle(staf_id):
    db.toggle_staf_active(staf_id)
    flash("Status staf berhasil diubah.", "success")
    return redirect(url_for("admin_staf"))


@app.route("/admin/staf/<int:staf_id>/delete", methods=["POST"])
@role_required("admin")
def admin_staf_delete(staf_id):
    db.delete_staf(staf_id)
    flash("Staf berhasil dihapus.", "success")
    return redirect(url_for("admin_staf"))


# ------------------------------------------------------------
# ERROR HANDLERS
# ------------------------------------------------------------
@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403,
                            message="Anda tidak memiliki akses ke halaman ini."), 403


@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404,
                            message="Halaman atau data yang Anda cari tidak ditemukan."), 404


# ------------------------------------------------------------
# ENTRY POINT
# ------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)