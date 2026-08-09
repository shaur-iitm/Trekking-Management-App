from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from functools import wraps
from models import db, User, Trek, Booking
from datetime import date

adminBp = Blueprint('admin', __name__)


# ── Access guard ──────────────────────────────────────────────────────────────
def adminRequired(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ─────────────────────────────────────────────────────────────────
@adminBp.route('/dashboard')
@login_required
@adminRequired
def dashboard():
    totalTreks    = Trek.query.count()
    totalUsers    = User.query.filter_by(role='user').count()
    totalStaff    = User.query.filter_by(role='staff').count()
    totalBookings = Booking.query.count()
    pendingStaff  = User.query.filter_by(role='staff', isApproved=False).count()

    # Booking counts per trek for chart
    treks = Trek.query.all()
    trekLabels  = [t.name for t in treks]
    trekBookings = [Booking.query.filter_by(trekId=t.id, status='Booked').count() for t in treks]

    recentBookings = Booking.query.order_by(Booking.bookingDate.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
        totalTreks=totalTreks,
        totalUsers=totalUsers,
        totalStaff=totalStaff,
        totalBookings=totalBookings,
        pendingStaff=pendingStaff,
        trekLabels=trekLabels,
        trekBookings=trekBookings,
        recentBookings=recentBookings,
    )


# ── Trek CRUD ─────────────────────────────────────────────────────────────────
@adminBp.route('/treks')
@login_required
@adminRequired
def treks():
    q = request.args.get('q', '').strip()
    query = Trek.query
    if q:
        query = query.filter(Trek.name.ilike(f'%{q}%') | Trek.location.ilike(f'%{q}%'))
    allTreks = query.order_by(Trek.id.desc()).all()
    staffList = User.query.filter_by(role='staff', isApproved=True, isBlacklisted=False).all()
    return render_template('admin/treks.html', treks=allTreks, staffList=staffList, q=q)


@adminBp.route('/treks/add', methods=['GET', 'POST'])
@login_required
@adminRequired
def addTrek():
    staffList = User.query.filter_by(role='staff', isApproved=True, isBlacklisted=False).all()
    if request.method == 'POST':
        total = _toInt(request.form.get('totalSlots')) or 10
        avail = _toInt(request.form.get('availSlots'))
        if avail is None:
            avail = total

        trek = Trek(
            name            = request.form['name'].strip(),
            location        = request.form['location'].strip(),
            difficulty      = request.form['difficulty'],
            durationDays   = int(request.form['durationDays']),
            availSlots = avail,
            totalSlots     = total,
            description     = request.form.get('description', '').strip(),
            status          = 'Pending',
            startDate      = _parseDate(request.form.get('startDate')),
            endDate        = _parseDate(request.form.get('endDate')),
            staffId = _toInt(request.form.get('staffId')),
        )
        db.session.add(trek)
        db.session.commit()
        flash(f'Trek "{trek.name}" created!', 'success')
        return redirect(url_for('admin.treks'))
    return render_template('admin/trekForm.html', trek=None, staffList=staffList)


@adminBp.route('/treks/<int:trekId>/edit', methods=['GET', 'POST'])
@login_required
@adminRequired
def editTrek(trekId):
    trek = Trek.query.get_or_404(trekId)
    staffList = User.query.filter_by(role='staff', isApproved=True, isBlacklisted=False).all()
    if request.method == 'POST':
        trek.name            = request.form['name'].strip()
        trek.location        = request.form['location'].strip()
        trek.difficulty      = request.form['difficulty']
        trek.durationDays   = int(request.form['durationDays'])
        
        tot = _toInt(request.form.get('totalSlots'))
        if tot is not None:
            trek.totalSlots = tot

        av = _toInt(request.form.get('availSlots'))
        if av is not None:
            trek.availSlots = av

        trek.description     = request.form.get('description', '').strip()
        trek.status          = request.form.get('status', trek.status)
        trek.startDate      = _parseDate(request.form.get('startDate'))
        trek.endDate        = _parseDate(request.form.get('endDate'))
        trek.staffId = _toInt(request.form.get('staffId'))
        db.session.commit()
        flash(f'Trek "{trek.name}" updated!', 'success')
        return redirect(url_for('admin.treks'))
    return render_template('admin/trekForm.html', trek=trek, staffList=staffList)


@adminBp.route('/treks/<int:trekId>/delete', methods=['POST'])
@login_required
@adminRequired
def deleteTrek(trekId):
    trek = Trek.query.get_or_404(trekId)
    name = trek.name
    db.session.delete(trek)
    db.session.commit()
    flash(f'Trek "{name}" deleted.', 'warning')
    return redirect(url_for('admin.treks'))


@adminBp.route('/treks/<int:trekId>/assign', methods=['POST'])
@login_required
@adminRequired
def assignStaff(trekId):
    trek = Trek.query.get_or_404(trekId)
    staffId = _toInt(request.form.get('staffId'))
    trek.staffId = staffId
    db.session.commit()
    flash('Staff assignment updated.', 'success')
    return redirect(url_for('admin.treks'))


# ── Staff management ──────────────────────────────────────────────────────────
@adminBp.route('/staff')
@login_required
@adminRequired
def staff():
    q = request.args.get('q', '').strip()
    query = User.query.filter_by(role='staff')
    if q:
        query = query.filter(User.username.ilike(f'%{q}%') | User.fullName.ilike(f'%{q}%'))
    allStaff = query.order_by(User.id.desc()).all()
    return render_template('admin/staff.html', staffList=allStaff, q=q)


@adminBp.route('/staff/<int:userId>/approve', methods=['POST'])
@login_required
@adminRequired
def approveStaff(userId):
    user = User.query.get_or_404(userId)
    user.isApproved = True
    db.session.commit()
    flash(f'Staff "{user.username}" approved.', 'success')
    return redirect(url_for('admin.staff'))


@adminBp.route('/staff/<int:userId>/blacklist', methods=['POST'])
@login_required
@adminRequired
def blacklistStaff(userId):
    user = User.query.get_or_404(userId)
    user.isBlacklisted = not user.isBlacklisted
    db.session.commit()
    status = 'blacklisted' if user.isBlacklisted else 'un-blacklisted'
    flash(f'Staff "{user.username}" {status}.', 'warning')
    return redirect(url_for('admin.staff'))


# ── User management ───────────────────────────────────────────────────────────
@adminBp.route('/users')
@login_required
@adminRequired
def users():
    q = request.args.get('q', '').strip()
    query = User.query.filter_by(role='user')
    if q:
        query = query.filter(User.username.ilike(f'%{q}%') | User.fullName.ilike(f'%{q}%'))
    allUsers = query.order_by(User.id.desc()).all()
    return render_template('admin/users.html', users=allUsers, q=q)


@adminBp.route('/users/<int:userId>/blacklist', methods=['POST'])
@login_required
@adminRequired
def blacklistUser(userId):
    user = User.query.get_or_404(userId)
    user.isBlacklisted = not user.isBlacklisted
    db.session.commit()
    status = 'blacklisted' if user.isBlacklisted else 'un-blacklisted'
    flash(f'User "{user.username}" {status}.', 'warning')
    return redirect(url_for('admin.users'))


# ── Bookings view ─────────────────────────────────────────────────────────────
@adminBp.route('/bookings')
@login_required
@adminRequired
def bookings():
    allBookings = Booking.query.order_by(Booking.bookingDate.desc()).all()
    return render_template('admin/bookings.html', bookings=allBookings)


# ── Helpers ───────────────────────────────────────────────────────────────────
def _parseDate(val):
    if not val:
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        return None


def _toInt(val):
    if not val or val == '':
        return None
    try:
        return int(val)
    except (ValueError, TypeError):
        return None
