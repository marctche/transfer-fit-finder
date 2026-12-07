from services.sample_data import sample_players
from utils.scoring import age_score, recommend_players, score_player


def test_goal_scorer_rewards_strikers_and_output():
    players = sample_players()
    haaland = next(player for player in players if player["name"] == "Erling Haaland")

    recommendation = score_player(haaland, "goal_scorer")

    assert recommendation["fit_score"] >= 85
    assert recommendation["score_parts"]["position_fit"] == 100
    assert "strong scoring rate" in recommendation["strengths"]


def test_creative_midfielder_returns_ranked_recommendations():
    recommendations = recommend_players(
        sample_players(),
        club_name="Chelsea",
        need="creative_midfielder",
        data_mode="sample",
    )

    assert recommendations
    assert recommendations[0]["fit_score"] >= recommendations[-1]["fit_score"]
    assert all(item["player"]["team"]["name"] != "Chelsea" for item in recommendations)


def test_age_score_buckets_are_explicit():
    assert age_score(20) == 100
    assert age_score(23) == 80
    assert age_score(25) == 60
    assert age_score(27) == 30
    assert age_score(30) == 10
    assert age_score(None) == 50
