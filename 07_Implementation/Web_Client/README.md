# CampOps Web Client

Initial responsive web workspace for Camp Operations Manager.

## Start the local development environment

Run from a terminal:

```bash
"/mnt/DATA/Documents/Operation management software project/07_Implementation/Web_Client/start-dev.sh"
```

Then open <http://127.0.0.1:5173/> in Firefox.

The launcher checks the existing PostgreSQL development service, starts the FastAPI backend if needed, verifies its database connection, and starts Vite if needed. Both services bind to `127.0.0.1`; they are not exposed to the local network or internet.

Development logs:

- Backend: `/tmp/campops-backend.log`
- Frontend: `/tmp/campops-frontend.log`

## Current scope

- Company-account sign-in using the existing authentication API.
- Company overview with live project, employee and site records.
- Project register with status filters.
- Responsive navigation shell and initial module placeholders.
- API requests are proxied through Vite to `http://127.0.0.1:8000`.

The operational modules are being connected incrementally. A navigation item is not a claim that its full workflow is implemented.

## Build

```bash
cd "/mnt/DATA/Documents/Operation management software project/07_Implementation/Web_Client"
npm run build
```
