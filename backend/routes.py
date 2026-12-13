from flask import Blueprint, jsonify, request, current_app

from database.database import (
    get_packets,
    get_alerts,
    get_events,
    get_traffic_history,
)

api = Blueprint("api", __name__, url_prefix="/api")


def get_manager():
    return current_app.extensions.get("monitoring_manager")


@api.route("/status", methods=["GET"])
def status():
    manager = get_manager()

    if manager is None:
        return jsonify({
            "status": "stopped",
            "capture_errors": 0,
            "detection_errors": 0,
            "message": "Monitoring manager is not connected."
        })

    return jsonify(manager.get_status())


@api.route("/monitor/start", methods=["POST"])
def start_monitoring():
    manager = get_manager()

    if manager is None:
        return jsonify({
            "success": False,
            "message": "Monitoring manager is not connected."
        }), 503

    try:
        result = manager.start()

        return jsonify({
            "success": result,
            "message": "Monitoring started."
        })

    except Exception as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 500


@api.route("/monitor/stop", methods=["POST"])
def stop_monitoring():
    manager = get_manager()

    if manager is None:
        return jsonify({
            "success": False,
            "message": "Monitoring manager is not connected."
        }), 503

    try:
        result = manager.stop()

        if not result:
            return jsonify({
                "success": False,
                "status": "stopping",
                "message": "Shutdown is incomplete."
            }), 504

        return jsonify({
            "success": True,
            "status": "stopped",
            "message": "Monitoring stopped successfully."
        })

    except Exception as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 500


@api.route("/packets", methods=["GET"])
def packets():
    try:
        limit = min(max(request.args.get("limit", 100, type=int), 1), 500)
        offset = max(request.args.get("offset", 0, type=int), 0)

        protocol = request.args.get("protocol")
        direction = request.args.get("direction")

        if protocol and protocol.upper() not in ("TCP", "UDP", "ICMP"):
            return jsonify({"error": "Invalid protocol."}), 400

        if direction and direction.lower() not in (
            "incoming", "outgoing", "other"
        ):
            return jsonify({"error": "Invalid direction."}), 400

        results = get_packets(
            limit=limit,
            offset=offset,
            protocol=protocol.upper() if protocol else None,
            direction=direction.lower() if direction else None
        )

        return jsonify({
            "success": True,
            "count": len(results),
            "packets": results
        })

    except Exception as error:
        return jsonify({"error": str(error)}), 500


@api.route("/alerts", methods=["GET"])
def alerts():
    try:
        limit = min(max(request.args.get("limit", 50, type=int), 1), 500)
        offset = max(request.args.get("offset", 0, type=int), 0)

        severity = request.args.get("severity")

        if severity and severity not in ("Low", "Medium", "High"):
            return jsonify({"error": "Invalid severity."}), 400

        results = get_alerts(
            limit=limit,
            offset=offset,
            severity=severity
        )

        return jsonify({
            "success": True,
            "count": len(results),
            "alerts": results
        })

    except Exception as error:
        return jsonify({"error": str(error)}), 500


@api.route("/events", methods=["GET"])
def events():
    try:
        limit = min(max(request.args.get("limit", 25, type=int), 1), 200)
        offset = max(request.args.get("offset", 0, type=int), 0)
        search = request.args.get("search")

        results = get_events(
            limit=limit,
            offset=offset,
            search=search
        )

        return jsonify({
            "success": True,
            "count": len(results),
            "events": results
        })

    except Exception as error:
        return jsonify({"error": str(error)}), 500


@api.route("/stats/history", methods=["GET"])
def stats_history():
    try:
        minutes = min(
            max(request.args.get("minutes", 60, type=int), 1),
            1440
        )

        results = get_traffic_history(minutes=minutes)

        return jsonify({
            "success": True,
            "count": len(results),
            "history": results
        })

    except Exception as error:
        return jsonify({"error": str(error)}), 500


@api.route("/stats", methods=["GET"])
def stats():
    manager = get_manager()

    if manager is None:
        return jsonify({
            "total_packets": 0,
            "protocol_distribution": {
                "TCP": 0,
                "UDP": 0,
                "ICMP": 0
            },
            "direction": {
                "incoming": 0,
                "outgoing": 0,
                "other": 0
            },
            "packets_per_second": 0,
            "top_sources": []
        })

    return jsonify(manager.get_stats())