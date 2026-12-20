<<<<<<< HEAD
# Moments & More — full-stack hackathon edition

A celebration planning platform built from the original React/Vite project. It retains the original event photographs, inspiration collection and twenty invitation assets, redesigns the interface in navy and white, and adds a Python/SQLite backend.

## Start on Windows (no npm install needed for the included build)

1. Back up your existing `C:\Users\varsh\Downloads\moments and more` folder.
2. Extract this ZIP. Open the extracted **moments and more** directory.
3. Ensure Python 3.10+ is installed. Double-click `START_MOMENTS.bat`, or open PowerShell in this folder and run:
   ```powershell
   py -3 backend/server.py
   ```
   If the `py` launcher isn't available, run `python backend/server.py`.
4. Open **http://127.0.0.1:8000**. Create your own account, then sign in. Keep the terminal open while using the application. Closing the terminal stops the server.
5. Your data is saved in `backend/data/moments.sqlite3`. This folder is created at first launch. Back it up before replacing the project. The application has no default account or stored passwords.

The included `dist` bundle is already compiled. The backend serves both the SPA and API from one origin. The original images are in `public/images` (served by the backend even when the prebuilt dist doesn't duplicate them).

## Developer setup

Requirements: Python 3.10+, Node.js 18+ (Node 20+ recommended), npm. The server has **no Python package dependencies**.

```powershell
npm ci
```

Run `npm run dev` from the project root. This command starts the Python API automatically, verifies the authentication endpoint, and then starts Vite. Open the URL shown by Vite (usually http://localhost:5173). Vite proxies API requests to port 8000. The launcher also detects and reuses an existing healthy backend. To run the backend yourself in a separate terminal, start `py -3 backend/server.py` followed by `npm run dev:frontend`. To rebuild the production frontend run `npm run build` and open port 8000 instead. The prebuilt bundle was generated with esbuild using the uploaded React dependencies; Vite remains the configured developer build.

Environment variables: `MOMENTS_DATA` (database folder), `PORT` (default 8000), `MOMENTS_HOST` (default 127.0.0.1), `MOMENTS_HTTPS=1` (Secure session cookie, when deployed over HTTPS). No third-party API keys are required for local operation. For development, `MOMENTS_API_PORT` overrides the launcher and Vite proxy port (default 8000). If sign-in fails with a connection or invalid-response error, stop the old development command and run `npm run dev` again; wait for the **Auth API ready** message. Register an account first if you have not yet created one.

## Demo walkthrough

1. Register. Explore inspiration or create a new celebration, selecting a theme and entering event details, guest target and budget. The selected theme is automatically saved to the event's inspiration board.
2. Open the event dashboard. Track tasks, their costs, RSVPs and seats. Save other gallery ideas to a personal or event-linked board.
3. Open the event's invitation studio. Pick artwork, edit invitation text, font and colours, add a photo, save and export a PNG. Cards are designed with the chosen artwork in a dedicated region and editable text below, not as a layered image editor.
4. Open Guests & Seating. Add guests manually or import a CSV. Example CSV:
   ```csv
   name,email,rsvp
   Aanya,aanya@example.com,Accepted
   Rohan,rohan@example.com,Pending
   Meera,meera@example.com,Accepted
   ```
   Create tables, drag tables using their move handles, drag guests onto tables or use the assignment selector. A table cannot exceed capacity; duplicate guests are rejected. The layout persists automatically.
5. Create an event-linked Gift List or choose Independent / no event to create a standalone gift list, Secret Santa exchange, or surprise plan. Add recipient, image, price and status, record contributions. Share via a revocable read-only link. Surprise items, images, contribution details and Santa assignments are not exposed on that link.
6. For Secret Santa, add at least two distinct participants with wishlists. Draw names; the cryptographically backed shuffle creates a circular one-to-one assignment with no self-matches. Reveal assignments only inside the organiser's authenticated interface. Participant changes invalidate the old draw.
7. Sign out and sign in again to verify the same persisted data.

## Architecture

- `src/main.jsx`: reusable React UI, routes, API client and session/data context.
- `src/catalog.js`: local catalog seed/fallback.
- `src/style.css`: responsive navy/white design system.
- `backend/catalog.json`: 25 inspiration entries, 20 invitation templates, category seed.
- `backend/server.py`: standard-library HTTP API and SQLite schema, prepared statement queries, input checks, ownership enforcement, PBKDF2-SHA256 passwords, hashed session tokens and HttpOnly/SameSite cookies, private image uploads, public share tokens.
- `tests/test_api.py`: automated isolated integration test.
- `dist/`: prebuilt browser frontend.
- `START_MOMENTS.bat`: Windows launcher.

The database has users (profile fields), sessions, events, event categories/themes, boards, saved ideas, guests (RSVP fields), tables, seating assignments, tasks/costs, invitation templates and user invitation designs, gift lists/items/recipients, contributions, participants, assignments, notifications/recent activity, and private uploaded media. Finance management tracks estimates and recorded contributions, not actual transactions.

### API summary

- `GET /api/health`, `GET /api/catalog` — server status, themes/templates.
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout`.
- `GET /api/state`, `PATCH /api/profile`.
- `POST /api/events`, `GET/PATCH/DELETE /api/events/:id` and nested guest/table/task CRUD, `POST /api/events/:id/seat`.
- `POST /api/boards`, `DELETE /api/boards/:id`, `POST /api/boards/:id/ideas` (toggle saved idea).
- `POST /api/invitations`, `PATCH/DELETE /api/invitations/:id`.
- `POST /api/lists`, `PATCH/DELETE /api/lists/:id`, nested gift/participant CRUD, contribution recording/deletion, share/revoke, draw.
- `GET /api/share/:token` — revocable public gift-list projection.
- `POST /api/media`, `GET /api/media/:id` — authenticated uploads and owner-only retrieval.

## Validation and deployment limitations

Run `py -3 -m unittest discover -s tests -v`. The test creates temporary isolated SQLite data and checks full wedding and Secret Santa workflows, duplicate guests, capacity, stored layout, gift contributions, private sharing, logout/login and cross-account access denial. Static production asset and private upload smoke checks also passed. The frontend compiled without errors. A browser executable was not available in the build environment, so visual and interactive browser verification must still be performed on your laptop. The stylesheet includes desktop, tablet and mobile breakpoints.

This is a local, functional hackathon build, not a hardened Internet-scale deployment. Before public production use: deploy behind HTTPS with a production server/reverse proxy, enable secure cookies, configure rate limiting, account verification/reset, moderation and backups; use a cloud database/object-storage provider if required, and audit image licensing. No cloud account credentials were provided. Email/SMS sending, live payment processing, multi-account collaboration, separate participant login/assignment delivery, and email/push notifications are not integrated. The share link works for people who can reach the running server; a localhost link is not usable from other devices. The landing page's illustrative stories are expressly labelled examples, not actual user testimonials. Contact is a placeholder and should be replaced before publication. Existing localStorage content from the original version is not automatically migrated to the new user-owned database.

Use the application locally first. To test sharing across devices on a trusted network, host with appropriate network configuration; do not expose the demo server on the public Internet without hardening it.
=======
# moments-and-more
Intelligent Celebration and Event Management Platform
>>>>>>> origin/main
