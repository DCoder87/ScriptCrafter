import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import traceback

# Robust imports to work both as a package and as a frozen EXE
try:
	from app.recorder import Recorder  # type: ignore
	from app.replayer import Replayer  # type: ignore
	from app.bootstrap import ensure_playwright_browsers  # type: ignore
	from app.config import set_playwright_cli_path, get_playwright_cli_path, set_python_interpreter_path, get_python_interpreter_path  # type: ignore
except Exception:
	try:
		from .recorder import Recorder  # type: ignore
		from .replayer import Replayer  # type: ignore
		from .bootstrap import ensure_playwright_browsers  # type: ignore
		from .config import set_playwright_cli_path, get_playwright_cli_path, set_python_interpreter_path, get_python_interpreter_path  # type: ignore
	except Exception:
		from recorder import Recorder  # type: ignore
		from replayer import Replayer  # type: ignore
		from bootstrap import ensure_playwright_browsers  # type: ignore
		from config import set_playwright_cli_path, get_playwright_cli_path, set_python_interpreter_path, get_python_interpreter_path  # type: ignore

APP_TITLE = "Test Script Generator"


def _base_dir() -> Path:
	if getattr(sys, "frozen", False):
		return Path(sys.executable).resolve().parent
	return Path(__file__).resolve().parent.parent


def _log_path() -> Path:
	return _base_dir() / "app_startup.log"


def log_exception(e: BaseException) -> None:
	try:
		with _log_path().open("a", encoding="utf-8") as f:
			f.write("==== Unhandled exception ===\n")
			traceback.print_exc(file=f)
			f.write("\n")
	except Exception:
		pass


EXPORTS_DIR = _base_dir() / "exports"


class App(tk.Tk):
	def __init__(self) -> None:
		super().__init__()
		self.title(APP_TITLE)
		self.geometry("720x360")
		self.resizable(False, False)

		self.recorder = Recorder(EXPORTS_DIR)
		self.replayer = Replayer()

		self._build_ui()
		self._post_init()

	def _build_ui(self) -> None:
		pad = 8
		container = tk.Frame(self)
		container.pack(fill=tk.BOTH, expand=True, padx=pad, pady=pad)

		self.start_btn = tk.Button(container, text="Start Recording", width=24, command=self.on_start_recording)
		self.stop_btn = tk.Button(container, text="Stop Recording", width=24, state=tk.DISABLED, command=self.on_stop_recording)
		self.replay_btn = tk.Button(container, text="Replay Script", width=24, command=self.on_replay)
		self.open_exports_btn = tk.Button(container, text="Open Exports Folder", width=24, command=self.on_open_exports)
		self.settings_cli_btn = tk.Button(container, text="Locate Playwright CLI...", width=24, command=self.on_locate_cli)
		self.settings_py_btn = tk.Button(container, text="Locate Python for Replay...", width=24, command=self.on_locate_python)

		self.status_lbl = tk.Label(container, text="Ready.")
		self.log_box = tk.Text(container, height=10, state=tk.DISABLED)

		self.start_btn.grid(row=0, column=0, padx=pad, pady=pad, sticky="w")
		self.stop_btn.grid(row=0, column=1, padx=pad, pady=pad, sticky="w")
		self.replay_btn.grid(row=1, column=0, padx=pad, pady=pad, sticky="w")
		self.open_exports_btn.grid(row=1, column=1, padx=pad, pady=pad, sticky="w")
		self.settings_cli_btn.grid(row=2, column=0, padx=pad, pady=pad, sticky="w")
		self.settings_py_btn.grid(row=2, column=1, padx=pad, pady=pad, sticky="w")
		self.status_lbl.grid(row=3, column=0, columnspan=2, sticky="w", padx=pad)
		self.log_box.grid(row=4, column=0, columnspan=2, sticky="nsew", padx=pad, pady=(pad, 0))

		container.grid_rowconfigure(4, weight=1)
		container.grid_columnconfigure(0, weight=1)
		container.grid_columnconfigure(1, weight=1)

	def _post_init(self) -> None:
		EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
		self.log("Ensuring Playwright browsers are installed (first run may take a minute)...")

		def _ensure():
			try:
				ensure_playwright_browsers()
				success_msg = "Playwright is ready."
				self.log(success_msg)
				self.set_status(success_msg)
			except Exception as exc:
				self.log(f"Bootstrap error: {exc}")
				self.set_status("Bootstrap failed; recording may prompt an install.")

		threading.Thread(target=_ensure, daemon=True).start()

	def set_status(self, text: str) -> None:
		self.status_lbl.configure(text=text)

	def log(self, text: str) -> None:
		self.log_box.configure(state=tk.NORMAL)
		self.log_box.insert(tk.END, text + "\n")
		self.log_box.configure(state=tk.DISABLED)
		self.log_box.see(tk.END)

	def on_locate_cli(self) -> None:
		initial = get_playwright_cli_path() or ""
		if sys.platform.startswith("win"):
			filetypes = [("Playwright CLI", "playwright.cmd"), ("Playwright EXE", "playwright.exe"), ("All Files", "*.*")]
		else:
			filetypes = [("Playwright CLI", "playwright"), ("All Files", "*.*")]
		path = filedialog.askopenfilename(title="Locate Playwright CLI", filetypes=filetypes, initialdir=str(Path(initial).parent) if initial else None)
		if not path:
			return
		set_playwright_cli_path(path)
		self.log(f"Saved Playwright CLI path: {path}")
		self.set_status("Playwright CLI saved. You can start recording now.")

	def on_locate_python(self) -> None:
		initial = get_python_interpreter_path() or ""
		filetypes = [("Python Interpreter", "python.exe"), ("All Files", "*.*")] if sys.platform.startswith("win") else [("Python Interpreter", "python"), ("All Files", "*.*")]
		path = filedialog.askopenfilename(title="Locate Python Interpreter for Replay", filetypes=filetypes, initialdir=str(Path(initial).parent) if initial else None)
		if not path:
			return
		set_python_interpreter_path(path)
		self.log(f"Saved Python interpreter path: {path}")
		self.set_status("Python interpreter saved for Replay.")

	def on_start_recording(self) -> None:
		if self.recorder.is_running:
			messagebox.showinfo(APP_TITLE, "Recording already in progress.")
			return
			
		self.set_status("Starting recorder...")
		self.log("Launching Playwright recorder...")

		def _start():
			try:
				output_path = self.recorder.start()
				self.log(f"Recording to: {output_path}")
				self.set_status("Recording... Perform actions in the opened browser.")
				self.start_btn.configure(state=tk.DISABLED)
				self.stop_btn.configure(state=tk.NORMAL)
			except Exception as exc:
				msg = str(exc)
				if "Playwright CLI not found" in msg or "Configure it via Settings" in msg:
					self.log("Playwright CLI not found. Please click 'Locate Playwright CLI...' and select the executable.")
					self.set_status("Playwright CLI required. Click 'Locate Playwright CLI...'")
					messagebox.showinfo(APP_TITLE, "Playwright CLI not found. Click 'Locate Playwright CLI...' to select it.")
				else:
					self.log(f"Failed to start recorder: {exc}")
					self.set_status("Failed to start recorder.")

		threading.Thread(target=_start, daemon=True).start()

	def on_stop_recording(self) -> None:
		if not self.recorder.is_running:
			messagebox.showinfo(APP_TITLE, "No recording is active.")
			return

		self.set_status("Stopping recorder...")
		self.log("Attempting graceful stop; this finalizes the exported script.")

		def _stop():
			try:
				output_path = self.recorder.stop()
				self.log(f"Saved: {output_path}")
				self.set_status("Recording saved.")
			except Exception as exc:
				self.log(f"Stop error: {exc}")
				self.set_status("Stop failed; check logs.")
			finally:
				self.start_btn.configure(state=tk.NORMAL)
				self.stop_btn.configure(state=tk.DISABLED)

		threading.Thread(target=_stop, daemon=True).start()

	def on_replay(self) -> None:
		file_path = filedialog.askopenfilename(
			title="Select exported script",
			filetypes=[("Python Scripts", "*.py"), ("All Files", "*.*")],
			initialdir=str(EXPORTS_DIR),
		)
		if not file_path:
			return

		self.log(f"Replaying: {file_path}")
		self.set_status("Replaying in a visible browser...")

		def _replay():
			try:
				self.replayer.replay_script(file_path)
				self.log("Replay finished.")
				self.set_status("Replay finished.")
			except Exception as exc:
				self.log(f"Replay error: {exc}")
				messagebox.showerror(APP_TITLE, f"Replay failed: {exc}")
				self.set_status("Replay failed.")

		threading.Thread(target=_replay, daemon=True).start()

	def on_open_exports(self) -> None:
		path = EXPORTS_DIR
		path.mkdir(parents=True, exist_ok=True)
		if sys.platform.startswith("win"):
			os.startfile(str(path))
		else:
			messagebox.showinfo(APP_TITLE, f"Exports at: {path}")


def main() -> None:
	def _hook(exc_type, exc, tb):
		log_exception(exc)
		try:
			messagebox.showerror(APP_TITLE, f"Unexpected error: {exc}")
		except Exception:
			pass
	
	sys.excepthook = _hook

	app = App()
	app.mainloop()


if __name__ == "__main__":
	try:
		main()
	except Exception as e:
		log_exception(e)
		raise
