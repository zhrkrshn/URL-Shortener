import secrets
import string
from urllib.parse import urlparse

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from .models import ShortURL, db

bp = Blueprint("shortener", __name__)

ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 6
MAX_URL_LENGTH = 2048
MAX_CODE_ATTEMPTS = 10


def error(message, status):
    return jsonify({"error": message}), status


def get_valid_url():
    """Return (url, None) when the JSON body holds a valid http(s) URL, else (None, error message)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"
    url = data.get("url")
    if not isinstance(url, str) or not url.strip():
        return None, "Field 'url' is required"
    url = url.strip()
    if len(url) > MAX_URL_LENGTH:
        return None, f"Field 'url' must be at most {MAX_URL_LENGTH} characters"
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None, "Field 'url' must be a valid http or https URL"
    return url, None


def generate_code():
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def find_or_404(short_code):
    return db.session.execute(
        db.select(ShortURL).filter_by(short_code=short_code)
    ).scalar_one_or_none()


@bp.post("/shorten")
def create_short_url():
    url, err = get_valid_url()
    if err:
        return error(err, 400)

    for _ in range(MAX_CODE_ATTEMPTS):
        record = ShortURL(url=url, short_code=generate_code())
        db.session.add(record)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            continue
        return jsonify(record.to_dict()), 201

    return error("Could not generate a unique short code", 500)


@bp.get("/shorten/<short_code>")
def retrieve_short_url(short_code):
    record = find_or_404(short_code)
    if record is None:
        return error("Short URL not found", 404)
    # Atomic increment so concurrent reads don't lose counts; leave updatedAt alone.
    db.session.execute(
        db.update(ShortURL)
        .where(ShortURL.id == record.id)
        .values(access_count=ShortURL.access_count + 1, updated_at=ShortURL.updated_at)
    )
    db.session.commit()
    return jsonify(record.to_dict()), 200


@bp.put("/shorten/<short_code>")
def update_short_url(short_code):
    record = find_or_404(short_code)
    if record is None:
        return error("Short URL not found", 404)
    url, err = get_valid_url()
    if err:
        return error(err, 400)
    record.url = url
    db.session.commit()
    return jsonify(record.to_dict()), 200


@bp.delete("/shorten/<short_code>")
def delete_short_url(short_code):
    record = find_or_404(short_code)
    if record is None:
        return error("Short URL not found", 404)
    db.session.delete(record)
    db.session.commit()
    return "", 204


@bp.get("/shorten/<short_code>/stats")
def short_url_stats(short_code):
    record = find_or_404(short_code)
    if record is None:
        return error("Short URL not found", 404)
    return jsonify(record.to_dict(include_stats=True)), 200
