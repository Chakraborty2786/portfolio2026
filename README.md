# Rahul Chakraborty — Data Science & AI Portfolio (Flask + SQLAlchemy + Bootstrap)

A full-stack academic and engineering portfolio web application built with **Python Flask**, **REST APIs**, **SQLite** via **SQLAlchemy ORM**, and **Bootstrap 5**, configured for deployment on **Vercel**.

## Included Features
- **Dynamic Sections & Subsections CRUD:** Create, edit, and delete sections (such as Education, Conferences & Research, Experience & Mentorship, Projects, Awards & Certifications) and nested items/subsections.
- **Proof Documents & Media:** Attach PDF or image proof documents to sections or subsections, view them in an in-browser modal, and update the profile avatar, institution/project logos, and CV PDF.
- **Admin Authentication & OTP Password Reset:** Email + password login with 6-digit SMTP OTP password recovery.
- **Direct SMTP Contact Form:** Visitors can send messages directly from the portfolio UI.
- **Light / Dark Theme:** Toggle between light and dark modes with local preference storage.

## Deploying to Vercel via GitHub
1. Push this repository to a **GitHub** repository.
2. Import the repository into **Vercel** (Python runtime is automatically detected via `api/index.py` and `vercel.json`).
3. Configure environment variables in Vercel Project Settings:
   - `SECRET_KEY`
   - `ADMIN_EMAIL`
   - `INITIAL_ADMIN_PASSWORD` (optional; otherwise generated on initial seed)
   - `SMTP_SERVER`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`
   - `DATABASE_URL` (optional external SQL database URL such as Postgres if you want data to persist across serverless cold starts beyond `/tmp/portfolio.db`)
