from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from functools import wraps
from models import db, Trek, Booking, User

staffBp = Blueprint('staff', __name__)


# ── Access guard ──────────────────────────────────────────────────────────────
def staffRequired(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'staff':
            abort(403)
        if not current_user.isApproved:
            flash('Your account is pending admin approval.', 'warning')
            return redirect(url_for('auth.login'))
        if current_user.isBlacklisted:
            flash('Your account has been blacklisted.', 'danger')
            return redirect(url_for('auth.logout'))
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ─────────────────────────────────────────────────────────────────
@staffBp.route('/dashboard')
@login_required
@staffRequired
def dashboard():
    myTreks = Trek.query.filter_by(staffId=current_user.id).all()
    trekData = []
    for t in myTreks:
        booked = Booking.query.filter_by(trekId=t.id, status='Booked').count()
        trekData.append({'trek': t, 'booked': booked})
    return render_template('staff/dashboard.html', trekData=trekData)


# ── Manage trek ───────────────────────────────────────────────────────────────
@staffBp.route('/treks/<int:trekId>')
@login_required
@staffRequired
def trekDetail(trekId):
    trek = Trek.query.get_or_404(trekId)
    if trek.staffId != current_user.id:
        abort(403)
    participants = Booking.query.filter_by(trekId=trekId, status='Booked').all()
    return render_template('staff/trekDetail.html', trek=trek, participants=participants)


@staffBp.route('/treks/<int:trekId>/update', methods=['POST'])
@login_required
@staffRequired
def updateTrek(trekId):
    trek = Trek.query.get_or_404(trekId)
    if trek.staffId != current_user.id:
        abort(403)

    newStatus = request.form.get('status')
    newSlots  = request.form.get('availSlots')

    if newStatus and newStatus in ('Open', 'Closed', 'Completed'):
        trek.status = newStatus

    if newSlots:
        try:
            trek.availSlots = int(newSlots)
        except ValueError:
            flash('Invalid slot count.', 'danger')
            return redirect(url_for('staff.trekDetail', trekId=trekId))

    db.session.commit()
    flash('Trek updated successfully.', 'success')
    return redirect(url_for('staff.trekDetail', trekId=trekId))


@staffBp.route('/treks/<int:trekId>/mark', methods=['POST'])
@login_required
@staffRequired
def markTrek(trekId):
    """Mark a trek as Started (Open) or Completed."""
    trek = Trek.query.get_or_404(trekId)
    if trek.staffId != current_user.id:
        abort(403)

    action = request.form.get('action')
    if action == 'start':
        trek.status = 'Open'
        flash('Trek marked as Started / Open.', 'success')
    elif action == 'complete':
        trek.status = 'Completed'
        # Mark all booked bookings as Completed
        for b in trek.bookings:
            if b.status == 'Booked':
                b.status = 'Completed'
        flash('Trek marked as Completed.', 'success')

    db.session.commit()
    return redirect(url_for('staff.trekDetail', trekId=trekId))


# ── Participant list ──────────────────────────────────────────────────────────
@staffBp.route('/treks/<int:trekId>/participants')
@login_required
@staffRequired
def participants(trekId):
    trek = Trek.query.get_or_404(trekId)
    if trek.staffId != current_user.id:
        abort(403)
    allBookings = Booking.query.filter_by(trekId=trekId).all()
    return render_template('staff/participants.html', trek=trek, bookings=allBookings)
