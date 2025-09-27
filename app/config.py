import json
import sys
from pathlib import Path
from typing import Optional, Dict, Any


def _base_dir() -> Path:
	if getattr(sys, "frozen", False):
		return Path(sys.executable).resolve().parent
	return Path(__file__).resolve().parent.parent


_CONFIG_PATH = _base_dir() / "config.json"


def _read_config() -> Dict[str, Any]:
	if not _CONFIG_PATH.exists():
		return {}
	try:
		return json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
	except Exception:
		return {}


def _write_config(cfg: Dict[str, Any]) -> None:
	try:
		_CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
	except Exception:
		pass


def get_playwright_cli_path() -> Optional[str]:
	cfg = _read_config()
	val = cfg.get("playwright_cli_path")
	return str(val) if isinstance(val, str) and val else None


def set_playwright_cli_path(path: str) -> None:
	cfg = _read_config()
	cfg["playwright_cli_path"] = path
	_write_config(cfg)


def get_python_interpreter_path() -> Optional[str]:
	cfg = _read_config()
	val = cfg.get("python_interpreter_path")
	return str(val) if isinstance(val, str) and val else None


def set_python_interpreter_path(path: str) -> None:
	cfg = _read_config()
	cfg["python_interpreter_path"] = path
	_write_config(cfg)
