"""Start the local web version of Xianxia Life.

    python3 run_web.py                 # http://localhost:8000
    python3 run_web.py --port 9000     # port lain
    python3 run_web.py --host 0.0.0.0  # bisa dibuka dari HP di jaringan yang sama

Save file yang dipakai sama dengan versi CLI (`save.json`), jadi progres bisa
dilanjutkan di kedua mode. Override dengan XIANXIA_SAVE=/path/ke/save.json.
"""

import argparse
import os
import sys
from pathlib import Path

from xianxia.web import serve

DEFAULT_SAVE = Path(os.environ.get("XIANXIA_SAVE") or (Path(__file__).resolve().parent / "save.json"))


def main(argv):
    parser = argparse.ArgumentParser(description="Xianxia Life — versi web lokal")
    parser.add_argument("--host", default="0.0.0.0", help="alamat bind (default 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="port (default 8000)")
    parser.add_argument("--save", default=str(DEFAULT_SAVE), help="lokasi save.json")
    args = parser.parse_args(argv)
    return serve(Path(args.save), host=args.host, port=args.port)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
