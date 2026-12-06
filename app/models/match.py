from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, JSON, String, Time, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.base import Base


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)

    tournament_code = Column(String(50), ForeignKey("tournament.tournament_code"), nullable=True)

    match_no = Column(String(50), nullable=True)
    court_no = Column(String(50), nullable=True)
    round_name = Column(String(100), nullable=True)
    gender = Column(String(50), nullable=True)

    match_type = Column(String(10), nullable=False, default="SINGLES", server_default="SINGLES")

    match_date = Column(Date, nullable=True)
    match_time = Column(Time, nullable=True)

    match_category = Column(String(100), nullable=True)
    age_category = Column(String(100), nullable=True)

    player1_id = Column(Integer, ForeignKey("players.id"), nullable=True)
    player1_name = Column(String(150), nullable=False)

    player2_id = Column(Integer, ForeignKey("players.id"), nullable=True)
    player2_name = Column(String(150), nullable=False)

    player3_id = Column(Integer, ForeignKey("players.id"), nullable=True)
    player3_name = Column(String(150), nullable=True)

    player4_id = Column(Integer, ForeignKey("players.id"), nullable=True)
    player4_name = Column(String(150), nullable=True)

    serving_state = Column(JSON, nullable=True)

    digital_scorer_id = Column(Integer, ForeignKey("officials.id"), nullable=True)
    referee_1_id = Column(Integer, ForeignKey("officials.id"), nullable=True)
    referee_2_id = Column(Integer, ForeignKey("officials.id"), nullable=True)
    umpire_id = Column(Integer, ForeignKey("officials.id"), nullable=True)

    best_of = Column(Integer, nullable=False, default=3, server_default="3")

    status = Column(String(20), nullable=False, default="SCHEDULED", server_default="SCHEDULED")

    side1_points = Column(Integer, nullable=False, default=0, server_default="0")
    side2_points = Column(Integer, nullable=False, default=0, server_default="0")
    side1_games_won = Column(Integer, nullable=False, default=0, server_default="0")
    side2_games_won = Column(Integer, nullable=False, default=0, server_default="0")

    match_winner = Column(String(10), nullable=True)

    is_active = Column(Boolean, default=True, nullable=False, server_default="1")
    is_deleted = Column(Boolean, default=False, nullable=False, server_default="0")

    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, nullable=True)

    games = relationship("MatchGame", back_populates="match", order_by="MatchGame.game_number")
    events = relationship("MatchEvent", back_populates="match", order_by="MatchEvent.event_number")


class MatchGame(Base):
    __tablename__ = "match_games"
    __table_args__ = (
        UniqueConstraint(
            "match_id",
            "game_number",
            name="uq_match_games_match_id_game_number",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)

    game_number = Column(Integer, nullable=False)
    side1_points = Column(Integer, nullable=False)
    side2_points = Column(Integer, nullable=False)
    game_winner = Column(String(10), nullable=False)

    match = relationship("Match", back_populates="games")


class MatchEvent(Base):
    __tablename__ = "match_events"
    __table_args__ = (
        UniqueConstraint(
            "match_id",
            "event_number",
            name="uq_match_events_match_id_event_number",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, index=True)

    event_number = Column(Integer, nullable=False)
    event_type = Column(String(30), nullable=False)
    game_number = Column(Integer, nullable=True)
    point_awarded_side = Column(String(10), nullable=True)
    server = Column(String(10), nullable=True)
    receiver = Column(String(10), nullable=True)
    participant_slot = Column(String(10), nullable=True)

    elapsed_seconds = Column(Integer, nullable=False, default=0, server_default="0")
    recorded_at = Column(DateTime, nullable=False)
    details = Column(JSON, nullable=True)

    match = relationship("Match", back_populates="events")


# Retain the old import name while dependent modules are updated separately.
MatchSet = MatchGame
