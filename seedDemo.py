"""
One-off script to seed demo staff and trekker users for demonstration.
Run with: python3 seedDemo.py
"""
from werkzeug.security import generate_password_hash
from app import createApp
from models import db, User

DEMO_PASSWORD = 'demo123'

staffUsers = [
    dict(username='rverma',  email='rverma@trek.com',  fullName='Rohit Verma',  contact='9811122233'),
    dict(username='ssingh',  email='ssingh@trek.com',  fullName='Simran Singh', contact='9822233344'),
    dict(username='akhan',   email='akhan@trek.com',   fullName='Aamir Khan',   contact='9833344455'),
]

trekkerUsers = [
    dict(username='pgupta',   email='pgupta@example.com',   fullName='Priya Gupta',    contact='9900011122'),
    dict(username='rmehta',   email='rmehta@example.com',   fullName='Rahul Mehta',    contact='9900022233'),
    dict(username='ndesai',   email='ndesai@example.com',   fullName='Neha Desai',     contact='9900033344'),
    dict(username='ksharma',  email='ksharma@example.com',  fullName='Kunal Sharma',   contact='9900044455'),
    dict(username='areddy',   email='areddy@example.com',   fullName='Ananya Reddy',   contact='9900055566'),
]


def seed():
    app = createApp()
    with app.app_context():
        created = 0

        for data in staffUsers:
            if User.query.filter_by(username=data['username']).first():
                continue
            user = User(
                username=data['username'],
                email=data['email'],
                fullName=data['fullName'],
                contact=data['contact'],
                pwdHash=generate_password_hash(DEMO_PASSWORD, method='pbkdf2:sha256'),
                role='staff',
                isApproved=True,
                isBlacklisted=False,
            )
            db.session.add(user)
            created += 1

        for data in trekkerUsers:
            if User.query.filter_by(username=data['username']).first():
                continue
            user = User(
                username=data['username'],
                email=data['email'],
                fullName=data['fullName'],
                contact=data['contact'],
                pwdHash=generate_password_hash(DEMO_PASSWORD, method='pbkdf2:sha256'),
                role='user',
                isApproved=True,
                isBlacklisted=False,
            )
            db.session.add(user)
            created += 1

        db.session.commit()
        print(f'[SEED] {created} demo user(s) created (password for all: {DEMO_PASSWORD})')


if __name__ == '__main__':
    seed()
