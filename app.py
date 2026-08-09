from flask import Flask
from flask_login import LoginManager
from config import Config
from models import db, User


def createApp():
    app = Flask(__name__)
    app.config.from_object(Config)

    # ── Initialize extensions ──────────────────────────────────────────────────
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def loadUser(userId):
        return db.session.get(User, int(userId))

    # ── Register blueprints ────────────────────────────────────────────────────
    from routes.auth  import authBp
    from routes.admin import adminBp
    from routes.staff import staffBp
    from routes.user  import userBp

    app.register_blueprint(authBp)
    app.register_blueprint(adminBp,  url_prefix='/admin')
    app.register_blueprint(staffBp,  url_prefix='/staff')
    app.register_blueprint(userBp,   url_prefix='/user')

    # ── Create tables + seed admin ─────────────────────────────────────────────
    with app.app_context():
        import os
        os.makedirs('instance', exist_ok=True)
        db.create_all()
        _seedAdmin()

    return app


def _seedAdmin():
    """Create the default admin account if it doesn't already exist."""
    from models import User
    from werkzeug.security import generate_password_hash

    if not User.query.filter_by(role='admin').first():
        admin = User(
            username      = 'admin',
            email         = 'admin@trek.com',
            pwdHash = generate_password_hash('admin123', method='pbkdf2:sha256'),
            role          = 'admin',
            fullName     = 'System Administrator',
            isApproved   = True,
            isBlacklisted= False,
        )
        db.session.add(admin)
        db.session.commit()
        print('[SEED] Admin account created  →  username: admin  password: admin123')


if __name__ == '__main__':
    app = createApp()
    app.run(debug=True, port=5001)

