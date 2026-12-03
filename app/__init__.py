"""Northbridge Health patient portal (fictional demo, synthetic data only)."""

import logging
import os
import sys

from flask import Flask, render_template

from . import db


def _configure_logging() -> None:
    root = logging.getLogger()
    if not any(getattr(h, "_northbridge", False) for h in root.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        handler._northbridge = True
        root.addHandler(handler)
    root.setLevel(logging.INFO)


def create_app(test_config=None):
    _configure_logging()
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        # Dev-only fallback; set NORTHBRIDGE_SECRET_KEY outside local demos.
        SECRET_KEY=os.environ.get("NORTHBRIDGE_SECRET_KEY", "dev-only-change-me"),
        DATABASE=os.path.join(app.instance_path, "northbridge.sqlite"),
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)

    from .routes import bp

    app.register_blueprint(bp)

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="You do not have access to this page."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="We couldn't find that page."), 404

    with app.app_context():
        db.ensure_db()

    return app
