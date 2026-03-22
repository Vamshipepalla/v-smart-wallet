import os
from urllib.parse import quote_plus
from flask import Flask
from dotenv import load_dotenv
from backend.extensions import db, login_manager, mail, csrf

load_dotenv()


def create_app():
    app = Flask(
        __name__,
        template_folder='../frontend/templates',   # frontend/templates/
        static_folder='../frontend/static'         # frontend/static/
    )

    # ── Secret key ───────────────────────────────────────────────────────────
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'vsw-dev-secret-change-me')

    # ── Database (MySQL only) ─────────────────────────────────────────────────
    _password = quote_plus(os.getenv('MYSQL_PASSWORD', ''))
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        f"mysql+pymysql://{os.getenv('MYSQL_USER','root')}:"
        f"{_password}@"
        f"{os.getenv('MYSQL_HOST','localhost')}:"
        f"{os.getenv('MYSQL_PORT','3306')}/"
        f"{os.getenv('MYSQL_DB','virtual_smart_wallet')}"
    )
    print('[DB] MySQL')

    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # ── Mail ─────────────────────────────────────────────────────────────────
    app.config['MAIL_SERVER']         = os.getenv('MAIL_SERVER',  'smtp.gmail.com')
    app.config['MAIL_PORT']           = int(os.getenv('MAIL_PORT', 587))
    app.config['MAIL_USE_TLS']        = os.getenv('MAIL_USE_TLS', 'True') == 'True'
    app.config['MAIL_USERNAME']       = os.getenv('MAIL_USERNAME')
    app.config['MAIL_PASSWORD']       = os.getenv('MAIL_PASSWORD')
    app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER')

    # ── Init extensions ───────────────────────────────────────────────────────
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)

    login_manager.login_view              = 'auth.login'
    login_manager.login_message           = 'Please log in to access this page.'
    login_manager.login_message_category  = 'warning'

    # ── Blueprints ────────────────────────────────────────────────────────────
    from backend.routes.auth       import auth_bp
    from backend.routes.dashboard  import dashboard_bp
    from backend.routes.income     import income_bp
    from backend.routes.expenses   import expenses_bp
    from backend.routes.accounts   import accounts_bp
    from backend.routes.categories import categories_bp
    from backend.routes.budget     import budget_bp
    from backend.routes.analytics  import analytics_bp
    from backend.routes.reports    import reports_bp
    from backend.routes.settings   import settings_bp
    from backend.routes.chatbot    import chatbot_bp

    app.register_blueprint(auth_bp,       url_prefix='/auth')
    app.register_blueprint(dashboard_bp,  url_prefix='/')
    app.register_blueprint(income_bp,     url_prefix='/income')
    app.register_blueprint(expenses_bp,   url_prefix='/expenses')
    app.register_blueprint(accounts_bp,   url_prefix='/accounts')
    app.register_blueprint(categories_bp, url_prefix='/categories')
    app.register_blueprint(budget_bp,     url_prefix='/budget')
    app.register_blueprint(analytics_bp,  url_prefix='/analytics')
    app.register_blueprint(reports_bp,    url_prefix='/reports')
    app.register_blueprint(settings_bp,   url_prefix='/settings')
    app.register_blueprint(chatbot_bp,    url_prefix='/chatbot')

    # ── Create tables on startup ──────────────────────────────────────────────
    with app.app_context():
        db.create_all()
        print('[DB] Tables ready ✓')

    return app