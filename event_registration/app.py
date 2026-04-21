from flask import Flask, render_template, redirect, url_for, flash, request, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_mail import Mail, Message
from datetime import datetime
import os
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///events.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Email config (update with real SMTP credentials)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'your-email@gmail.com'       # <-- Change this
app.config['MAIL_PASSWORD'] = 'your-app-password'           # <-- Change this
app.config['MAIL_DEFAULT_SENDER'] = 'your-email@gmail.com' # <-- Change this

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
mail = Mail(app)

# ─── Models ───────────────────────────────────────────────────────────────────

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    registrations = db.relationship('Registration', backref='user', lazy=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, nullable=False)
    venue = db.Column(db.String(200), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(50), default='General')
    registrations = db.relationship('Registration', backref='event', lazy=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def registered_count(self):
        return len(self.registrations)

    @property
    def spots_left(self):
        return self.capacity - self.registered_count

    @property
    def is_full(self):
        return self.registered_count >= self.capacity

class Registration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)

# ─── Decorators ───────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            flash('Admin access required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated

# ─── Auth Routes ──────────────────────────────────────────────────────────────

@app.route('/')
def index():
    events = Event.query.order_by(Event.date.asc()).limit(6).all()
    return render_template('index.html', events=events)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        confirm = request.form['confirm_password']

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please log in.', 'warning')
            return redirect(url_for('login'))

        hashed = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(name=name, email=email, password=hashed)
        db.session.add(user)
        db.session.commit()

        # Send welcome email
        try:
            msg = Message('Welcome to EventHub!', recipients=[email])
            msg.body = f"Hi {name},\n\nWelcome to EventHub! Your account has been created successfully.\n\nStart exploring events and register today!\n\n— EventHub Team"
            mail.send(msg)
        except Exception:
            pass  # Email not critical

        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['is_admin'] = user.is_admin
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect(url_for('admin_dashboard') if user.is_admin else url_for('dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# ─── User Routes ──────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    user = User.query.get(session['user_id'])
    my_registrations = Registration.query.filter_by(user_id=user.id).all()
    all_events = Event.query.order_by(Event.date.asc()).all()
    registered_event_ids = {r.event_id for r in my_registrations}
    return render_template('dashboard.html', user=user,
                           my_registrations=my_registrations,
                           all_events=all_events,
                           registered_event_ids=registered_event_ids)

@app.route('/events')
def events():
    category = request.args.get('category', '')
    search = request.args.get('search', '')
    query = Event.query
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(Event.title.ilike(f'%{search}%'))
    events = query.order_by(Event.date.asc()).all()
    categories = db.session.query(Event.category).distinct().all()
    categories = [c[0] for c in categories]
    registered_event_ids = set()
    if 'user_id' in session:
        regs = Registration.query.filter_by(user_id=session['user_id']).all()
        registered_event_ids = {r.event_id for r in regs}
    return render_template('events.html', events=events, categories=categories,
                           registered_event_ids=registered_event_ids,
                           selected_category=category, search=search)

@app.route('/event/<int:event_id>')
def event_detail(event_id):
    event = Event.query.get_or_404(event_id)
    is_registered = False
    if 'user_id' in session:
        is_registered = Registration.query.filter_by(
            user_id=session['user_id'], event_id=event_id).first() is not None
    return render_template('event_detail.html', event=event, is_registered=is_registered)

@app.route('/register_event/<int:event_id>', methods=['POST'])
@login_required
def register_event(event_id):
    event = Event.query.get_or_404(event_id)
    user = User.query.get(session['user_id'])

    if event.is_full:
        flash('Sorry, this event is full.', 'danger')
        return redirect(url_for('event_detail', event_id=event_id))

    existing = Registration.query.filter_by(user_id=user.id, event_id=event_id).first()
    if existing:
        flash('You are already registered for this event.', 'info')
        return redirect(url_for('event_detail', event_id=event_id))

    reg = Registration(user_id=user.id, event_id=event_id)
    db.session.add(reg)
    db.session.commit()

    # Send confirmation email
    try:
        msg = Message(f'Registration Confirmed: {event.title}', recipients=[user.email])
        msg.body = (f"Hi {user.name},\n\n"
                    f"You have successfully registered for:\n\n"
                    f"Event: {event.title}\n"
                    f"Date: {event.date.strftime('%B %d, %Y at %I:%M %p')}\n"
                    f"Venue: {event.venue}\n\n"
                    f"See you there!\n— EventHub Team")
        mail.send(msg)
    except Exception:
        pass

    flash(f'Successfully registered for {event.title}!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/cancel_registration/<int:event_id>', methods=['POST'])
@login_required
def cancel_registration(event_id):
    reg = Registration.query.filter_by(
        user_id=session['user_id'], event_id=event_id).first_or_404()
    db.session.delete(reg)
    db.session.commit()
    flash('Registration cancelled.', 'info')
    return redirect(url_for('dashboard'))

# ─── Admin Routes ─────────────────────────────────────────────────────────────

@app.route('/admin')
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_events = Event.query.count()
    total_registrations = Registration.query.count()
    events = Event.query.order_by(Event.date.asc()).all()
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_events=total_events,
                           total_registrations=total_registrations,
                           events=events, users=users)

@app.route('/admin/event/new', methods=['GET', 'POST'])
@admin_required
def admin_new_event():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        date_str = request.form['date']
        venue = request.form['venue']
        capacity = int(request.form['capacity'])
        category = request.form['category']
        date = datetime.strptime(date_str, '%Y-%m-%dT%H:%M')
        event = Event(title=title, description=description, date=date,
                      venue=venue, capacity=capacity, category=category)
        db.session.add(event)
        db.session.commit()
        flash(f'Event "{title}" created successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/new_event.html')

@app.route('/admin/event/edit/<int:event_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_event(event_id):
    event = Event.query.get_or_404(event_id)
    if request.method == 'POST':
        event.title = request.form['title']
        event.description = request.form['description']
        event.date = datetime.strptime(request.form['date'], '%Y-%m-%dT%H:%M')
        event.venue = request.form['venue']
        event.capacity = int(request.form['capacity'])
        event.category = request.form['category']
        db.session.commit()
        flash('Event updated successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/edit_event.html', event=event)

@app.route('/admin/event/delete/<int:event_id>', methods=['POST'])
@admin_required
def admin_delete_event(event_id):
    event = Event.query.get_or_404(event_id)
    Registration.query.filter_by(event_id=event_id).delete()
    db.session.delete(event)
    db.session.commit()
    flash('Event deleted.', 'info')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/make_admin/<int:user_id>', methods=['POST'])
@admin_required
def make_admin(user_id):
    user = User.query.get_or_404(user_id)
    user.is_admin = not user.is_admin
    db.session.commit()
    flash(f'{"Admin granted to" if user.is_admin else "Admin removed from"} {user.name}.', 'success')
    return redirect(url_for('admin_dashboard'))

# ─── Init ─────────────────────────────────────────────────────────────────────

def create_sample_data():
    if User.query.count() == 0:
        admin = User(name='Admin', email='admin@college.edu',
                     password=bcrypt.generate_password_hash('admin123').decode('utf-8'),
                     is_admin=True)
        db.session.add(admin)

        sample_events = [
            Event(title='Tech Symposium 2026', description='Annual technology symposium featuring talks from industry leaders, workshops on AI/ML, cloud computing, and cybersecurity. Open to all CS and IT students.',
                  date=datetime(2026, 5, 10, 10, 0), venue='Main Auditorium', capacity=300, category='Technology'),
            Event(title='Cultural Fest - Rang Mahotsav', description='Celebrate diversity with music, dance, drama, and art competitions. Inter-college cultural extravaganza with prizes worth ₹50,000.',
                  date=datetime(2026, 5, 20, 9, 0), venue='College Ground', capacity=1000, category='Cultural'),
            Event(title='Hackathon 2026', description='24-hour coding competition. Form teams of 2-4 and build innovative solutions for real-world problems. Prizes for top 3 teams.',
                  date=datetime(2026, 6, 1, 8, 0), venue='Computer Lab Block', capacity=120, category='Technology'),
            Event(title='Entrepreneurship Summit', description='Connect with startup founders, VCs, and mentors. Pitch your ideas and win seed funding. Keynote by successful alumni entrepreneurs.',
                  date=datetime(2026, 6, 15, 11, 0), venue='Seminar Hall', capacity=200, category='Business'),
            Event(title='Sports Day 2026', description='Annual inter-department sports competition including cricket, football, basketball, badminton, and athletics. Register your team now!',
                  date=datetime(2026, 7, 5, 7, 0), venue='Sports Complex', capacity=500, category='Sports'),
        ]
        db.session.add_all(sample_events)
        db.session.commit()

with app.app_context():
    db.create_all()
    create_sample_data()

if __name__ == '__main__':
    app.run(debug=True)
