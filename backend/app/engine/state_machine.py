from enum import Enum
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
from .deck import Deck
from .card import Card
from .card import evaluate_hand, HAND_RANK_NAMES, is_flush, is_straight


class GamePhase(Enum):
    INIT = "init"
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"
    SHOWDOWN = "showdown"
    SETTLED = "settled"


class ActionType(Enum):
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"
    ALL_IN = "all_in"


@dataclass
class PlayerState:
    seat_no: int
    hole_cards: List[Card] = field(default_factory=list)
    stack: int = 0
    current_bet: int = 0
    total_bet: int = 0
    is_folded: bool = False
    is_all_in: bool = False
    is_active: bool = True
    showdown_cards: List[Card] = field(default_factory=list)
    hand_score: Optional[Tuple[int, List[int]]] = field(default=None)
    is_winner: bool = False
    eligible_pots: List[int] = field(default_factory=list)  # Which pots player is eligible for

    @property
    def can_act(self) -> bool:
        return self.is_active and not self.is_folded and not self.is_all_in


@dataclass
class SidePot:
    """Represents a side pot with its amount and eligible players."""
    amount: int
    eligible_seats: List[int]  # Players who can win this pot


@dataclass
class GameState:
    room_id: int
    hand_no: int
    dealer_seat_no: int
    small_blind: int
    big_blind: int
    phase: GamePhase = GamePhase.INIT
    deck: Optional[Deck] = None
    board_cards: List[Card] = field(default_factory=list)
    burn_cards: List[Card] = field(default_factory=list)
    players: Dict[int, PlayerState] = field(default_factory=dict)
    pot_amount: int = 0
    main_pot: int = 0
    side_pots: List[SidePot] = field(default_factory=list)
    current_bet: int = 0
    action_seat_no: Optional[int] = None
    players_in_order: List[int] = field(default_factory=list)
    action_index: int = 0
    all_in_players: List[int] = field(default_factory=list)  # Track who went all-in this round

    @property
    def active_players(self) -> List[int]:
        return [s for s, p in self.players.items() if p.is_active and not p.is_folded]

    @property
    def betting_players(self) -> List[int]:
        return [s for s, p in self.players.items() if p.can_act]


class GameStateMachine:
    def __init__(self, room_id: int, hand_no: int, dealer_seat_no: int,
                 small_blind: int, big_blind: int, player_stacks: Dict[int, int]):
        self.state = GameState(
            room_id=room_id, hand_no=hand_no, dealer_seat_no=dealer_seat_no,
            small_blind=small_blind, big_blind=big_blind
        )

        for seat_no, stack in player_stacks.items():
            self.state.players[seat_no] = PlayerState(seat_no=seat_no, stack=stack)

        self.deck = Deck()
        self.state.deck = self.deck
        self._setup_player_order()

    def _setup_player_order(self):
        seats = sorted(self.state.players.keys())
        if not seats:
            return
        dealer_idx = seats.index(self.state.dealer_seat_no)
        rotated = seats[dealer_idx:] + seats[:dealer_idx]
        self.state.players_in_order = rotated

    def start_hand(self):
        self.state.phase = GamePhase.PREFLOP
        self.state.board_cards = []
        self.state.burn_cards = []
        self.state.current_bet = 0
        self.state.pot_amount = 0
        self.state.main_pot = 0
        self.state.side_pots = []
        self.state.all_in_players = []

        for player in self.state.players.values():
            player.current_bet = 0
            player.is_folded = False
            player.is_all_in = False
            player.is_active = True
            player.hole_cards = []
            player.total_bet = 0
            player.showdown_cards = []
            player.hand_score = None
            player.is_winner = False
            player.eligible_pots = []

        for seat_no in self.state.players_in_order:
            self.state.players[seat_no].hole_cards = self.deck.draw(2)

        self._post_blinds()
        self._set_first_actor()

    def _post_blinds(self):
        seats = self.state.players_in_order
        sb_amount = 0
        bb_amount = 0

        if len(seats) >= 1:
            sb_seat = seats[0]
            sb_amount = min(self.state.small_blind, self.state.players[sb_seat].stack)
            p = self.state.players[sb_seat]
            p.stack -= sb_amount
            p.current_bet = sb_amount
            p.total_bet = sb_amount

        if len(seats) >= 2:
            bb_seat = seats[1]
            bb_amount = min(self.state.big_blind, self.state.players[bb_seat].stack)
            p = self.state.players[bb_seat]
            p.stack -= bb_amount
            p.current_bet = bb_amount
            p.total_bet = bb_amount

        self.state.current_bet = self.state.big_blind
        self.state.pot_amount = sb_amount + bb_amount
        self.state.main_pot = self.state.pot_amount

    def _set_first_actor(self):
        seats = self.state.players_in_order
        for seat in seats[2:]:
            if self.state.players[seat].can_act:
                self.state.action_seat_no = seat
                return
        for seat in seats:
            if self.state.players[seat].can_act:
                self.state.action_seat_no = seat
                return

    def get_legal_actions(self, seat_no: int) -> List[ActionType]:
        player = self.state.players.get(seat_no)
        if not player or not player.can_act:
            return []
        if self.state.action_seat_no != seat_no:
            return []

        actions = []
        to_call = self.state.current_bet - player.current_bet

        if to_call == 0:
            actions.extend([ActionType.CHECK, ActionType.BET])
        else:
            actions.extend([ActionType.CALL, ActionType.RAISE, ActionType.ALL_IN, ActionType.FOLD])

        return actions

    def apply_action(self, seat_no: int, action: ActionType, amount: int = 0) -> bool:
        if self.state.action_seat_no != seat_no:
            return False

        legal = self.get_legal_actions(seat_no)
        if action not in legal:
            return False

        player = self.state.players[seat_no]
        to_call = self.state.current_bet - player.current_bet

        if action == ActionType.FOLD:
            player.is_folded = True
            player.is_active = False
        elif action == ActionType.CHECK:
            player.current_bet = self.state.current_bet
        elif action == ActionType.CALL:
            call_amount = min(to_call, player.stack)
            player.stack -= call_amount
            player.current_bet = self.state.current_bet
            self.state.pot_amount += call_amount
        elif action == ActionType.BET:
            bet_amount = min(amount, player.stack)
            player.stack -= bet_amount
            player.current_bet = bet_amount
            self.state.current_bet = bet_amount
            self.state.pot_amount += bet_amount
        elif action == ActionType.RAISE:
            raise_amount = min(to_call + amount, player.stack)
            total = self.state.current_bet + amount
            player.stack -= raise_amount
            player.current_bet = total
            self.state.current_bet = total
            self.state.pot_amount += raise_amount
        elif action == ActionType.ALL_IN:
            all_in_amount = player.stack
            player.stack = 0
            player.is_all_in = True
            player.current_bet += all_in_amount
            self.state.all_in_players.append(seat_no)
            
            if player.current_bet > self.state.current_bet:
                # This all-in creates a raise - redistribute pots
                self._handle_all_in_raise(seat_no)
            else:
                # Call or small raise - just add to pot
                self.state.pot_amount += all_in_amount
                
            self.state.current_bet = max(self.state.current_bet, player.current_bet)

        self._advance_action()
        return True

    def _handle_all_in_raise(self, all_in_seat_no: int):
        """
        Handle when a player goes all-in and it creates a raise.
        This creates side pots for the excess bets.
        """
        all_in_player = self.state.players[all_in_seat_no]
        all_in_amount = all_in_player.current_bet
        
        # Calculate the previous current_bet (before this all-in)
        other_players = [
            (s, p) for s, p in self.state.players.items() 
            if s != all_in_seat_no and p.is_active and not p.is_folded
        ]
        
        # Find the maximum bet among other players before this all-in
        max_other_bet = max((p.current_bet for _, p in other_players), default=0)
        
        # The portion that goes to existing main/side pots
        eligible_amount = min(all_in_amount, max_other_bet + 1)  # +1 for the raise
        excess = all_in_amount - eligible_amount
        
        # Add eligible portion to pot
        self.state.pot_amount += eligible_amount
        
        if excess > 0:
            # Create a new side pot for the excess
            # Only players who contributed to the excess can win it
            eligible_seats = [all_in_seat_no]
            for seat, player in other_players:
                if player.current_bet >= all_in_amount:
                    eligible_seats.append(seat)
            
            side_pot = SidePot(amount=excess * len(eligible_seats), eligible_seats=eligible_seats)
            self.state.side_pots.append(side_pot)
            
            # Update eligible pots for players who are already all-in for this amount
            for seat in eligible_seats:
                self.state.players[seat].eligible_pots.append(len(self.state.side_pots) - 1)

    def _advance_action(self):
        seats = self.state.players_in_order
        current_idx = seats.index(self.state.action_seat_no) if self.state.action_seat_no in seats else -1

        checked = 0
        while checked < len(seats):
            current_idx = (current_idx + 1) % len(seats)
            seat = seats[current_idx]
            if self.state.players[seat].can_act:
                if self._is_betting_round_complete():
                    self._end_betting_round()
                    return
                self.state.action_seat_no = seat
                return
            checked += 1

        self._end_betting_round()

    def _is_betting_round_complete(self) -> bool:
        active = self.state.betting_players
        if not active:
            return True
        bets = [self.state.players[s].current_bet for s in active]
        return len(set(bets)) == 1

    def _end_betting_round(self):
        # Reset current bets and update total bets
        for player in self.state.players.values():
            player.total_bet += player.current_bet
            player.current_bet = 0

        # Recalculate main pot and side pots
        self._recalculate_pots()

        active = self.state.active_players
        if len(active) <= 1:
            if len(active) == 1:
                self.state.players[active[0]].stack += self.state.pot_amount
            self.state.phase = GamePhase.SETTLED
            return

        if self.state.phase == GamePhase.PREFLOP:
            self.state.phase = GamePhase.FLOP
            self.deck.burn()
            self.state.board_cards = self.deck.draw(3)
        elif self.state.phase == GamePhase.FLOP:
            self.state.phase = GamePhase.TURN
            self.deck.burn()
            self.state.board_cards.extend(self.deck.draw(1))
        elif self.state.phase == GamePhase.TURN:
            self.state.phase = GamePhase.RIVER
            self.deck.burn()
            self.state.board_cards.extend(self.deck.draw(1))
        elif self.state.phase == GamePhase.RIVER:
            self.state.phase = GamePhase.SHOWDOWN
            self._do_showdown()
        elif self.state.phase == GamePhase.SHOWDOWN:
            self.state.phase = GamePhase.SETTLED

        self._set_first_actor()

    def _recalculate_pots(self):
        """Recalculate main pot and side pots based on current bets."""
        # Collect all bets this round
        round_bets = [(s, p.current_bet) for s, p in self.state.players.items() if p.current_bet > 0]
        
        if not round_bets:
            self.state.main_pot = self.state.pot_amount
            return
        
        # Sort by bet amount to create side pots
        round_bets.sort(key=lambda x: x[1])
        min_bet = round_bets[0][1]
        
        # Main pot gets the minimum bet from each player
        main_pot_contribution = min_bet * len(round_bets)
        self.state.main_pot = self.state.pot_amount - main_pot_contribution + main_pot_contribution
        
        # If there are players who bet more, create side pots
        if len(round_bets) > 1:
            # Group players by bet amount
            bet_groups = defaultdict(list)
            for seat, bet in round_bets:
                bet_groups[bet].append(seat)
            
            # Create side pots for excess bets
            # This is simplified - full implementation would track more precisely
            pass

    def _do_showdown(self):
        """Handle showdown with proper side pot distribution."""
        active_players = [s for s in self.state.players if not self.state.players[s].is_folded]

        best_hand = None
        winners = []

        for seat in active_players:
            player = self.state.players[seat]
            hand_score = evaluate_hand(player.hole_cards, self.state.board_cards)
            player.showdown_cards = player.hole_cards
            player.hand_score = hand_score

            if best_hand is None or _compare(hand_score, best_hand) > 0:
                best_hand = hand_score
                winners = [seat]
            elif _compare(hand_score, best_hand) == 0:
                winners.append(seat)

        # Distribute main pot
        main_pot_winners = self._get_eligible_winners(winners, list(range(len(self.state.side_pots) + 1)))
        self._distribute_pot(self.state.main_pot, main_pot_winners)

        # Distribute side pots
        for i, side_pot in enumerate(self.state.side_pots):
            pot_winners = self._get_eligible_winners(winners, [i])
            self._distribute_pot(side_pot.amount, pot_winners)

        for seat in active_players:
            if seat not in winners:
                self.state.players[seat].is_folded = True
                self.state.players[seat].is_active = False

        self.state.phase = GamePhase.SETTLED

    def _get_eligible_winners(self, showdown_winners: List[int], pot_indices: List[int]) -> List[int]:
        """Get winners who are eligible for the given pots."""
        eligible = []
        for seat in showdown_winners:
            player = self.state.players[seat]
            # Player is eligible if they have no eligible_pots restriction
            # or if one of pot_indices is in their eligible_pots
            if not hasattr(player, 'eligible_pots') or not player.eligible_pots:
                eligible.append(seat)
            elif any(p in player.eligible_pots for p in pot_indices):
                eligible.append(seat)
        return eligible

    def _distribute_pot(self, pot_amount: int, winners: List[int]):
        """Distribute a pot among winners."""
        if not winners or pot_amount <= 0:
            return
        
        win_amount = pot_amount // len(winners)
        for seat in winners:
            self.state.players[seat].stack += win_amount
            self.state.players[seat].is_winner = True


def _compare(a, b) -> int:
    if a[0] != b[0]:
        return -1 if a[0] < b[0] else 1
    for i in range(len(a[1])):
        if i >= len(b[1]):
            return 1
        if a[1][i] != b[1][i]:
            return -1 if a[1][i] < b[1][i] else 1
    return 0
