import io
import logging
import re
import secrets
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Flask, jsonify, render_template, request, session
from flask_limiter import Limiter
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from PIL import Image

import config
from services import google_store as store

app = Flask(__name__)
app.config.update(SECRET_KEY=config.SECRET_KEY, MAX_CONTENT_LENGTH=5 * 1024 * 1024,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=config.PRODUCTION)
# limit har verified email ke hisaab se
limiter = Limiter(lambda: session.get("email", "anonymous"), app=app, storage_uri="memory://")
lock = threading.Lock()   # isliye gunicorn --workers 1 rakhein


def now():
    return datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S")


def fail(msg, code=400):
    return jsonify(error=msg), code


@app.before_request
def csrf():
    if request.method == "POST":
        sent = request.headers.get("X-CSRF-Token", "")
        if not sent or not secrets.compare_digest(sent.encode(), session.get("csrf", "").encode()):
            return fail("Page refresh karke dobara try karein", 403)


@app.after_request
def secure_headers(res):
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    if config.PRODUCTION:
        res.headers["Strict-Transport-Security"] = "max-age=31536000"
        res.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return res


@app.errorhandler(429)
def too_many(e):
    return fail("Bahut zyada requests, ek minute baad try karein", 429)


@app.errorhandler(Exception)
def on_error(e):
    code = getattr(e, "code", 500)
    if not isinstance(code, int) or code >= 500:
        logging.error("Request failed: %s", type(e).__name__)   # personal data log nahi
        return fail("Save nahi hua, dobara try karein", 502)
    return fail("Request sahi nahi hai", code)


@app.route("/")
def home():
    session.setdefault("csrf", secrets.token_urlsafe(24))
    return render_template("competition.html", csrf=session["csrf"], client_id=config.GOOGLE_CLIENT_ID)


@app.post("/auth/google")
def google_login():
    try:   # signature, audience, issuer, expiry yahin check hote hain
        info = id_token.verify_oauth2_token((request.get_json(silent=True) or {}).get("credential", ""),
                                            google_requests.Request(), config.GOOGLE_CLIENT_ID)
    except ValueError:
        return fail("Google verification fail hua", 401)
    if not info.get("email_verified"):
        return fail("Email verified nahi hai", 401)
    session["email"] = info["email"].lower()
    session.pop("reg", None)
    return jsonify(email=session["email"])


@app.post("/register")
@limiter.limit("10 per minute")
def register():
    d = request.get_json(silent=True) or {}
    name, partner, phone, email = (str(d.get(k, "")).strip() for k in ("name", "partner", "phone", "email"))
    if not session.get("email") or email.lower() != session["email"]:
        return fail("Form ka email aur Google email same hona chahiye")
    if not (2 <= len(name) <= 80 and 2 <= len(partner) <= 80 and re.fullmatch(r"[6-9]\d{9}", phone)):
        return fail("Naam aur 10 digit mobile number sahi bharein")
    if d.get("image_consent") is not True or d.get("rules_consent") is not True:
        return fail("Dono consent zaroori hain")
    with lock:
        old = next((r for _, r in store.rows() if r[4].lower() == session["email"]), None)
        if old and old[11] == "Completed":
            return fail("Is email se entry pehle hi complete hai", 409)
        reg = old[0] if old else "NY27-" + secrets.token_hex(4).upper()
        if not old:
            store.append([reg, now(), name, phone, session["email"], "Verified", partner,
                          "Yes", "Yes", "", "", "Pending selfie", ""])
    session["reg"] = reg
    return jsonify(id=reg)


@app.post("/selfie")
@limiter.limit("10 per minute")
def selfie():
    reg, photo = session.get("reg"), request.files.get("selfie")
    if not reg or not photo:
        return fail("Pehle registration karein")
    try:
        img = Image.open(io.BytesIO(photo.read()))
        if img.format not in ("JPEG", "PNG", "WEBP") or img.width * img.height > 25_000_000:
            return fail("JPG, PNG ya WebP photo bhejein")
        out = io.BytesIO()
        img.convert("RGB").save(out, "JPEG", quality=85)   # re-encode se EXIF/location hat jata hai
    except (OSError, Image.DecompressionBombError):
        return fail("Photo sahi nahi hai")
    with lock:
        found = next(((n, r) for n, r in store.rows() if r[0] == reg and r[4].lower() == session.get("email")), None)
        if not found:
            return fail("Registration nahi mila", 404)
        number, row = found
        if row[11] != "Completed":
            safe = re.sub(r"\W+", "_", row[2])
            file = store.upload_selfie(reg, f"{reg}_{safe}_{datetime.now():%Y%m%d%H%M%S}.jpg", out.getvalue())
            row[9:13] = [file["id"], file["webViewLink"], "Completed", now()]
            store.write(number, row)
    return jsonify(id=reg, name=row[2], email=row[4], status=row[11])


if __name__ == "__main__":
    app.run(port=5000,debug=True)
