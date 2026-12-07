from config import DEFAULT_SEASON

NEEDS = {
    "goal_scorer": "Goal scorer",
    "creative_midfielder": "Creative midfielder",
    "ball_winning_midfielder": "Ball-winning midfielder",
    "reliable_defender": "Reliable defender",
    "young_prospect": "Young prospect",
    "low_card_risk": "Low-card-risk player",
}

STAT_CAPS = {
    "goals_per_90": 0.85,
    "assists_per_90": 0.45,
    "goal_assist_per_90": 1.0,
    "shots_on_target_per_90": 1.4,
    "tackles_per_90": 3.5,
    "interceptions_per_90": 2.5,
    "minutes": 2500,
    "rating": 7.5,
    "cards_per_90": 0.35,
}

POSITION_FIT = {
    "goal_scorer": {"ST": 100, "CF": 95, "ATT": 90, "LW": 75, "RW": 75, "CAM": 55, "MID": 40, "DEF": 10},
    "creative_midfielder": {
        "CAM": 100,
        "CM": 90,
        "MID": 90,
        "LW": 80,
        "RW": 80,
        "ATT": 72,
        "ST": 45,
        "CF": 55,
        "CDM": 40,
        "DEF": 10,
    },
    "ball_winning_midfielder": {"CDM": 100, "CM": 85, "MID": 85, "CB": 65, "DEF": 60, "LB": 45, "RB": 45},
    "reliable_defender": {"CB": 100, "DEF": 95, "LB": 85, "RB": 85, "CDM": 60, "MID": 50, "GK": 40},
    "young_prospect": {
        "ST": 100,
        "CF": 100,
        "ATT": 100,
        "CAM": 100,
        "CM": 100,
        "MID": 100,
        "CDM": 100,
        "LW": 100,
        "RW": 100,
        "CB": 100,
        "DEF": 100,
        "LB": 100,
        "RB": 100,
        "GK": 75,
    },
    "low_card_risk": {
        "GK": 100,
        "ST": 90,
        "CF": 90,
        "ATT": 88,
        "LW": 85,
        "RW": 85,
        "CAM": 80,
        "CM": 75,
        "MID": 75,
        "LB": 65,
        "RB": 65,
        "CDM": 60,
        "CB": 60,
        "DEF": 60,
    },
}

WEIGHTS = {
    "goal_scorer": {
        "goals_per_90": 45,
        "shots_on_target_per_90": 20,
        "minutes": 15,
        "rating": 10,
        "position_fit": 10,
    },
    "creative_midfielder": {
        "assists_per_90": 40,
        "goals_per_90": 15,
        "minutes": 15,
        "rating": 15,
        "position_fit": 15,
    },
    "ball_winning_midfielder": {
        "tackles_per_90": 30,
        "interceptions_per_90": 25,
        "minutes": 15,
        "discipline": 15,
        "position_fit": 15,
    },
    "reliable_defender": {
        "minutes": 30,
        "discipline": 25,
        "rating": 15,
        "interceptions_per_90": 15,
        "position_fit": 15,
    },
    "young_prospect": {
        "age_score": 35,
        "minutes": 20,
        "goal_assist_per_90": 20,
        "rating": 10,
        "position_fit": 15,
    },
    "low_card_risk": {
        "discipline": 45,
        "minutes": 25,
        "rating": 15,
        "position_fit": 15,
    },
}


MIN_RECOMMENDATION_MINUTES = 450


def recommend_players(players, club_name, need, data_mode="sample", limit=8):
    need = need if need in NEEDS else "creative_midfielder"
    recommendations = []
    for player in players:
        if player["team"]["name"].lower() == club_name.lower():
            continue
        if not has_meaningful_stats(player):
            continue
        recommendation = score_player(player, need, data_mode)
        recommendations.append(recommendation)
    recommendations.sort(key=lambda item: item["fit_score"], reverse=True)
    return recommendations[:limit]


def has_meaningful_stats(player):
    return (player.get("stats", {}).get("minutes") or 0) >= MIN_RECOMMENDATION_MINUTES


def score_player(player, need, data_mode="sample"):
    components = score_components(player, need)
    weighted = WEIGHTS[need]
    total_weight = sum(weighted.values())
    raw_score = sum(components[key] * weight for key, weight in weighted.items()) / total_weight
    fit_score = int(round(raw_score))
    strengths, risks = explain_components(components, need)
    display_player = {
        **player,
        "initials": initials(player["name"]),
        "use_photo": data_mode != "sample" and bool(player.get("photo")),
    }
    return {
        "player": display_player,
        "need": need,
        "need_label": NEEDS[need],
        "fit_score": fit_score,
        "score_tone": score_tone(fit_score),
        "score_parts": {key: round(value, 1) for key, value in components.items()},
        "strengths": strengths,
        "risks": risks,
        "data_mode": data_mode,
        "reason": reason_for_fit(player, need, strengths, risks),
    }


def score_components(player, need):
    stats = player.get("stats", {})
    minutes = stats.get("minutes") or 0
    goals = stats.get("goals") or 0
    assists = stats.get("assists") or 0
    shots_on_target = optional_stat(stats.get("shots_on_target"))
    tackles = optional_stat(stats.get("tackles"))
    interceptions = optional_stat(stats.get("interceptions"))
    rating = stats.get("rating")
    position = player.get("position") or "UNK"

    return {
        "goals_per_90": normalize(per_90(goals, minutes), STAT_CAPS["goals_per_90"]),
        "assists_per_90": normalize(per_90(assists, minutes), STAT_CAPS["assists_per_90"]),
        "goal_assist_per_90": normalize(per_90(goals + assists, minutes), STAT_CAPS["goal_assist_per_90"]),
        "shots_on_target_per_90": normalize(
            per_90(shots_on_target, minutes), STAT_CAPS["shots_on_target_per_90"]
        ),
        "tackles_per_90": normalize(per_90(tackles, minutes), STAT_CAPS["tackles_per_90"]),
        "interceptions_per_90": normalize(
            per_90(interceptions, minutes), STAT_CAPS["interceptions_per_90"]
        ),
        "minutes": normalize(minutes, STAT_CAPS["minutes"]),
        "rating": normalize(rating if rating is not None else 3.75, STAT_CAPS["rating"]),
        "discipline": discipline_score(stats, minutes),
        "age_score": age_score(player.get("age")),
        "position_fit": POSITION_FIT.get(need, {}).get(position, 50),
    }


def normalize(value, cap):
    if value is None:
        return 50
    return min(max(value, 0) / cap, 1) * 100


def per_90(value, minutes):
    if not minutes:
        return 0
    return value / minutes * 90


def optional_stat(value):
    return 0 if value is None else value


def discipline_score(stats, minutes):
    yellow_cards = stats.get("yellow_cards") or 0
    red_cards = stats.get("red_cards") or 0
    weighted_cards = yellow_cards + red_cards * 3
    penalty = normalize(per_90(weighted_cards, minutes), STAT_CAPS["cards_per_90"])
    return max(0, 100 - penalty)


def age_score(age):
    if age is None:
        return 50
    if 18 <= age <= 21:
        return 100
    if 22 <= age <= 23:
        return 80
    if 24 <= age <= 25:
        return 60
    if 26 <= age <= 28:
        return 30
    return 10


def explain_components(components, need):
    weighted_keys = WEIGHTS[need].keys()
    sorted_parts = sorted(
        ((key, components[key]) for key in weighted_keys),
        key=lambda item: item[1],
        reverse=True,
    )
    strengths = [label_for_part(key) for key, value in sorted_parts if value >= 75][:3]
    risks = [risk_for_part(key) for key, value in sorted_parts if value < 45][:2]
    if not strengths:
        strengths = ["Balanced statistical profile"]
    if not risks:
        risks = ["No major statistical red flags"]
    return strengths, risks


def label_for_part(key):
    labels = {
        "goals_per_90": "strong scoring rate",
        "assists_per_90": "creative output",
        "goal_assist_per_90": "direct attacking impact",
        "shots_on_target_per_90": "shot threat",
        "tackles_per_90": "ball-winning volume",
        "interceptions_per_90": "reading of play",
        "minutes": "regular minutes",
        "rating": "high match rating",
        "discipline": "low card risk",
        "age_score": "development upside",
        "position_fit": "natural role fit",
    }
    return labels.get(key, key.replace("_", " "))


def risk_for_part(key):
    labels = {
        "goals_per_90": "limited scoring output",
        "assists_per_90": "limited chance creation",
        "goal_assist_per_90": "limited end product",
        "shots_on_target_per_90": "low shot volume",
        "tackles_per_90": "low defensive volume",
        "interceptions_per_90": "limited interception output",
        "minutes": "limited minutes",
        "rating": "average match rating",
        "discipline": "card risk",
        "age_score": "older than prospect profile",
        "position_fit": "imperfect role fit",
    }
    return labels.get(key, key.replace("_", " "))


def reason_for_fit(player, need, strengths, risks):
    return (
        f"{player['name']} fits the {NEEDS[need].lower()} brief because of "
        f"{', '.join(strengths[:2])}. Watch point: {risks[0]}."
    )


def api_needs():
    return [{"id": key, "label": value} for key, value in NEEDS.items()]


def default_season():
    return DEFAULT_SEASON


def initials(name):
    parts = [part for part in name.replace("-", " ").split() if part]
    if not parts:
        return "PL"
    return "".join(part[0].upper() for part in parts[:2])


def score_tone(score):
    if score >= 85:
        return "elite"
    if score >= 75:
        return "strong"
    if score >= 65:
        return "good"
    if score >= 55:
        return "watch"
    return "low"
