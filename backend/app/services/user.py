from datetime import datetime
from typing import Optional, List

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.game import GameAction, GameResult
from app.models.user import User, File
from app.services.settlement_repair import repair_finished_game_settlements


class UserService:
    """Service for user operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get a user by ID."""
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get a user by email."""
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get a user by username."""
        stmt = select(User).where(User.username == username)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        bio: Optional[str] = None
    ) -> Optional[User]:
        """Update user profile information."""
        updates = {}
        if username is not None:
            updates["username"] = username

        if not updates:
            return await self.get_user_by_id(user_id)

        stmt = update(User).where(User.id == user_id).values(**updates)
        await self.db.execute(stmt)
        await self.db.commit()

        return await self.get_user_by_id(user_id)

    async def update_avatar(self, user_id: int, file_id: int) -> Optional[User]:
        """Update user's avatar file."""
        stmt = update(User).where(User.id == user_id).values(display_avatar_file_id=file_id)
        await self.db.execute(stmt)
        await self.db.commit()
        return await self.get_user_by_id(user_id)

    async def get_technique_profile(self, user_id: int) -> dict:
        """Build a compact poker style profile from settled hands and actions."""
        await repair_finished_game_settlements(self.db)

        results_stmt = select(GameResult).where(GameResult.user_id == user_id)
        results = list((await self.db.execute(results_stmt)).scalars().all())

        result_seats = {(item.game_id, item.seat_no) for item in results}
        game_ids = {game_id for game_id, _seat_no in result_seats}
        actions: list[GameAction] = []
        if game_ids:
            actions_stmt = select(GameAction).where(
                GameAction.game_id.in_(game_ids),
                GameAction.actor_type == "user",
            )
            all_user_actions = list((await self.db.execute(actions_stmt)).scalars().all())
            actions = [item for item in all_user_actions if (item.game_id, item.seat_no) in result_seats]

        hands_played = len(results)
        actions_taken = len(actions)
        aggressive_actions = sum(1 for item in actions if item.action_type in {"bet", "raise", "all_in"})
        passive_calls = sum(1 for item in actions if item.action_type == "call")
        folds = sum(1 for item in actions if item.action_type == "fold")
        showdowns = sum(1 for item in results if item.hand_name or item.hand_rank > 0)
        wins = sum(1 for item in results if item.rank_place == 1)
        podiums = sum(1 for item in results if item.rank_place <= 3)
        net_profit = sum((item.win_chips or 0) - (item.lose_chips or 0) for item in results)

        def pct(part: int, whole: int) -> float:
            return round((part / whole) * 100, 1) if whole else 0.0

        raise_rate = pct(aggressive_actions, actions_taken)
        call_rate = pct(passive_calls, actions_taken)
        fold_rate = pct(folds, actions_taken)
        showdown_rate = pct(showdowns, hands_played)
        win_rate = pct(wins, hands_played)
        top_finish_rate = pct(podiums, hands_played)

        aggression = min(100, round(raise_rate * 1.25 + win_rate * 0.35))
        patience = max(0, min(100, round(50 + fold_rate * 0.55 - raise_rate * 0.28)))
        pressure = min(100, round(raise_rate * 0.75 + top_finish_rate * 0.55))
        reading = min(100, round(showdown_rate * 0.45 + win_rate * 0.9))
        survival = min(100, round(top_finish_rate * 0.85 + max(0, net_profit) / 120))
        discipline = max(0, min(100, round(70 - fold_rate * 0.18 + max(0, net_profit) / 180)))

        if aggression >= 70:
            style_title = "主动压迫型"
            style_summary = "你更愿意用下注和加注拿回节奏，适合主动制造弃牌率。"
        elif patience >= 70:
            style_title = "稳健观察型"
            style_summary = "你更重视入池质量和摊牌价值，节奏偏克制。"
        elif pressure >= 60:
            style_title = "机会捕手型"
            style_summary = "你会在赔率和位置出现窗口时加压，胜负手通常比较清晰。"
        else:
            style_title = "均衡成长型"
            style_summary = "样本还在积累，当前打法比较均衡，可以继续观察趋势。"

        return {
            "hands_played": hands_played,
            "actions_taken": actions_taken,
            "vpip_rate": round(raise_rate + call_rate, 1),
            "raise_rate": raise_rate,
            "fold_rate": fold_rate,
            "showdown_rate": showdown_rate,
            "net_profit": net_profit,
            "best_finish": min((item.rank_place for item in results), default=None),
            "style_title": style_title,
            "style_summary": style_summary,
            "metrics": [
                {"key": "aggression", "label": "进攻", "value": aggression, "note": "下注、加注和全下频率"},
                {"key": "patience", "label": "耐心", "value": patience, "note": "弃牌选择与入池克制"},
                {"key": "pressure", "label": "压迫", "value": pressure, "note": "持续施压与前三率"},
                {"key": "reading", "label": "读牌", "value": reading, "note": "摊牌表现和胜率"},
                {"key": "survival", "label": "存活", "value": survival, "note": "名次稳定性和盈利"},
                {"key": "discipline", "label": "纪律", "value": discipline, "note": "亏损控制和节奏稳定"},
            ],
        }

    async def get_user_profile(self, user_id: int) -> Optional[dict]:
        """Get user profile with stats."""
        await repair_finished_game_settlements(self.db)
        user = await self.get_user_by_id(user_id)
        if user is None:
            return None

        # Get avatar URL if exists
        avatar_url = None
        if user.display_avatar_file_id:
            stmt = select(File).where(File.id == user.display_avatar_file_id)
            result = await self.db.execute(stmt)
            file = result.scalar_one_or_none()
            if file:
                avatar_url = f"/api/files/{file.id}"

        results_stmt = select(GameResult).where(GameResult.user_id == user_id)
        results = list((await self.db.execute(results_stmt)).scalars().all())
        total_games = len(results)
        wins = sum(1 for item in results if item.rank_place == 1)
        chips_delta = sum((item.win_chips or 0) - (item.lose_chips or 0) for item in results)
        rating_delta = sum(item.rating_change or 0 for item in results)

        profile = {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "avatar_url": avatar_url,
            "bio": None,
            "rating": 1200 + rating_delta,
            "chips": 10000 + chips_delta,
            "total_games": total_games,
            "wins": wins,
            "win_rate": round((wins / total_games) * 100, 1) if total_games else 0.0,
            "created_at": user.created_at,
        }
        return profile

    async def deactivate_user(self, user_id: int) -> bool:
        """Deactivate a user account."""
        stmt = update(User).where(User.id == user_id).values(is_active=False)
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount > 0

    async def list_users(self, limit: int = 50, offset: int = 0) -> List[User]:
        """List users with pagination."""
        stmt = select(User).where(User.is_active == True).limit(limit).offset(offset)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
