# launcher_gui.py
"""
Simple GUI launcher (offline) for the Streamlit app.
- Creates/uses .venv
- Installs requirements on demand (button)
- Starts/stops Streamlit
- Opens browser to http://localhost:8501

No external APIs. Works locally.
"""
from __future__ import annotations

import os
import sys
import subprocess
import threading
import queue
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

BASE_DIR = Path(__file__).resolve().parent
VENV_DIR = BASE_DIR / ".venv"
APP_FILE = BASE_DIR / "app.py"
REQ_FILE = BASE_DIR / "requirements.txt"
DEFAULT_URL = "http://localhost:8501"


def _is_windows() -> bool:
    return os.name == "nt"


def venv_python() -> Path:
    if _is_windows():
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def ensure_venv(log):
    if not VENV_DIR.exists():
        log("Creating virtual environment (.venv)...")
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV_DIR)])
        log("Venv created.")


def pip_install(log):
    ensure_venv(log)
    py = venv_python()
    log("Installing/updating requirements (pip)...")
    subprocess.check_call([str(py), "-m", "pip", "install", "-r", str(REQ_FILE)])
    log("Requirements installed.")


class LauncherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Analyst English Trainer — Launcher")
        self.geometry("760x520")
        self.minsize(700, 480)

        self.proc: subprocess.Popen | None = None
        self.out_q: "queue.Queue[str]" = queue.Queue()

        # UI
        self._build_ui()
        self.after(150, self._drain_output)

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        header = ttk.Frame(self, padding=12)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(1, weight=1)

        ttk.Label(header, text="🧠 Analyst English Trainer", font=("Segoe UI", 16, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(header, text="Offline launcher: install → start → open browser", foreground="#666").grid(row=1, column=0, sticky="w", pady=(4, 0))

        controls = ttk.Frame(self, padding=(12, 6))
        controls.grid(row=1, column=0, sticky="ew")
        controls.columnconfigure(6, weight=1)

        self.status_var = tk.StringVar(value="Status: idle")
        ttk.Label(controls, textvariable=self.status_var).grid(row=0, column=0, sticky="w", padx=(0, 10))

        self.btn_install = ttk.Button(controls, text="Install/Update", command=self.on_install)
        self.btn_install.grid(row=0, column=1, padx=5)

        self.btn_start = ttk.Button(controls, text="Start app", command=self.on_start)
        self.btn_start.grid(row=0, column=2, padx=5)

        self.btn_open = ttk.Button(controls, text="Open in browser", command=self.on_open)
        self.btn_open.grid(row=0, column=3, padx=5)

        self.btn_stop = ttk.Button(controls, text="Stop", command=self.on_stop, state="disabled")
        self.btn_stop.grid(row=0, column=4, padx=5)

        self.port_var = tk.StringVar(value="8501")
        ttk.Label(controls, text="Port:").grid(row=0, column=5, padx=(18, 4))
        ttk.Entry(controls, width=7, textvariable=self.port_var).grid(row=0, column=6, sticky="w")

        # Log box
        log_frame = ttk.Frame(self, padding=12)
        log_frame.grid(row=2, column=0, sticky="nsew")
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_text = tk.Text(log_frame, wrap="word", height=18)
        self.log_text.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=scroll.set)

        footer = ttk.Frame(self, padding=(12, 0, 12, 12))
        footer.grid(row=3, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)

        ttk.Label(
            footer,
            text="Tip: First run → click Install/Update once. Next runs → Start app.",
            foreground="#666"
        ).grid(row=0, column=0, sticky="w")

    def log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")

    def set_status(self, msg: str):
        self.status_var.set(f"Status: {msg}")

    def _run_bg(self, fn, done_msg: str | None = None):
        def worker():
            try:
                self.set_status("working…")
                fn()
                if done_msg:
                    self.out_q.put(done_msg)
            except subprocess.CalledProcessError as e:
                self.out_q.put(f"[ERROR] Command failed: {e}")
                messagebox.showerror("Error", f"Command failed.\n\n{e}")
            except Exception as e:
                self.out_q.put(f"[ERROR] {e}")
                messagebox.showerror("Error", str(e))
            finally:
                self.set_status("idle" if self.proc is None else "running")
        threading.Thread(target=worker, daemon=True).start()

    def on_install(self):
        self._run_bg(lambda: pip_install(self.out_q.put), done_msg="Install/Update done ✅")

    def on_start(self):
        if self.proc is not None and self.proc.poll() is None:
            messagebox.showinfo("Info", "App is already running.")
            return
        try:
            port = int(self.port_var.get().strip())
        except Exception:
            messagebox.showerror("Error", "Port must be a number.")
            return

        def start():
            ensure_venv(self.out_q.put)
            py = venv_python()
            # Start streamlit headless (no extra console UI), but it will log to stdout
            cmd = [
                str(py), "-m", "streamlit", "run", str(APP_FILE),
                "--server.headless", "true",
                "--server.port", str(port),
            ]
            self.out_q.put("Starting Streamlit…")
            self.out_q.put(" ".join(cmd))
            self.proc = subprocess.Popen(
                cmd,
                cwd=str(BASE_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            self.btn_stop.configure(state="normal")
            self.set_status("running")
            # Read output stream
            assert self.proc.stdout is not None
            for line in self.proc.stdout:
                self.out_q.put(line.rstrip("\n"))
            self.out_q.put("Streamlit stopped.")
            self.proc = None
            self.btn_stop.configure(state="disabled")
            self.set_status("idle")

        threading.Thread(target=start, daemon=True).start()

    def on_open(self):
        try:
            port = int(self.port_var.get().strip())
        except Exception:
            port = 8501
        url = f"http://localhost:{port}"
        webbrowser.open(url)

    def on_stop(self):
        if self.proc is None:
            return
        if self.proc.poll() is None:
            self.out_q.put("Stopping…")
            try:
                self.proc.terminate()
            except Exception:
                pass

    def _drain_output(self):
        try:
            while True:
                msg = self.out_q.get_nowait()
                self.log(msg)
        except queue.Empty:
            pass
        self.after(150, self._drain_output)


def main():
    os.chdir(BASE_DIR)
    app = LauncherApp()
    app.mainloop()


if __name__ == "__main__":
    main()
