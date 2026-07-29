from flask import Flask
from app.config import get_config
from app.extensions import db, migrate, login_manager, cors
from app.models import user, poll, vote, prediction, audit_log  # register models


def create_app(config_name=None):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_object(get_config(config_name))

    # Init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.polls import polls_bp
    from app.routes.voting import voting_bp
    from app.routes.admin import admin_bp
    from app.routes.prediction import prediction_bp
    from app.routes.analytics import analytics_bp
    from app.routes.genai import genai_bp
    from app.routes.s3 import s3_bp
    from app.routes.ml import ml_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(polls_bp)
    app.register_blueprint(voting_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(prediction_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(genai_bp)
    app.register_blueprint(s3_bp)
    app.register_blueprint(ml_bp)

    # Page routes (serve HTML templates)
    from app.routes.pages import pages_bp
    app.register_blueprint(pages_bp)

    # Setup login manager
    login_manager.login_view = "pages.login_page"
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))

    return app
