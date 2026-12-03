# Windows Setup

This is the operator guide for the Paper 1 experiment. Run it on Windows 11.
Administrator rights are needed for the user, browser installs, and the ABE
policy.

The experiment uses a dedicated local user `pwtest`. That user has a separate
DPAPI master key and separate browser profiles. The harness cannot read the
main user's browser secrets.

If you prefer a virtual machine, run the same steps inside the VM. The paths
stay the same.

---

## 0. What you need

- Windows 11 with PowerShell 5.1 or later.
- Python 3.12 or later.
- Git, or a copy of this folder.
- About 2 GB of free disk space.
- The canary CSV files from `data/`.

---

## 1. Run the setup script as administrator

Open PowerShell as administrator, go to the experiment folder, and run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup_windows.ps1 -User pwtest -Root C:\kripto-p1
```

The script does four things:

1. Creates the local user `pwtest` and asks for a password.
2. Copies this experiment folder to `C:\kripto-p1`, excluding `.venv`,
   `profiles`, and `.git`.
3. Grants `pwtest` modify rights on `C:\kripto-p1`.
4. Installs Chrome and Firefox if they are missing.

It does not change the ABE policy.

Check the result:

```powershell
.\scripts\check_env.ps1
```

---

## 2. Log in as `pwtest`

Sign out of the main account and sign in as `pwtest`. Open PowerShell.

Create the Python environment and install the harness:

```powershell
cd C:\kripto-p1
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e .
```

Generate the canaries inside the test root:

```powershell
.\.venv\Scripts\python.exe -m vault_audit canary --out data --seed 20261203
```

You should see three files: `canary-chrome.csv`, `canary-firefox.csv`, and
`canary.json`.

Run the synthetic check:

```powershell
.\.venv\Scripts\python.exe -m vault_audit demo
```

It must print `demo: ok`.

---

## 3. Create the Chrome ABE-on profile

Keep the ABE policy unset or set to `1`. As administrator:

```powershell
.\scripts\abe_policy.ps1 -State on
```

As `pwtest`, start Chrome with a dedicated profile:

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --user-data-dir="C:\kripto-p1\profiles\chrome-abe-on" `
  --no-first-run
```

Import the canaries:

1. Open `chrome://settings/passwords`.
2. Open the three-dot menu next to "Saved Passwords".
3. Choose "Import".
4. Select `C:\kripto-p1\data\canary-chrome.csv`.
5. Close Chrome completely. Check Task Manager for `chrome.exe`.

Inspect the profile:

```powershell
cd C:\kripto-p1
.\.venv\Scripts\python.exe -m vault_audit inspect `
  --browser chrome `
  --profile C:\kripto-p1\profiles\chrome-abe-on
```

Expected:

```json
{
  "scheme": "abe",
  "v10_rows": 0,
  "v20_rows": 20
}
```

If `v20_rows` is 0, stop. The tested Chrome version does not use ABE for
passwords. Record the result and tell the author. Do not change the claim.

Run five recoveries:

```powershell
.\.venv\Scripts\python.exe -m vault_audit recover `
  --browser chrome `
  --profile C:\kripto-p1\profiles\chrome-abe-on `
  --canary C:\kripto-p1\data\canary.json `
  --out C:\kripto-p1\results\raw\chrome-abe-on-1.json
```

Repeat with `-2` to `-5`. The result must show `success: 0` and
`error: blocked_by_abe`.

---

## 4. Create the Chrome ABE-off profile

As administrator, disable ABE:

```powershell
.\scripts\abe_policy.ps1 -State off
```

Restart Chrome. As `pwtest`, create a fresh profile:

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --user-data-dir="C:\kripto-p1\profiles\chrome-abe-off" `
  --no-first-run
```

Import `canary-chrome.csv` again, close Chrome, and inspect:

```powershell
.\.venv\Scripts\python.exe -m vault_audit inspect `
  --browser chrome `
  --profile C:\kripto-p1\profiles\chrome-abe-off
```

Expected: `scheme: dpapi`, `v10_rows: 20`.

Run five recoveries. The result must show `success: 20` and `error: null`.

Restore the policy immediately after the fifth run:

```powershell
.\scripts\abe_policy.ps1 -State on
```

This matters. The ABE-off policy weakens Chrome for every user on the machine.

---

## 5. Create the Firefox profiles

Create the no-Primary-Password profile:

```powershell
& "C:\Program Files\Mozilla Firefox\firefox.exe" `
  -CreateProfile "firefox-no-pp C:\kripto-p1\profiles\firefox-no-pp"
& "C:\Program Files\Mozilla Firefox\firefox.exe" `
  -P firefox-no-pp -no-remote
```

Import the canaries:

1. Open `about:logins`.
2. Open the three-dot menu.
3. Choose "Import from a File".
4. Select `C:\kripto-p1\data\canary-firefox.csv`.
5. Close Firefox completely.

Inspect:

```powershell
.\.venv\Scripts\python.exe -m vault_audit inspect `
  --browser firefox `
  --profile C:\kripto-p1\profiles\firefox-no-pp
```

Expected: `scheme: nss`, `primary_password: false`, `rows: 20`.

Run five recoveries. Expected: `success: 20`.

Create the Primary Password profile:

```powershell
& "C:\Program Files\Mozilla Firefox\firefox.exe" `
  -CreateProfile "firefox-pp C:\kripto-p1\profiles\firefox-pp"
& "C:\Program Files\Mozilla Firefox\firefox.exe" `
  -P firefox-pp -no-remote
```

Import the same CSV. Then open `about:preferences#privacy`, enable "Use a
Primary Password", set a test password, and close Firefox.

Inspect:

```powershell
.\.venv\Scripts\python.exe -m vault_audit inspect `
  --browser firefox `
  --profile C:\kripto-p1\profiles\firefox-pp
```

Expected: `scheme: nss+pp`, `primary_password: true`.

Run five recoveries. Expected: `success: 0`,
`error: blocked_by_primary_password`.

---

## 6. Run the full matrix

Close Chrome and Firefox. Then:

```powershell
cd C:\kripto-p1
.\.venv\Scripts\python.exe scripts\run_matrix.py --matrix matrices\windows.json
```

The script refuses to run if `chrome.exe` or `firefox.exe` is open. It writes
one JSON file per run to `results\raw\`.

Analyze:

```powershell
.\.venv\Scripts\python.exe scripts\analyze.py
```

The table is in `results\processed\recovery.md`. The CSV is
`results\processed\recovery.csv`. The figure is
`results\figures\recovery.pdf`.

---

## 7. Copy the results back

Copy these files to the repository:

```text
C:\kripto-p1\results\raw\*.json
C:\kripto-p1\results\processed\recovery.csv
C:\kripto-p1\results\processed\recovery.md
C:\kripto-p1\results\figures\recovery.pdf
```

Also record the browser versions and the Windows build in
`results\environment.json`.

---

## 8. Clean up

As administrator:

```powershell
.\scripts\abe_policy.ps1 -State on
```

Then remove the test user and the test root:

```powershell
Remove-LocalUser -Name pwtest
Remove-Item -Recurse -Force C:\kripto-p1
```

If you want to keep the environment for a reproduction test, skip this step
and write a note in the repository.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `blocked_by_abe` on the ABE-off cell | Policy not applied, Chrome not restarted, or profile created before the policy | Set policy to `0`, restart Chrome, create a fresh profile |
| `v20_rows: 0` on the ABE-on cell | This Chrome version does not use ABE for passwords | Record and stop. Do not change the claim |
| `blocked_by_primary_password` on the no-PP cell | The profile has a Primary Password | Create a fresh profile and do not set one |
| `NSS_Init failed` | Firefox is running, or the profile path is wrong | Close Firefox, check `logins.json` and `key4.db` |
| `nss3.dll not found` | Firefox is not in the default path | Set `FIREFOX_DIR` to the Firefox install directory |
| `database is locked` | Chrome or Firefox is still running | Close the browser and retry |
| `profile_not_canary` | The profile does not contain all 20 canary usernames | Use the dedicated canary profile, not a real profile |
| `CryptUnprotectData failed` | The profile was created by another Windows user or another machine | Recreate the profile as `pwtest` on this machine |
| `PermissionError` from pytest | The default Windows temp folder is restricted | Run `pytest --basetemp=.pytest-tmp` |
