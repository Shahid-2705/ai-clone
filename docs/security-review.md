# Local defensive review

Scope covers the active Windows project environment, API, browser client, data boundaries, background workers and routine dependency maintenance. The review was performed by the implementing assistant. It is not independent certification. No public deployment, external penetration test or third-party identity verification was performed.

## Dependency inventory

The initial public registry comparison flagged pip 25.2, requests 2.32.4 and Starlette 0.47.3. The project environment was updated to pip 26.3.1, requests 2.34.2 and Starlette 1.11.2, with FastAPI 0.168.4 for compatibility. Setup installs the updated versions. A new PyPI version comparison returned zero active advisories or query failures across 77 packages. npm audit returned zero reported advisories for 275 dependencies in the lockfile audit. These are point-in-time matches from public registry metadata. They do not cover standalone Ollama, Windows, Chrome, drivers, disabled rehearsal copies, or unpublished issues.

The version query script is for environments containing only public dependencies. It sends installed package names and versions to PyPI. The npm check sends dependency metadata to the configured npm registry. Neither needs application records. Raw results are in .data/pypi-before.json, .data/pypi-review.json and .data/npm-before.json.

## Control changes

- Authentication now bounds concurrent password hashing, uses a synchronized local rate limiter and performs a password verification even when an account is absent. Signing in replaces the prior session in that browser. Expired session rows are purged. Cookies are HttpOnly, Strict and scoped to /api/v1. Local HTTP is loopback-only. The cookie is not protected by TLS.
- Clone checks use workspace membership. Version and export filtering hides prior private proposals when an edited version is approved. Expired memories disappear from query results without waiting for the deletion sweep. Document workers recheck membership before publication. Generation rechecks session, membership and thread at startup, during long streams and before saving.
- The web client and API deny framing, limit referrers and restrict resource origins. Vite CORS is disabled. API requests use explicit local origins. Ordinary body sizes are capped separately from uploads. Validation responses omit the supplied input. Access logs record route templates and timings.
- Tests cover session rotation, revocation, private proposal history, workspace boundaries, content limits, deletion, source separation, thermal refusal and safe escaping in blind review files. The browser test checks cookie attributes, logout and browser request origins.
- A live source test returned the requested fact but repeated an unrelated instruction from the same excerpt. The server now omits sentences matching common English instruction overrides from document context and the corresponding citation preview. It leaves stored documents intact. The suite checks preservation of ordinary instructions, omission of override sentences and a real model answer with the correct source. This narrow filter can remove relevant text or miss paraphrases. Review the original when wording matters.

## Operating boundary

Use one trusted Windows account and the loopback endpoints only. The local SQLite file, exports, temporary reports and diagnostic artifacts are not encrypted by Forma. Host-level access, other programs running as the user, administrator access and physical access are outside the application's security boundary. The file parser runs with resource limits and the user's OS privileges. The model may still follow untrusted text or cite incorrect information. The local Vite server is intended for local development. No external access is needed after setup for core inference. Keep the older .data/install-* rehearsal environments offline and use the project launcher.

Repeat checks after dependency changes. Before distributing or sharing this machine, obtain an independent assessment of the application, deployment and host storage protections.
