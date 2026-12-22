# CareNest — Independent Living Support

A clean, readable **monolithic Django** web application designed to help elderly people live independently with trusted local helpers, medicine & appointment reminders, private health records, voice-note assistance, shared visit maps, and emergency SOS alerts.

Built deliberately **without DRF, React, Redis, Celery, or paid APIs** so students can run it on `localhost`, read every file end-to-end, and explain it confidently in a viva.

---

## Quick Start (Localhost)

```bash
# 1. Create & activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate

# 2. Install Python dependencies (Django + Pillow)
pip install -r requirements.txt

# 3. Create the SQLite database tables
python manage.py migrate

# 4. (Optional) Seed demo data for all 4 roles
python manage.py seed_demo

# 5. Create an admin superuser for /admin/ (if you didn't run seed_demo)
python manage.py createsuperuser

# 6. Run the development server
python manage.py runserver
```

Open **http://127.0.0.1:8000/** — it goes straight to the **Sign In** screen (no marketing landing page).

> **Note:** Tailwind CSS is pre-compiled in `static/css/output.css`, so you do **not** need Node.js to run this project.

---

## Features Implemented

### Core Platform & UI
- **Single-Form Login & Role-Aware Registration:** Email + password sign-in automatically redirects each user to their dashboard (`Elder`, `Helper`, `Family Member`, or `Admin`). Role selection lives exclusively on `/accounts/register/`, with a matching split-screen layout whose left panel copy updates dynamically per selected role.
- **Collapsible Left Sidebar (`264px` ↔ `80px`):** Compact inline toggle icon beside the CareNest logo collapses the sidebar down to logo mark, navigation icons, and profile avatar (persisted via `localStorage`).
- **Accessible Elderly-Friendly Light Theme:** High-contrast `#F7F9F8` / `#0F2A3D` / `#0F766E` palette with `Plus Jakarta Sans`, amber reminder states, and crimson `#DC2626` reserved strictly for Emergency SOS.
- **Full-Width Helper Profile with Photo Upload:** Profile photo upload with live preview, contact & service pill cards, bio, stats, and private ID proof upload/download.

### Functional Modules
- **Assistance Requests & Verified Helper Booking:** Elders request Groceries, Medicine Collection, Household Help, or Other and book directly from verified local Helpers (`REQUESTED` → `ACCEPTED` → `IN_PROGRESS` → `COMPLETED` / `DECLINED` / `CANCELLED`).
- **Voice-Based Assistance (2 Ways):**
  - **Speech-to-Text** (`Web Speech API`) to dictate details directly into the request form.
  - **Recordable Voice Notes** (`MediaRecorder` API) saved privately in `private_media/voice_notes/` and playable via a permission-checked `<audio>` player by the Elder, assigned Helper, linked Family Members, and Admins.
- **Shared Visit Map (Free, Zero API Key):** Embedded **Leaflet.js + Esri World Street Map** on Booking Details, Helper Dashboard, Family Dashboard, and Visit Map showing **both** the Elder's pin (blue) and Helper's starting pin (teal) connected by a route line.
- **Emergency SOS Alerts:** Top-bar SOS button with a hover-only tooltip captures browser geolocation (or saved home coordinates), records an `SOSAlert` visible in both **CareNest Admin** (`/dashboard/`) and **Django Admin** (`/admin/`), and alerts:
  - Linked **Family Members**
  - **Admins**
  - **Nearby verified Helpers** (with a single-container alert card and a **Message Received** dismiss button)
  - Plus simulated console email output (`console.EmailBackend`).
- **Medicine & Appointment Management:** Daily medicine schedules with page-load `DUE` / `UPCOMING` / `TAKEN` / `MISSED` status, automatic Family notifications on missed doses, and hospital appointment tracking.
- **Private Health Records:** PDF/JPG/PNG uploads (≤ 5 MB) stored outside public media (`private_media/`) and served strictly through server-side permission checks.
- **Family Link Code:** Short revocable code (e.g., `CN-4821`) that authorizes Family Members to monitor an Elder's visits, medicines, records, and SOS alerts.
- **Admin Verification & Oversight:** Pending Helper Verification queue (`Verify` / `Reject` + private ID proof download), Users & Roles overview, All Bookings, SOS alert management, and Django `/admin/`.

---

## Future Enhancements

- **Real-Time Live Helper GPS Tracking:** Continuous GPS streaming via WebSockets (Django Channels + Redis) or periodic polling with live ETA.
- **AI-Based Helper Matching:** Optional Gemini API / ML recommendation engine considering distance, past ratings, language preferences, and availability.
- **Real SMS, Push & SMTP Notifications:** Twilio/WhatsApp SMS alerts for Emergency SOS and scheduled medicine reminder push notifications (via Celery/cron).
- **Post-Booking Helper Ratings & Reviews:** UI allowing Elders and Family Members to rate Helpers after a `COMPLETED` visit.
- **Full CRUD (Edit & Delete):** In-place editing and deletion for Medicines, Appointments, Health Records, and open Service Requests.
- **Elder & Family Profile Pages:** Profile photo upload and password reset flows for all roles.
- **Dark Mode:** Optional accessible dark theme toggle matching the light-mode design tokens.
- **Production Deployment Hardening:** PostgreSQL database, HTTPS, object storage (S3/R2) for private documents, `DEBUG=False`, and secret management via environment variables.

---

## Project Structure (5 Django Apps)

| App | Responsibility |
|---|---|
| `accounts` | Custom `User` (`role`, `avatar`), `ElderProfile` (Link Code), `HelperProfile` (verification + ID proof), `FamilyLink`, login/register |
| `assistance` | `ServiceRequest` (text, speech-to-text, private `voice_note`), `Booking` lifecycle, Esri/Leaflet visit map views |
| `health` | `Medicine`, `DoseLog`, `Appointment`, private `HealthRecord` with permission-checked downloads |
| `safety` | `SOSAlert`, `Notification`, nearby-helper SOS broadcast, `Message Received` dismissal |
| `core` | Entry redirect, `About` page, 4 role dashboards, `seed_demo` command, base shell template |

---

## Running Automated Tests

```bash
python manage.py check
python manage.py test
```

See [GLOSSARY.md](GLOSSARY.md) and [docs/adr/](docs/adr/) for domain terminology and architecture decision records.
