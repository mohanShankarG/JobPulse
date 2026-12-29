# JobPulse

**Daily job opportunity monitoring** for Windows — a lightweight, zero-dependency Python tool that polls public employer job boards every morning, filters and scores matching roles, verifies application links, and sends an HTML email digest via Gmail.

## Features

- **Zero pip dependencies:** Uses Python 3.10+ standard library and Windows built-in `curl.exe`.
- **Multi-source monitoring:** Scans **46 Ashby** boards (`boards.txt`) and **8 SmartRecruiters** India feeds (`smart.txt`).
- **Rule-based filtering:**
  - Posted within the last **72 hours** (IST timestamps)
  - **Permanent, full-time** roles (excludes contract/fixed-term/temporary/part-time and fee/Telegram scam indicators)
  - **2–5 minimum years** of experience
  - **Locations:** Hyderabad, Bengaluru, Pune, Chennai (Remote/Hybrid/Onsite), or Remote India
  - **Compensation:** INR **9–15 LPA** overlap or undisclosed
  - **Role targeting:** Full Stack, Backend, MERN, Node.js, Python, Computer Vision, Software/Applied AI/ML/Web Engineer/Developer (excludes intern, lead, manager, staff, principal, QA/SDET, architect, director, mobile, sales, support, trainee)
  - **Fit score:** Minimum **65%** estimated match based on configured skills, experience, project relevance, and skill gaps (top **20** matches per digest)
- **Link verification:** Checks each application URL resolves to a supported domain (`jobs.ashbyhq.com`, `jobs.smartrecruiters.com`, `apply.smartrecruiters.com`) and rejects expired/closed listings.
- **Deduplication:** Tracks previously sent links and company+title keys in `sent.json` alongside manual exclusions in `settings.json` (`prior`).
- **Secure credential storage:** Gmail App Password is encrypted for your Windows user via **DPAPI** and stored outside the repo in `%LOCALAPPDATA%\MohanJobAlerts\gmail.dat`.
- **Automated daily runs:** Registers a Windows Task Scheduler job (`Mohan Job Alerts 7AM IST`) that runs at **07:00 IST** daily with wake and missed-start recovery enabled.

## Requirements

- Windows 10/11 with **India Standard Time** timezone
- **Drive `D:`** (target install path: `D:\Job_Alerts`)
- **Python 3.10+** (with the Python launcher)
- Built-in Windows **`curl.exe`** and internet access
- A Gmail account with **2-Step Verification** and a dedicated 16-character **App Password**

## Cloud Setup (Render Cron Job)

JobPulse includes [`render.yaml`](render.yaml) to deploy directly on **Render** as a dedicated daily Cron Job (runs at **07:00 IST** / `01:30 UTC` daily, independent of GitHub Actions).

1. Sign in at [render.com](https://render.com) → **New +** → **Blueprint** → connect **`mohanShankarG/JobPulse`**.
2. Enter the two prompted environment variables:
   - `GMAIL_EMAIL` — your Gmail address
   - `GMAIL_APP_PASSWORD` — your 16-character Gmail App Password
3. Click **Apply** to deploy `jobpulse-daily-alerts`, then click **Trigger Run** to test immediately.
4. Once Render is active, disable the GitHub Actions workflow (`Actions → JobPulse Daily Alerts → ... → Disable workflow`) to avoid duplicate emails.

> Note: Render Cron Jobs require a paid plan (e.g. Starter) and use an ephemeral filesystem — because `sent.json` does not persist across runs on Render Cron Jobs, the 72-hour window can re-send the same match on consecutive days.

## Cloud Setup (GitHub Actions — no PC required)

JobPulse includes [`.github/workflows/jobpulse.yml`](.github/workflows/jobpulse.yml) to run automatically every day at **07:00 IST** (`01:30 UTC`) on GitHub-hosted Linux runners.

1. In your GitHub repo, open **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `GMAIL_EMAIL` — your Gmail address (sender and recipient)
   - `GMAIL_APP_PASSWORD` — your 16-character Gmail App Password
2. Open the **Actions** tab → **JobPulse Daily Alerts** → **Run workflow** to test immediately (`send` runs the full digest and emails you; `test` sends a quick delivery check; `preview` searches without emailing).
3. Deduplication state (`sent.json`, `last.txt`) is persisted between daily runs using GitHub Actions cache.

> Note: On a **Public** repository, workflow run logs are visible to anyone. Consider changing repository visibility to **Private** if you want private run logs.

## Windows Setup (Local)

1. Copy `settings.example.json` to `settings.json` and update:
   - `email` — your Gmail address (used as both sender and recipient)
   - `skills` — regex patterns for your core skills
   - `check` — skills to flag as gaps in the digest
   - `prior` — company+title strings to exclude
2. Run **`Install.cmd`** as your normal Windows user. It will:
   - Copy the application files to `D:\Job_Alerts` (preserving an existing `settings.json`)
   - Open Google App Passwords and securely prompt for your 16-character App Password
   - Send a test email over `smtp.gmail.com:465`
   - Register the daily scheduled task **`Mohan Job Alerts 7AM IST`** at `07:00`
   - Run the first digest immediately
3. Keep the PC signed in (locked is fine) with internet access at 07:00 IST.

> **Never commit `settings.json` or `gmail.dat`.** `settings.json` and runtime state files are excluded via `.gitignore`.

## Controls

All control scripts operate on the installed copy in `D:\Job_Alerts`:

| Script | Action |
| --- | --- |
| `Install.cmd` | Runs `Setup.ps1` to install/update, save encrypted Gmail credentials, register the task, and send the first digest |
| `Preview.cmd` | Runs a local search (`alerts.py preview`) and opens `latest.html` without emailing or updating `sent.json` |
| `SendNow.cmd` | Runs a search and sends the digest immediately (`alerts.py send`), marking today as sent |
| `RemoveSchedule.cmd` | Deletes the `Mohan Job Alerts 7AM IST` scheduled task and removes `%LOCALAPPDATA%\MohanJobAlerts\gmail.dat` |

You can also run `alerts.py` directly from this folder (for example, `python alerts.py preview`).

## Local State & Logs

Runtime files are stored in `%LOCALAPPDATA%\MohanJobAlerts`:

- `alerts.log` — run history and feed errors
- `latest.html` — most recent generated digest
- `sent.json` — deduplication history (delete only if you want older matches re-evaluated)
- `last.txt` — date of the last sent digest
- `gmail.dat` — DPAPI-encrypted Gmail App Password
- `python.txt` — Python executable path used by `.cmd` scripts

## Customization

- **Add/remove boards:** Add one public board slug per line in `boards.txt` (Ashby) or `smart.txt` (SmartRecruiters). Note that reinstalling via `Setup.ps1` refreshes both list files, so back up customizations.
- **Adjust matching rules:** Edit `settings.json` for skills, gaps, and prior exclusions (preserved across reinstalls), or tweak filters and scoring thresholds in `alerts.py`.

## Tests

Run the offline unit tests (uses mocked mail and temporary state):

```powershell
python test_alerts.py
```

## Notes & Limitations

- Only public Ashby and SmartRecruiters feeds are checked; it does not scrape LinkedIn or Naukri or submit applications.
- Job listings with missing location, timestamp, experience, permanence, ambiguous salary, or unreachable pages may be skipped.
- Always verify job details, compensation, and employer legitimacy on the official application page. Never pay a recruiter or application fee.
- When retiring the app, run `RemoveSchedule.cmd` and revoke the dedicated App Password in your Google Account settings.
