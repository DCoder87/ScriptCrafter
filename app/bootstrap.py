import os
import shutil
import subprocess
import sys


def ensure_playwright_browsers() -> None:
	# Prefer CLI to avoid recursion in frozen single-file mode
	cli = None
	if os.name == "nt":
		cli = shutil.which("playwright.cmd") or shutil.which("playwright.exe")
	else:
		cli = shutil.which("playwright")

	if cli:
		try:
			subprocess.run([cli, "--version"], check=True, capture_output=True)
		except Exception:
			pass
		subprocess.run([cli, "install", "chromium"], check=False)
		return

	# If not frozen, fallback to python -m playwright
	if not getattr(sys, "frozen", False):
		try:
			subprocess.run([sys.executable, "-m", "playwright", "--version"], check=True, capture_output=True)
		except Exception:
			pass
		subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)
		return

	# Frozen EXE and CLI not found: skip; UI will prompt for CLI when starting recording
	return
