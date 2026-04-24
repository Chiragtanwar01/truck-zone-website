"""
TruckBazaar — Flask Application
Trucks & Buses Exchange Platform
"""

import os, uuid, json
from datetime import datetime
from functools import wraps
from pathlib import Path
from dotenv import load_dotenv

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, jsonify, session, abort, send_from_directory
)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from flask_bcrypt import Bcrypt
from werkzeug.utils import secure_filename
from PIL import Image

# ── Load env ────────────────────────────────────────────────
load_dotenv()

# ── App init ────────────────────────────────────────────────
app = Flask(__name__)

app.config.update(
    SECRET_KEY          = os.getenv('SECRET_KEY', 'change-me-in-production'),
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///truckbazaar.db'),
    SQLALCHEMY_TRACK_MODIFICATIONS = False,
    UPLOAD_FOLDER       = os.path.join(app.root_path, os.getenv('UPLOAD_FOLDER', 'uploads')),
    MAX_CONTENT_LENGTH  = int(os.getenv('MAX_CONTENT_LENGTH', 10 * 1024 * 1024)),
    ALLOWED_EXTENSIONS  = {'jpg', 'jpeg', 'png', 'webp'},
)

Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)

db      = SQLAlchemy(app)
bcrypt  = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to continue.'
login_manager.login_message_category = 'info'


# ══════════════════════════════════════════════════════════════
#  MODELS
# ══════════════════════════════════════════════════════════════

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(150), unique=True, nullable=False)
    phone      = db.Column(db.String(20))
    password   = db.Column(db.String(200), nullable=False)
    role       = db.Column(db.String(30), default='buyer')   # buyer / dealer / company
    is_admin   = db.Column(db.Boolean, default=False)
    is_active  = db.Column(db.Boolean, default=True)
    status     = db.Column(db.String(20), default='active')  # active / suspended
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    vehicles   = db.relationship('Vehicle', backref='seller', lazy=True, foreign_keys='Vehicle.user_id')
    enquiries  = db.relationship('Enquiry', backref='buyer',  lazy=True, foreign_keys='Enquiry.user_id')
    watchlist  = db.relationship('Watchlist', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, pw):   self.password = bcrypt.generate_password_hash(pw).decode('utf-8')
    def check_password(self, pw): return bcrypt.check_password_hash(self.password, pw)

    def __repr__(self): return f'<User {self.email}>'


class Vehicle(db.Model):
    __tablename__ = 'vehicles'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    title       = db.Column(db.String(200), nullable=False)
    brand       = db.Column(db.String(100), nullable=False)
    vehicle_type= db.Column(db.String(30),  nullable=False)   # Truck / Bus
    model       = db.Column(db.String(100))
    year        = db.Column(db.Integer, nullable=False)
    km_driven   = db.Column(db.Integer, default=0)
    price       = db.Column(db.Integer, nullable=False)
    fuel        = db.Column(db.String(30), default='Diesel')
    engine_cc   = db.Column(db.String(30))
    gvw         = db.Column(db.String(30))
    permit      = db.Column(db.String(50), default='All India')
    rc_number   = db.Column(db.String(30))
    location    = db.Column(db.String(100), default='Delhi NCR')
    description = db.Column(db.Text)
    status      = db.Column(db.String(20), default='active')   # active / sold / pending / archived
    is_featured = db.Column(db.Boolean, default=False)
    views       = db.Column(db.Integer, default=0)
    _images     = db.Column('images', db.Text, default='[]')   # JSON list
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    enquiries   = db.relationship('Enquiry',  backref='vehicle', lazy=True, cascade='all, delete-orphan')
    watchlisted = db.relationship('Watchlist', backref='vehicle', lazy=True, cascade='all, delete-orphan')

    @property
    def images(self):
        try: return json.loads(self._images or '[]')
        except: return []

    @images.setter
    def images(self, val):
        self._images = json.dumps(val)

    @property
    def cover(self):
        imgs = self.images
        return imgs[0] if imgs else None

    @property
    def price_display(self):
        p = self.price
        if p >= 10_000_000: return f'₹{p/10_000_000:.1f} Cr'
        if p >= 100_000:    return f'₹{p/100_000:.1f}L'
        return f'₹{p:,}'

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'brand': self.brand,
            'vehicle_type': self.vehicle_type, 'year': self.year,
            'km_driven': self.km_driven, 'price': self.price,
            'price_display': self.price_display, 'fuel': self.fuel,
            'engine_cc': self.engine_cc, 'gvw': self.gvw,
            'location': self.location, 'status': self.status,
            'is_featured': self.is_featured, 'views': self.views,
            'images': self.images, 'cover': self.cover,
            'created_at': self.created_at.isoformat()
        }

    def __repr__(self): return f'<Vehicle {self.title}>'


class Enquiry(db.Model):
    __tablename__ = 'enquiries'
    id          = db.Column(db.Integer, primary_key=True)
    vehicle_id  = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    name        = db.Column(db.String(100), nullable=False)
    email       = db.Column(db.String(150), nullable=False)
    phone       = db.Column(db.String(20),  nullable=False)
    message     = db.Column(db.Text)
    status      = db.Column(db.String(20), default='pending')  # pending / active / closed
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self): return f'<Enquiry {self.id} {self.name}>'


class Watchlist(db.Model):
    __tablename__ = 'watchlist'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    vehicle_id  = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('user_id', 'vehicle_id'),)


class SiteSetting(db.Model):
    __tablename__ = 'site_settings'
    key   = db.Column(db.String(60), primary_key=True)
    value = db.Column(db.Text, nullable=False)

    @classmethod
    def get(cls, key, default=''):
        row = cls.query.get(key)
        return row.value if row else default

    @classmethod
    def set(cls, key, value):
        row = cls.query.get(key)
        if row: row.value = value
        else: db.session.add(cls(key=key, value=value))
        db.session.commit()


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ── Decorators ────────────────────────────────────────────────
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return login_required(decorated)


# ── Helpers ────────────────────────────────────────────────────
ALLOWED_EXT = {'jpg', 'jpeg', 'png', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT

def save_image(file):
    """Save uploaded image, resize if too large, return filename."""
    if not file or not allowed_file(file.filename):
        return None
    ext      = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    path     = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    img = Image.open(file)
    img.thumbnail((1200, 900), Image.LANCZOS)
    img.save(path, quality=88, optimize=True)
    return filename

def delete_image(filename):
    if filename:
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(path):
            os.remove(path)


# ══════════════════════════════════════════════════════════════
#  PUBLIC ROUTES
# ══════════════════════════════════════════════════════════════

@app.route('/')
def index():
    featured  = Vehicle.query.filter_by(is_featured=True, status='active').order_by(Vehicle.created_at.desc()).limit(6).all()
    recent    = Vehicle.query.filter_by(status='active').order_by(Vehicle.created_at.desc()).limit(6).all()
    trucks_ct = Vehicle.query.filter_by(vehicle_type='Truck', status='active').count()
    buses_ct  = Vehicle.query.filter_by(vehicle_type='Bus',   status='active').count()
    total_ct  = Vehicle.query.filter_by(status='active').count()
    return render_template('index.html',
        featured=featured, recent=recent,
        trucks_ct=trucks_ct, buses_ct=buses_ct, total_ct=total_ct)


@app.route('/vehicles')
def vehicles():
    q          = request.args
    query      = Vehicle.query.filter(Vehicle.status != 'archived')
    vtype      = q.get('type', '')
    brand      = q.get('brand', '')
    min_price  = q.get('min_price', '')
    max_price  = q.get('max_price', '')
    min_year   = q.get('min_year',  '')
    max_year   = q.get('max_year',  '')
    search     = q.get('search',    '')
    sort       = q.get('sort', 'newest')
    page       = int(q.get('page', 1))

    if vtype:      query = query.filter_by(vehicle_type=vtype)
    if brand:      query = query.filter_by(brand=brand)
    if min_price:  query = query.filter(Vehicle.price >= int(min_price))
    if max_price:  query = query.filter(Vehicle.price <= int(max_price))
    if min_year:   query = query.filter(Vehicle.year  >= int(min_year))
    if max_year:   query = query.filter(Vehicle.year  <= int(max_year))
    if search:
        like = f'%{search}%'
        query = query.filter(db.or_(
            Vehicle.title.ilike(like), Vehicle.brand.ilike(like),
            Vehicle.model.ilike(like), Vehicle.location.ilike(like)
        ))

    sort_map = {
        'newest':     Vehicle.created_at.desc(),
        'price_asc':  Vehicle.price.asc(),
        'price_desc': Vehicle.price.desc(),
        'views':      Vehicle.views.desc(),
    }
    query = query.order_by(sort_map.get(sort, Vehicle.created_at.desc()))

    pagination = query.paginate(page=page, per_page=12, error_out=False)
    brands     = [r[0] for r in db.session.query(Vehicle.brand).distinct().order_by(Vehicle.brand).all()]

    return render_template('vehicles.html',
        vehicles=pagination.items, pagination=pagination,
        brands=brands,
        filters=dict(type=vtype, brand=brand, min_price=min_price,
                     max_price=max_price, min_year=min_year,
                     max_year=max_year, search=search, sort=sort))


@app.route('/vehicle/<int:vid>')
def vehicle_detail(vid):
    vehicle = Vehicle.query.get_or_404(vid)
    vehicle.views += 1
    db.session.commit()
    related = Vehicle.query.filter(
        Vehicle.vehicle_type == vehicle.vehicle_type,
        Vehicle.id != vehicle.id,
        Vehicle.status == 'active'
    ).limit(3).all()
    in_watchlist = False
    if current_user.is_authenticated:
        in_watchlist = Watchlist.query.filter_by(
            user_id=current_user.id, vehicle_id=vid).first() is not None
    return render_template('vehicle_detail.html',
        vehicle=vehicle, related=related, in_watchlist=in_watchlist)


@app.route('/vehicle/<int:vid>/enquiry', methods=['POST'])
def submit_enquiry(vid):
    vehicle = Vehicle.query.get_or_404(vid)
    name    = request.form.get('name', '').strip()
    email   = request.form.get('email', '').strip()
    phone   = request.form.get('phone', '').strip()
    message = request.form.get('message', '').strip()

    if not name or not email or not phone:
        flash('Please fill all required fields.', 'error')
        return redirect(url_for('vehicle_detail', vid=vid))

    enq = Enquiry(
        vehicle_id = vid,
        user_id    = current_user.id if current_user.is_authenticated else None,
        name=name, email=email, phone=phone, message=message
    )
    db.session.add(enq)
    db.session.commit()
    flash('Your enquiry has been sent! We will contact you within 2 hours.', 'success')
    return redirect(url_for('vehicle_detail', vid=vid))


@app.route('/vehicle/<int:vid>/watchlist', methods=['POST'])
@login_required
def toggle_watchlist(vid):
    Vehicle.query.get_or_404(vid)
    existing = Watchlist.query.filter_by(user_id=current_user.id, vehicle_id=vid).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'saved': False, 'msg': 'Removed from watchlist'})
    db.session.add(Watchlist(user_id=current_user.id, vehicle_id=vid))
    db.session.commit()
    return jsonify({'saved': True, 'msg': 'Saved to watchlist'})


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# ══════════════════════════════════════════════════════════════
#  AUTH ROUTES
# ══════════════════════════════════════════════════════════════

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))
        user     = User.query.filter_by(email=email).first()
        if user and user.check_password(password) and user.status == 'active':
            login_user(user, remember=remember)
            flash(f'Welcome back, {user.name}!', 'success')
            nxt = request.args.get('next')
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            return redirect(nxt or url_for('index'))
        flash('Invalid email or password.', 'error')
    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        name     = request.form.get('name', '').strip()
        email    = request.form.get('email', '').strip().lower()
        phone    = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        role     = request.form.get('role', 'buyer')

        if not name or not email or not password:
            flash('Please fill all required fields.', 'error')
            return render_template('signup.html')
        if len(password) < 8:
            flash('Password must be at least 8 characters.', 'error')
            return render_template('signup.html')
        if User.query.filter_by(email=email).first():
            flash('This email is already registered.', 'error')
            return render_template('signup.html')

        user = User(name=name, email=email, phone=phone, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash(f'Welcome to TruckBazaar, {name}!', 'success')
        return redirect(url_for('index'))
    return render_template('signup.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


@app.route('/profile')
@login_required
def profile():
    enquiries = Enquiry.query.filter_by(user_id=current_user.id).order_by(Enquiry.created_at.desc()).all()
    watchlist = Watchlist.query.filter_by(user_id=current_user.id).order_by(Watchlist.created_at.desc()).all()
    return render_template('profile.html', enquiries=enquiries, watchlist=watchlist)


# ══════════════════════════════════════════════════════════════
#  ADMIN ROUTES
# ══════════════════════════════════════════════════════════════

@app.route('/admin')
@admin_required
def admin_dashboard():
    total_v   = Vehicle.query.filter(Vehicle.status != 'archived').count()
    active_v  = Vehicle.query.filter_by(status='active').count()
    sold_v    = Vehicle.query.filter_by(status='sold').count()
    total_u   = User.query.filter_by(is_admin=False).count()
    open_enq  = Enquiry.query.filter_by(status='pending').count()
    total_enq = Enquiry.query.count()
    trucks_ct = Vehicle.query.filter_by(vehicle_type='Truck', status='active').count()
    buses_ct  = Vehicle.query.filter_by(vehicle_type='Bus', status='active').count()

    recent_enquiries  = Enquiry.query.order_by(Enquiry.created_at.desc()).limit(8).all()
    top_vehicles      = Vehicle.query.order_by(Vehicle.views.desc()).limit(6).all()

    return render_template('admin/dashboard.html',
        total_v=total_v, active_v=active_v, sold_v=sold_v,
        total_u=total_u, open_enq=open_enq, total_enq=total_enq,
        trucks_ct=trucks_ct, buses_ct=buses_ct,
        recent_enquiries=recent_enquiries, top_vehicles=top_vehicles)


@app.route('/admin/vehicles')
@admin_required
def admin_vehicles():
    page  = int(request.args.get('page', 1))
    q     = request.args.get('q', '')
    vtype = request.args.get('type', '')
    status= request.args.get('status', '')
    query = Vehicle.query
    if q:      query = query.filter(db.or_(Vehicle.title.ilike(f'%{q}%'), Vehicle.brand.ilike(f'%{q}%')))
    if vtype:  query = query.filter_by(vehicle_type=vtype)
    if status: query = query.filter_by(status=status)
    pagination = query.order_by(Vehicle.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('admin/vehicles.html', pagination=pagination,
        filters=dict(q=q, type=vtype, status=status))


@app.route('/admin/vehicles/add', methods=['GET', 'POST'])
@admin_required
def admin_add_vehicle():
    if request.method == 'POST':
        f = request.form
        v = Vehicle(
            title        = f.get('title', '').strip(),
            brand        = f.get('brand', '').strip(),
            vehicle_type = f.get('vehicle_type', 'Truck'),
            model        = f.get('model', '').strip(),
            year         = int(f.get('year', 2020)),
            km_driven    = int(f.get('km_driven', 0) or 0),
            price        = int(f.get('price', 0)),
            fuel         = f.get('fuel', 'Diesel'),
            engine_cc    = f.get('engine_cc', '').strip(),
            gvw          = f.get('gvw', '').strip(),
            permit       = f.get('permit', 'All India').strip(),
            rc_number    = f.get('rc_number', '').strip(),
            location     = f.get('location', 'Delhi NCR').strip(),
            description  = f.get('description', '').strip(),
            status       = f.get('status', 'active'),
            is_featured  = bool(f.get('is_featured')),
        )
        images = []
        for file in request.files.getlist('images'):
            fn = save_image(file)
            if fn: images.append(fn)
        v.images = images
        db.session.add(v)
        db.session.commit()
        flash(f'Vehicle "{v.title}" listed successfully!', 'success')
        return redirect(url_for('admin_vehicles'))
    return render_template('admin/vehicle_form.html', vehicle=None)


@app.route('/admin/vehicles/<int:vid>/edit', methods=['GET', 'POST'])
@admin_required
def admin_edit_vehicle(vid):
    v = Vehicle.query.get_or_404(vid)
    if request.method == 'POST':
        f = request.form
        v.title        = f.get('title', v.title).strip()
        v.brand        = f.get('brand', v.brand).strip()
        v.vehicle_type = f.get('vehicle_type', v.vehicle_type)
        v.model        = f.get('model', '').strip()
        v.year         = int(f.get('year', v.year))
        v.km_driven    = int(f.get('km_driven', 0) or 0)
        v.price        = int(f.get('price', v.price))
        v.fuel         = f.get('fuel', v.fuel)
        v.engine_cc    = f.get('engine_cc', '').strip()
        v.gvw          = f.get('gvw', '').strip()
        v.permit       = f.get('permit', 'All India').strip()
        v.rc_number    = f.get('rc_number', '').strip()
        v.location     = f.get('location', v.location).strip()
        v.description  = f.get('description', '').strip()
        v.status       = f.get('status', v.status)
        v.is_featured  = bool(f.get('is_featured'))
        v.updated_at   = datetime.utcnow()

        # Handle new uploads
        new_images = list(v.images)
        for file in request.files.getlist('images'):
            fn = save_image(file)
            if fn: new_images.append(fn)

        # Handle removals
        remove = request.form.getlist('remove_image')
        for fn in remove:
            if fn in new_images:
                new_images.remove(fn)
                delete_image(fn)
        v.images = new_images

        db.session.commit()
        flash('Vehicle updated successfully!', 'success')
        return redirect(url_for('admin_vehicles'))
    return render_template('admin/vehicle_form.html', vehicle=v)


@app.route('/admin/vehicles/<int:vid>/delete', methods=['POST'])
@admin_required
def admin_delete_vehicle(vid):
    v = Vehicle.query.get_or_404(vid)
    for fn in v.images: delete_image(fn)
    db.session.delete(v)
    db.session.commit()
    flash('Vehicle deleted.', 'success')
    return redirect(url_for('admin_vehicles'))


@app.route('/admin/vehicles/<int:vid>/status', methods=['POST'])
@admin_required
def admin_vehicle_status(vid):
    v = Vehicle.query.get_or_404(vid)
    v.status = request.form.get('status', v.status)
    db.session.commit()
    return jsonify({'ok': True, 'status': v.status})


@app.route('/admin/enquiries')
@admin_required
def admin_enquiries():
    page   = int(request.args.get('page', 1))
    status = request.args.get('status', '')
    query  = Enquiry.query
    if status: query = query.filter_by(status=status)
    pagination = query.order_by(Enquiry.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template('admin/enquiries.html', pagination=pagination, status_filter=status)


@app.route('/admin/enquiries/<int:eid>/status', methods=['POST'])
@admin_required
def admin_enquiry_status(eid):
    e = Enquiry.query.get_or_404(eid)
    e.status = request.form.get('status', e.status)
    db.session.commit()
    flash('Enquiry updated.', 'success')
    return redirect(url_for('admin_enquiries'))


@app.route('/admin/users')
@admin_required
def admin_users():
    page  = int(request.args.get('page', 1))
    q     = request.args.get('q', '')
    query = User.query.filter_by(is_admin=False)
    if q: query = query.filter(db.or_(User.name.ilike(f'%{q}%'), User.email.ilike(f'%{q}%')))
    pagination = query.order_by(User.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template('admin/users.html', pagination=pagination, q=q)


@app.route('/admin/users/<int:uid>/status', methods=['POST'])
@admin_required
def admin_user_status(uid):
    u = User.query.get_or_404(uid)
    if u.is_admin: abort(403)
    u.status    = request.form.get('status', u.status)
    u.is_active = (u.status == 'active')
    db.session.commit()
    flash(f'User {u.name} {u.status}.', 'success')
    return redirect(url_for('admin_users'))


@app.route('/admin/settings', methods=['GET', 'POST'])
@admin_required
def admin_settings():
    if request.method == 'POST':
        for key in ['site_name','contact_email','contact_phone','address','gst']:
            val = request.form.get(key, '')
            SiteSetting.set(key, val)
        flash('Settings saved.', 'success')
    settings = {
        'site_name':     SiteSetting.get('site_name',     'TruckBazaar'),
        'contact_email': SiteSetting.get('contact_email', 'hello@truckbazaar.in'),
        'contact_phone': SiteSetting.get('contact_phone', '+91 98110 00000'),
        'address':       SiteSetting.get('address',       'Okhla Industrial Area, New Delhi – 110020'),
        'gst':           SiteSetting.get('gst',           '07AABCT1234A1Z5'),
    }
    return render_template('admin/settings.html', settings=settings)


# ── Context processors ─────────────────────────────────────────
@app.context_processor
def inject_globals():
    return {
        'site_name':    SiteSetting.get('site_name',     'TruckBazaar'),
        'contact_phone':SiteSetting.get('contact_phone', '+91 98110 00000'),
    }


@app.template_filter('fmt_km')
def fmt_km(n):
    return f"{int(n):,} km" if n else '—'

@app.template_filter('fmt_price')
def fmt_price(n):
    if not n: return '—'
    if n >= 10_000_000: return f'₹{n/10_000_000:.1f} Cr'
    if n >= 100_000:    return f'₹{n/100_000:.1f}L'
    return f'₹{n:,}'


# ── Error handlers ─────────────────────────────────────────────
@app.errorhandler(403)
def forbidden(e):    return render_template('errors/403.html'), 403
@app.errorhandler(404)
def not_found(e):    return render_template('errors/404.html'), 404
@app.errorhandler(500)
def server_error(e): return render_template('errors/500.html'), 500


# ══════════════════════════════════════════════════════════════
#  DATABASE INIT + SEED
# ══════════════════════════════════════════════════════════════

def seed_db():
    """Create admin + sample vehicles on first run."""
    # Admin user
    admin_email = os.getenv('ADMIN_EMAIL', 'admin@truckbazaar.in')
    if not User.query.filter_by(email=admin_email).first():
        admin = User(
            name='Admin', email=admin_email,
            role='admin', is_admin=True, status='active'
        )
        admin.set_password(os.getenv('ADMIN_PASSWORD', 'Admin@123456'))
        db.session.add(admin)
        print(f'  [DB] Admin created: {admin_email}')

    # Default site settings
    defaults = [
        ('site_name',     'TruckBazaar'),
        ('contact_email', 'hello@truckbazaar.in'),
        ('contact_phone', '+91 98110 00000'),
        ('address',       'Okhla Industrial Area, Phase II, New Delhi – 110020'),
        ('gst',           '07AABCT1234A1Z5'),
    ]
    for k, v in defaults:
        if not SiteSetting.query.get(k):
            db.session.add(SiteSetting(key=k, value=v))

    # Sample vehicles if empty
    if Vehicle.query.count() == 0:
        samples = [
            dict(title='Tata LPT 2518 Heavy Truck', brand='Tata Motors', vehicle_type='Truck',
                 model='LPT 2518', year=2019, km_driven=82000, price=1850000, fuel='Diesel',
                 engine_cc='5700 CC', gvw='25 Ton', permit='All India',
                 rc_number='DL 01 AA 2518', location='Okhla, Delhi',
                 description='Well maintained heavy duty truck. Single owner. All documents clear. RC free from hypothecation. Service history available.',
                 is_featured=True),
            dict(title='Ashok Leyland Viking 52-Seat Bus', brand='Ashok Leyland', vehicle_type='Bus',
                 model='Viking', year=2017, km_driven=125000, price=1400000, fuel='Diesel',
                 engine_cc='4000 CC', gvw='12.5 Ton', permit='All India',
                 rc_number='UP 15 AB 9876', location='Mayur Vihar, Delhi',
                 description='52-seater Ashok Leyland Viking. Used for school route. AC fitted. Insurance valid. All papers clear.',
                 is_featured=True),
            dict(title='Eicher Pro 1059 Mini Truck', brand='Eicher', vehicle_type='Truck',
                 model='Pro 1059', year=2020, km_driven=48500, price=920000, fuel='Diesel',
                 engine_cc='3300 CC', gvw='5.9 Ton', permit='Delhi NCR',
                 rc_number='DL 12 CX 1059', location='Narela, Delhi',
                 description='Low mileage. Full load body. All papers clear. Ready to transfer.',
                 is_featured=False),
            dict(title='Tata LPT 1109 Medium Truck', brand='Tata Motors', vehicle_type='Truck',
                 model='LPT 1109', year=2018, km_driven=97000, price=1180000, fuel='Diesel',
                 engine_cc='3800 CC', gvw='11 Ton', permit='All India',
                 rc_number='HR 26 BK 1109', location='Faridabad, Delhi NCR',
                 description='Reliable medium duty. Used for inter-city freight. Tyres recently replaced.',
                 is_featured=False),
            dict(title='BharatBenz 2523R Heavy Truck', brand='BharatBenz', vehicle_type='Truck',
                 model='2523R', year=2021, km_driven=62000, price=2650000, fuel='Diesel',
                 engine_cc='5100 CC', gvw='25 Ton', permit='All India',
                 rc_number='DL 05 DP 2523', location='Badarpur, Delhi',
                 description='Premium BharatBenz. Fuel efficient. GPS fitted. No challan history.',
                 is_featured=True),
            dict(title='Mahindra FURIO 7 Mini Truck', brand='Mahindra', vehicle_type='Truck',
                 model='FURIO 7', year=2022, km_driven=28000, price=780000, fuel='Diesel',
                 engine_cc='2500 CC', gvw='7 Ton', permit='Delhi NCR',
                 rc_number='DL 08 EF 7777', location='Rohini, Delhi',
                 description='Near-new condition. Warranty remaining. Easy to drive, low maintenance.',
                 is_featured=False),
            dict(title='Tata 407 Mini Truck', brand='Tata Motors', vehicle_type='Truck',
                 model='407', year=2016, km_driven=160000, price=450000, fuel='Diesel',
                 engine_cc='2956 CC', gvw='4 Ton', permit='Delhi NCR',
                 rc_number='DL 14 GH 4070', location='Kashmere Gate, Delhi',
                 description='Classic Tata 407. Excellent for intra-city logistics. Well maintained engine.',
                 is_featured=False),
            dict(title='Volvo 9400 AC Sleeper Bus', brand='Volvo', vehicle_type='Bus',
                 model='9400', year=2019, km_driven=210000, price=3200000, fuel='Diesel',
                 engine_cc='7000 CC', gvw='18 Ton', permit='All India',
                 rc_number='DL 01 VV 9400', location='Anand Vihar, Delhi',
                 description='Luxury AC sleeper coach. 36 berths. Full Volvo service records.',
                 is_featured=True),
        ]
        for s in samples:
            db.session.add(Vehicle(**s))
        print(f'  [DB] Seeded {len(samples)} vehicles')

    db.session.commit()
    print('  [DB] Ready.')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_db()
    app.run(debug=True, port=5000)
