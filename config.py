import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CACHE_DIR = Path("/tmp/transfer-fit-cache") if os.getenv("VERCEL") else BASE_DIR / ".cache"

API_FOOTBALL_BASE_URL = "https://v3.football.api-sports.io"
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "")

PREMIER_LEAGUE_ID = 39
DEFAULT_SEASON = 2024
DEFAULT_CLUB = "Chelsea"
DEFAULT_NEED = "creative_midfielder"

CACHE_TTL_SECONDS = 60 * 60 * 24
MAX_LEAGUE_PLAYER_API_PAGES = 3
MAX_TEAM_PLAYER_API_PAGES = 3
