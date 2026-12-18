import logging

from flask import Flask, jsonify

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

    app = Flask(__name__)

    initialize_database()

    detection_engine = DetectionEngine()
    manager = MonitoringManager(detection_engine=detection_engine)

    app.extensions["monitoring_manager"] = manager

    app.register_blueprint(api)

    @app.route("/")
    def home():

        return jsonify({
            "project": "Network Intrusion Detection System",
            "status": "running",
            "api": "/api"
        })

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
            