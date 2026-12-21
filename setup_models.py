"""Prepare the two local checkpoints for a fresh PhishGuard checkout."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = "https://github.com/theluyashwanth-hub/phishlang.git"
REVISION = "6b7283854ef8a6edc73f945c1ce7e51b2e1dc4fd"


def prepare():
    os.chdir(Path(__file__).resolve().parent)
    source = Path("phishlang")
    base = source / "src/model/model.safetensors"
    page = Path("models/page/model.safetensors")
    url = Path("models/url/model.safetensors")
    if page.parent.exists() and not page.is_file():
        sys.exit("Incomplete models/page folder. Restore its weights before continuing.")
    if page.is_file() and not url.is_file():
        sys.exit("Custom page model found. Restore the matching URL checkpoint before continuing.")
    if not page.is_file() and not base.is_file():
        if source.exists():
            sys.exit(f"Existing folder is incomplete. Restore {base} and its tokenizer first.")
        print("Downloading the pinned page model with Git...", flush=True)
        with tempfile.TemporaryDirectory(dir=".") as temp:
            repo = Path(temp) / "reference"

            def git(*args):
                subprocess.run(["git", "-C", str(repo), *args], check=True)

            repo.mkdir()
            git("init", "-q")
            git("remote", "add", "origin", SOURCE)
            git("sparse-checkout", "set", "--no-cone", "/src/model/")
            git("fetch", "--depth=1", "--filter=blob:none", "origin", REVISION)
            git("checkout", "--detach", REVISION)
            repo.rename(source)
    if not url.is_file():
        print("Building the demo URL model. Leave this window open...", flush=True)
        subprocess.run([sys.executable, "-u", "train.py"], check=True)
    from main import load, models
    load()
    if set(models) != {"page", "url"}:
        sys.exit("Model verification failed.")
    print("Both models loaded successfully. Run .\\start.cmd next.")


if __name__ == "__main__":
    try:
        prepare()
    except FileNotFoundError as error:
        sys.exit(f"{error}. Check that Git is installed and restart PowerShell.")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Setup stopped. Check the command output above and retry. {error}")
