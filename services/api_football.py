import requests

from config import (
    API_FOOTBALL_BASE_URL,
    API_FOOTBALL_KEY,
    DEFAULT_SEASON,
    MAX_LEAGUE_PLAYER_API_PAGES,
    MAX_TEAM_PLAYER_API_PAGES,
    PREMIER_LEAGUE_ID,
)
from services.cache import JsonCache
from services.sample_data import premier_league_teams, sample_players


class ApiFootballClient:
    def __init__(self, api_key=API_FOOTBALL_KEY, cache=None):
        self.api_key = api_key
        self.cache = cache or JsonCache()

    def _get(self, endpoint, params):
        cache_key = f"{endpoint}?{sorted(params.items())}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            errors = cached.get("errors")
            if errors and errors != [] and errors != {}:
                self.cache.delete(cache_key)
            else:
                return cached, "cache"

        if not self.api_key:
            raise RuntimeError("API_FOOTBALL_KEY is not configured")

        response = requests.get(
            f"{API_FOOTBALL_BASE_URL}{endpoint}",
            headers={"x-apisports-key": self.api_key},
            params=params,
            timeout=12,
        )
        response.raise_for_status()
        payload = response.json()
        errors = payload.get("errors")
        if errors and errors != [] and errors != {}:
            raise RuntimeError(f"API error: {errors}")
        self.cache.set(cache_key, payload)
        return payload, "live"

    def players(self, season=DEFAULT_SEASON):
        try:
            payloads, mode = self._player_pages(
                {"league": PREMIER_LEAGUE_ID, "season": season},
                MAX_LEAGUE_PLAYER_API_PAGES,
            )
            return normalize_api_player_pages(payloads), mode
        except Exception:
            return sample_players(), "sample"

    def players_for_team(self, team_id, season=DEFAULT_SEASON):
        try:
            payloads, mode = self._player_pages(
                {"league": PREMIER_LEAGUE_ID, "season": season, "team": team_id},
                MAX_TEAM_PLAYER_API_PAGES,
            )
            return normalize_api_player_pages(payloads), mode
        except Exception:
            fallback = [
                player
                for player in sample_players()
                if player.get("team", {}).get("id") == team_id
            ]
            return fallback, "sample"

    def players_for_teams(self, teams, season=DEFAULT_SEASON):
        all_players = []
        seen = set()
        modes = []
        for team in teams:
            team_id = team.get("id")
            if not team_id:
                continue
            players, mode = self.players_for_team(team_id, season)
            modes.append(mode)
            for player in players:
                key = (player.get("id"), player.get("team", {}).get("id"))
                if key in seen:
                    continue
                all_players.append(player)
                seen.add(key)
        if not all_players:
            return sample_players(), "sample"
        if "live" in modes:
            return all_players, "live"
        if "cache" in modes:
            return all_players, "cache"
        return all_players, "sample"

    def players_for_need(self, teams, need, season=DEFAULT_SEASON):
        endpoint_map = {
            "goal_scorer": ["/players/topscorers"],
            "creative_midfielder": ["/players/topassists", "/players/topscorers"],
            "young_prospect": ["/players/topassists", "/players/topscorers"],
        }
        endpoints = endpoint_map.get(need)
        if endpoints:
            players, mode = self.players_from_endpoints(endpoints, season)
            if players:
                return players, mode
        return self.players_for_teams(teams, season)

    def players_from_endpoints(self, endpoints, season=DEFAULT_SEASON):
        all_players = []
        seen = set()
        modes = []
        for endpoint in endpoints:
            try:
                payload, mode = self._get(endpoint, {"league": PREMIER_LEAGUE_ID, "season": season})
            except Exception:
                continue
            modes.append(mode)
            for player in normalize_api_players(payload):
                key = (player.get("id"), player.get("team", {}).get("id"))
                if key in seen:
                    continue
                all_players.append(player)
                seen.add(key)
        if not all_players:
            return [], "sample"
        if "live" in modes:
            return all_players, "live"
        return all_players, "cache"

    def _player_pages(self, params, max_pages):
        first_payload, mode = self._get("/players", {**params, "page": 1})
        payloads = [first_payload]
        total_pages = first_payload.get("paging", {}).get("total") or 1
        for page in range(2, min(total_pages, max_pages) + 1):
            payload, page_mode = self._get("/players", {**params, "page": page})
            payloads.append(payload)
            if page_mode == "live":
                mode = "live"
        return payloads, mode

    def teams(self, season=DEFAULT_SEASON):
        try:
            payload, mode = self._get("/teams", {"league": PREMIER_LEAGUE_ID, "season": season})
            teams = [
                {
                    "id": item["team"]["id"],
                    "name": item["team"]["name"],
                    "logo": item["team"].get("logo"),
                }
                for item in payload.get("response", [])
                if item.get("team")
            ]
            if not teams:
                raise RuntimeError("No teams returned")
            return sorted(teams, key=lambda team: team["name"]), mode
        except Exception:
            return premier_league_teams(), "sample"


def normalize_api_player_pages(payloads):
    players = []
    seen = set()
    for payload in payloads:
        for player in normalize_api_players(payload):
            key = (player["id"], player["team"]["id"])
            if key not in seen:
                players.append(player)
                seen.add(key)
    return players


def normalize_api_players(payload):
    players = []
    for item in payload.get("response", []):
        player = item.get("player", {})
        stat = (item.get("statistics") or [{}])[0]
        team = stat.get("team", {})
        games = stat.get("games", {})
        goals = stat.get("goals", {})
        shots = stat.get("shots", {})
        tackles = stat.get("tackles", {})
        cards = stat.get("cards", {})

        players.append(
            {
                "id": player.get("id"),
                "name": player.get("name") or "Unknown player",
                "age": player.get("age"),
                "nationality": player.get("nationality"),
                "photo": player.get("photo"),
                "team": {
                    "id": team.get("id"),
                    "name": team.get("name") or "Unknown club",
                    "logo": team.get("logo"),
                },
                "position": normalize_position(games.get("position")),
                "stats": {
                    "minutes": games.get("minutes") or 0,
                    "appearances": games.get("appearences") or games.get("appearances") or 0,
                    "goals": goals.get("total") or 0,
                    "assists": goals.get("assists") or 0,
                    "shots_on_target": shots.get("on"),
                    "tackles": tackles.get("total"),
                    "interceptions": tackles.get("interceptions"),
                    "yellow_cards": cards.get("yellow") or 0,
                    "red_cards": cards.get("red") or 0,
                    "rating": parse_rating(games.get("rating")),
                },
            }
        )
    return players


def normalize_position(position):
    if not position:
        return "UNK"
    mapping = {
        "Attacker": "ATT",
        "Midfielder": "MID",
        "Defender": "DEF",
        "Goalkeeper": "GK",
    }
    return mapping.get(position, position)


def parse_rating(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def team_logo(team_id):
    for team in premier_league_teams():
        if team.get("id") == team_id:
            return team.get("logo")
    return None
