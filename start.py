import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENV_DIR = BASE_DIR / ".venv"

def run(cmd):
    subprocess.run(cmd, shell=True, check=True)

def main():
    os.chdir(BASE_DIR)

    if not VENV_DIR.exists():
        print("Creating virtual environment...")
        run(f"{sys.executable} -m venv .venv")

    if os.name == "nt":
        activate = ".venv\\Scripts\\activate"
        python_exec = ".venv\\Scripts\\python"
    else:
        activate = "source .venv/bin/activate"
        python_exec = ".venv/bin/python"

    print("Installing requirements...")
    run(f"{python_exec} -m pip install -r requirements.txt")

    print("Starting Streamlit app...")
    run(f"{python_exec} -m streamlit run app.py")

if __name__ == "__main__":
    main()
