import os
import signal
import subprocess
import sys
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

# Robust import of config in both packaged and non-packaged modes
try:
	from app.config import get_playwright_cli_path  # type: ignore
except Exception:
	try:
		from .config import get_playwright_cli_path  # type: ignore
	except Exception:
		from config import get_playwright_cli_path  # type: ignore

CREATE_NEW_PROCESS_GROUP = 0x00000200


class Recorder:
	def __init__(self, exports_dir: Path) -> None:
		self.exports_dir = exports_dir
		self.process: Optional[subprocess.Popen] = None
		self.output_path: Optional[Path] = None

	@property
	def is_running(self) -> bool:
		return self.process is not None and self.process.poll() is None

	def _resolve_playwright_cli(self) -> Optional[str]:
		# Configured path takes precedence
		configured = get_playwright_cli_path()
		if configured and Path(configured).exists():
			return configured
		# PATH-based discovery
		if os.name == "nt":
			cli = shutil.which("playwright.cmd") or shutil.which("playwright.exe")
		else:
			cli = shutil.which("playwright")
		return cli

	def start(self) -> Path:
		self.exports_dir.mkdir(parents=True, exist_ok=True)
		timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
		self.output_path = self.exports_dir / f"recording_{timestamp}.py"

		cli = self._resolve_playwright_cli()
		if cli:
			cmd = [
				cli,
				"codegen",
				"--target",
				"python",
				"--browser",
				"chromium",
				"-o",
				str(self.output_path),
			]
		else:
			# Fallback to python -m playwright only when not frozen (safe)
			if getattr(sys, "frozen", False):
				raise RuntimeError(
					"Playwright CLI not found. Configure it via Settings > Locate Playwright CLI."
				)
			cmd = [
				sys.executable,
				"-m",
				"playwright",
				"codegen",
				"--target",
				"python",
				"--browser",
				"chromium",
				"-o",
				str(self.output_path),
			]

		self.process = subprocess.Popen(
			cmd,
			creationflags=CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
		)
		return self.output_path

	def stop(self) -> Path:
		if not self.is_running:
			raise RuntimeError("Recorder is not running")

		assert self.process is not None
		try:
			if os.name == "nt":
				os.kill(self.process.pid, signal.CTRL_BREAK_EVENT)  # type: ignore[attr-defined]
			else:
				self.process.send_signal(signal.SIGINT)
			self.process.wait(timeout=10)
		except Exception:
			self.process.terminate()
			try:
				self.process.wait(timeout=5)
			except Exception:
				self.process.kill()
		finally:
			self.process = None

		if not self.output_path or not self.output_path.exists():
			raise RuntimeError("Recording did not produce an output script. Try again.")

		return self.output_path
