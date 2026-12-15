from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class AdminUser(db.Model):
    __tablename__ = "admin_users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    reset_otp = db.Column(db.String(10), nullable=True)
    otp_expires_at = db.Column(db.DateTime, nullable=True)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class Profile(db.Model):
    __tablename__ = "profiles"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    headline = db.Column(db.String(255), nullable=False)
    bio = db.Column(db.Text, nullable=False)
    email = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(60), nullable=True)
    location = db.Column(db.String(150), nullable=True)
    linkedin_url = db.Column(db.String(255), nullable=True)
    github_url = db.Column(db.String(255), nullable=True)
    research_interests = db.Column(db.String(500), nullable=True)
    avatar_data_url = db.Column(db.Text, nullable=True)
    cv_data_url = db.Column(db.Text, nullable=True)
    cv_filename = db.Column(db.String(255), nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "headline": self.headline,
            "bio": self.bio,
            "email": self.email,
            "phone": self.phone,
            "location": self.location,
            "linkedin_url": self.linkedin_url,
            "github_url": self.github_url,
            "research_interests": [
                t.strip() for t in (self.research_interests or "").split(",") if t.strip()
            ],
            "avatar_data_url": self.avatar_data_url,
            "has_cv": bool(self.cv_data_url),
            "cv_filename": self.cv_filename,
        }


class Section(db.Model):
    __tablename__ = "sections"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    subtitle = db.Column(db.String(255), nullable=True)
    icon_class = db.Column(db.String(80), default="bi-folder2-open")
    display_order = db.Column(db.Integer, default=0)

    subsections = db.relationship(
        "Subsection",
        backref="section",
        cascade="all, delete-orphan",
        order_by="Subsection.display_order.asc(), Subsection.id.asc()",
    )
    documents = db.relationship(
        "ProofDocument",
        backref="section",
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "subtitle": self.subtitle,
            "icon_class": self.icon_class,
            "display_order": self.display_order,
            "subsections": [sub.to_dict() for sub in self.subsections],
            "documents": [
                doc.to_dict() for doc in self.documents if doc.subsection_id is None
            ],
        }


class Subsection(db.Model):
    __tablename__ = "subsections"

    id = db.Column(db.Integer, primary_key=True)
    section_id = db.Column(db.Integer, db.ForeignKey("sections.id"), nullable=False)
    title = db.Column(db.String(220), nullable=False)
    organization = db.Column(db.String(220), nullable=True)
    location = db.Column(db.String(120), nullable=True)
    date_range = db.Column(db.String(120), nullable=True)
    description = db.Column(db.Text, nullable=True)
    external_link = db.Column(db.String(300), nullable=True)
    logo_data_url = db.Column(db.Text, nullable=True)
    display_order = db.Column(db.Integer, default=0)

    documents = db.relationship(
        "ProofDocument",
        backref="subsection",
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "section_id": self.section_id,
            "title": self.title,
            "organization": self.organization,
            "location": self.location,
            "date_range": self.date_range,
            "description": self.description,
            "external_link": self.external_link,
            "logo_data_url": self.logo_data_url,
            "display_order": self.display_order,
            "documents": [doc.to_dict() for doc in self.documents],
        }


class ProofDocument(db.Model):
    __tablename__ = "proof_documents"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    mime_type = db.Column(db.String(100), nullable=False)
    file_kind = db.Column(db.String(20), nullable=False)  # "pdf" or "image"
    data_url = db.Column(db.Text, nullable=False)
    section_id = db.Column(db.Integer, db.ForeignKey("sections.id"), nullable=True)
    subsection_id = db.Column(db.Integer, db.ForeignKey("subsections.id"), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "filename": self.filename,
            "mime_type": self.mime_type,
            "file_kind": self.file_kind,
            "data_url": self.data_url,
            "section_id": self.section_id,
            "subsection_id": self.subsection_id,
        }


class ContactInquiry(db.Model):
    __tablename__ = "contact_inquiries"

    id = db.Column(db.Integer, primary_key=True)
    sender_name = db.Column(db.String(150), nullable=False)
    sender_email = db.Column(db.String(150), nullable=False)
    subject = db.Column(db.String(220), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
