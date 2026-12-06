from datetime import timezone

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
    transaction,
)
from app.models.player import Player
from app.repositories.match_repo import MatchRepository
from app.schemas.match import FinalizeMatchRequest, MatchCreate, MatchUpdate
from app.schemas.match import MatchResponse
from app.utils.logger import logger

VALID_BEST_OF = {3, 5, 7, 9}


class MatchService:

    @staticmethod
    def build_match_response(match):
        match_data = {
            attribute.key: getattr(match, attribute.key)
            for attribute in inspect(match).mapper.column_attrs
        }
        return MatchResponse.model_validate(match_data)

    @staticmethod
    def create_match(db: Session, data: MatchCreate):
        if data.best_of not in VALID_BEST_OF:
            raise BadRequestException("best_of must be 3, 5, 7, or 9")

        for player_id in (
            data.player1_id,
            data.player2_id,
            data.player3_id,
            data.player4_id,
        ):
            if player_id is None:
                continue
            player = (
                db.query(Player)
                .filter(
                    Player.id == player_id,
                    Player.is_active == True,
                    Player.is_deleted == False,
                )
                .first()
            )
            if player is None:
                raise BadRequestException(
                    f"Registered player {player_id} does not exist or is inactive"
                )

        payload = data.model_dump(exclude={"round"})
        payload["round_name"] = data.round
        payload["serving_state"] = data.serving_state.model_dump(mode="json")

        logger.info(
            f"Creating {data.match_type} match: "
            f"{data.player1_name} vs {data.player2_name}"
        )

        return MatchRepository.create_match(db, payload)

    @staticmethod
    def get_match_by_id(db: Session, match_id: int, for_update: bool = False):
        match = MatchRepository.get_match_by_id(db, match_id, for_update=for_update)
        if not match:
            raise NotFoundException("Match not found")
        return match

    @staticmethod
    def get_match_events(db: Session, match_id: int):
        MatchService.get_match_by_id(db, match_id)
        return MatchRepository.get_match_events(db, match_id)

    @staticmethod
    def get_all_matches(
        db: Session,
        page: int,
        page_size: int,
        status_filter: str | None,
        is_complete: bool | None = None,
    ):
        return MatchRepository.get_all_matches(
            db, page, page_size, status_filter, is_complete
        )

    @staticmethod
    def update_match(db: Session, match_id: int, data: MatchUpdate):
        match = MatchService.get_match_by_id(db, match_id)
        if match.status == "COMPLETED":
            raise ConflictException("Completed matches cannot be modified")

        update_data = data.model_dump(exclude_unset=True)
        if update_data.get("status") == "LIVE" and match.status != "SCHEDULED":
            raise ConflictException("Only scheduled matches can be started")

        return MatchRepository.update_match(db, match, update_data)

    @staticmethod
    def delete_match(db: Session, match_id: int, deleted_by: int | None = None):
        match = MatchService.get_match_by_id(db, match_id)
        MatchRepository.delete_match(db, match, deleted_by)
        return True

    @staticmethod
    def restore_match(db: Session, match_id: int):
        result = MatchRepository.restore_match(db, match_id)
        if not result:
            raise NotFoundException("Match not found")
        return result

    @staticmethod
    def get_scoreboard(db: Session, match_id: int):
        match = MatchService.get_match_by_id(db, match_id)
        completed_games = MatchRepository.get_match_games(db, match_id)

        return {
            "match": match,
            "current_game": None,
            "completed_games": completed_games,
            "side1_games_won": match.side1_games_won,
            "side2_games_won": match.side2_games_won,
            "match_winner": match.match_winner,
            "current_server": None,
            "current_receiver": None,
            "status": match.status,
        }

    @staticmethod
    def _validate_final_state(match, data: FinalizeMatchRequest):
        if match.match_type not in ("SINGLES", "DOUBLES"):
            raise BadRequestException("Invalid saved match type")
        if match.best_of not in VALID_BEST_OF:
            raise BadRequestException("Invalid saved best_of format")

        participants = ["PLAYER1", "PLAYER2"]
        if match.match_type == "DOUBLES":
            participants.extend(["PLAYER3", "PLAYER4"])

        for slot in participants:
            name = getattr(match, f"{slot.lower()}_name", None)
            if not name or not name.strip():
                raise BadRequestException("Match player configuration is incomplete")

        final_state = data.final_state
        if final_state.serving_state.match_type != match.match_type:
            raise BadRequestException(
                "Serving-state match type does not match the match"
            )

        wins_needed = match.best_of // 2 + 1
        max_games = match.best_of
        games = final_state.completed_games
        if not wins_needed <= len(games) <= max_games:
            raise BadRequestException(
                "Completed game count is incompatible with best_of"
            )

        side1_wins = 0
        side2_wins = 0
        for game_number, game in enumerate(games, start=1):
            if game.game_number != game_number:
                raise BadRequestException(
                    "Completed game numbers must be continuous starting at 1"
                )
            if game.side1_points == game.side2_points:
                raise BadRequestException("A completed game cannot have tied scores")

            winner = "SIDE_1" if game.side1_points > game.side2_points else "SIDE_2"
            if game.game_winner != winner:
                raise BadRequestException(
                    "Game winner must agree with the submitted game scores"
                )
            if (
                max(game.side1_points, game.side2_points) < 11
                or abs(game.side1_points - game.side2_points) < 2
            ):
                raise BadRequestException(
                    "A completed game must reach 11 points and lead by 2"
                )

            if game.game_winner == "SIDE_1":
                side1_wins += 1
            else:
                side2_wins += 1

            if max(side1_wins, side2_wins) >= wins_needed and game_number < len(games):
                raise BadRequestException(
                    "Completed games cannot follow a match-winning game"
                )

        if (
            final_state.side1_games_won != side1_wins
            or final_state.side2_games_won != side2_wins
        ):
            raise BadRequestException(
                "Match game totals must match the completed game results"
            )
        if final_state.match_winner == "SIDE_1":
            winner_games, loser_games = side1_wins, side2_wins
        else:
            winner_games, loser_games = side2_wins, side1_wins
        if winner_games < wins_needed or loser_games >= wins_needed:
            raise BadRequestException(
                "Match winner must have enough game wins for the configured format"
            )

        previous_game_number = 0
        for event_number, event in enumerate(data.events, start=1):
            if event.event_number != event_number:
                raise BadRequestException(
                    "event_number must start at 1 and be continuous"
                )
            if event.game_number is not None:
                if (
                    event.game_number > len(games)
                    or event.game_number < previous_game_number
                ):
                    raise BadRequestException(
                        "Event game numbers must be ordered and refer to completed games"
                    )
                previous_game_number = event.game_number

            for slot in (event.server, event.receiver, event.participant_slot):
                if slot is not None and slot not in participants:
                    raise BadRequestException(
                        "Event participant slot is not valid for this match"
                    )

    @staticmethod
    def finalize_match(
        db: Session,
        match_id: int,
        data: FinalizeMatchRequest,
    ):
        normalized_event_rows = []
        for event in data.events:
            recorded_at = event.recorded_at.astimezone(timezone.utc).replace(
                tzinfo=None
            )
            normalized_event_rows.append(
                {
                    "event_number": event.event_number,
                    "event_type": event.event_type.value,
                    "game_number": event.game_number,
                    "point_awarded_side": event.point_awarded_side,
                    "server": event.server,
                    "receiver": event.receiver,
                    "participant_slot": event.participant_slot,
                    "elapsed_seconds": event.elapsed_seconds or 0,
                    "recorded_at": recorded_at,
                    "details": event.details,
                }
            )

        with transaction(db, "finalize table tennis match"):
            match = MatchService.get_match_by_id(db, match_id, for_update=True)
            if match.status == "COMPLETED" or match.match_winner:
                raise ConflictException("Match is already completed")
            if match.status != "LIVE":
                raise ConflictException("Only live matches can be finalized")
            if MatchRepository.has_match_events(
                db, match.id
            ) or MatchRepository.get_match_games(db, match.id):
                raise ConflictException("Match already has persisted games or events")

            MatchService._validate_final_state(match, data)
            final_state = data.final_state
            final_game = final_state.completed_games[-1]

            MatchRepository.update_match(
                db,
                match,
                {
                    "side1_points": final_game.side1_points,
                    "side2_points": final_game.side2_points,
                    "side1_games_won": final_state.side1_games_won,
                    "side2_games_won": final_state.side2_games_won,
                    "match_winner": final_state.match_winner,
                    "status": "COMPLETED",
                    "serving_state": final_state.serving_state.model_dump(
                        mode="json"
                    ),
                },
                commit=False,
            )

            for game in final_state.completed_games:
                MatchRepository.add_match_game(
                    db,
                    {
                        "match_id": match.id,
                        "game_number": game.game_number,
                        "side1_points": game.side1_points,
                        "side2_points": game.side2_points,
                        "game_winner": game.game_winner,
                    },
                    commit=False,
                )

            MatchRepository.create_match_events(db, match.id, normalized_event_rows)

        return MatchService.get_scoreboard(db, match_id)
