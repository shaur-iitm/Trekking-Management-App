from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from functools import wraps
from models import db, Trek, Booking, User
from werkzeug.security import generate_password_hash

userBp = Blueprint('user', __name__)


# ── Access guard ──────────────────────────────────────────────────────────────
def userRequired(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'user':
            abort(403)
        if current_user.isBlacklisted:
            flash('Your account has been blacklisted. Contact admin.', 'danger')
            return redirect(url_for('auth.logout'))
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ─────────────────────────────────────────────────────────────────
@userBp.route('/dashboard')
@login_required
@userRequired
def dashboard():
    # Available treks (Open only)
    difficulty = request.args.get('difficulty', '').strip()
    location   = request.args.get('location', '').strip()

    query = Trek.query.filter_by(status='Open')
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if location:
        query = query.filter(Trek.location.ilike(f'%{location}%'))

    availTreks = query.all()

    # User's bookings
    myBookings = Booking.query.filter_by(userId=current_user.id)\
                               .order_by(Booking.bookingDate.desc()).all()

    return render_template('user/dashboard.html',
        availTreks=availTreks,
        myBookings=myBookings,
        difficulty=difficulty,
        location=location,
    )


# ── Book a trek ───────────────────────────────────────────────────────────────
@userBp.route('/book/<int:trekId>', methods=['POST'])
@login_required
@userRequired
def bookTrek(trekId):
    trek = Trek.query.get_or_404(trekId)

    # Business rule: only Open treks
    if trek.status != 'Open':
        flash('This trek is not open for booking.', 'danger')
        return redirect(url_for('user.dashboard'))

    # Business rule: no overbooking
    if trek.availSlots <= 0:
        flash('No slots remaining for this trek.', 'danger')
        return redirect(url_for('user.dashboard'))

    # Business rule: no duplicate booking
    existing = Booking.query.filter_by(userId=current_user.id,
                                       trekId=trekId,
                                       status='Booked').first()
    if existing:
        flash('You have already booked this trek.', 'warning')
        return redirect(url_for('user.dashboard'))

    booking = Booking(userId=current_user.id, trekId=trekId, status='Booked')
    trek.availSlots -= 1
    db.session.add(booking)
    db.session.commit()
    flash(f'Successfully booked "{trek.name}"!', 'success')
    return redirect(url_for('user.myBookings'))


# ── Cancel booking ────────────────────────────────────────────────────────────
@userBp.route('/cancel/<int:bookingId>', methods=['POST'])
@login_required
@userRequired
def cancelBooking(bookingId):
    booking = Booking.query.get_or_404(bookingId)
    if booking.userId != current_user.id:
        abort(403)
    if booking.status != 'Booked':
        flash('Only active bookings can be cancelled.', 'warning')
        return redirect(url_for('user.myBookings'))

    booking.status = 'Cancelled'
    if booking.trek:
        booking.trek.availSlots = min(booking.trek.totalSlots, booking.trek.availSlots + 1)
    db.session.commit()
    flash('Booking cancelled.', 'info')
    return redirect(url_for('user.myBookings'))


# ── My bookings / history ─────────────────────────────────────────────────────
@userBp.route('/my-bookings')
@login_required
@userRequired
def myBookings():
    allBookings = Booking.query.filter_by(userId=current_user.id)\
                                .order_by(Booking.bookingDate.desc()).all()
    return render_template('user/myBookings.html', bookings=allBookings)


# ── Trek detail ───────────────────────────────────────────────────────────────
@userBp.route('/trek/<int:trekId>')
@login_required
@userRequired
def trekDetail(trekId):
    trek = Trek.query.get_or_404(trekId)
    alreadyBooked = Booking.query.filter_by(
        userId=current_user.id, trekId=trekId, status='Booked'
    ).first()
    return render_template('user/trekDetail.html', trek=trek, alreadyBooked=alreadyBooked)


# ── Profile ───────────────────────────────────────────────────────────────────
@userBp.route('/profile', methods=['GET', 'POST'])
@login_required
@userRequired
def profile():
    if request.method == 'POST':
        current_user.fullName = request.form.get('fullName', '').strip()
        current_user.contact   = request.form.get('contact', '').strip()
        newPassword = request.form.get('newPassword', '').strip()
        if newPassword:
            current_user.pwdHash = generate_password_hash(newPassword, method='pbkdf2:sha256')
        db.session.commit()
        flash('Profile updated!', 'success')
        return redirect(url_for('user.profile'))
    return render_template('user/profile.html')
