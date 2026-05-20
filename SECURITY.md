# Security Policy

## Secrets

Never commit real API keys, tokens, generated private images, or local history files.

The following paths are intentionally ignored:

- `scripts/config.json`
- `.env`
- `.env.*`
- `output/`
- `*.log`

Use `scripts/config.example.json` as the public template.

## Reporting a Vulnerability

If you discover a vulnerability, please open a private security advisory on GitHub if available, or contact the maintainer directly. Avoid posting exploitable details in a public issue until the issue has been reviewed.

## If a Key Was Committed

1. Revoke or rotate the key with the API provider immediately.
2. Remove the key from the repository.
3. Rewrite Git history before publishing if the key was committed locally.
4. Force-push only if you understand the impact on collaborators.
