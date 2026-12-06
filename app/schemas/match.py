from datetime import date, datetime, time, timezone
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


MatchType = Literal["SINGLES", "DOUBLES"]
Side = Literal["SIDE_1", "SIDE_2"]
PlayerSlot = Literal["PLAYER1", "PLAYER2", "PLAYER3", "PLAYER4"]
End = Literal["END_A", "END_B"]


class InitialOrder(BaseModel):
    first_server: PlayerSlot
    first_receiver: PlayerSlot
    service_order: list[PlayerSlot]
    receiving_order: list[PlayerSlot]


class CurrentGameServingState(BaseModel):
    game_number: int = Field(..., ge=1)
    first_server: PlayerSlot
    first_receiver: PlayerSlot
    service_order: list[PlayerSlot]
    receiving_order: list[PlayerSlot]
    current_server: PlayerSlot
    current_receiver: PlayerSlot
    ends: dict[Side, End]
    ends_changed_this_game: bool
    deciding_game_receiving_order_changed: bool


class ServingState(BaseModel):
    version: Literal[1] = 1
    match_type: MatchType
    initial_order: InitialOrder
    current_game: CurrentGameServingState
    expedite_active: bool

    @model_validator(mode="after")
    def validate_participants(self):
        participants = ["PLAYER1", "PLAYER2"]
        if self.match_type == "DOUBLES":
            participants.extend(["PLAYER3", "PLAYER4"])

        for order in (self.initial_order, self.current_game):
            if sorted(order.service_order) != sorted(participants):
                raise ValueError("service_order must contain each match participant once")
            if sorted(order.receiving_order) != sorted(participants):
                raise ValueError("receiving_order must contain each match participant once")
            if order.first_server not in participants or order.first_receiver not in participants:
                raise ValueError("Initial server and receiver must belong to this match")
            if order.service_order[0] != order.first_server:
                raise ValueError("service_order must start with first_server")
            if order.receiving_order[0] != order.first_receiver:
                raise ValueError("receiving_order must start with first_receiver")
            if any(
                _side_for(server, self.match_type)
                == _side_for(receiver, self.match_type)
                for server, receiver in zip(
                    order.service_order, order.receiving_order
                )
            ):
                raise ValueError("Each server must be paired with a receiver on the opposing side")

        if self.current_game.game_number == 1:
            if self.current_game.first_server != self.initial_order.first_server:
                raise ValueError("Game 1 first_server must match initial_order")
            if self.current_game.first_receiver != self.initial_order.first_receiver:
                raise ValueError("Game 1 first_receiver must match initial_order")
        if set(self.current_game.ends) != {"SIDE_1", "SIDE_2"}:
            raise ValueError("ends must define SIDE_1 and SIDE_2")
        if self.current_game.ends["SIDE_1"] == self.current_game.ends["SIDE_2"]:
            raise ValueError("Sides must occupy opposite ends")
        if (
            self.current_game.current_server not in participants
            or self.current_game.current_receiver not in participants
        ):
            raise ValueError("Current server and receiver must belong to this match")
        if _side_for(
            self.current_game.current_server, self.match_type
        ) == _side_for(self.current_game.current_receiver, self.match_type):
            raise ValueError("Current server and receiver must be on opposing sides")
        return self


class MatchCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    match_type: MatchType
    best_of: Literal[3, 5, 7, 9]
    tournament_code: Optional[str] = None
    match_date: Optional[date] = None
    match_time: Optional[time] = None
    court_no: Optional[str] = None
    match_no: Optional[str] = None
    match_category: Optional[str] = None
    age_category: Optional[str] = None
    gender: Optional[str] = None
    round: Optional[str] = None
    player1_id: Optional[int] = None
    player1_name: str = Field(..., min_length=1, max_length=150)
    player2_id: Optional[int] = None
    player2_name: str = Field(..., min_length=1, max_length=150)
    player3_id: Optional[int] = None
    player3_name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    player4_id: Optional[int] = None
    player4_name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    digital_scorer_id: Optional[int] = None
    referee_1_id: Optional[int] = None
    referee_2_id: Optional[int] = None
    umpire_id: Optional[int] = None
    serving_state: ServingState

    @model_validator(mode="after")
    def validate_match(self):
        if self.match_type == "SINGLES":
            if any(
                (
                    self.player3_id,
                    self.player3_name,
                    self.player4_id,
                    self.player4_name,
                )
            ):
                raise ValueError("SINGLES cannot include PLAYER3 or PLAYER4")
        elif not self.player3_name or not self.player4_name:
            raise ValueError("DOUBLES requires all four player names")

        if self.serving_state.match_type != self.match_type:
            raise ValueError("serving_state match_type must match match_type")
        return self


class MatchUpdate(BaseModel):
    match_no: Optional[str] = None
    court_no: Optional[str] = None
    round_name: Optional[str] = None
    match_date: Optional[date] = None
    match_time: Optional[time] = None
    match_category: Optional[str] = None
    age_category: Optional[str] = None
    gender: Optional[str] = None
    digital_scorer_id: Optional[int] = None
    referee_1_id: Optional[int] = None
    referee_2_id: Optional[int] = None
    umpire_id: Optional[int] = None
    is_active: Optional[bool] = None
    status: Optional[Literal["LIVE"]] = None


class MatchEventType(str, Enum):
    RALLY = "RALLY"
    LET = "LET"
    WARNING = "WARNING"
    PENALTY = "PENALTY"
    CHANGE_OF_END = "CHANGE_OF_END"
    ORDER_CORRECTION = "ORDER_CORRECTION"
    EXPEDITE_ACTIVATED = "EXPEDITE_ACTIVATED"


class OrderCorrectionDetails(BaseModel):
    correction_type: Literal["SERVICE_ORDER", "RECEIVING_ORDER", "ENDS"]
    expected_server: Optional[PlayerSlot] = None
    actual_server: Optional[PlayerSlot] = None
    expected_receiver: Optional[PlayerSlot] = None
    actual_receiver: Optional[PlayerSlot] = None
    expected_ends: Optional[dict[Side, End]] = None
    actual_ends: Optional[dict[Side, End]] = None

    @model_validator(mode="after")
    def validate_correction(self):
        if self.correction_type == "ENDS":
            if self.expected_ends is None or self.actual_ends is None:
                raise ValueError("ENDS correction requires expected_ends and actual_ends")
        elif any(
            value is None
            for value in (
                self.expected_server,
                self.actual_server,
                self.expected_receiver,
                self.actual_receiver,
            )
        ):
            raise ValueError(
                "Service and receiving corrections require expected and actual "
                "server and receiver"
            )
        return self


class FinalMatchEvent(BaseModel):
    event_number: int = Field(..., ge=1)
    event_type: MatchEventType
    game_number: Optional[int] = Field(default=None, ge=1)
    point_awarded_side: Optional[Side] = None
    server: Optional[PlayerSlot] = None
    receiver: Optional[PlayerSlot] = None
    participant_slot: Optional[PlayerSlot] = None
    recorded_at: datetime
    elapsed_seconds: Optional[int] = Field(default=None, ge=0)
    details: Optional[dict] = None

    @field_validator("recorded_at", mode="before")
    @classmethod
    def validate_timestamp(cls, value):
        return _normalize_timestamp(value)

    @model_validator(mode="after")
    def validate_event(self):
        details = self.details or {}
        if self.event_type == MatchEventType.RALLY:
            required = (
                self.game_number,
                self.point_awarded_side,
                self.server,
                self.receiver,
                self.elapsed_seconds,
            )
            if any(value is None for value in required):
                raise ValueError("RALLY requires game, awarded side, server, receiver and elapsed time")
        elif self.event_type == MatchEventType.LET:
            if self.game_number is None or self.point_awarded_side is not None:
                raise ValueError("LET requires game_number and cannot award a point")
        elif self.event_type in (MatchEventType.WARNING, MatchEventType.PENALTY):
            if self.participant_slot is None or not str(details.get("reason", "")).strip():
                raise ValueError(f"{self.event_type.value} requires participant_slot and a reason")
            if self.event_type == MatchEventType.PENALTY and self.point_awarded_side is None:
                raise ValueError("PENALTY requires point_awarded_side")
        elif self.event_type == MatchEventType.CHANGE_OF_END:
            valid_triggers = ("BETWEEN_GAMES", "DECIDING_GAME_SIDE_REACHED_5")
            if self.game_number is None or details.get("trigger") not in valid_triggers:
                raise ValueError("CHANGE_OF_END requires a game_number and valid trigger")
        elif self.event_type == MatchEventType.ORDER_CORRECTION:
            if self.game_number is None or "correction" not in details:
                raise ValueError("ORDER_CORRECTION requires game_number and correction details")
            OrderCorrectionDetails.model_validate(details["correction"])
        elif self.event_type == MatchEventType.EXPEDITE_ACTIVATED:
            valid_reasons = ("ELAPSED_10_MINUTES", "JOINT_REQUEST")
            if (
                self.game_number is None
                or details.get("activation_reason") not in valid_reasons
            ):
                raise ValueError("EXPEDITE_ACTIVATED requires a game_number and valid activation_reason")

        if self.event_type != MatchEventType.RALLY and self.elapsed_seconds is None:
            self.elapsed_seconds = 0
        return self


class CompletedGameInput(BaseModel):
    game_number: int = Field(..., ge=1)
    side1_points: int = Field(..., ge=0)
    side2_points: int = Field(..., ge=0)
    game_winner: Side

    @model_validator(mode="after")
    def validate_result(self):
        if self.side1_points == self.side2_points:
            raise ValueError("A completed game cannot have tied scores")
        winner = "SIDE_1" if self.side1_points > self.side2_points else "SIDE_2"
        if self.game_winner != winner:
            raise ValueError("game_winner must agree with the submitted scores")
        if (
            max(self.side1_points, self.side2_points) < 11
            or abs(self.side1_points - self.side2_points) < 2
        ):
            raise ValueError("A completed game must reach 11 points and lead by 2")
        return self


class FinalMatchState(BaseModel):
    side1_games_won: int = Field(..., ge=0)
    side2_games_won: int = Field(..., ge=0)
    completed_games: list[CompletedGameInput] = Field(..., min_length=1)
    match_winner: Side
    serving_state: ServingState


class FinalizeMatchRequest(BaseModel):
    final_state: FinalMatchState
    events: list[FinalMatchEvent] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_events(self):
        game_count = len(self.final_state.completed_games)
        match_type = self.final_state.serving_state.match_type
        participants = ["PLAYER1", "PLAYER2"]
        if match_type == "DOUBLES":
            participants.extend(["PLAYER3", "PLAYER4"])

        previous_game = 0
        for number, event in enumerate(self.events, start=1):
            if event.event_number != number:
                raise ValueError("event_number must be continuous starting at 1")
            if event.game_number is not None:
                if (
                    event.game_number > game_count
                    or event.game_number < previous_game
                ):
                    raise ValueError(
                        "Event game numbers must be ordered and refer to a "
                        "completed game"
                    )
                previous_game = event.game_number
            for slot in (event.server, event.receiver, event.participant_slot):
                if slot is not None and slot not in participants:
                    raise ValueError("Event participant slot is not valid for this match")
            if event.event_type == MatchEventType.PENALTY:
                if (
                    _side_for(event.participant_slot, match_type)
                    == event.point_awarded_side
                ):
                    raise ValueError("PENALTY point_awarded_side must oppose the penalized participant")
        return self


class GameResponse(BaseModel):
    game_number: int
    side1_points: int
    side2_points: int
    game_winner: Side

    class Config:
        from_attributes = True


class MatchResponse(BaseModel):
    id: int
    match_type: MatchType
    best_of: Literal[3, 5, 7, 9]
    status: Literal["SCHEDULED", "LIVE", "COMPLETED"]
    tournament_code: Optional[str] = None
    match_date: Optional[date] = None
    match_time: Optional[time] = None
    match_no: Optional[str] = None
    court_no: Optional[str] = None
    round_name: Optional[str] = None
    match_category: Optional[str] = None
    age_category: Optional[str] = None
    gender: Optional[str] = None
    player1_id: Optional[int] = None
    player1_name: str
    player2_id: Optional[int] = None
    player2_name: str
    player3_id: Optional[int] = None
    player3_name: Optional[str] = None
    player4_id: Optional[int] = None
    player4_name: Optional[str] = None
    side1_points: Optional[int] = None
    side2_points: Optional[int] = None
    side1_games_won: int
    side2_games_won: int
    match_winner: Optional[Side] = None
    serving_state: Optional[ServingState] = None
    digital_scorer_id: Optional[int] = None
    referee_1_id: Optional[int] = None
    referee_2_id: Optional[int] = None
    umpire_id: Optional[int] = None
    is_active: bool

    class Config:
        from_attributes = True

    @model_validator(mode="after")
    def hide_live_state(self):
        if self.status == "LIVE":
            self.side1_points = None
            self.side2_points = None
            self.serving_state = None
        return self


class CurrentGameResponse(BaseModel):
    game_number: int
    side1_points: int
    side2_points: int


class MatchScoreboardResponse(BaseModel):
    match: MatchResponse
    current_game: Optional[CurrentGameResponse] = None
    completed_games: list[GameResponse] = Field(default_factory=list)
    side1_games_won: int = Field(..., ge=0)
    side2_games_won: int = Field(..., ge=0)
    match_winner: Optional[Side] = None
    current_server: Optional[PlayerSlot] = None
    current_receiver: Optional[PlayerSlot] = None
    status: Literal["SCHEDULED", "LIVE", "COMPLETED"]

    @model_validator(mode="after")
    def validate_persisted_scoreboard(self):
        if self.status == "LIVE":
            if any(
                (
                    self.current_game is not None,
                    self.current_server is not None,
                    self.current_receiver is not None,
                )
            ):
                raise ValueError(
                    "Persisted live scoreboard cannot claim current scoring or "
                    "service state"
                )
        elif self.status == "COMPLETED" and self.current_game is not None:
            raise ValueError("Completed matches cannot have a current game")
        return self


class MatchEventResponse(BaseModel):
    id: int
    event_number: int
    event_type: MatchEventType
    game_number: Optional[int] = None
    point_awarded_side: Optional[Side] = None
    server: Optional[PlayerSlot] = None
    receiver: Optional[PlayerSlot] = None
    participant_slot: Optional[PlayerSlot] = None
    recorded_at: datetime
    elapsed_seconds: int = 0
    details: Optional[dict] = None

    class Config:
        from_attributes = True

    @field_validator("recorded_at", mode="before")
    @classmethod
    def normalize_recorded_at(cls, value):
        return _normalize_timestamp(value)


def _side_for(slot: str, match_type: str) -> str:
    if match_type == "SINGLES":
        return "SIDE_1" if slot == "PLAYER1" else "SIDE_2"
    return "SIDE_1" if slot in ("PLAYER1", "PLAYER2") else "SIDE_2"


def _normalize_timestamp(value) -> datetime:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("recorded_at must be a valid ISO-8601 timestamp") from exc
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("recorded_at must include a valid timezone")
    return value.astimezone(timezone.utc)
