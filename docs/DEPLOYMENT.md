# Deployment checklist

1. Copy `.env.example` to `.env`; set `ENVIRONMENT=production`, a long random `JWT_SECRET` (the app refuses to start with the default outside development), `ALLOW_DEMO_LOGIN=false`, and real `CORS_ORIGINS`.
2. Use PostgreSQL (`DATABASE_URL`) and add Alembic migrations; back up the DB and `storage/`.
3. `DATA_MODE=production` (or `research`), `DETECTION_MODE=real`, install `ultralytics torch`.
4. Create real users with `python -m backend.create_user --email ... --name ... --role admin` (the seed script only runs in demo mode).
5. Serve behind HTTPS (nginx/Caddy). Camera access in browsers requires HTTPS (localhost excepted).
6. Docker: `docker compose up --build` (backend, frontend, PostgreSQL). Review ports and secrets first.
7. Add rate limiting, log shipping, and a retention policy for stored images.
