from pathlib import Path
import runpy
import sys


APP_DIR = Path(__file__).resolve().parent / "food_bot_extracted" / "food_bot"
if not (APP_DIR / "main.py").is_file():
    raise SystemExit(f"Bot loyihasi topilmadi: {APP_DIR}")

sys.path.insert(0, str(APP_DIR))
runpy.run_path(str(APP_DIR / "main.py"), run_name="__main__")
