"""Adapt match tables for Table Tennis.

Revision ID: f4b6c2a91d07
Revises: e23fae603f15

This migration requires MySQL and an online connection for its preflight.
MySQL DDL can implicitly commit. Stop application writes to matches,
match_sets/match_games, and match_events for the duration of the migration.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f4b6c2a91d07"
down_revision: Union[str, Sequence[str], None] = "e23fae603f15"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CURRENT_REVISION = "e23fae603f15"
_MATCH_GAMES_REVISION = "f4b6c2a91d07"


def _column(kind, nullable, length=None, default=None):
    return kind, length, nullable, default


def _table(columns, primary_key, foreign_keys, indexes, unique_constraints=()):
    return {
        "columns": columns,
        "primary_key": primary_key,
        "foreign_keys": foreign_keys,
        "indexes": indexes,
        "unique_constraints": unique_constraints,
    }


_LEGACY_MATCHES = _table(
    {
        "id": _column("integer", False),
        "tournament_code": _column("string", True, 50),
        "match_no": _column("string", True, 50),
        "court_no": _column("string", True, 50),
        "round_name": _column("string", True, 100),
        "gender": _column("string", True, 50),
        "player1_id": _column("integer", True),
        "player2_id": _column("integer", True),
        "player1_name": _column("string", False, 150),
        "player2_name": _column("string", False, 150),
        "umpire_id": _column("integer", True),
        "match_format": _column("string", False, 20),
        "status": _column("string", False, 20),
        "first_server": _column("string", False, 10),
        "server": _column("string", False, 10),
        "player1_points": _column("integer", False),
        "player2_points": _column("integer", False),
        "is_tiebreak": _column("boolean", False),
        "tiebreak_player1_points": _column("integer", False),
        "tiebreak_player2_points": _column("integer", False),
        "player1_games": _column("integer", False),
        "player2_games": _column("integer", False),
        "player1_sets": _column("integer", False),
        "player2_sets": _column("integer", False),
        "winner": _column("string", True, 10),
        "is_active": _column("boolean", False),
        "is_deleted": _column("boolean", False),
        "deleted_at": _column("datetime", True),
        "deleted_by": _column("integer", True),
        "match_type": _column("string", False, 10),
        "player3_id": _column("integer", True),
        "player4_id": _column("integer", True),
        "player3_name": _column("string", True, 150),
        "player4_name": _column("string", True, 150),
        "service_order": _column("json", False),
        "match_date": _column("date", True),
        "match_time": _column("time", True),
        "match_category": _column("string", True, 100),
        "age_category": _column("string", True, 100),
        "digital_scorer_id": _column("integer", True),
        "referee_1_id": _column("integer", True),
        "referee_2_id": _column("integer", True),
        "serving_state": _column("json", True),
    },
    ("id",),
    (
        (("tournament_code",), "tournament", ("tournament_code",)),
        (("player1_id",), "players", ("id",)),
        (("player2_id",), "players", ("id",)),
        (("player3_id",), "players", ("id",)),
        (("player4_id",), "players", ("id",)),
        (("umpire_id",), "officials", ("id",)),
        (("digital_scorer_id",), "officials", ("id",)),
        (("referee_1_id",), "officials", ("id",)),
        (("referee_2_id",), "officials", ("id",)),
    ),
    (
        ("ix_matches_id", ("id",)),
        ("player1_id", ("player1_id",)),
        ("player2_id", ("player2_id",)),
        ("tournament_code", ("tournament_code",)),
        ("umpire_id", ("umpire_id",)),
        ("fk_matches_player3_id_players", ("player3_id",)),
        ("fk_matches_player4_id_players", ("player4_id",)),
        ("referee_1_id", ("referee_1_id",)),
        ("referee_2_id", ("referee_2_id",)),
        ("digital_scorer_id", ("digital_scorer_id",)),
    ),
)

_LEGACY_MATCH_SETS = _table(
    {
        "id": _column("integer", False),
        "match_id": _column("integer", False),
        "set_number": _column("integer", False),
        "player1_games": _column("integer", False),
        "player2_games": _column("integer", False),
        "was_tiebreak": _column("boolean", False),
        "tiebreak_player1_points": _column("integer", True),
        "tiebreak_player2_points": _column("integer", True),
        "serving_state": _column("json", True),
    },
    ("id",),
    ((("match_id",), "matches", ("id",)),),
    (("ix_match_sets_id", ("id",)),),
    (("uq_match_sets_match_id_set_number", ("match_id", "set_number")),),
)

_LEGACY_MATCH_EVENTS = _table(
    {
        "id": _column("integer", False),
        "match_id": _column("integer", False),
        "event_number": _column("integer", False),
        "event_type": _column("string", False, 30),
        "player": _column("string", False, 10),
        "elapsed_seconds": _column("integer", False, default="0"),
        "recorded_at": _column("datetime", True),
        "server": _column("string", True, 10),
    },
    ("id",),
    ((("match_id",), "matches", ("id",)),),
    (
        ("ix_match_events_id", ("id",)),
        ("ix_match_events_match_id", ("match_id",)),
    ),
    (("uq_match_events_match_id_event_number", ("match_id", "event_number")),),
)

_TABLE_TENNIS_MATCHES = _table(
    {
        "id": _column("integer", False),
        "tournament_code": _column("string", True, 50),
        "match_no": _column("string", True, 50),
        "court_no": _column("string", True, 50),
        "round_name": _column("string", True, 100),
        "gender": _column("string", True, 50),
        "match_type": _column("string", False, 10, "SINGLES"),
        "match_date": _column("date", True),
        "match_time": _column("time", True),
        "match_category": _column("string", True, 100),
        "age_category": _column("string", True, 100),
        "player1_id": _column("integer", True),
        "player1_name": _column("string", False, 150),
        "player2_id": _column("integer", True),
        "player2_name": _column("string", False, 150),
        "player3_id": _column("integer", True),
        "player3_name": _column("string", True, 150),
        "player4_id": _column("integer", True),
        "player4_name": _column("string", True, 150),
        "serving_state": _column("json", True),
        "digital_scorer_id": _column("integer", True),
        "referee_1_id": _column("integer", True),
        "referee_2_id": _column("integer", True),
        "umpire_id": _column("integer", True),
        "best_of": _column("integer", False, default="3"),
        "status": _column("string", False, 20, "SCHEDULED"),
        "side1_points": _column("integer", False, default="0"),
        "side2_points": _column("integer", False, default="0"),
        "side1_games_won": _column("integer", False, default="0"),
        "side2_games_won": _column("integer", False, default="0"),
        "match_winner": _column("string", True, 10),
        "is_active": _column("boolean", False, default="1"),
        "is_deleted": _column("boolean", False, default="0"),
        "deleted_at": _column("datetime", True),
        "deleted_by": _column("integer", True),
    },
    ("id",),
    (
        (("tournament_code",), "tournament", ("tournament_code",)),
        (("player1_id",), "players", ("id",)),
        (("player2_id",), "players", ("id",)),
        (("player3_id",), "players", ("id",)),
        (("player4_id",), "players", ("id",)),
        (("umpire_id",), "officials", ("id",)),
        (("digital_scorer_id",), "officials", ("id",)),
        (("referee_1_id",), "officials", ("id",)),
        (("referee_2_id",), "officials", ("id",)),
    ),
    (
        ("ix_matches_id", ("id",)),
        ("player1_id", ("player1_id",)),
        ("player2_id", ("player2_id",)),
        ("tournament_code", ("tournament_code",)),
        ("umpire_id", ("umpire_id",)),
        ("fk_matches_player3_id_players", ("player3_id",)),
        ("fk_matches_player4_id_players", ("player4_id",)),
        ("referee_1_id", ("referee_1_id",)),
        ("referee_2_id", ("referee_2_id",)),
        ("digital_scorer_id", ("digital_scorer_id",)),
    ),
)

_TABLE_TENNIS_MATCH_GAMES = _table(
    {
        "id": _column("integer", False),
        "match_id": _column("integer", False),
        "game_number": _column("integer", False),
        "side1_points": _column("integer", False),
        "side2_points": _column("integer", False),
        "game_winner": _column("string", False, 10),
    },
    ("id",),
    ((("match_id",), "matches", ("id",)),),
    (("ix_match_games_id", ("id",)),),
    (("uq_match_games_match_id_game_number", ("match_id", "game_number")),),
)

_TABLE_TENNIS_MATCH_EVENTS = _table(
    {
        "id": _column("integer", False),
        "match_id": _column("integer", False),
        "event_number": _column("integer", False),
        "event_type": _column("string", False, 30),
        "game_number": _column("integer", True),
        "point_awarded_side": _column("string", True, 10),
        "server": _column("string", True, 10),
        "receiver": _column("string", True, 10),
        "participant_slot": _column("string", True, 10),
        "elapsed_seconds": _column("integer", False, default="0"),
        "recorded_at": _column("datetime", False),
        "details": _column("json", True),
    },
    ("id",),
    ((("match_id",), "matches", ("id",)),),
    (
        ("ix_match_events_id", ("id",)),
        ("ix_match_events_match_id", ("match_id",)),
    ),
    (("uq_match_events_match_id_event_number", ("match_id", "event_number")),),
)


def _normalise_default(value):
    if value is None:
        return None
    value = str(value).strip()
    while value.startswith("(") and value.endswith(")"):
        value = value[1:-1].strip()
    return value.strip("'\"")


def _matches_type(actual, kind, length):
    if kind == "integer":
        return isinstance(actual, sa.Integer)
    if kind == "string":
        return isinstance(actual, sa.String) and actual.length == length
    if kind == "boolean":
        return isinstance(actual, sa.Boolean) or (
            actual.__class__.__name__.upper() == "TINYINT"
            and getattr(actual, "display_width", None) == 1
        )
    if kind == "json":
        return isinstance(actual, sa.JSON)
    if kind == "date":
        return isinstance(actual, sa.Date)
    if kind == "time":
        return isinstance(actual, sa.Time)
    if kind == "datetime":
        return isinstance(actual, sa.DateTime)
    return False


def _check_table(inspector, table_name, expected, errors):
    columns = inspector.get_columns(table_name)
    actual_names = {column["name"] for column in columns}
    expected_names = set(expected["columns"])
    if actual_names != expected_names:
        errors.append(
            f"{table_name} columns differ; missing={sorted(expected_names - actual_names)}, "
            f"unexpected={sorted(actual_names - expected_names)}"
        )
        return

    for column in columns:
        kind, length, nullable, default = expected["columns"][column["name"]]
        if not _matches_type(column["type"], kind, length):
            errors.append(
                f"{table_name}.{column['name']} has unexpected type {column['type']}"
            )
        if column["nullable"] != nullable:
            errors.append(
                f"{table_name}.{column['name']} has unexpected nullability"
            )
        if _normalise_default(column.get("default")) != default:
            errors.append(
                f"{table_name}.{column['name']} has unexpected server default"
            )

    primary_key = tuple(inspector.get_pk_constraint(table_name).get("constrained_columns") or ())
    if primary_key != expected["primary_key"]:
        errors.append(f"{table_name} primary key differs from the expected structure")

    foreign_keys = []
    for foreign_key in inspector.get_foreign_keys(table_name):
        local_columns = tuple(foreign_key.get("constrained_columns") or ())
        referred_columns = tuple(foreign_key.get("referred_columns") or ())
        foreign_keys.append(
            (local_columns, foreign_key.get("referred_table"), referred_columns)
        )
        options = foreign_key.get("options") or {}
        for action in ("ondelete", "onupdate"):
            value = options.get(action)
            if value and value.upper() not in ("NO ACTION", "RESTRICT"):
                errors.append(
                    f"{table_name}.{local_columns} has unexpected {action} action"
                )
    if sorted(foreign_keys) != sorted(expected["foreign_keys"]):
        errors.append(f"{table_name} foreign keys differ from the expected structure")

    indexes = {
        (index["name"], tuple(index.get("column_names") or ()))
        for index in inspector.get_indexes(table_name)
        if not index.get("unique") and index["name"] != "PRIMARY"
    }
    if indexes != set(expected["indexes"]):
        errors.append(f"{table_name} indexes differ from the expected structure")

    unique_constraints = {
        (constraint.get("name"), tuple(constraint.get("column_names") or ()))
        for constraint in inspector.get_unique_constraints(table_name)
    }
    if unique_constraints != set(expected["unique_constraints"]):
        errors.append(
            f"{table_name} unique constraints differ from the expected structure"
        )


def _preflight(expected_revision, expected_tables, required_tables, forbidden_tables):
    context = op.get_context()
    if context.as_sql:
        raise RuntimeError(
            "This migration requires an online connection to run its safety checks."
        )

    bind = op.get_bind()
    if bind.dialect.name != "mysql":
        raise RuntimeError("This migration supports MySQL only.")

    inspector = sa.inspect(bind)
    errors = []

    if not inspector.has_table("alembic_version"):
        errors.append("Missing alembic_version table.")
    else:
        try:
            revisions = list(
                bind.execute(
                    sa.text("SELECT version_num FROM alembic_version")
                ).scalars()
            )
            if revisions != [expected_revision]:
                errors.append(
                    f"Expected Alembic revision {expected_revision}; found {revisions!r}."
                )
        except Exception as exc:
            errors.append(f"Could not verify the Alembic revision: {exc}")

    for table_name in required_tables:
        if not inspector.has_table(table_name):
            errors.append(f"Required table {table_name} is missing.")

    for table_name in forbidden_tables:
        if inspector.has_table(table_name):
            errors.append(f"Unexpected table {table_name} already exists.")

    for table_name, expected in expected_tables.items():
        if inspector.has_table(table_name):
            try:
                _check_table(inspector, table_name, expected, errors)
            except Exception as exc:
                errors.append(f"Could not verify table {table_name}: {exc}")

    for table_name in required_tables:
        if not inspector.has_table(table_name):
            continue
        try:
            row = bind.execute(
                sa.text(f"SELECT 1 FROM `{table_name}` LIMIT 1")
            ).first()
            if row is not None:
                errors.append(
                    f"Table {table_name} contains records; no schema changes were made."
                )
        except Exception as exc:
            errors.append(f"Could not verify that {table_name} is empty: {exc}")

    if errors:
        raise RuntimeError(
            "Table Tennis migration preflight failed:\n- " + "\n- ".join(errors)
        )


def upgrade() -> None:
    """Convert empty legacy match tables to the Table Tennis schema."""
    _preflight(
        _CURRENT_REVISION,
        {
            "matches": _LEGACY_MATCHES,
            "match_sets": _LEGACY_MATCH_SETS,
            "match_events": _LEGACY_MATCH_EVENTS,
        },
        ("matches", "match_sets", "match_events"),
        ("match_games",),
    )

    op.drop_index("ix_match_sets_id", table_name="match_sets")
    op.rename_table("match_sets", "match_games")
    op.alter_column(
        "match_games",
        "set_number",
        new_column_name="game_number",
        existing_type=sa.Integer(),
        existing_nullable=False,
    )
    op.execute(
        "ALTER TABLE match_games RENAME INDEX "
        "uq_match_sets_match_id_set_number "
        "TO uq_match_games_match_id_game_number"
    )
    op.drop_column("match_games", "player1_games")
    op.drop_column("match_games", "player2_games")
    op.drop_column("match_games", "was_tiebreak")
    op.drop_column("match_games", "tiebreak_player1_points")
    op.drop_column("match_games", "tiebreak_player2_points")
    op.drop_column("match_games", "serving_state")
    op.add_column("match_games", sa.Column("side1_points", sa.Integer(), nullable=False))
    op.add_column("match_games", sa.Column("side2_points", sa.Integer(), nullable=False))
    op.add_column("match_games", sa.Column("game_winner", sa.String(10), nullable=False))
    op.create_index("ix_match_games_id", "match_games", ["id"], unique=False)

    for column in (
        "service_order",
        "first_server",
        "server",
        "match_format",
        "player1_points",
        "player2_points",
        "is_tiebreak",
        "tiebreak_player1_points",
        "tiebreak_player2_points",
        "player1_games",
        "player2_games",
        "player1_sets",
        "player2_sets",
        "winner",
    ):
        op.drop_column("matches", column)

    op.add_column(
        "matches",
        sa.Column("best_of", sa.Integer(), server_default="3", nullable=False),
    )
    op.add_column(
        "matches",
        sa.Column("side1_points", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "matches",
        sa.Column("side2_points", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "matches",
        sa.Column("side1_games_won", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "matches",
        sa.Column("side2_games_won", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("matches", sa.Column("match_winner", sa.String(10), nullable=True))
    op.alter_column(
        "matches",
        "status",
        existing_type=sa.String(20),
        existing_nullable=False,
        server_default="SCHEDULED",
    )
    op.alter_column(
        "matches",
        "is_active",
        existing_type=sa.Boolean(),
        existing_nullable=False,
        server_default="1",
    )
    op.alter_column(
        "matches",
        "is_deleted",
        existing_type=sa.Boolean(),
        existing_nullable=False,
        server_default="0",
    )
    op.alter_column(
        "matches",
        "match_type",
        existing_type=sa.String(10),
        existing_nullable=False,
        server_default="SINGLES",
    )

    op.drop_column("match_events", "player")
    op.add_column("match_events", sa.Column("game_number", sa.Integer(), nullable=True))
    op.add_column(
        "match_events", sa.Column("point_awarded_side", sa.String(10), nullable=True)
    )
    op.add_column("match_events", sa.Column("receiver", sa.String(10), nullable=True))
    op.add_column(
        "match_events", sa.Column("participant_slot", sa.String(10), nullable=True)
    )
    op.add_column("match_events", sa.Column("details", sa.JSON(), nullable=True))
    op.alter_column(
        "match_events",
        "recorded_at",
        existing_type=sa.DateTime(),
        existing_nullable=True,
        nullable=False,
    )


def downgrade() -> None:
    """Restore the legacy Tennis schema only when match tables are empty."""
    _preflight(
        _MATCH_GAMES_REVISION,
        {
            "matches": _TABLE_TENNIS_MATCHES,
            "match_games": _TABLE_TENNIS_MATCH_GAMES,
            "match_events": _TABLE_TENNIS_MATCH_EVENTS,
        },
        ("matches", "match_games", "match_events"),
        ("match_sets",),
    )

    op.drop_column("match_events", "details")
    op.drop_column("match_events", "participant_slot")
    op.drop_column("match_events", "receiver")
    op.drop_column("match_events", "point_awarded_side")
    op.drop_column("match_events", "game_number")
    op.add_column("match_events", sa.Column("player", sa.String(10), nullable=False))
    op.alter_column(
        "match_events",
        "recorded_at",
        existing_type=sa.DateTime(),
        existing_nullable=False,
        nullable=True,
    )

    for column in (
        "best_of",
        "side1_points",
        "side2_points",
        "side1_games_won",
        "side2_games_won",
        "match_winner",
    ):
        op.drop_column("matches", column)

    op.alter_column(
        "matches",
        "match_type",
        existing_type=sa.String(10),
        existing_nullable=False,
        server_default=None,
    )

    op.add_column("matches", sa.Column("match_format", sa.String(20), nullable=False))
    op.add_column("matches", sa.Column("first_server", sa.String(10), nullable=False))
    op.add_column("matches", sa.Column("server", sa.String(10), nullable=False))
    op.add_column("matches", sa.Column("player1_points", sa.Integer(), nullable=False))
    op.add_column("matches", sa.Column("player2_points", sa.Integer(), nullable=False))
    op.add_column("matches", sa.Column("is_tiebreak", sa.Boolean(), nullable=False))
    op.add_column(
        "matches", sa.Column("tiebreak_player1_points", sa.Integer(), nullable=False)
    )
    op.add_column(
        "matches", sa.Column("tiebreak_player2_points", sa.Integer(), nullable=False)
    )
    op.add_column("matches", sa.Column("player1_games", sa.Integer(), nullable=False))
    op.add_column("matches", sa.Column("player2_games", sa.Integer(), nullable=False))
    op.add_column("matches", sa.Column("player1_sets", sa.Integer(), nullable=False))
    op.add_column("matches", sa.Column("player2_sets", sa.Integer(), nullable=False))
    op.add_column("matches", sa.Column("winner", sa.String(10), nullable=True))
    op.add_column("matches", sa.Column("service_order", sa.JSON(), nullable=False))
    op.alter_column(
        "matches", "status", existing_type=sa.String(20), server_default=None
    )
    op.alter_column(
        "matches", "is_active", existing_type=sa.Boolean(), server_default=None
    )
    op.alter_column(
        "matches", "is_deleted", existing_type=sa.Boolean(), server_default=None
    )

    op.drop_index("ix_match_games_id", table_name="match_games")
    op.rename_table("match_games", "match_sets")
    op.alter_column(
        "match_sets",
        "game_number",
        new_column_name="set_number",
        existing_type=sa.Integer(),
        existing_nullable=False,
    )
    op.execute(
        "ALTER TABLE match_sets RENAME INDEX "
        "uq_match_games_match_id_game_number "
        "TO uq_match_sets_match_id_set_number"
    )
    op.drop_column("match_sets", "side1_points")
    op.drop_column("match_sets", "side2_points")
    op.drop_column("match_sets", "game_winner")
    op.add_column("match_sets", sa.Column("player1_games", sa.Integer(), nullable=False))
    op.add_column("match_sets", sa.Column("player2_games", sa.Integer(), nullable=False))
    op.add_column("match_sets", sa.Column("was_tiebreak", sa.Boolean(), nullable=False))
    op.add_column(
        "match_sets",
        sa.Column("tiebreak_player1_points", sa.Integer(), nullable=True),
    )
    op.add_column(
        "match_sets",
        sa.Column("tiebreak_player2_points", sa.Integer(), nullable=True),
    )
    op.add_column("match_sets", sa.Column("serving_state", sa.JSON(), nullable=True))
    op.create_index("ix_match_sets_id", "match_sets", ["id"], unique=False)
