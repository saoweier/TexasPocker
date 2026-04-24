from __future__ import annotations

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ai_character import AICharacter
from app.models.game import Game, GameResult
from app.models.user import User
from app.services.ai_catalog import material_avatar_url
from app.services.settlement_repair import repair_finished_game_settlements


class StatsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _result_rows(self) -> list[GameResult]:
        stmt = select(GameResult).order_by(GameResult.created_at.desc(), GameResult.id.desc())
        return list((await self.db.execute(stmt)).scalars().all())

    def _aggregate_entities(
        self,
        results: list[GameResult],
        key_name: str,
        entity_map: dict[int, dict],
        *,
        base_rating: int = 1200,
        base_chips: int = 10000,
    ) -> list[dict]:
        grouped: dict[int, list[GameResult]] = defaultdict(list)
        for result in results:
            entity_id = getattr(result, key_name)
            if entity_id is None:
                continue
            grouped[entity_id].append(result)

        rows: list[dict] = []
        for entity_id, entity in entity_map.items():
            entity_results = grouped.get(entity_id, [])
            total_games = len(entity_results)
            wins = sum(1 for item in entity_results if item.rank_place == 1)
            chips_delta = sum((item.win_chips or 0) - (item.lose_chips or 0) for item in entity_results)
            rating_delta = sum(item.rating_change or 0 for item in entity_results)
            podiums = sum(1 for item in entity_results if item.rank_place <= 3)
            rows.append(
                {
                    "id": entity_id,
                    "name": entity["name"],
                    "avatar_url": entity.get("avatar_url"),
                    "kind": entity["kind"],
                    "title": entity.get("title"),
                    "personality_tags": entity.get("personality_tags", []),
                    "rating": base_rating + rating_delta,
                    "chips": base_chips + chips_delta,
                    "chips_delta": chips_delta,
                    "total_games": total_games,
                    "wins": wins,
                    "podiums": podiums,
                    "win_rate": round((wins / total_games) * 100, 1) if total_games else 0.0,
                    "top_finish_rate": round((podiums / total_games) * 100, 1) if total_games else 0.0,
                    "best_finish": min((item.rank_place for item in entity_results), default=None),
                    "last_seen_at": entity_results[0].created_at if entity_results else None,
                }
            )
        return rows

    async def get_leaderboard(self) -> list[dict]:
        await repair_finished_game_settlements(self.db)
        results = await self._result_rows()
        users = list((await self.db.execute(select(User).where(User.is_active == True))).scalars().all())
        ais = list((await self.db.execute(select(AICharacter).where(AICharacter.enabled == True))).scalars().all())

        user_rows = self._aggregate_entities(
            results,
            "user_id",
            {
                user.id: {
                    "name": user.username,
                    "avatar_url": f"/api/files/{user.display_avatar_file_id}" if user.display_avatar_file_id else None,
                    "kind": "human",
                }
                for user in users
            },
        )
        ai_rows = self._aggregate_entities(
            results,
            "ai_character_id",
            {
                ai.id: {
                    "name": ai.name,
                    "avatar_url": material_avatar_url(ai.name),
                    "kind": "ai",
                    "title": ai.title,
                    "personality_tags": ai.personality_tags or [],
                }
                for ai in ais
            },
        )

        leaderboard = user_rows + ai_rows
        leaderboard.sort(
            key=lambda row: (row["rating"], row["chips"], row["wins"], row["total_games"]),
            reverse=True,
        )
        return leaderboard

    async def get_recent_games(self, limit: int = 20) -> list[dict]:
        stmt = (
            select(Game)
            .where(Game.status == "finished")
            .options(selectinload(Game.players))
            .order_by(Game.ended_at.desc().nullslast(), Game.id.desc())
            .limit(limit)
        )
        games = list((await self.db.execute(stmt)).scalars().all())
        results = await self._result_rows()
        results_by_game: dict[int, list[GameResult]] = defaultdict(list)
        for result in results:
            results_by_game[result.game_id].append(result)

        recent_games: list[dict] = []
        for game in games:
            game_results = results_by_game.get(game.id, [])
            participants = []
            for player in sorted(game.players, key=lambda item: item.seat_no):
                settlement = next((item for item in game_results if item.seat_no == player.seat_no), None)
                participants.append(
                    {
                        "seat_no": player.seat_no,
                        "name": player.display_name,
                        "is_ai": player.ai_character_id is not None,
                        "rank_place": settlement.rank_place if settlement else None,
                        "profit": player.profit_amount,
                        "result": player.result,
                        "hand_rank_name": player.hand_rank,
                        "showdown_cards": player.showdown_cards or [],
                    }
                )

            recent_games.append(
                {
                    "game_id": game.id,
                    "room_id": game.room_id,
                    "hand_no": game.hand_no,
                    "phase": game.phase,
                    "board_cards": game.board_cards or [],
                    "pot_amount": game.pot_amount,
                    "started_at": game.started_at,
                    "ended_at": game.ended_at,
                    "winner_names": [player["name"] for player in participants if player["result"] == "win"],
                    "participants": participants,
                }
            )
        return recent_games

    async def get_overview(self) -> dict:
        leaderboard = await self.get_leaderboard()
        results = await self._result_rows()
        recent_games = await self.get_recent_games()
        best_rating = max((row["rating"] for row in leaderboard), default=1200)
        biggest_winner = max(leaderboard, key=lambda row: row["chips_delta"], default=None)
        finished_hands = len({result.game_id for result in results})

        return {
            "summary": {
                "finished_hands": finished_hands,
                "human_count": sum(1 for row in leaderboard if row["kind"] == "human"),
                "ai_count": sum(1 for row in leaderboard if row["kind"] == "ai"),
                "active_competitors": sum(1 for row in leaderboard if row["total_games"] > 0),
                "best_rating": best_rating,
                "biggest_winner": biggest_winner,
            },
            "leaderboard": leaderboard,
            "recent_games": recent_games,
        }
