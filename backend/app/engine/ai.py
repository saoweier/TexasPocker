import random
from typing import List, Dict, Optional, Tuple
from enum import Enum

from app.engine.state_machine import GameState, PlayerState, ActionType
from app.engine.card import Card, evaluate_hand, Rank


class AIPersonality(Enum):
    """AI personality types based on strategy_profile."""
    TAGGER = "tagger"           # Plays tight, only premium hands
    LOOSE_PASSIVE = "loose_passive"  # Plays many hands, doesn't raise much
    LOOSE_AGGRESSIVE = "loose_aggressive"  # Plays many hands, raises often
    TIGHT_AGGRESSIVE = "tight_aggressive"  # Plays few hands but plays them hard
    MANIAC = "maniac"          # Very aggressive, lots of bluffs
    ROCK = "rock"              # Predictable, only strong hands
    CALLING_STATION = "calling_station"  # Calls too much, rarely raises


class AIDecisionEngine:
    """
    AI decision engine that makes poker decisions based on personality profile.
    """

    def __init__(self, strategy_profile: Dict, difficulty: int = 1):
        """
        Initialize with strategy profile from AICharacter.
        
        Strategy profile expected keys:
        - personality: str (personality type)
        - aggression_factor: float (0.0-2.0, higher = more aggressive)
        - bluff_frequency: float (0.0-1.0, probability of bluffing)
        - slow_play_threshold: float (0.0-1.0, when to slowplay strong hands)
        - stack_awareness: bool (consider stack sizes in decisions)
        """
        self.personality = AIPersonality(strategy_profile.get("personality", "tight_aggressive"))
        self.aggression_factor = strategy_profile.get("aggression_factor", 1.0)
        self.bluff_frequency = strategy_profile.get("bluff_frequency", 0.1)
        self.slow_play_threshold = strategy_profile.get("slow_play_threshold", 0.8)
        self.stack_awareness = strategy_profile.get("stack_awareness", True)
        self.difficulty = max(1, min(10, difficulty))

    def decide_action(
        self,
        game_state: GameState,
        player_state: PlayerState,
        pot_odds: float,
        position: int  # 0 = early, higher = later position
    ) -> Tuple[ActionType, int]:
        """
        Decide the best action for the AI player.
        
        Returns: (action_type, amount)
        """
        legal_actions = self._get_legal_actions(game_state, player_state)
        if not legal_actions:
            return ActionType.FOLD, 0

        # Evaluate hand strength
        hand_strength = self._evaluate_hand_strength(player_state, game_state)
        
        # Get position-adjusted values
        position_factor = self._get_position_factor(position, len(game_state.players))
        
        # Consider stack sizes
        stack_factor = self._get_stack_factor(player_state, game_state)
        
        # Calculate action scores based on personality
        action_scores = self._calculate_action_scores(
            game_state, player_state, legal_actions, 
            hand_strength, pot_odds, position_factor, stack_factor
        )
        
        # Select best action with some randomness based on difficulty
        noise = (10 - self.difficulty) / 100  # Higher difficulty = less noise
        for i in range(len(action_scores)):
            action_scores[i] += random.uniform(-noise, noise)
        
        best_idx = action_scores.index(max(action_scores))
        best_action = legal_actions[best_idx]
        
        # Calculate bet amount if needed
        amount = self._calculate_bet_amount(
            game_state, player_state, best_action, 
            hand_strength, pot_odds, stack_factor
        )
        
        return best_action, amount

    def _get_legal_actions(
        self, 
        game_state: GameState, 
        player_state: PlayerState
    ) -> List[ActionType]:
        """Get list of legal actions for the player."""
        if not player_state.can_act:
            return []
        if game_state.action_seat_no != player_state.seat_no:
            return []
        
        to_call = game_state.current_bet - player_state.current_bet
        actions = []
        
        if to_call == 0:
            actions.extend([ActionType.CHECK, ActionType.BET])
        else:
            actions.extend([ActionType.CALL, ActionType.RAISE, ActionType.ALL_IN, ActionType.FOLD])
        
        return actions

    def _evaluate_hand_strength(
        self, 
        player_state: PlayerState, 
        game_state: GameState
    ) -> float:
        """
        Evaluate hand strength on scale 0.0-1.0.
        Considers both hole cards and board cards.
        """
        if len(player_state.hole_cards) < 2:
            return 0.0
        
        # Get hand score from evaluation
        if player_state.hand_score:
            rank = player_state.hand_score[0]
            # Convert hand rank to 0-1 scale (royal flush = 9, high card = 0)
            return rank / 9.0
        
        # Calculate hand strength
        hand_score = evaluate_hand(player_state.hole_cards, game_state.board_cards)
        return hand_score[0] / 9.0

    def _get_position_factor(self, position: int, num_players: int) -> float:
        """Get position-based adjustment factor."""
        if num_players <= 2:
            return 1.0 if position == 0 else 1.2
        
        # Early position = 0.8, middle = 1.0, late = 1.2
        position_ratio = position / max(1, num_players - 1)
        return 0.8 + (0.4 * position_ratio)

    def _get_stack_factor(
        self, 
        player_state: PlayerState, 
        game_state: GameState
    ) -> float:
        """Get stack size adjustment factor."""
        if not self.stack_awareness:
            return 1.0
        
        # Consider effective stack vs pot
        effective_stack = player_state.stack
        pot_size = game_state.pot_amount
        
        if pot_size == 0:
            return 1.0
        
        stack_to_pot = effective_stack / pot_size
        
        if stack_to_pot < 2:
            return 0.7  # Short stacked - be more aggressive
        elif stack_to_pot > 10:
            return 1.1  # Deep stacked - more room for play
        return 1.0

    def _calculate_action_scores(
        self,
        game_state: GameState,
        player_state: PlayerState,
        legal_actions: List[ActionType],
        hand_strength: float,
        pot_odds: float,
        position_factor: float,
        stack_factor: float
    ) -> List[float]:
        """Calculate scores for each legal action."""
        scores = []
        to_call = game_state.current_bet - player_state.current_bet
        
        for action in legal_actions:
            score = 0.0
            
            if action == ActionType.FOLD:
                # Folding is bad unless hand is terrible
                score = (1 - hand_strength) * 3.0
                
            elif action == ActionType.CHECK:
                # Checking is good with weak hands, bad with strong
                score = (1 - hand_strength) * 2.0 + position_factor
                
            elif action == ActionType.CALL:
                # Calling is based on pot odds vs hand strength
                if hand_strength > 0.5 or pot_odds > 0.3:
                    score = hand_strength * 2.0 + pot_odds * 1.5
                else:
                    score = hand_strength * 0.5
                    
            elif action == ActionType.BET:
                # Betting based on hand strength and personality
                bet_score = hand_strength * self.aggression_factor * position_factor
                
                # Consider bluffing with weak hands
                if hand_strength < 0.3 and random.random() < self.bluff_frequency:
                    bet_score += 1.0
                    
                # Consider slowplaying strong hands
                if hand_strength > self.slow_play_threshold:
                    bet_score *= 0.5  # Reduce betting with very strong hands
                    
                score = bet_score
                
            elif action == ActionType.RAISE:
                # Raising is strong action
                raise_score = hand_strength * self.aggression_factor * 1.5
                raise_score *= stack_factor
                
                # Adjust based on personality
                if self.personality in [AIPersonality.MANIAC, AIPersonality.LOOSE_AGGRESSIVE]:
                    raise_score *= 1.3
                elif self.personality in [AIPersonality.ROCK, AIPersonality.TAGGER]:
                    raise_score *= 0.7 if hand_strength < 0.7 else 1.2
                    
                score = raise_score
                
            elif action == ActionType.ALL_IN:
                # All-in is maximum aggression
                all_in_score = hand_strength * 2.0
                
                # Only go all-in with strong hands or as bluff
                if hand_strength < 0.5 and random.random() > self.bluff_frequency * 0.3:
                    all_in_score *= 0.3
                    
                # Short stacked more likely to go all-in
                if stack_factor < 0.8:
                    all_in_score *= 1.5
                    
                score = all_in_score
                
            scores.append(score)
            
        return scores

    def _calculate_bet_amount(
        self,
        game_state: GameState,
        player_state: PlayerState,
        action: ActionType,
        hand_strength: float,
        pot_odds: float,
        stack_factor: float
    ) -> int:
        """Calculate the bet amount for betting actions."""
        if action not in [ActionType.BET, ActionType.RAISE]:
            return 0
        
        base_bet: int = 0  # Initialize to satisfy type checker
        pot_size = game_state.pot_amount
        to_call = game_state.current_bet - player_state.current_bet
        
        if action == ActionType.BET:
            # Bet sizing based on hand strength and personality
            if hand_strength > 0.7:
                # Strong hand - bet big
                base_bet = int(pot_size * 0.8 * self.aggression_factor)
            elif hand_strength > 0.4:
                # Medium hand - moderate bet
                base_bet = int(pot_size * 0.5 * self.aggression_factor)
            else:
                # Weak hand - small bet or bluff
                base_bet = int(pot_size * 0.3)
                if random.random() < self.bluff_frequency:
                    base_bet = int(pot_size * 0.25)  # Bluff bet
                    
        elif action == ActionType.RAISE:
            # Raise sizing
            raise_amount = to_call + int(pot_size * 0.5 * self.aggression_factor)
            
            # Cap at stack
            max_raise = player_state.stack - to_call
            base_bet = min(raise_amount, max_raise if max_raise > 0 else 0)
            
        # Ensure bet is within stack limits
        max_bet = player_state.stack
        return max(1, min(base_bet, max_bet))

    def should_slow_play(self, hand_strength: float, board_cards: List[Card]) -> bool:
        """
        Determine if AI should slowplay (check/call with strong hand).
        """
        if hand_strength < self.slow_play_threshold:
            return False
            
        # Check if board is scary (could give opponents better hand)
        if len(board_cards) >= 3:
            # Simple heuristic - could be improved
            return random.random() < 0.3
            
        return False

    def should_bluff(self, game_state: GameState, player_state: PlayerState) -> bool:
        """
        Determine if AI should attempt a bluff.
        """
        if random.random() > self.bluff_frequency:
            return False
            
        # Consider pot size - larger pots are harder to bluff
        if game_state.pot_amount > player_state.stack * 0.5:
            return False
            
        # Consider number of opponents
        active_opponents = len([s for s in game_state.active_players if s != player_state.seat_no])
        if active_opponents > 3:
            return False
            
        return True


def create_ai_engine(ai_character_data: Dict) -> AIDecisionEngine:
    """
    Factory function to create AI engine from character data.
    """
    strategy_profile = ai_character_data.get("strategy_profile", {})
    difficulty = ai_character_data.get("difficulty", 1)
    
    return AIDecisionEngine(
        strategy_profile=strategy_profile,
        difficulty=difficulty
    )
