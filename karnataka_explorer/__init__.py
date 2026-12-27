"""Karnataka Explorer Flask application."""
from __future__ import annotations

import hmac
import os
import secrets
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

from .database import connect, initialize


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the web application."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE_PATH=os.environ.get("DATABASE_PATH", str(Path(app.instance_path) / "karnataka_explorer.sqlite3")),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false").lower() == "true",
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    initialize(app.config["DATABASE_PATH"])

    def current_session_id() -> str:
        """Return an opaque identifier used to scope a visitor's itinerary."""
        if "trip_id" not in session:
            session["trip_id"] = secrets.token_urlsafe(24)
        return session["trip_id"]

    def valid_csrf() -> bool:
        expected = session.get("csrf_token", "")
        supplied = request.form.get("csrf_token", "")
        return bool(expected and supplied and hmac.compare_digest(expected, supplied))

    @app.context_processor
    def inject_csrf_token() -> dict[str, object]:
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {"csrf_token": session["csrf_token"]}

    @app.get("/")
    def index():
        query = request.args.get("q", "").strip()[:100]
        region = request.args.get("region", "").strip()[:40]
        category = request.args.get("category", "").strip()[:40]
        sql = "SELECT * FROM places WHERE 1 = 1"
        params: list[str] = []
        if query:
            needle = f"%{query}%"
            sql += " AND (name LIKE ? OR district LIKE ? OR summary LIKE ? OR tags LIKE ?)"
            params.extend([needle] * 4)
        if region:
            sql += " AND region = ?"
            params.append(region)
        if category:
            sql += " AND category = ?"
            params.append(category)
        sql += " ORDER BY featured DESC, name COLLATE NOCASE"
        with connect(app.config["DATABASE_PATH"]) as db:
            places = db.execute(sql, params).fetchall()
            regions = [row[0] for row in db.execute("SELECT DISTINCT region FROM places ORDER BY region")]
            categories = [row[0] for row in db.execute("SELECT DISTINCT category FROM places ORDER BY category")]
            total = db.execute("SELECT COUNT(*) FROM places").fetchone()[0]
        return render_template("index.html", places=places, regions=regions, categories=categories,
                               query=query, selected_region=region, selected_category=category, total=total)

    @app.get("/places/<slug>")
    def place_detail(slug: str):
        with connect(app.config["DATABASE_PATH"]) as db:
            place = db.execute("SELECT * FROM places WHERE slug = ?", (slug,)).fetchone()
            planned = False
            if place:
                planned = db.execute("SELECT 1 FROM itinerary_items WHERE session_id = ? AND place_id = ?",
                                     (current_session_id(), place["id"])).fetchone() is not None
        if place is None:
            abort(404)
        return render_template("place.html", place=place, planned=planned)

    @app.get("/itinerary")
    def itinerary():
        with connect(app.config["DATABASE_PATH"]) as db:
            places = db.execute(
                """SELECT p.*, i.added_at FROM itinerary_items i
                   JOIN places p ON p.id = i.place_id
                   WHERE i.session_id = ? ORDER BY i.added_at, p.name""",
                (current_session_id(),),
            ).fetchall()
        return render_template("itinerary.html", places=places)

    @app.post("/itinerary/add/<int:place_id>")
    def add_to_itinerary(place_id: int):
        if not valid_csrf():
            abort(400, description="This form expired. Reload the page and try again.")
        with connect(app.config["DATABASE_PATH"]) as db:
            place = db.execute("SELECT slug FROM places WHERE id = ?", (place_id,)).fetchone()
            if place is None:
                abort(404)
            db.execute("INSERT OR IGNORE INTO itinerary_items (session_id, place_id) VALUES (?, ?)",
                       (current_session_id(), place_id))
        flash("Added to your itinerary.", "success")
        return redirect(url_for("place_detail", slug=place["slug"]))

    @app.post("/itinerary/remove/<int:place_id>")
    def remove_from_itinerary(place_id: int):
        if not valid_csrf():
            abort(400, description="This form expired. Reload the page and try again.")
        with connect(app.config["DATABASE_PATH"]) as db:
            db.execute("DELETE FROM itinerary_items WHERE session_id = ? AND place_id = ?",
                       (current_session_id(), place_id))
        flash("Removed from your itinerary.", "success")
        return redirect(url_for("itinerary"))

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, title="Place not found",
                               message="We couldn't find that destination. Try exploring the full collection."), 404

    @app.errorhandler(400)
    def bad_request(error):
        message = getattr(error, "description", "That request could not be completed.")
        return render_template("error.html", code=400, title="Request could not be completed", message=message), 400

    return app

