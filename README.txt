MOHAN | DAILY JOB ALERTS FOR WINDOWS

1. Extract the entire ZIP into a new folder in Downloads. Keep the files together.
2. Check settings.json. The one email address is both sender and recipient.
3. Use Windows 10/11, India Standard Time, drive D:, curl.exe (built into recent Windows),
   Python 3.10+ from https://www.python.org/downloads/windows/ and an internet connection.
   No pip packages, AI subscription, or paid job API needed.
4. Run Install.cmd as your normal Windows user. Setup copies the app to D:\Job_Alerts.
   Google opens at https://myaccount.google.com/apppasswords. Sign in with the same account.
   Enable 2-Step Verification if necessary. Create a dedicated app password named Job Alerts.
   Paste it in the hidden prompt on your PC, never in a chat or settings.json. Do not use your
   regular Google password. Google may disable app passwords for some accounts.
5. Check for a test email, the NextRunTime display and a first digest. If there is a failure,
   check the terminal and %LOCALAPPDATA%\MohanJobAlerts\alerts.log. Rerun setup to retry.
   Windows Task Scheduler task name: Mohan Job Alerts 7AM IST. Run time 07:00 daily.
   Keep the computer signed in (locked is fine) with internet. The task requests wake and
   missed-start recovery, subject to Windows settings. A powered-off PC cannot send at 7.
   The search begins at 7 and email follows after checks. A manual send also marks today sent.

CONTROLS in D:\Job_Alerts
Preview.cmd runs a local search without sending or marking jobs sent.
SendNow.cmd runs and sends immediately. A no-match report is normal.
RemoveSchedule.cmd asks Windows to remove the task and then removes its saved local secret.
Also revoke the dedicated Google app password on the Google page above when retiring the app.
The password is encrypted for your Windows account using Windows DPAPI. Keep the app folder
private and use only your own trusted copy. Changing your Google password can revoke app passwords.
Local report, log, delivery history and encrypted credential live in %LOCALAPPDATA%\MohanJobAlerts.
Do not share these files. Run python test_alerts.py for offline checks with simulated mail.

SCOPE
This is a standalone rules-based search across 46 Ashby employer boards and 8 SmartRecruiters
India feeds. Add a matching public board slug per line to boards.txt (Ashby) or smart.txt
(SmartRecruiters). It does not access LinkedIn, Naukri or ChatGPT or apply for jobs.
It uses a snapshot of skills and interests rather than uploading your resume. Edit settings.json
to change keywords and seed exclusions. Existing settings.json survives reinstall. The board
lists are refreshed by a reinstall, so back up any customizations.
The filters use published timestamps, permanent full-time evidence, 2-5 minimum years,
Hyderabad, remote India, Bengaluru, Pune and Chennai, INR 9-15 LPA overlap or undisclosed,
and 75% minimum estimated fit. It checks public application page reachability and allows
only supported board domains. No fee-based sources. Never pay a recruiter.
Matches are sorted by skill score then location priority, up to 20. Scores use technology
matches, years, project keywords and possible missing skills. No concurrent years are added.
Employers can omit key facts, repost old ads or change terms. Missing location, date,
experience, permanence, ambiguous pay or unreachable links may omit valid jobs. Public page
checks cannot guarantee an employer, salary, application status or lack of scams.
Previously sent links or identical employer/title pairs are suppressed. Clear sent.json only
if you want older matches to be eligible again. No third-party tracking or web server.
