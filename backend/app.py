"""Nebula Mission Control backend.

Tier 2 of the application: a small Flask API backed by MySQL in Docker /
Kubernetes. SQLite is supported only so unit tests and GitHub Actions can run
without starting MySQL.
"""

from __future__ import annotations

import os
import sqlite3
import time
from datetime import date
from typing import Any

from flask import Flask, Response, jsonify, request

DESTINATIONS = {
    "Low Earth Orbit": 42,
    "Moon": 68,
    "Mars": 84,
    "Europa": 93,
    "Titan": 97,
    "Deep Space": 99,
}
PRIORITIES = {"Low", "Medium", "High", "Critical"}
STATUSES = {"Planning", "In Transit", "Orbiting", "Completed", "Delayed"}

SEED_MISSIONS = [
    (
        "Aurora Relay",
        "NSV Aurora",
        "Low Earth Orbit",
        "Commander Ayesha Khan",
        "Deploy a resilient communications relay for remote research stations.",
        "High",
        "Orbiting",
        78,
        "2026-12-18",
    ),
    (
        "Crimson Horizon",
        "NSV Horizon",
        "Mars",
        "Commander Daniel Reyes",
        "Map subsurface water deposits near the equator before crew arrival.",
        "Critical",
        "In Transit",
        46,
        "2026-11-02",
    ),
    (
        "Silent Ocean",
        "NSV Abyss",
        "Europa",
        "Commander Mei Chen",
        "Listen for movement beneath Europa's ice and sample plume chemistry.",
        "High",
        "Planning",
        18,
        "2027-03-14",
    ),
    (
        "Golden Meridian",
        "NSV Meridian",
        "Moon",
        "Commander Omar Farouk",
        "Establish a navigation beacon network around the lunar south pole.",
        "Medium",
        "Completed",
        100,
        "2026-08-21",
    ),
]


class Database:
    def __init__(self, config: dict[str, Any]):
        self.engine = config["DB_ENGINE"].lower()
        self.config = config
        self.placeholder = "?" if self.engine == "sqlite" else "%s"

    def connect(self):
        if self.engine == "sqlite":
            connection = sqlite3.connect(self.config["SQLITE_PATH"])
            connection.row_factory = sqlite3.Row
            return connection

        import pymysql
        from pymysql.cursors import DictCursor

        return pymysql.connect(
            host=self.config["DB_HOST"],
            port=int(self.config["DB_PORT"]),
            user=self.config["DB_USER"],
            password=self.config["DB_PASSWORD"],
            database=self.config["DB_NAME"],
            cursorclass=DictCursor,
            autocommit=False,
            connect_timeout=5,
        )

    def execute(self, query: str, params: tuple = (), *, fetch: str | None = None):
        connection = self.connect()
        try:
            cursor = connection.cursor()
            cursor.execute(query, params)
            if fetch == "one":
                row = cursor.fetchone()
                result = dict(row) if row else None
            elif fetch == "all":
                result = [dict(row) for row in cursor.fetchall()]
            else:
                result = cursor.lastrowid
            connection.commit()
            return result
        finally:
            connection.close()

    def initialise(self) -> None:
        if self.engine == "sqlite":
            create_table = """
                CREATE TABLE IF NOT EXISTS missions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(120) NOT NULL UNIQUE,
                    spacecraft VARCHAR(120) NOT NULL,
                    destination VARCHAR(60) NOT NULL,
                    commander VARCHAR(120) NOT NULL,
                    objective TEXT NOT NULL,
                    priority VARCHAR(20) NOT NULL,
                    status VARCHAR(30) NOT NULL,
                    progress INTEGER NOT NULL DEFAULT 0,
                    launch_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
        else:
            create_table = """
                CREATE TABLE IF NOT EXISTS missions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(120) NOT NULL UNIQUE,
                    spacecraft VARCHAR(120) NOT NULL,
                    destination VARCHAR(60) NOT NULL,
                    commander VARCHAR(120) NOT NULL,
                    objective TEXT NOT NULL,
                    priority VARCHAR(20) NOT NULL,
                    status VARCHAR(30) NOT NULL,
                    progress INT NOT NULL DEFAULT 0,
                    launch_date DATE NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """

        last_error: Exception | None = None
        for _ in range(30):
            try:
                self.execute(create_table)
                break
            except Exception as exc:  # Database may still be starting.
                last_error = exc
                time.sleep(2)
        else:
            raise RuntimeError(f"Database did not become ready: {last_error}")

        if str(self.config.get("SEED_DATA", "true")).lower() == "true":
            count = self.execute("SELECT COUNT(*) AS total FROM missions", fetch="one")
            if count and count["total"] == 0:
                p = self.placeholder
                insert = f"""
                    INSERT INTO missions
                        (name, spacecraft, destination, commander, objective,
                         priority, status, progress, launch_date)
                    VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})
                """
                for mission in SEED_MISSIONS:
                    self.execute(insert, mission)


def enrich_mission(mission: dict[str, Any]) -> dict[str, Any]:
    """Add presentation-friendly telemetry calculated by the backend."""
    mission = dict(mission)
    progress = int(mission["progress"])
    distance_factor = DESTINATIONS.get(mission["destination"], 75)
    mission["signal_strength"] = max(8, min(99, 105 - distance_factor + progress // 4))

    if mission["status"] == "Completed":
        mission["risk_level"] = "Nominal"
    elif mission["priority"] == "Critical" and progress < 50:
        mission["risk_level"] = "Elevated"
    elif mission["status"] == "Delayed":
        mission["risk_level"] = "Watch"
    else:
        mission["risk_level"] = "Nominal"

    if mission.get("launch_date") is not None:
        mission["launch_date"] = str(mission["launch_date"])
    if mission.get("created_at") is not None:
        mission["created_at"] = str(mission["created_at"])
    if mission.get("updated_at") is not None:
        mission["updated_at"] = str(mission["updated_at"])
    return mission


def validate_mission(data: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    required = ["name", "spacecraft", "destination", "commander", "objective"]
    cleaned = {key: str(data.get(key, "")).strip() for key in required}

    for key in required:
        if not cleaned[key]:
            return None, f"{key.replace('_', ' ').title()} is required."
        if len(cleaned[key]) > (500 if key == "objective" else 120):
            return None, f"{key.replace('_', ' ').title()} is too long."

    if cleaned["destination"] not in DESTINATIONS:
        return None, "Choose a valid destination."

    priority = str(data.get("priority", "Medium")).strip().title()
    if priority not in PRIORITIES:
        return None, "Choose a valid priority."

    status = str(data.get("status", "Planning")).strip().title()
    if status not in STATUSES:
        return None, "Choose a valid status."

    try:
        progress = int(data.get("progress", 0))
    except (TypeError, ValueError):
        return None, "Progress must be a number between 0 and 100."
    if not 0 <= progress <= 100:
        return None, "Progress must be between 0 and 100."
    if progress == 100:
        status = "Completed"

    launch_date = str(data.get("launch_date", "")).strip() or None
    if launch_date:
        try:
            date.fromisoformat(launch_date)
        except ValueError:
            return None, "Launch date must use YYYY-MM-DD format."

    cleaned.update(
        priority=priority,
        status=status,
        progress=progress,
        launch_date=launch_date,
    )
    return cleaned, None


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        DB_ENGINE=os.getenv("DB_ENGINE", "mysql"),
        DB_HOST=os.getenv("DB_HOST", "db"),
        DB_PORT=os.getenv("DB_PORT", "3306"),
        DB_NAME=os.getenv("DB_NAME", "nebula"),
        DB_USER=os.getenv("DB_USER", "nebula_user"),
        DB_PASSWORD=os.getenv("DB_PASSWORD", "nebula_password"),
        SQLITE_PATH=os.getenv("SQLITE_PATH", "/tmp/nebula-test.db"),
        SEED_DATA=os.getenv("SEED_DATA", "true"),
    )
    if test_config:
        app.config.update(test_config)

    db = Database(app.config)
    db.initialise()
    p = db.placeholder

    @app.get("/api/health")
    def health():
        try:
            db.execute("SELECT 1 AS ok", fetch="one")
        except Exception:
            return jsonify(status="degraded", database="unavailable"), 503
        return jsonify(
            status="healthy",
            service="nebula-backend",
            database="connected",
            tier="backend",
        )

    @app.get("/api/missions")
    def list_missions():
        search = request.args.get("search", "").strip()
        status = request.args.get("status", "").strip().title()
        query = "SELECT * FROM missions"
        conditions: list[str] = []
        params: list[Any] = []

        if search:
            like = f"%{search}%"
            conditions.append(
                f"(name LIKE {p} OR spacecraft LIKE {p} OR commander LIKE {p} "
                f"OR destination LIKE {p})"
            )
            params.extend([like, like, like, like])
        if status and status != "All":
            if status not in STATUSES:
                return jsonify(error="Invalid status filter."), 400
            conditions.append(f"status = {p}")
            params.append(status)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY created_at DESC, id DESC"

        missions = db.execute(query, tuple(params), fetch="all")
        return jsonify(missions=[enrich_mission(mission) for mission in missions])

    @app.post("/api/missions")
    def create_mission():
        mission, error = validate_mission(request.get_json(silent=True) or {})
        if error:
            return jsonify(error=error), 400

        try:
            mission_id = db.execute(
                f"""
                INSERT INTO missions
                    (name, spacecraft, destination, commander, objective,
                     priority, status, progress, launch_date)
                VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})
                """,
                (
                    mission["name"],
                    mission["spacecraft"],
                    mission["destination"],
                    mission["commander"],
                    mission["objective"],
                    mission["priority"],
                    mission["status"],
                    mission["progress"],
                    mission["launch_date"],
                ),
            )
        except Exception as exc:
            if "unique" in str(exc).lower() or "duplicate" in str(exc).lower():
                return jsonify(error="A mission with that name already exists."), 409
            raise

        created = db.execute(
            f"SELECT * FROM missions WHERE id = {p}", (mission_id,), fetch="one"
        )
        return jsonify(mission=enrich_mission(created)), 201

    @app.patch("/api/missions/<int:mission_id>")
    def update_mission(mission_id: int):
        existing = db.execute(
            f"SELECT * FROM missions WHERE id = {p}", (mission_id,), fetch="one"
        )
        if not existing:
            return jsonify(error="Mission not found."), 404

        data = request.get_json(silent=True) or {}
        progress = existing["progress"]
        status = existing["status"]

        if "progress" in data:
            try:
                progress = int(data["progress"])
            except (TypeError, ValueError):
                return jsonify(error="Progress must be a number between 0 and 100."), 400
            if not 0 <= progress <= 100:
                return jsonify(error="Progress must be between 0 and 100."), 400

        if "status" in data:
            status = str(data["status"]).strip().title()
            if status not in STATUSES:
                return jsonify(error="Choose a valid status."), 400

        if progress == 100:
            status = "Completed"
        elif status == "Completed" and progress < 100:
            progress = 100

        db.execute(
            f"""
            UPDATE missions
            SET progress = {p}, status = {p}, updated_at = CURRENT_TIMESTAMP
            WHERE id = {p}
            """,
            (progress, status, mission_id),
        )
        updated = db.execute(
            f"SELECT * FROM missions WHERE id = {p}", (mission_id,), fetch="one"
        )
        return jsonify(mission=enrich_mission(updated))

    @app.delete("/api/missions/<int:mission_id>")
    def delete_mission(mission_id: int):
        existing = db.execute(
            f"SELECT id FROM missions WHERE id = {p}", (mission_id,), fetch="one"
        )
        if not existing:
            return jsonify(error="Mission not found."), 404
        db.execute(f"DELETE FROM missions WHERE id = {p}", (mission_id,))
        return jsonify(message="Mission removed from the operations board.")

    @app.get("/api/stats")
    def stats():
        rows = db.execute(
            "SELECT status, priority, progress FROM missions", fetch="all"
        )
        total = len(rows)
        return jsonify(
            total_missions=total,
            active_missions=sum(row["status"] != "Completed" for row in rows),
            completed_missions=sum(row["status"] == "Completed" for row in rows),
            critical_missions=sum(row["priority"] == "Critical" for row in rows),
            average_progress=round(
                sum(int(row["progress"]) for row in rows) / total
            )
            if total
            else 0,
        )

    @app.get("/metrics")
    def metrics():
        """Prometheus-compatible metrics for the later monitoring stage."""
        rows = db.execute(
            "SELECT status, COUNT(*) AS total FROM missions GROUP BY status",
            fetch="all",
        )
        lines = [
            "# HELP nebula_app_up Whether the Nebula backend is running.",
            "# TYPE nebula_app_up gauge",
            "nebula_app_up 1",
            "# HELP nebula_missions_total Missions grouped by status.",
            "# TYPE nebula_missions_total gauge",
        ]
        for row in rows:
            lines.append(
                f'nebula_missions_total{{status="{row["status"]}"}} {row["total"]}'
            )
        return Response("\n".join(lines) + "\n", mimetype="text/plain")

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify(error="Route not found."), 404

    return app


app = None if os.getenv("SKIP_GLOBAL_APP") == "1" else create_app()

if __name__ == "__main__":
    (app or create_app()).run(host="0.0.0.0", port=5000)
