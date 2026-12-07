GRID_COORDINATES = {
    "1:1": {"x": 50, "y": 88},
    "2:1": {"x": 18, "y": 68},
    "2:2": {"x": 39, "y": 70},
    "2:3": {"x": 61, "y": 70},
    "2:4": {"x": 82, "y": 68},
    "3:1": {"x": 32, "y": 52},
    "3:2": {"x": 50, "y": 54},
    "3:3": {"x": 68, "y": 52},
    "4:1": {"x": 28, "y": 34},
    "4:2": {"x": 50, "y": 32},
    "4:3": {"x": 72, "y": 34},
    "5:1": {"x": 50, "y": 15},
}

POSITION_SLOTS = [
    {"grid": "1:1", "slot": "GK", "positions": ["GK"]},
    {"grid": "2:1", "slot": "LB", "positions": ["LB", "LWB", "DEF", "CB"]},
    {"grid": "2:2", "slot": "CB", "positions": ["CB", "DEF", "CDM", "LB", "RB"]},
    {"grid": "2:3", "slot": "CB", "positions": ["CB", "DEF", "CDM", "RB", "LB"]},
    {"grid": "2:4", "slot": "RB", "positions": ["RB", "RWB", "DEF", "CB"]},
    {"grid": "3:1", "slot": "CDM", "positions": ["CDM", "MID", "CM", "CB"]},
    {"grid": "3:2", "slot": "CM", "positions": ["CM", "MID", "CDM", "CAM"]},
    {"grid": "3:3", "slot": "CAM", "positions": ["CAM", "MID", "CM", "ATT", "RW", "LW"]},
    {"grid": "4:1", "slot": "LW", "positions": ["LW", "LM", "ATT", "ST", "CF"]},
    {"grid": "5:1", "slot": "ST", "positions": ["ST", "CF", "ATT", "LW", "RW"]},
    {"grid": "4:3", "slot": "RW", "positions": ["RW", "RM", "ATT", "ST", "CF"]},
]


def with_coordinates(lineup):
    players = []
    use_photo = lineup.get("photo_mode") in {"live", "cache"}
    fixture = lineup.get("fixture", {})
    opponent = fixture.get("opponent") or "Opponent"
    venue = fixture.get("venue") or "home"
    if lineup.get("data_mode") == "projected":
        matchup = "Minutes by position"
    else:
        matchup = f"vs {opponent}" if venue == "home" else f"@ {opponent}"
    for index, player in enumerate(lineup.get("players", [])):
        coordinates = GRID_COORDINATES.get(player.get("grid")) or fallback_coordinates(index)
        players.append(
            {
                **player,
                **coordinates,
                "initials": initials(player.get("name", "")),
                "use_photo": use_photo and bool(player.get("photo")),
            }
        )
    return {**lineup, "fixture": {**fixture, "matchup": matchup}, "players": players}


def projected_lineup_from_players(players, club, source_mode="sample"):
    club_players = [
        player
        for player in players
        if player.get("team", {}).get("name", "").lower() == club.get("name", "").lower()
    ]
    ranked_players = sorted(
        club_players,
        key=lambda player: (
            player.get("stats", {}).get("minutes") or 0,
            player.get("stats", {}).get("rating") or 0,
        ),
        reverse=True,
    )

    selected = []
    selected_ids = set()
    for slot in POSITION_SLOTS:
        player = best_player_for_slot(ranked_players, selected_ids, slot["positions"])
        if not player:
            continue
        selected.append(lineup_player(player, slot["grid"], slot["slot"]))
        selected_ids.add(player.get("id"))

    if len(selected) < 11:
        used_grids = {player["grid"] for player in selected}
        open_slots = [slot for slot in POSITION_SLOTS if slot["grid"] not in used_grids]
        for player, grid in zip(
            (player for player in ranked_players if player.get("id") not in selected_ids),
            open_slots,
        ):
            selected.append(lineup_player(player, grid["grid"], grid["slot"]))

    return {
        "fixture": {
            "id": None,
            "label": "Predicted XI",
            "opponent": None,
            "venue": "home",
            "date": "Player-season minutes",
        },
        "team": club,
        "formation": "4-3-3",
        "data_mode": "projected",
        "photo_mode": source_mode,
        "players": selected[:11],
    }


def best_player_for_slot(players, selected_ids, positions):
    for position in positions:
        match = next(
            (
                player
                for player in players
                if player.get("id") not in selected_ids and player.get("position") == position
            ),
            None,
        )
        if match:
            return match
    return None


def lineup_player(player, grid, slot):
    return {
        "id": player.get("id"),
        "name": player.get("name") or "Unknown player",
        "position": player.get("position") or "UNK",
        "photo": player.get("photo"),
        "grid": grid,
        "slot": slot,
    }


def fallback_coordinates(index):
    fallback = [
        {"x": 50, "y": 88},
        {"x": 20, "y": 70},
        {"x": 40, "y": 70},
        {"x": 60, "y": 70},
        {"x": 80, "y": 70},
        {"x": 35, "y": 52},
        {"x": 65, "y": 52},
        {"x": 25, "y": 34},
        {"x": 50, "y": 30},
        {"x": 75, "y": 34},
        {"x": 50, "y": 15},
    ]
    return fallback[index % len(fallback)]


def initials(name):
    parts = [part for part in name.replace("-", " ").split() if part]
    if not parts:
        return "XI"
    return "".join(part[0].upper() for part in parts[:2])
