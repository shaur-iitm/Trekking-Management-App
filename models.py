from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, timezone

db = SQLAlchemy()


def utcNow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    """
    Unified user table for admin, trek staff, and trekkers.
    role: 'admin' | 'staff' | 'user'
    """
    __tablename__ = 'user'

    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    pwdHash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20),  nullable=False, default='user')  # admin / staff / user
    fullName     = db.Column(db.String(120))
    contact       = db.Column(db.String(20))
    isBlacklisted = db.Column(db.Boolean, default=False)
    isApproved   = db.Column(db.Boolean, default=True)   # staff approval flag (False until admin approves)
    createdAt    = db.Column(db.DateTime, default=utcNow)

    # Relationships
    bookings      = db.relationship('Booking', foreign_keys='Booking.userId', backref='trekker', lazy=True)
    myTreks = db.relationship('Trek', foreign_keys='Trek.staffId', backref='staffMember', lazy=True)

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class Trek(db.Model):
    """
    Represents a trekking event.
    status: Pending | Approved | Open | Closed | Completed
    difficulty: Easy | Moderate | Hard
    """
    __tablename__ = 'trek'

    id                = db.Column(db.Integer, primary_key=True)
    name              = db.Column(db.String(120), nullable=False)
    location          = db.Column(db.String(120), nullable=False)
    difficulty        = db.Column(db.String(20),  nullable=False)  # Easy / Moderate / Hard
    durationDays     = db.Column(db.Integer,     nullable=False)
    availSlots   = db.Column(db.Integer,     nullable=False, default=10)
    totalSlots       = db.Column(db.Integer,     nullable=False, default=10)  # for reference
    staffId = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    status            = db.Column(db.String(20),  nullable=False, default='Pending')
    startDate        = db.Column(db.Date,  nullable=True)
    endDate          = db.Column(db.Date,  nullable=True)
    description       = db.Column(db.Text)
    createdAt        = db.Column(db.DateTime, default=utcNow)

    # Relationships
    bookings = db.relationship('Booking', backref='trek', lazy=True, cascade='all, delete-orphan')

    @property
    def bookedCount(self):
        return Booking.query.filter_by(trekId=self.id, status='Booked').count()

    def __repr__(self):
        return f'<Trek {self.name}>'


class Booking(db.Model):
    """
    Records each booking a user makes for a trek.
    status: Booked | Cancelled | Completed
    Bookings are never deleted — only status changes.
    """
    __tablename__ = 'booking'

    id           = db.Column(db.Integer, primary_key=True)
    userId      = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    trekId      = db.Column(db.Integer, db.ForeignKey('trek.id'), nullable=False)
    bookingDate = db.Column(db.DateTime, default=utcNow)
    status       = db.Column(db.String(20), nullable=False, default='Booked')  # Booked / Cancelled / Completed

    def __repr__(self):
        return f'<Booking user={self.userId} trek={self.trekId} status={self.status}>'

