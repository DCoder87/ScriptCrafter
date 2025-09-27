import runpy
import subprocess
import sys
from pathlib import Path

# Try robust config import
try:
	from app.config import get_playwright_cli_path, get_python_interpreter_path  # type: ignore
except Exception:
	try:
		from .config import get_playwright_cli_path, get_python_interpreter_path  # type: ignore
	except Exception:
		from config import get_playwright_cli_path, get_python_interpreter_path  # type: ignore


class Replayer:
	def _python_from_cli(self) -> Path:
		# Prefer explicitly configured Python interpreter
		configured_py = get_python_interpreter_path()
		if configured_py and Path(configured_py).exists():
			return Path(configured_py)
		cli = get_playwright_cli_path()
		if not cli:
			raise RuntimeError("Playwright CLI is not configured. Use 'Locate Playwright CLI...' first.")
		cli_path = Path(cli)
		candidate = (cli_path.parent.parent / "python.exe") if sys.platform.startswith("win") else Path(sys.executable)
		if candidate.exists():
			return candidate
		if not getattr(sys, "frozen", False):
			return Path(sys.executable)
		raise RuntimeError("Could not locate Python interpreter for replay. Click 'Locate Python for Replay...' or install Playwright for Python.")

	def replay_script(self, script_path: str) -> None:
		path = Path(script_path)
		if not path.exists():
			raise FileNotFoundError(f"Script not found: {path}")

		# Try in-process first to benefit from bundled modules
		try:
			runpy.run_path(str(path), run_name="__main__")
			return
		except ModuleNotFoundError:
			python_path = self._python_from_cli()
			subprocess.run([str(python_path), str(path)], check=True)
