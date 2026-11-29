# Security policy

## Reporting

If you find a vulnerability, open an issue or email the owner privately. Do not post secrets or live credentials in a public issue.

## What we guarantee

- No secret, token, key or password is committed in this repository.
- `config.example.yaml` contains relative paths and safe defaults only. The user supplies real values locally after download.
- Runtime makes no network calls and needs no paid service.
- Path inputs are validated to stay inside the configured home.

## What we ask from users

- Keep your own keys in your local environment, never in a tracked file.
- Review hook code before enabling it in your Hermes home.
