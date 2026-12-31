from pathlib import Path
import sys

WINDOWS = sys.platform == 'win32'
DEFAULT_ENGINE = 'tinyasr' if WINDOWS else 'whisper'
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT if getattr(sys, 'frozen', False) else ROOT / 'work'
RATE = 16000
FRAME = 512
