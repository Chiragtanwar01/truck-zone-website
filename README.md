# TruckBazaar — Flask Web App
**Trucks & Buses Exchange Platform for Delhi NCR**

A complete, production-ready Flask web application for buying and selling used commercial vehicles (trucks and buses only).

---

## ⚡ Quick Start (VS Code)

### Step 1 — Open in VS Code
```
File → Open Folder → select truckbazaar_flask/
```

### Step 2 — Create virtual environment
Open the VS Code terminal (`Ctrl + ~`) and run:

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Mac / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Set up environment
```bash
copy .env.example .env        # Windows
cp .env.example .env          # Mac/Linux
```

Then open `.env` and change **at minimum**:
```
SECRET_KEY=any-long-random-string-here
ADMIN_EMAIL=your@email.com
ADMIN_PASSWORD=YourStrongPassword123
```

### Step 5 — Run the app
```bash
python app.py
```

Open your browser: **http://localhost:5000**

The database (`truckbazaar.db`) and admin account are created automatically on first run.

---

## 🔑 Default Admin Login

| Field    | Value                  |
|----------|------------------------|
| Email    | admin@truckbazaar.in   |
| Password | Admin@123456           |
| URL      | http://localhost:5000/admin |

> ⚠️ Change these in `.env` before going live!

---

## 📁 Project Structure

```
truckbazaar_flask/
├── app.py                      ← Main Flask app (all routes + models)
├── requirements.txt            ← Python dependencies
├── .env.example                ← Config template (copy to .env)
├── truckbazaar.db              ← SQLite database (auto-created)
├── uploads/                    ← Vehicle photo storage (auto-created)
└── templates/
    ├── base.html               ← Design system (CSS tokens, navbar, footer)
    ├── index.html              ← Homepage
    ├── vehicles.html           ← Browse/filter listings
    ├── vehicle_detail.html     ← Single vehicle + enquiry form
    ├── login.html              ← Sign in
    ├── signup.html             ← Register
    ├── profile.html            ← User dashboard
    └── admin/
        ├── _sidebar.html       ← Admin sidebar
        ├── dashboard.html      ← Metrics + charts
        ├── vehicles.html       ← Manage listings
        ├── vehicle_form.html   ← Add / edit vehicle
        ├── enquiries.html      ← Manage enquiries
        ├── users.html          ← Manage users
        └── settings.html       ← Site settings
```

---

## 🗄️ Database Models

| Table          | Description                              |
|----------------|------------------------------------------|
| users          | Buyers, dealers, admins                  |
| vehicles       | All truck/bus listings (Truck / Bus only)|
| enquiries      | Contact form submissions                 |
| watchlist      | User saved vehicles                      |
| site_settings  | Editable site config (name, phone, etc.) |

---

## 🌐 All Routes

| Route                          | Description                  |
|-------------------------------|-------------------------------|
| `/`                           | Homepage                      |
| `/vehicles`                   | Browse listings (with filters)|
| `/vehicle/<id>`               | Vehicle detail page           |
| `/vehicle/<id>/enquiry`       | Submit enquiry (POST)         |
| `/vehicle/<id>/watchlist`     | Toggle watchlist (POST, AJAX) |
| `/login`                      | Sign in                       |
| `/signup`                     | Register                      |
| `/logout`                     | Log out                       |
| `/profile`                    | User account dashboard        |
| `/uploads/<filename>`         | Serve uploaded photos         |
| `/admin`                      | Admin dashboard               |
| `/admin/vehicles`             | Manage all listings           |
| `/admin/vehicles/add`         | Add new vehicle               |
| `/admin/vehicles/<id>/edit`   | Edit vehicle                  |
| `/admin/vehicles/<id>/delete` | Delete vehicle                |
| `/admin/enquiries`            | View/manage enquiries         |
| `/admin/users`                | Manage registered users       |
| `/admin/settings`             | Site-wide settings            |

---

## 🚀 Production Deployment

### Option 1: Gunicorn (Linux / Mac)
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

### Option 2: Nginx + Gunicorn
Point Nginx to `127.0.0.1:8000` and serve `/uploads/` as static.

### Option 3: Railway / Render / Heroku
1. Create a `Procfile`:
   ```
   web: gunicorn app:app
   ```
2. Set environment variables in the platform dashboard
3. Push and deploy

---

## 🔧 Customisation

### Change brand colors
Open `templates/base.html` and edit the `:root` CSS variables:
```css
--amber: #e07b0a;    /* Accent color */
--navy:  #0f2d5e;    /* Primary navy */
--ink:   #0c1220;    /* Dark background */
```

### Switch to PostgreSQL
In `.env`:
```
DATABASE_URL=postgresql://user:password@localhost/truckbazaar
```
Then install: `pip install psycopg2-binary`

### Add more vehicle brands
In `templates/admin/vehicle_form.html`, edit the brand `<option>` list.

---

## 📦 Tech Stack

| Layer      | Technology                          |
|------------|-------------------------------------|
| Backend    | Flask 3.0 + Python 3.10+            |
| Database   | SQLite (dev) / PostgreSQL (prod)    |
| ORM        | SQLAlchemy + Flask-SQLAlchemy       |
| Auth       | Flask-Login + Flask-Bcrypt          |
| Images     | Pillow (auto-resize to 1200×900)    |
| Frontend   | Vanilla HTML/CSS/JS (no frameworks) |
| Fonts      | DM Sans + Barlow Condensed (Google) |
| Deployment | Gunicorn + Nginx / Any cloud PaaS   |

---

## 💡 Tips

- **Seeded data**: 8 sample vehicles are loaded on first run if the database is empty
- **Images**: Stored in `/uploads/`, auto-resized to max 1200×900 px
- **Sessions**: Expire on browser close unless "Remember me" is checked
- **Flash messages**: Auto-disappear after 4.5 seconds

---

*Built with Flask · SQLite · Pure CSS · No frontend frameworks*
