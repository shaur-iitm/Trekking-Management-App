from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User

authBp = Blueprint('auth', __name__)


# ── Home ──────────────────────────────────────────────────────────────────────
@authBp.route('/')
def index():
    if current_user.is_authenticated:
        return _redirectDash()
    return redirect(url_for('auth.login'))


# ── Register ──────────────────────────────────────────────────────────────────
@authBp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return _redirectDash()

    if request.method == 'POST':
        username  = request.form.get('username', '').strip()
        email     = request.form.get('email', '').strip()
        fullName = request.form.get('fullName', '').strip()
        contact   = request.form.get('contact', '').strip()
        password  = request.form.get('password', '')
        role      = request.form.get('role', 'user')  # user | staff (admin never self-registers)

        # Validate
        if not username or not email or not password:
            flash('Username, email and password are required.', 'danger')
            return render_template('auth/register.html')

        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
            return render_template('auth/register.html')

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html')

        if role not in ('user', 'staff'):
            role = 'user'

        # Staff accounts need admin approval before they can use the dashboard
        isApproved = True if role == 'user' else False

        newUser = User(
            username      = username,
            email         = email,
            fullName     = fullName,
            contact       = contact,
            pwdHash = generate_password_hash(password, method='pbkdf2:sha256'),
            role          = role,
            isApproved   = isApproved,
            isBlacklisted= False,
        )
        db.session.add(newUser)
        db.session.commit()

        if role == 'staff':
            flash('Staff account created! Wait for admin approval before logging in.', 'info')
        else:
            flash('Account created! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


# ── Login ─────────────────────────────────────────────────────────────────────
@authBp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return _redirectDash()

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()

        if not user or not check_password_hash(user.pwdHash, password):
            flash('Invalid username or password.', 'danger')
            return render_template('auth/login.html')

        if user.isBlacklisted:
            flash('Your account has been blacklisted. Contact admin.', 'danger')
            return render_template('auth/login.html')

        if user.role == 'staff' and not user.isApproved:
            flash('Your staff account is pending admin approval.', 'warning')
            return render_template('auth/login.html')

        login_user(user)
        flash(f'Welcome back, {user.fullName or user.username}!', 'success')
        return _redirectDash()

    return render_template('auth/login.html')


# ── Logout ────────────────────────────────────────────────────────────────────
@authBp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


# ── Helper ────────────────────────────────────────────────────────────────────
def _redirectDash():
    if current_user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    elif current_user.role == 'staff':
        return redirect(url_for('staff.dashboard'))
    else:
        return redirect(url_for('user.dashboard'))
