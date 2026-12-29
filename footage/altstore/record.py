"""Record the booted simulator until the command given ends: record.py OUT_DIR -- COMMAND..."""
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "ios"))
from film import record  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
stop = threading.Event()
camera = threading.Thread(target=record, args=(out, stop))
camera.start()
time.sleep(3)
code = subprocess.run(sys.argv[3:]).returncode
stop.set()
camera.join(180)
sys.exit(code)
