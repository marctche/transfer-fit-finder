import json

from config import DATA_DIR


def load_json(filename):
    with (DATA_DIR / filename).open(encoding="utf-8") as handle:
        return json.load(handle)


def sample_players():
    return load_json("sample_players.json")


def premier_league_teams():
    return load_json("premier_league_teams.json")


def available_clubs(players=None):
    clubs = {team["name"].lower(): team for team in premier_league_teams()}
    players = players or []
    for player in players:
        team = player["team"]
        clubs[team["name"].lower()] = team
    return sorted(clubs.values(), key=lambda team: team["name"])


def find_club(name, players=None):
    if not name:
        return None
    normalized = name.strip().lower()
    clubs = players if players and all("team" not in item for item in players) else available_clubs(players)
    for club in clubs:
        club_name = club["name"].lower()
        if normalized == club_name or normalized in club_name:
            return club
    return None
