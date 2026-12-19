# PhishGuard

Desktop Chromium research prototype based on S. S. Roy and S. Nilizadeh, [PhishLang](https://arxiv.org/abs/2408.05667). The supplied PhishLang repository remains unchanged. Its MobileBERT weights and tokenizer in phishlang/src/model supply page inference and initialize the demo URL checkpoint. No license file was apparent at its root. Check permission before sharing the weights or derivatives.

## Set up a fresh clone

The Git repository excludes model weights, training archives and the separate PhishLang checkout. From the PhishGuard root, use Python 3.11 and Git to install dependencies, fetch the reference revision and build the demo URL weights. Access to the linked reference repository is required. Skip these steps if both local checkpoints already exist.

```powershell
python -m pip install -r requirements.txt
git clone https://github.com/theluyashwanth-hub/phishlang.git phishlang
git -C phishlang checkout 6b7283854ef8a6edc73f945c1ce7e51b2e1dc4fd
python train.py
```

Before starting, check for both `phishlang/src/model/model.safetensors` and `models/url/model.safetensors`. The separate candidate classifier is optional. Version 1.1 displays the synthetic URL score for diagnostics only, superseding the earlier weighting described in the [major project report](output/pdf/PhishGuard-Major-Project-Report.pdf). See also the [two-page overview](output/pdf/PhishGuard-Short-Overview.pdf).

## Run on Windows

1. Use Python 3.11 in this directory. For a new environment run `python -m pip install -r requirements.txt`. This computer already has the runtime packages.
2. Double-click start.cmd and leave the console open. Wait for READY. The demo opens automatically. Check http://127.0.0.1:18764/health for ready=true or read startup.log if it fails. If already running, the second launcher opens the demo and exits. The service binds to 127.0.0.1 on port 18764.
3. In a separate test profile open chrome://extensions or edge://extensions, enable Developer mode, choose Load unpacked and select the extension folder. Pin PhishGuard. Reload existing tabs.
4. Visit http://127.0.0.1:18764/ and use dummy information only. Expect a warning and two disabled fields. Open the toolbar popup, review reasons and scores, then confirm unlock twice. Reload to reset. Dismissing a warning leaves fields locked. The popup setting suppresses banners on pages without sensitive fields.
5. Disable or remove the extension before stopping the server with Ctrl+C. If offline it keeps detected fields locked until retry or explicit unlock.

## Development stages

1. Adapt the supplied page classifier to FastAPI. The extension sends selected page text, title, field categories, action origins, link and script origins, and the page URL without credentials, query or fragment. It never reads input values. Text echoed by a site and URL paths can still contain private information. No scan history is saved. Only the display preference persists.
2. Fine-tune a separate URL checkpoint. Running `python train.py` reproduces the synthetic URL model using 256 invented examples before splitting, updating the last encoder layer and classification head. The supplied phishing archives use brand and timestamp filenames, which cannot supply original URLs.
3. Combine evidence. Cross-host or insecure HTTPS-to-HTTP submission adds 0.80, HTTP sensitive fields 0.55, IP host 0.42 and a recognized brand outside listed domains 0.45. Version 1.1 displays the synthetic URL score for diagnostics only. The demo adds 0.90 times the page score, reduced to 0.30 for fewer than 128 text characters after false alarms on short examples. This can miss short threats without rule matches. Real-data mode uses URL 0.40 and page 0.60. The total is capped at 1. Scores below 0.40 are Safe, from 0.40 Suspicious and from 0.75 Dangerous. These are provisional decision scores, not calibrated probabilities.
4. Guard detected passwords, OTPs and payment fields during checks and risky results. A changed snapshot resets consent. Each matched HTTP(S) frame is assessed separately. Cross-host checks include subdomains and may flag legitimate identity providers. Arbitrary scripts can bypass DOM protection. Custom controls, shadow DOM, embedded frames, autofill and changing pages may evade checks or cause repeated locks. Safe means no alert threshold was reached.
5. Verify with `python -m pytest test_guard.py -q` and, while the service is stopped, `python browser_test.py` with Playwright Chromium installed. Run `python evaluate.py` for synthetic English, Hindi and Telugu smoke checks. The 12 examples reuse URL patterns and informed the short-text adjustment. Results in evaluation.txt are development observations only. Timings exclude browser and network overhead.

## Real-data training and evaluation still required

The search-context-1 update requires a detected sensitive field for the brand mismatch rule. HTTPS /search results on exact Google, Google India and Bing hosts without sensitive fields or form actions exclude the raw page score from the decision. This avoids treating quoted third-party text as the search provider's own content. A newly detected credential form restores normal scoring. Links are evaluated on navigation, never certified by the search page verdict. The synthetic URL score no longer contributes to any live decision. The current health endpoint reports url-diagnostics-2.

Run `python train_candidate.py` from the workspace with the original PhishLang sample archives to fit an experimental replacement classification head on frozen MobileBERT embeddings. The candidate directory is separate from the active models. Its validation counts use rows [benign, phishing] and columns [predicted benign, predicted phishing] at a standalone 0.40 cutoff. These are reconstructed 128-token examples grouped by filename prefix, with potential overlap with the original encoder training data. They omit link and script origins. They cannot establish real-world accuracy. The service uses up to 512 tokens, so a matching browser evaluation is required before deployment.

Use a separate working copy because training replaces checkpoints and splits. Prepare a rights-cleared CSV with url, html and binary label columns (1 phishing, 0 legitimate). Run `python train.py pages.csv` with internet for initial pretrained weights and preferably a GPU. HTML is parsed offline. The script drops missing values and duplicate raw URLs, groups by registrable domain, uses five of seven stratified folds for training and one each for validation and testing, weights classes, and selects the best validation F1 over three epochs. Review duplicates across mirrors, labels, split balance and preprocessing differences before deployment. Training HTML uses input types and more body text than the live extension.

Run `python evaluate.py validation` to compare model-only cutoffs and a character TF-IDF logistic baseline. Fix the chosen threshold in main.py and evaluate.py before running `python evaluate.py test` once. Evaluate end-to-end rules separately on realistic held-out browser fixtures. No CompPhish training, independent multilingual benchmark, production validation or Edge-specific testing has been completed.
