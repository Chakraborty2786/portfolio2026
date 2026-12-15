import base64
import html
import os
import secrets
import smtplib
import string
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from functools import wraps
from flask import Blueprint, jsonify, render_template, request, session
from werkzeug.utils import secure_filename
from .models import AdminUser, ContactInquiry, Profile, ProofDocument, Section, Subsection, db

bp = Blueprint("portfolio", __name__)

IMAGE_EXT_MIME = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "gif": "image/gif",
}


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return jsonify({"error": "Unauthorized. Please log in as admin."}), 401
        return fn(*args, **kwargs)
    return wrapper


def _file_to_data_url(file_storage, allowed_kind: str):
    if not file_storage or not file_storage.filename:
        return None
    safe_name = secure_filename(file_storage.filename)
    if "." not in safe_name:
        raise ValueError("File must have an extension.")
    ext = safe_name.rsplit(".", 1)[1].lower()

    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(raw_bytes) > 4 * 1024 * 1024:
        raise ValueError("File size must be 4 MB or smaller for serverless storage.")

    if allowed_kind == "image":
        if ext not in IMAGE_EXT_MIME:
            raise ValueError("Images must be PNG, JPG, JPEG, WEBP, or GIF.")
        mime = IMAGE_EXT_MIME[ext]
        kind = "image"
    elif allowed_kind == "pdf":
        if ext != "pdf":
            raise ValueError("File must be a PDF.")
        mime = "application/pdf"
        kind = "pdf"
    elif allowed_kind == "proof":
        if ext == "pdf":
            mime = "application/pdf"
            kind = "pdf"
        elif ext in IMAGE_EXT_MIME:
            mime = IMAGE_EXT_MIME[ext]
            kind = "image"
        else:
            raise ValueError("Proof must be a PDF or image (PNG, JPG, WEBP).")
    else:
        raise ValueError("Invalid upload type.")

    b64 = base64.b64encode(raw_bytes).decode("ascii")
    return {
        "filename": safe_name,
        "mime_type": mime,
        "file_kind": kind,
        "data_url": f"data:{mime};base64,{b64}",
    }


def _send_email(to_addr: str, subject: str, html_body: str, reply_to: str | None = None) -> bool:
    host = os.getenv("SMTP_SERVER", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()

    if not all([host, user, password]):
        print(f"[SMTP UNCONFIGURED] To={to_addr} | Subject={subject}")
        return False

    msg = MIMEMultipart("alternative")
    msg["From"] = user
    msg["To"] = to_addr
    msg["Subject"] = subject
    if reply_to:
        msg.add_header("Reply-To", reply_to)
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
    return True


@bp.route("/")
def index():
    return render_template("index.html")


# --- Auth & Password Reset ---
@bp.route("/api/auth/status", methods=["GET"])
def auth_status():
    return jsonify({
        "is_admin": bool(session.get("is_admin")),
        "email": session.get("admin_email"),
    })


@bp.route("/api/auth/login", methods=["POST"])
def auth_login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    admin = AdminUser.query.filter_by(email=email).first()
    if admin and admin.check_password(password):
        session["is_admin"] = True
        session["admin_email"] = admin.email
        return jsonify({"message": "Logged in", "email": admin.email})
    return jsonify({"error": "Invalid email or password."}), 401


@bp.route("/api/auth/logout", methods=["POST"])
def auth_logout():
    session.clear()
    return jsonify({"message": "Logged out"})


@bp.route("/api/auth/request-reset", methods=["POST"])
def request_reset():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    admin = AdminUser.query.filter_by(email=email).first()
    if not admin:
        return jsonify({"error": "Admin account not found."}), 404

    otp = "".join(secrets.choice(string.digits) for _ in range(6))
    admin.reset_otp = otp
    admin.otp_expires_at = datetime.utcnow() + timedelta(minutes=15)
    db.session.commit()

    body = (
        f"<p>Your password reset code for Rahul Chakraborty's portfolio is:</p>"
        f"<p style='font-size:20px;font-weight:bold;'>{html.escape(otp)}</p>"
        f"<p>This code expires in 15 minutes.</p>"
    )
    sent = _send_email(admin.email, "Portfolio Admin Password Reset OTP", body)
    if sent:
        return jsonify({"message": "OTP sent via SMTP to your email."})
    return jsonify({
        "message": "SMTP not configured in environment variables; check server logs for OTP."
    })


@bp.route("/api/auth/reset-password", methods=["POST"])
def reset_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    otp = (data.get("otp") or "").strip()
    new_password = data.get("new_password") or ""

    if len(new_password) < 8:
        return jsonify({"error": "New password must be at least 8 characters."}), 400

    admin = AdminUser.query.filter_by(email=email).first()
    if (
        not admin
        or not admin.reset_otp
        or admin.reset_otp != otp
        or not admin.otp_expires_at
        or datetime.utcnow() > admin.otp_expires_at
    ):
        return jsonify({"error": "Invalid or expired OTP."}), 400

    admin.set_password(new_password)
    admin.reset_otp = None
    admin.otp_expires_at = None
    db.session.commit()
    return jsonify({"message": "Password updated. Please sign in."})


# --- Profile ---
@bp.route("/api/profile", methods=["GET"])
def get_profile():
    profile = Profile.query.first()
    return jsonify(profile.to_dict() if profile else {})


@bp.route("/api/profile", methods=["PUT"])
@admin_required
def update_profile():
    profile = Profile.query.first()
    form = request.form

    profile.full_name = (form.get("full_name") or profile.full_name).strip()
    profile.headline = (form.get("headline") or profile.headline).strip()
    profile.bio = (form.get("bio") or profile.bio).strip()
    profile.email = (form.get("email") or profile.email).strip()
    profile.phone = (form.get("phone") or "").strip()
    profile.location = (form.get("location") or "").strip()
    profile.linkedin_url = (form.get("linkedin_url") or "").strip()
    profile.github_url = (form.get("github_url") or "").strip()
    profile.research_interests = (form.get("research_interests") or "").strip()

    try:
        if "avatar" in request.files and request.files["avatar"].filename:
            avatar_info = _file_to_data_url(request.files["avatar"], "image")
            profile.avatar_data_url = avatar_info["data_url"]

        if "cv_pdf" in request.files and request.files["cv_pdf"].filename:
            cv_info = _file_to_data_url(request.files["cv_pdf"], "pdf")
            profile.cv_data_url = cv_info["data_url"]
            profile.cv_filename = cv_info["filename"]
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    db.session.commit()
    return jsonify(profile.to_dict())


@bp.route("/api/profile/cv", methods=["GET"])
def get_cv():
    profile = Profile.query.first()
    if not profile or not profile.cv_data_url:
        return jsonify({"error": "No CV uploaded yet."}), 404
    return jsonify({
        "filename": profile.cv_filename or "Rahul_Chakraborty_CV.pdf",
        "data_url": profile.cv_data_url,
    })


# --- Sections CRUD ---
@bp.route("/api/sections", methods=["GET"])
def list_sections():
    sections = Section.query.order_by(Section.display_order.asc(), Section.id.asc()).all()
    return jsonify([s.to_dict() for s in sections])


@bp.route("/api/sections", methods=["POST"])
@admin_required
def create_section():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Section title is required."}), 400

    sec = Section(
        title=title,
        subtitle=(data.get("subtitle") or "").strip(),
        icon_class=(data.get("icon_class") or "bi-folder2-open").strip(),
        display_order=int(data.get("display_order") or 0),
    )
    db.session.add(sec)
    db.session.commit()
    return jsonify(sec.to_dict()), 201


@bp.route("/api/sections/<int:section_id>", methods=["PUT"])
@admin_required
def update_section(section_id: int):
    sec = Section.query.get_or_404(section_id)
    data = request.get_json(silent=True) or {}
    sec.title = (data.get("title") or sec.title).strip()
    sec.subtitle = (data.get("subtitle") if "subtitle" in data else sec.subtitle or "").strip()
    sec.icon_class = (data.get("icon_class") or sec.icon_class).strip()
    sec.display_order = int(data.get("display_order") if data.get("display_order") is not None else sec.display_order)
    db.session.commit()
    return jsonify(sec.to_dict())


@bp.route("/api/sections/<int:section_id>", methods=["DELETE"])
@admin_required
def delete_section(section_id: int):
    sec = Section.query.get_or_404(section_id)
    db.session.delete(sec)
    db.session.commit()
    return jsonify({"message": "Section deleted"})


# --- Subsections CRUD ---
@bp.route("/api/subsections", methods=["POST"])
@admin_required
def create_subsection():
    form = request.form
    section_id = form.get("section_id")
    title = (form.get("title") or "").strip()
    if not section_id or not title:
        return jsonify({"error": "Section and title are required."}), 400

    Section.query.get_or_404(int(section_id))

    logo_data_url = None
    try:
        if "logo" in request.files and request.files["logo"].filename:
            logo_info = _file_to_data_url(request.files["logo"], "image")
            logo_data_url = logo_info["data_url"]
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    sub = Subsection(
        section_id=int(section_id),
        title=title,
        organization=(form.get("organization") or "").strip(),
        location=(form.get("location") or "").strip(),
        date_range=(form.get("date_range") or "").strip(),
        description=(form.get("description") or "").strip(),
        external_link=(form.get("external_link") or "").strip(),
        logo_data_url=logo_data_url,
        display_order=int(form.get("display_order") or 0),
    )
    db.session.add(sub)
    db.session.commit()
    return jsonify(sub.to_dict()), 201


@bp.route("/api/subsections/<int:sub_id>", methods=["PUT"])
@admin_required
def update_subsection(sub_id: int):
    sub = Subsection.query.get_or_404(sub_id)
    form = request.form

    sub.title = (form.get("title") or sub.title).strip()
    sub.organization = (form.get("organization") or "").strip()
    sub.location = (form.get("location") or "").strip()
    sub.date_range = (form.get("date_range") or "").strip()
    sub.description = (form.get("description") or "").strip()
    sub.external_link = (form.get("external_link") or "").strip()
    sub.display_order = int(form.get("display_order") if form.get("display_order") else sub.display_order)

    try:
        if "logo" in request.files and request.files["logo"].filename:
            logo_info = _file_to_data_url(request.files["logo"], "image")
            sub.logo_data_url = logo_info["data_url"]
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    db.session.commit()
    return jsonify(sub.to_dict())


@bp.route("/api/subsections/<int:sub_id>", methods=["DELETE"])
@admin_required
def delete_subsection(sub_id: int):
    sub = Subsection.query.get_or_404(sub_id)
    db.session.delete(sub)
    db.session.commit()
    return jsonify({"message": "Entry deleted"})


# --- Proof Documents ---
@bp.route("/api/documents", methods=["POST"])
@admin_required
def upload_proof():
    title = (request.form.get("title") or "").strip()
    section_id = request.form.get("section_id")
    subsection_id = request.form.get("subsection_id")

    if not title or "file" not in request.files:
        return jsonify({"error": "Document label and file are required."}), 400

    try:
        info = _file_to_data_url(request.files["file"], "proof")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    doc = ProofDocument(
        title=title,
        filename=info["filename"],
        mime_type=info["mime_type"],
        file_kind=info["file_kind"],
        data_url=info["data_url"],
        section_id=int(section_id) if section_id else None,
        subsection_id=int(subsection_id) if subsection_id else None,
    )
    db.session.add(doc)
    db.session.commit()
    return jsonify(doc.to_dict()), 201


@bp.route("/api/documents/<int:doc_id>", methods=["DELETE"])
@admin_required
def delete_proof(doc_id: int):
    doc = ProofDocument.query.get_or_404(doc_id)
    db.session.delete(doc)
    db.session.commit()
    return jsonify({"message": "Proof deleted"})


# --- Direct SMTP Contact ---
@bp.route("/api/contact", methods=["POST"])
def contact_submit():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    sender_email = (data.get("email") or "").strip()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()

    if not all([name, sender_email, subject, message]):
        return jsonify({"error": "Please fill out all fields."}), 400

    inquiry = ContactInquiry(
        sender_name=name,
        sender_email=sender_email,
        subject=subject,
        message=message,
    )
    db.session.add(inquiry)
    db.session.commit()

    profile = Profile.query.first()
    recipient = (profile.email if profile else os.getenv("ADMIN_EMAIL", "rahul.chakraborty267@gmail.com"))

    html_body = (
        f"<h3>Portfolio Contact from {html.escape(name)}</h3>"
        f"<p><strong>Email:</strong> {html.escape(sender_email)}</p>"
        f"<p><strong>Subject:</strong> {html.escape(subject)}</p>"
        f"<hr><p>{html.escape(message).replace(chr(10), '<br>')}</p>"
    )

    try:
        sent = _send_email(
            to_addr=recipient,
            subject=f"[Portfolio] {subject}",
            html_body=html_body,
            reply_to=sender_email,
        )
        if sent:
            return jsonify({"message": "Email sent successfully."})
        return jsonify({"message": "Message recorded. Configure SMTP environment variables to send live emails."})
    except Exception as exc:
        return jsonify({"message": f"Message recorded; SMTP send failed ({exc})."})
