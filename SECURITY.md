# Security Policy

## Supported Versions

The `main` branch receives all security updates. Older tagged releases are not
maintained — please upgrade to the latest commit on `main` before reporting.

## Reporting a Vulnerability

If you find a security issue in this project, **please do not open a public
GitHub issue**. Instead, open a private security advisory:

1. Go to the repository's **Security → Advisories → New draft security advisory**.
2. Describe the vulnerability, steps to reproduce, and your suggested fix.

You should receive an acknowledgement within 72 hours. Coordinated disclosure
will be agreed before any public release.

## Hardening Checklist (deployment)

When publishing this API to the internet, please verify the following:

- [ ] `API_SECRET_KEY` is set to a long random value (use `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
- [ ] `.env` is **never** committed (already covered by `.gitignore`).
- [ ] CORS `allow_origins=["*"]` in [main.py](main.py) is replaced with your real frontend origin.
- [ ] The service is behind TLS (Traefik + Let's Encrypt config is provided).
- [ ] Upload size is capped at your reverse proxy (`client_max_body_size`).
- [ ] Rate limiting is added (e.g. Traefik `ratelimit` middleware) before exposing publicly.
- [ ] `/metrics` and `/debug/gpu` are firewalled or auth-protected — they leak operational detail.
