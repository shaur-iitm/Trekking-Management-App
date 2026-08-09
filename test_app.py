import unittest
from datetime import date, datetime
from werkzeug.security import generate_password_hash
from app import createApp
from models import db, User, Trek, Booking

class TrekAppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = createApp()
        self.app.config['TESTING'] = True
        # Use an in-memory SQLite database for fast, isolated tests
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_admin_seeding(self):
        with self.app.app_context():
            admin = User.query.filter_by(username='admin').first()
            self.assertIsNotNone(admin)
            self.assertEqual(admin.role, 'admin')

    def test_user_registration_and_login(self):
        # Register a user
        response = self.client.post('/register', data={
            'username': 'trekker1',
            'email': 'trekker1@trek.com',
            'fullName': 'Trekker One',
            'contact': '9876543210',
            'password': 'password123',
            'role': 'user'
        }, follow_redirects=True)
        self.assertIn(b'Account created! Please log in.', response.data)

        # Login as user
        response = self.client.post('/login', data={
            'username': 'trekker1',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertIn(b'Welcome back, Trekker One!', response.data)
        self.assertIn(b'EXPLORE TREKS', response.data)

    def test_staff_registration_approval_flow(self):
        # Register staff
        response = self.client.post('/register', data={
            'username': 'staff1',
            'email': 'staff1@trek.com',
            'fullName': 'Staff One',
            'contact': '1234567890',
            'password': 'password123',
            'role': 'staff'
        }, follow_redirects=True)
        self.assertIn(b'Staff account created! Wait for admin approval before logging in.', response.data)

        # Try to login before approval
        response = self.client.post('/login', data={
            'username': 'staff1',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertIn(b'Your staff account is pending admin approval.', response.data)

        # Approve staff via admin session
        with self.app.app_context():
            staff = User.query.filter_by(username='staff1').first()
            self.assertFalse(staff.isApproved)
            staff.isApproved = True
            db.session.commit()

        # Login again as approved staff
        response = self.client.post('/login', data={
            'username': 'staff1',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertIn(b'Welcome back, Staff One!', response.data)

    def test_trek_crud_and_booking_workflow(self):
        # Login as admin
        self.client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        # Create a trek
        with self.app.app_context():
            trek = Trek(
                name='Himalayan Pass',
                location='Himachal',
                difficulty='Moderate',
                durationDays=5,
                availSlots=2,
                totalSlots=2,
                status='Pending'
            )
            db.session.add(trek)
            db.session.commit()

            # Assign staff member
            staff = User(
                username='staffMember',
                email='staffMember@trek.com',
                pwdHash=generate_password_hash('password123', method='pbkdf2:sha256'),
                role='staff',
                isApproved=True
            )
            db.session.add(staff)
            db.session.commit()

            trek.staffId = staff.id
            db.session.commit()

        # Check booking logic: trek status must be 'Open' to book
        with self.app.app_context():
            trek = Trek.query.filter_by(name='Himalayan Pass').first()
            trekker = User(
                username='trekker2',
                email='trekker2@trek.com',
                pwdHash=generate_password_hash('password123', method='pbkdf2:sha256'),
                role='user'
            )
            db.session.add(trekker)
            db.session.commit()

        # Try to book when trek status is 'Pending'
        # Log in as trekker2
        self.client.get('/logout', follow_redirects=True)
        self.client.post('/login', data={'username': 'trekker2', 'password': 'password123'})
        response = self.client.post(f'/user/book/1', follow_redirects=True)
        self.assertIn(b'This trek is not open for booking.', response.data)

        # Open the trek (Staff changes status to Open)
        with self.app.app_context():
            trek = db.session.get(Trek, 1)
            trek.status = 'Open'
            db.session.commit()

        # Book the trek successfully
        response = self.client.post(f'/user/book/1', follow_redirects=True)
        self.assertIn(b'Successfully booked &#34;Himalayan Pass&#34;!', response.data)

        with self.app.app_context():
            # Available slots should be 1 now
            trek = db.session.get(Trek, 1)
            self.assertEqual(trek.availSlots, 1)
            trekker_user = User.query.filter_by(username='trekker2').first()
            booking = Booking.query.filter_by(userId=trekker_user.id, trekId=trek.id).first()
            self.assertIsNotNone(booking)
            self.assertEqual(booking.status, 'Booked')

        # Add another user to book the last slot
        with self.app.app_context():
            trekker3 = User(
                username='trekker3',
                email='trekker3@trek.com',
                pwdHash=generate_password_hash('password123', method='pbkdf2:sha256'),
                role='user'
            )
            db.session.add(trekker3)
            db.session.commit()

        self.client.get('/logout', follow_redirects=True)
        self.client.post('/login', data={'username': 'trekker3', 'password': 'password123'})
        response = self.client.post(f'/user/book/1', follow_redirects=True)
        self.assertIn(b'Successfully booked &#34;Himalayan Pass&#34;!', response.data)

        with self.app.app_context():
            trek = db.session.get(Trek, 1)
            self.assertEqual(trek.availSlots, 0)

        # Add 4th user, try to book when 0 slots available (overbooking prevention)
        with self.app.app_context():
            trekker4 = User(
                username='trekker4',
                email='trekker4@trek.com',
                pwdHash=generate_password_hash('password123', method='pbkdf2:sha256'),
                role='user'
            )
            db.session.add(trekker4)
            db.session.commit()

        self.client.get('/logout', follow_redirects=True)
        self.client.post('/login', data={'username': 'trekker4', 'password': 'password123'})
        response = self.client.post(f'/user/book/1', follow_redirects=True)
        self.assertIn(b'No slots remaining for this trek.', response.data)

if __name__ == '__main__':
    unittest.main()
