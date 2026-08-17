import logging
import os
from pathlib import Path

from flask import Flask, jsonify, render_template

from config import Config
from models.database import db, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    for d in [Config.UPLOAD_DIR, Config.OUTPUT_DIR, Config.REGULATIONS_DIR, Config.BOUNDARIES_DIR]:
        Path(d).mkdir(parents=True, exist_ok=True)

    db.init_app(app)

    from api.boundaries import boundaries_bp
    from api.decisions import decisions_bp
    from api.events import events_bp
    from api.health import health_bp
    from api.regulations import regulations_bp
    from api.replay import replay_bp
    from api.vessels import vessels_bp

    app.register_blueprint(events_bp)
    app.register_blueprint(replay_bp)
    app.register_blueprint(vessels_bp)
    app.register_blueprint(boundaries_bp)
    app.register_blueprint(decisions_bp)
    app.register_blueprint(regulations_bp)
    app.register_blueprint(health_bp)

    @app.route("/")
    def index():
        return render_template(
            "dashboard.html",
            google_maps_api_key=Config.GOOGLE_MAPS_API_KEY,
        )

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Resource not found"}}), 404

    @app.errorhandler(500)
    def server_error(e):
        logger.exception("Internal server error")
        return jsonify({"success": False, "error": {"code": "SERVER_ERROR", "message": "Internal server error"}}), 500

    with app.app_context():
        import models.ai_cache  # noqa: F401
        import models.audit  # noqa: F401
        import models.boundary  # noqa: F401
        import models.boundary_rule  # noqa: F401
        import models.decision  # noqa: F401
        import models.regulation  # noqa: F401
        import models.regulatory_chunk  # noqa: F401
        import models.replay  # noqa: F401
        import models.telemetry  # noqa: F401
        import models.vessel  # noqa: F401

        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=os.getenv("FLASK_DEBUG", "1") == "1")
