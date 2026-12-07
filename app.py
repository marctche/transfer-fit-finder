from flask import Flask, render_template, request

from config import DEFAULT_CLUB, DEFAULT_NEED, DEFAULT_SEASON
from services.api_football import ApiFootballClient
from services.sample_data import find_club
from utils.lineup import projected_lineup_from_players, with_coordinates
from utils.response import error, success
from utils.scoring import api_needs, recommend_players


def create_app():
    app = Flask(__name__)
    client = ApiFootballClient()

    @app.route("/")
    def dashboard():
        club = request.args.get("club", DEFAULT_CLUB)
        need = request.args.get("need", DEFAULT_NEED)
        clubs, clubs_mode = client.teams(DEFAULT_SEASON)
        players, player_mode = client.players_for_need(clubs, need, DEFAULT_SEASON)
        club_record = find_club(club, clubs)
        if not club_record:
            club = DEFAULT_CLUB
            club_record = find_club(club, clubs)
        if not club_record and clubs:
            club_record = clubs[0]
        lineup_players, lineup_mode = client.players_for_team(club_record["id"], DEFAULT_SEASON)
        recommendations = recommend_players(players, club_record["name"], need, player_mode)
        lineup = projected_lineup_from_players(lineup_players, club_record, lineup_mode)
        return render_template(
            "dashboard.html",
            clubs=clubs,
            current_club=club_record,
            needs=api_needs(),
            current_need=need,
            season=DEFAULT_SEASON,
            recommendations=recommendations,
            selected=recommendations[0] if recommendations else None,
            lineup=with_coordinates(lineup),
            data_mode=player_mode,
        )

    @app.route("/api/docs")
    def api_docs():
        return render_template("api_docs.html", needs=api_needs(), default_season=DEFAULT_SEASON)

    @app.route("/api/needs")
    def needs():
        return success(api_needs(), data_mode="static")

    @app.route("/api/recommendations")
    def recommendations_api():
        club = request.args.get("club")
        need = request.args.get("need", DEFAULT_NEED)
        if not club:
            return error(400, "missing_club", "Provide a club query parameter.")
        clubs, _ = client.teams(DEFAULT_SEASON)
        players, mode = client.players_for_need(clubs, need, DEFAULT_SEASON)
        club_record = find_club(club, clubs)
        if not club_record:
            return error(404, "club_not_found", "No Premier League club matched that name.")
        if need not in {item["id"] for item in api_needs()}:
            return error(400, "invalid_need", "The requested transfer need is not supported.")
        data = {
            "club": club_record,
            "season": DEFAULT_SEASON,
            "need": need,
            "recommendations": recommend_players(players, club_record["name"], need, mode),
        }
        return success(data, data_mode=mode)

    @app.route("/api/player/<int:player_id>")
    def player_api(player_id):
        clubs, _ = client.teams(DEFAULT_SEASON)
        players, mode = client.players_for_teams(clubs, DEFAULT_SEASON)
        player = next((item for item in players if item["id"] == player_id), None)
        if not player:
            return error(404, "player_not_found", "No player matched that id.")
        return success(player, data_mode=mode)

    @app.route("/api/lineup")
    def lineup_api():
        club = request.args.get("club")
        if not club:
            return error(400, "missing_club", "Provide a club query parameter.")
        clubs, _ = client.teams(DEFAULT_SEASON)
        club_record = find_club(club, clubs)
        if not club_record:
            return error(404, "club_not_found", "No Premier League club matched that name.")
        players, player_mode = client.players_for_team(club_record["id"], DEFAULT_SEASON)
        lineup = projected_lineup_from_players(players, club_record, player_mode)
        return success(with_coordinates(lineup), data_mode="projected")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
