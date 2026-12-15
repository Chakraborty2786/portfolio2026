import os
import secrets
import string
from flask import Flask
from dotenv import load_dotenv
from .models import db, AdminUser, Profile, Section, Subsection

load_dotenv()


def _resolve_database_uri() -> str:
    env_db = os.getenv("DATABASE_URL", "").strip()
    if env_db:
        if env_db.startswith("postgres://"):
            env_db = env_db.replace("postgres://", "postgresql://", 1)
        return env_db

    # Vercel's root filesystem is read-only; /tmp is writable during execution
    if os.getenv("VERCEL") == "1" or os.getenv("VERCEL_ENV"):
        return "sqlite:////tmp/portfolio.db"

    os.makedirs("instance", exist_ok=True)
    return "sqlite:///instance/portfolio.db"


def create_app() -> Flask:
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    app = Flask(
        __name__,
        template_folder=os.path.join(base_dir, "templates"),
        static_folder=os.path.join(base_dir, "static"),
    )

    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    app.config["SQLALCHEMY_DATABASE_URI"] = _resolve_database_uri()
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB

    is_https = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = is_https

    db.init_app(app)

    from .routes import bp
    app.register_blueprint(bp)

    with app.app_context():
        db.create_all()
        _seed_initial_data()

    return app


def _seed_initial_data() -> None:
    admin_email = os.getenv("ADMIN_EMAIL", "rahul.chakraborty267@gmail.com").strip()
    if not AdminUser.query.filter_by(email=admin_email).first():
        alphabet = string.ascii_letters + string.digits + "!@#$%"
        initial_pw = os.getenv("INITIAL_ADMIN_PASSWORD") or "".join(
            secrets.choice(alphabet) for _ in range(14)
        )
        admin = AdminUser(email=admin_email)
        admin.set_password(initial_pw)
        db.session.add(admin)
        print(f"[PORTFOLIO SEED] Admin: {admin_email} | Initial Password: {initial_pw}")

    if not Profile.query.first():
        profile = Profile(
            full_name="Rahul Chakraborty",
            headline="M.Tech Data Science @ IIT Roorkee | AI in Healthcare, BCI/HCI & Multimodal ML",
            bio=(
                "AI and Data Science postgraduate student at IIT Roorkee with hands-on experience in "
                "large-scale data pipelines, time-series forecasting, Computer Vision, Speech Data, and LLMs. "
                "Researching Human-Computer / Brain-Computer Interfaces (HCI/BCI) and AI in Neuroscience to "
                "address clinical and human-safety challenges. Seeking PhD positions and R&D roles."
            ),
            email="rahul.chakraborty267@gmail.com",
            phone="+91 9873228024",
            location="Roorkee / Kolkata, India",
            linkedin_url="https://www.linkedin.com/in/rahul2786/",
            github_url="https://github.com/",
            research_interests="Brain-Computer Interfaces (EEG/EMG), AI in Neuroscience, Multimodal Digital Twins, Time-Series Forecasting, Computer Vision, LLMs",
        )
        db.session.add(profile)

    if not Section.query.first():
        sec_edu = Section(
            title="Education",
            subtitle="Degrees and academic training",
            icon_class="bi-mortarboard-fill",
            display_order=1,
        )
        sec_pub = Section(
            title="Conferences & Research",
            subtitle="Conference papers and posters",
            icon_class="bi-journal-richtext",
            display_order=2,
        )
        sec_exp = Section(
            title="Experience & Mentorship",
            subtitle="Industry data science, teaching, and research mentorship",
            icon_class="bi-briefcase-fill",
            display_order=3,
        )
        sec_proj = Section(
            title="Projects",
            subtitle="Machine learning systems and full-stack web applications",
            icon_class="bi-cpu-fill",
            display_order=4,
        )
        sec_awards = Section(
            title="Awards, Exams & Certifications",
            subtitle="Competitive rankings, national exams, and training",
            icon_class="bi-award-fill",
            display_order=5,
        )
        db.session.add_all([sec_edu, sec_pub, sec_exp, sec_proj, sec_awards])
        db.session.flush()

        items = [
            Subsection(
                section_id=sec_edu.id,
                title="M.Tech in Data Science",
                organization="Indian Institute of Technology, Roorkee (IITR)",
                location="Roorkee, India",
                date_range="07/2025 - Current",
                description="Postgraduate research in Data Science, neuro-signal modeling, and applied AI.",
                display_order=1,
            ),
            Subsection(
                section_id=sec_edu.id,
                title="B.S. in Data Science and Applications",
                organization="Indian Institute of Technology, Madras (IITM)",
                location="Chennai, India",
                date_range="01/2021 - 12/2024",
                description="Coursework across machine learning, deep learning, databases, and application development.",
                display_order=2,
            ),
            Subsection(
                section_id=sec_edu.id,
                title="B.Tech in Electronics & Communication",
                organization="MAKAUT",
                location="Kolkata, India",
                date_range="07/2013 - 06/2017",
                description="Foundations in signal processing, electronics, and communication systems.",
                display_order=3,
            ),
            Subsection(
                section_id=sec_pub.id,
                title="When Should Driver-Intent AI Defer? Risk-Aware Human Correction in Uncertainty-Calibrated EEG-EMG Driver Assistance",
                organization="CARE Conference - Advances in Foundational and Applied AI",
                location="Roorkee, India",
                date_range="12/2026",
                description="Risk-aware deferral and uncertainty calibration for EEG-EMG driver assistance.",
                external_link="https://lnkd.in/p/djUPSs4h",
                display_order=1,
            ),
            Subsection(
                section_id=sec_pub.id,
                title="Do EEG Foundation Models Learn ADHD-Specific Neural Representations? A Subject-Independent Study with LaBraM",
                organization="International Conference on AI Across Disciplines (ICAAD)",
                location="Konya, Turkey",
                date_range="10/2026",
                description="Subject-independent evaluation of LaBraM EEG foundation models on ADHD neural representations.",
                external_link="https://icaad.selcuk.edu.tr/online-posters/534.pdf",
                display_order=2,
            ),
            Subsection(
                section_id=sec_exp.id,
                title="Data Science Intern",
                organization="A2B Sweets India Pvt. Ltd.",
                location="Chennai, India",
                date_range="04/2025 - 05/2025",
                description="Cleaned 3.5 years of multi-outlet data and built seasonality/lag time-series forecasting for 2,000+ products across 200 outlets (>90% accuracy; <1% error on top SKUs).",
                display_order=1,
            ),
            Subsection(
                section_id=sec_exp.id,
                title="Academic Mentor, Teaching Assistant & Proctor",
                organization="IIT Madras",
                location="India",
                date_range="09/2023 - Current",
                description="Mentored 300+ students in Business Data Management, System Design, and Application Development; leading a student research group exploring AI gaps.",
                display_order=2,
            ),
            Subsection(
                section_id=sec_proj.id,
                title="Computer Vision & Super-Resolution Projects",
                organization="Deep Learning & Kaggle",
                date_range="09/2024 - 12/2024",
                description="Built 12 vision projects using EfficientNet_V2 (96.6% accuracy), YOLOv5 (0.58 mAP), UNet depth estimation, and custom denoising/super-resolution (36.45 PSNR); multiple top-15 Kaggle finishes.",
                display_order=1,
            ),
            Subsection(
                section_id=sec_proj.id,
                title="Course Portal & Recommender System",
                organization="Flask, SQLAlchemy, Bootstrap, Azure",
                date_range="09/2023 - 12/2023",
                description="Multi-role learning portal with Flask-RESTful, Flask-SQLAlchemy, Swagger docs, and a performance/difficulty-based course recommender.",
                display_order=2,
            ),
            Subsection(
                section_id=sec_awards.id,
                title="GATE Qualified (2024 & 2025)",
                organization="GATE",
                date_range="2024 - 2025",
                description="Qualified GATE in 2024 and 2025 for Master's and Ph.D. pathways.",
                display_order=1,
            ),
            Subsection(
                section_id=sec_awards.id,
                title="Winter School on Deep Learning for Vision and Language Modeling",
                organization="IIT Guwahati",
                date_range="01/2025",
                description="Specialized training on vision and language deep learning models.",
                display_order=2,
            ),
            Subsection(
                section_id=sec_awards.id,
                title="AI Hackathon Wins & Kaggle 7th Place",
                organization="Competitions & Hackathons",
                date_range="2022 - 2025",
                description="Won multiple AI hackathons and ranked 7th among 200+ participants in Student Enrollment Prediction.",
                display_order=3,
            ),
        ]
        db.session.add_all(items)

    db.session.commit()
