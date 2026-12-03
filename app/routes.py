import functools
import logging
from datetime import datetime, timezone

from flask import (
    Blueprint,
    abort,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .db import get_db

log = logging.getLogger("northbridge.portal")

bp = Blueprint("portal", __name__)


def _load_user():
    role = session.get("role")
    user_id = session.get("user_id")
    if role == "patient":
        row = get_db().execute("SELECT id, name FROM patients WHERE id = ?", (user_id,)).fetchone()
    elif role == "clinician":
        row = get_db().execute("SELECT id, name FROM clinicians WHERE id = ?", (user_id,)).fetchone()
    else:
        return None
    if row is None:
        session.clear()
        return None
    return {"id": row["id"], "name": row["name"], "role": role}


@bp.before_app_request
def load_current_user():
    g.user = _load_user()


def role_required(role):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("portal.index"))
            if g.user["role"] != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def _audit_results(db, results, action):
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db.executemany(
        """
        INSERT INTO audit_events
            (timestamp, actor_id, actor_role, action, patient_id, result_id)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            (
                timestamp,
                g.user["id"],
                g.user["role"],
                action,
                result["patient_id"],
                result["id"],
            )
            for result in results
        ],
    )
    db.commit()


@bp.get("/")
def index():
    db = get_db()
    patients = db.execute("SELECT id, name FROM patients ORDER BY id").fetchall()
    clinicians = db.execute("SELECT id, name, specialty FROM clinicians ORDER BY id").fetchall()
    return render_template("index.html", patients=patients, clinicians=clinicians)


@bp.post("/demo/sign-in")
def demo_sign_in():
    role, _, raw_id = request.form.get("identity", "").partition(":")
    if role not in ("patient", "clinician") or not raw_id.isdigit():
        abort(400)
    user_id = int(raw_id)
    if role == "patient":
        exists = get_db().execute("SELECT 1 FROM patients WHERE id = ?", (user_id,)).fetchone()
    else:
        exists = get_db().execute("SELECT 1 FROM clinicians WHERE id = ?", (user_id,)).fetchone()
    if exists is None:
        abort(400)
    session.clear()
    session["role"] = role
    session["user_id"] = user_id
    log.info("demo sign-in role=%s user_id=%s", role, user_id)
    if role == "clinician":
        return redirect(url_for("portal.clinician_results"))
    return redirect(url_for("portal.index"))


@bp.post("/demo/sign-out")
def demo_sign_out():
    session.clear()
    return redirect(url_for("portal.index"))


@bp.get("/clinician/results")
@role_required("clinician")
def clinician_results():
    db = get_db()
    results = db.execute(
        """
        SELECT r.id, r.patient_id, p.name AS patient_name, p.mrn, r.test_name, r.value,
               r.unit, r.reference_range, r.collected_at, r.status, r.released_at,
               c.name AS released_by_name
        FROM lab_results r
        JOIN patients p ON p.id = r.patient_id
        LEFT JOIN clinicians c ON c.id = r.released_by
        ORDER BY r.status, r.collected_at DESC, r.id
        """
    ).fetchall()
    _audit_results(db, results, "view")
    log.info("clinician_id=%s listed lab results count=%d", g.user["id"], len(results))
    return render_template("clinician_results.html", results=results)


@bp.get("/my/results")
@role_required("patient")
def my_results():
    db = get_db()
    results = db.execute(
        """
        SELECT id, patient_id, test_name, value, unit, reference_range,
               collected_at, released_at
        FROM lab_results
        WHERE patient_id = ? AND status = 'released'
        ORDER BY collected_at DESC, id
        """,
        (g.user["id"],),
    ).fetchall()
    pending = db.execute(
        """
        SELECT id, patient_id
        FROM lab_results
        WHERE patient_id = ? AND status = 'pending_review'
        """,
        (g.user["id"],),
    ).fetchall()
    _audit_results(db, [*results, *pending], "view")
    return render_template(
        "my_results.html", results=results, pending_count=len(pending)
    )


@bp.get("/my/results/<int:result_id>")
@role_required("patient")
def my_result_detail(result_id):
    db = get_db()
    result = db.execute(
        """
        SELECT id, patient_id, test_name, value, unit, reference_range,
               collected_at, released_at
        FROM lab_results
        WHERE id = ? AND patient_id = ? AND status = 'released'
        """,
        (result_id, g.user["id"]),
    ).fetchone()
    if result is None:
        abort(404)
    _audit_results(db, [result], "view")
    return render_template("my_result_detail.html", result=result)


@bp.post("/clinician/results/<int:result_id>/release")
@role_required("clinician")
def release_result(result_id):
    db = get_db()
    result = db.execute(
        "SELECT id, patient_id, status FROM lab_results WHERE id = ?", (result_id,)
    ).fetchone()
    if result is None:
        abort(404)
    if result["status"] != "pending_review":
        abort(409)

    released_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    updated = db.execute(
        """
        UPDATE lab_results
        SET status = 'released', released_by = ?, released_at = ?
        WHERE id = ? AND status = 'pending_review'
        """,
        (g.user["id"], released_at, result_id),
    )
    if updated.rowcount != 1:
        abort(409)
    _audit_results(db, [result], "release")
    return redirect(url_for("portal.clinician_results"))


@bp.get("/clinician/audit")
@role_required("clinician")
def clinician_audit():
    events = get_db().execute(
        """
        SELECT timestamp, actor_id, actor_role, action, patient_id, result_id
        FROM audit_events
        ORDER BY id DESC
        """
    ).fetchall()
    return render_template("clinician_audit.html", events=events)
