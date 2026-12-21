# PhishGuard

PhishGuard is a desktop browser prototype that checks a page for signs of phishing before you enter a password, one-time code or card number. It temporarily locks recognized fields while it scans, then shows the result and any warning reasons.

**Two parts must run together.** The browser extension controls the fields. A Python service on your PC checks the page. Installing the extension alone leaves the scanner offline.

[Install on Windows](#install-on-windows) · [Try the demo](#try-the-demo) · [Everyday use](#everyday-use) · [Troubleshooting](#troubleshooting)

## Install on Windows

These steps use Windows PowerShell and a desktop Chromium browser. Use a separate Chrome profile for testing. Edge users can follow the equivalent steps below, although Edge has not been independently tested.

### 1. Install the prerequisites

- [Python 3.11 for Windows](https://www.python.org/downloads/release/python-3119/) — choose the 64-bit Windows installer for a standard x64 PC. Enable **Add python.exe to PATH** during installation.
- [Git for Windows](https://git-scm.com/download/win) — required for the model download even if you download the application as a ZIP.
- Google Chrome or Microsoft Edge. A GPU is optional. Initial setup needs internet access and room for Python packages and model files.

Close and reopen PowerShell after installing the tools. Check both commands.

```powershell
python --version
git --version
```

Expect Python 3.11.x and a Git version number. If another Python version appears, see [Troubleshooting](#troubleshooting).

### 2. Download the project

Open PowerShell and run these commands one at a time. They create a folder named **PhishGuard** inside your Windows user folder.

```powershell
cd $HOME
git clone https://github.com/theluyashwanth-hub/-PhishGuard.git PhishGuard
cd .\PhishGuard
```

If GitHub asks you to sign in, use an account with access to this repository. If you already downloaded the project using **Code → Download ZIP**, extract it completely. Open the extracted folder containing `start.cmd`, `setup_models.py` and `requirements.txt`. Type `powershell` in File Explorer’s address bar and press Enter. Skip the clone commands.

**Run all remaining commands from that project folder.** Keep the folder in a permanent location because Chrome loads the extension directly from it.

### 3. Install the Python packages

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The first command creates a private Python environment inside the project. The remaining commands use it directly, so you do not need to activate it or change PowerShell permissions. Wait for each command to finish. If a command reports an error, resolve it before continuing.

### 4. Prepare the models once

The GitHub download contains the code and configuration files. **The model weights are downloaded or built separately.** Run the included helper.

```powershell
.\.venv\Scripts\python.exe .\setup_models.py
```

The helper downloads the page classifier from a pinned revision, builds the demo URL classifier locally using invented addresses and checks that both models load. The first run can take several minutes on a CPU. Keep the terminal open. If both checkpoints already exist, the helper checks them without rebuilding them.

Look for **Both models loaded successfully**. You do not need a training dataset, an API key or a separate database for the demo. See [model credits and permissions](ATTRIBUTION.md) for provenance.

### 5. Start the local service

```powershell
.\start.cmd
```

Wait for **READY - Both models loaded**. Leave the server window open while using PhishGuard. A demonstration page should open automatically. If it opens in another browser, copy the address into the Chrome profile you plan to use.

Open [the service health check](http://127.0.0.1:18764/health) on the same PC. A working installation returns a response like this.

```json
{"service":"PhishGuard","ready":true,"engine":"url-diagnostics-2"}
```

The service can be ready before the extension is installed. Complete the next step to enable the warning banner and field protection.

### 6. Load the extension

1. In Chrome, enter `chrome://extensions/` in the address bar. In Edge, use `edge://extensions/`.
2. Turn on **Developer mode** and click **Load unpacked**.
3. Select the **extension** folder inside your project. It contains `manifest.json`, `guard.js`, `worker.js` and the popup files. Select the folder itself.
4. Check that **PhishGuard** appears and is enabled. In the browser’s Extensions menu, pin it to the toolbar.
5. Return to the demo tab and **refresh it**. Tabs opened before installation must be reloaded. Click the PhishGuard icon and look for **Server online · Both models ready**.

To find the exact folder to select, open another PowerShell window in the project folder and run `Resolve-Path .\extension`.

## Try the demo

Use only fictional data. You do not need to enter or submit anything.

1. Open [the local demo](http://127.0.0.1:18764/) in the profile where you installed PhishGuard.
2. Expect **Dangerous** and two disabled input fields. This result is intentional. The demo requests sensitive information over HTTP at a numeric address.
3. Click **Dismiss**. The banner disappears, but the fields should stay locked.
4. Open the toolbar popup. Review the reasons and choose **Review unlock** followed by **I accept the risk — unlock once**. The two demo fields should become editable.
5. Refresh the page or select **Scan again**. The lock should return. This confirms that the browser and local service are communicating.

## Everyday use

After restarting your PC, double-click `start.cmd` in the project folder, wait for **READY**, then open or refresh the page you want to check. You only need to install the extension once per browser profile. If a service is already running, the launcher opens the demo and exits.

| Popup status | What happens | What to do |
| --- | --- | --- |
| Checking | Recognized fields are held during the scan. | Wait for a result. |
| Safe | The score is below 0.40. Held fields are released. | Verify the site address before entering anything sensitive. |
| Suspicious | The score is at least 0.40 but below 0.75. Fields stay locked. | Read the warning and verify the destination independently. |
| Dangerous | The score is 0.75 or higher. Fields stay locked. | Leave the page if you cannot verify it. |
| Unavailable | The local check failed. Detected fields stay locked. | Check the service and choose **Retry scan**. |

**Scan controls.** The popup shows the current host, risk score and reasons. **Scan again** starts a fresh check. A changed form or page can also reset an earlier unlock. Enable **Only show alerts on pages with sensitive fields** to reduce banners while keeping scans active.

**How to interpret the numbers.** The demo uses the page model and rules for decisions. The URL model was trained on synthetic examples, so its displayed score is diagnostic only. A high URL score alone does not trigger a warning. Risk is a decision score, not a probability. A Safe result does not certify the page or its links.

**Privacy and limits.** The extension sends the address without its query or fragment, selected visible text, field categories and destination metadata to the local service. It skips input values, but titles, visible text and paths can still contain personal information. No scan history is saved. Custom controls and malicious scripts can bypass field protection. Keep your browser’s built-in protection enabled.

## Stop, update or remove

- **Stop for now.** Disable the extension in the browser first, then press Ctrl+C in the original server window. If the extension stays enabled without the server, detected fields can remain locked.
- **Update a Git installation.** Stop the service. In the project folder run `git pull --ff-only`, repeat steps 3–4 if dependencies or models changed, then start the server. On the extensions page, reload PhishGuard, enable it and refresh open tabs.
- **Remove.** Choose **Remove** on the extensions page and stop the service. The project folder contains the local environment, model files and startup log. Keep any files or training work you want before removing the folder.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Python is missing or opens the Microsoft Store | Reopen PowerShell after installing Python. If `py -3.11 --version` works, use `py -3.11 -m venv .venv` in step 3. |
| Git is missing or the repository cannot be found | Install Git, reopen PowerShell and check repository access. Keep the leading hyphen in `-PhishGuard.git`. |
| Cannot find requirements.txt or start.cmd | Open PowerShell inside the extracted project folder. Run `Get-ChildItem` to confirm the files are present. |
| Model download or training stopped | Check internet access, disk space and the first error above the failure. Rerun step 4 after correcting it. Preserve any custom checkpoints. |
| Double-clicking the launcher appears to do nothing | Run `.\start.cmd` from PowerShell. Check `Get-Content .\startup.log -Tail 30` and the health link. A second launcher can exit when the server is already running. |
| Missing Python package | Repeat the pip commands in step 3 using the project’s own Python executable. |
| Port 18764 is busy | Check the health link. If it identifies a ready PhishGuard service, use it. Otherwise identify what owns the port before stopping anything. |
| Chrome reports a missing manifest | Select the folder that directly contains `manifest.json`. Extract the ZIP before loading it. |
| Server online but no scan appears | Verify the current browser profile and extension site access. Reload a normal HTTP or HTTPS page. Browser settings, new tabs and internal pages cannot be scanned. |
| Unexpected warning | Review the host and reasons. Try a fresh scan. Report the browser version and a sanitized example without credentials, private URLs or account details. |

## Optional developer checks

From the project folder, run the rule tests and synthetic language checks. The language examples are development fixtures and cannot establish real-world accuracy.

```powershell
.\.venv\Scripts\python.exe -m pytest test_guard.py -q
.\.venv\Scripts\python.exe evaluate.py
```

For the isolated browser test, stop the normal service first. The test starts its own service on port 18764.

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe browser_test.py
```

[Two-page overview](output/pdf/PhishGuard-Short-Overview.pdf) · [Major project report](output/pdf/PhishGuard-Major-Project-Report.pdf)
