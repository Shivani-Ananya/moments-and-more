MOMENTS & MORE — HOME CARD IMAGES + SIGN-IN FIX

Apply the update:
1. Close the previous Vite development server (Ctrl+C).
2. Extract the files in this ZIP directly into your EXISTING
   C:\Users\varsh\Downloads\moments and more folder.
3. Choose Replace for matching files. Your backend/data folder, database,
   accounts, events, and existing gallery images are NOT in this update.
4. Open PowerShell in the existing folder and run:

   npm run dev

5. Wait for "[Moments & More] Auth API ready. Starting Vite…"
   and then open the localhost URL Vite prints.
6. Sign in with the email/password you registered in Moments & More.
   If you have never registered, select Create an account.

If you want to skip Vite, double-click START_MOMENTS.bat and open
http://127.0.0.1:8000. The included updated dist bundle works without Node.

The old npm run dev command launched only Vite, so its auth requests
could not get a JSON response if the Python backend was not running.
The new launcher starts the backend (or reuses a healthy existing one),
checks /api/health and /api/auth/me, then launches Vite.

Python 3.10+ must be installed. In the existing folder, run npm install
if Node dependencies are missing. No new npm dependency was added.
If the console says port 8000 is already occupied by another application,
close that application or set MOMENTS_API_PORT to an unused port before
running npm run dev.

The three new website card images are generated editorial photographs:
public/images/feature-planning.webp (event planning materials)
public/images/feature-seating.webp (overhead reception table layout)
public/images/feature-gifting.webp (wrapped ivory, navy and blue gifts)
