# Project constraints

- Preserve read-only Merchant API access. No mutation, arbitrary HTTP proxy, feed
  fetch, OAuth developer registration or account administration tools.
- The content scope is broader than the server. State this honestly in documentation.
- `connection_status` is local and never verifies live access. No implicit browser login.
- Keep Google login profile `account` distinct from Merchant account `merchant_id`.
- Preserve explicit one-page pagination, native currencies and report timezones.
- Never commit OAuth credentials, real customer data, token files or local configuration.
- Validate new endpoints against current official Google documentation/Discovery.
- Run ruff, pytest, Python build and MCPB smoke test before delivery. Live access
  and PyPI publication must be verified separately; do not imply they happened.
