
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    JSON,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Player(Base):
    """Модель игрока League of Legends."""

    __tablename__ = "players"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    puuid: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )

    game_name: Mapped[str] = mapped_column(
        String(50),
        index=True,
        nullable=False,
    )

    tag_line: Mapped[str] = mapped_column(
        String(20),
        index=True,
        nullable=False,
    )

    region: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    platform: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    summoner_level: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    profile_icon_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Связь игрока с его статистикой в матчах
    match_stats: Mapped[list["PlayerMatchStat"]] = relationship(
        back_populates="player",
        cascade="all, delete-orphan",
    )


class Match(Base):
    """Модель матча League of Legends."""

    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    match_id: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )

    game_mode: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    game_duration: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # Unix timestamp в миллисекундах
    game_creation: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    # Полный JSON-ответ Riot Match-V5
    raw_data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    # Связь матча со статистикой его участников,
    # которые сохранены в нашей БД
    participants: Mapped[list["PlayerMatchStat"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan",
    )


class PlayerMatchStat(Base):
    """Статистика игрока в конкретном матче."""

    __tablename__ = "player_match_stats"

    __table_args__ = (
        UniqueConstraint(
            "player_id",
            "match_id",
            name="uq_player_match",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Здесь хранится внутренний ID записи из таблицы matches,
    # а не строковый Riot match_id
    match_id: Mapped[int] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
    )

    champion_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    kills: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    deaths: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    assists: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    win: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    # Обратная связь с игроком
    player: Mapped["Player"] = relationship(
        back_populates="match_stats",
    )

    # Обратная связь с матчем
    match: Mapped["Match"] = relationship(
        back_populates="participants",
    )
