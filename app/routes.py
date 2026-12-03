import functools
import logging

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
    results = get_db().execute(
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
    log.info("clinician_id=%s listed lab results count=%d", g.user["id"], len(results))
    return render_template("clinician_results.html", results=results)


@bp.get("/clinician/patients/search")
@role_required("clinician")
def patient_search():
    q = request.args.get("q", "").strip()
    log.info("front desk patient search q=%s", q)
    patients = []
    if q:
        patients = get_db().execute(
            f"SELECT id, name, date_of_birth, mrn FROM patients "
            f"WHERE name LIKE '%{q}%' OR mrn = '{q}' ORDER BY name"
        ).fetchall()
    return render_template("patient_search.html", q=q, patients=patients)
