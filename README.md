# Garmin auto-sync dashboard

Files: index.html (dashboard), sync_garmin.py (fetcher), .github/workflows/sync.yml (daily schedule).

1. Create a GitHub account and a new repository (public is needed for free GitHub Pages). Upload all four files, keeping the .github/workflows folder structure.
2. On your computer (Python 3.10+): `pip install garminconnect`, then `python sync_garmin.py --login`. Enter your Garmin details and verification code. Copy the long text it prints.
3. In the repository: Settings > Secrets and variables > Actions > New repository secret. Name: GARMIN_TOKENS_B64, value: the long text.
4. Settings > Pages > deploy from branch "main", folder "/ (root)".
5. Actions tab > "Sync Garmin" > Run workflow. After it finishes, open your Pages link. It then refreshes every day on its own.

Only summary fields are stored (date, type, time, distance, calories, average heart rate). No GPS. In a public repository anyone with the link can read them.
