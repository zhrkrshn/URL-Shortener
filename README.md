# URL-Shortener
A simple RESTful API that allows users to shorten long URLs. The API provides endpoints to create, retrieve, update, and delete short URLs. It provides statistics on the number of times a short URL has been accessed.

Built with Python, Flask, Flask-SQLAlchemy and MySQL (via PyMySQL).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d          # starts MySQL 8 on localhost:3306 (or use your own server)
cp .env.example .env          # edit DATABASE_URL if needed
python run.py                 # serves on http://127.0.0.1:5000
```

The `short_urls` table is created on startup; `schema.sql` has the same schema for creating it by hand.

## Endpoints

| Method | Path | Success | Errors |
|---|---|---|---|
| POST | `/shorten` | 201 Created | 400 Bad Request |
| GET | `/shorten/<shortCode>` | 200 OK | 404 Not Found |
| PUT | `/shorten/<shortCode>` | 200 OK | 400 Bad Request, 404 Not Found |
| DELETE | `/shorten/<shortCode>` | 204 No Content | 404 Not Found |
| GET | `/shorten/<shortCode>/stats` | 200 OK | 404 Not Found |

POST and PUT take a JSON body: `{"url": "https://www.example.com/some/long/url"}`. The URL must be http or https.

`GET /shorten/<shortCode>` returns the original URL as JSON; the frontend is responsible for redirecting. Each call increments the access count. The stats endpoint does not.

Example record:

```json
{
  "id": "1",
  "url": "https://www.example.com/some/long/url",
  "shortCode": "abc123",
  "createdAt": "2021-09-01T12:00:00Z",
  "updatedAt": "2021-09-01T12:00:00Z"
}
```

The stats endpoint returns the same fields plus `"accessCount"`. Errors are returned as `{"error": "..."}`.

## Tests

```bash
pytest
```

The tests use an in-memory SQLite database, so they don't need MySQL.
