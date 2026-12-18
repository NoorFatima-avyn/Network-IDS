import logging
from pathlib import Path

from flask import Flask, jsonify, render_template

from config import BACKEND
from database.database import initialize_database
from backend.routes import api
from backend.monitoring import MonitoringManager
from detection.detection_engine import DetectionEngine


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)


def create_app():
    project_dir = Path(__file__).resolve().parent

    app = Flask(
        __name__,
        template_folder=str(project_dir / "frontend" / "templates"),
        static_folder=str(project_dir / "frontend" / "static")
    )

    initialize_database()

    detection_engine = DetectionEngine()
    manager = MonitoringManager(detection_engine=detection_engine)

    app.extensions["monitoring_manager"] = manager

    app.register_blueprint(api)

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "error": "Resource not found."
        }), 404

    return app


app = create_app()


if __name__ == "__main__":
    manager = app.extensions["monitoring_manager"]

    try:
        app.run(
            host=BACKEND["host"],
            port=BACKEND["port"],
            debug=False,
            use_reloader=False
        )

    finally:
        if not manager.stop():
            logging.critical(
                "Application shutdown incomplete. "
                "Backend worker is still processing pending data."
            )
