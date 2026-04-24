from enum import Enum
from typing import List, Tuple, Optional
from collections import Counter
from itertools import combinations


class Suit(Enum):
    SPADES = "s"
    HEARTS = "h"
    DIAMONDS = "d"
    CLUBS = "c"

    @classmethod
    def from_char(cls, char: str) -> "Suit":
        return {s.value: s for s in cls}[char.lower()]


class Rank(Enum):
    TWO = (2, "2")
    THREE = (3, "3")
    FOUR = (4, "4")
    FIVE = (5, "5")
    SIX = (6, "6")
    SEVEN = (7, "7")
    EIGHT = (8, "8")
    NINE = (9, "9")
    TEN = (10, "T")
    JACK = (11, "J")
    QUEEN = (12, "Q")
    KING = (13, "K")
    ACE = (14, "A")

    @classmethod
    def from_char(cls, char: str) -> "Rank":
        char = char.upper()
        return {r.value[1]: r for r in cls}[char]

    @property
    def value_int(self) -> int:
        return self.value[0]


class Card:
    def __init__(self, rank: Rank, suit: Suit):
        self.rank = rank
        self.suit = suit

    @classmethod
    def from_string(cls, card_str: str) -> "Card":
        if len(card_str) == 2:
            rank_char, suit_char = card_str[0], card_str[1]
        else:
            rank_char, suit_char = card_str[:2], card_str[2]
        return cls(Rank.from_char(rank_char), Suit.from_char(suit_char))

    @property
    def code(self) -> str:
        return f"{self.rank.value[1]}{self.suit.value}"

    def __repr__(self) -> str:
        return self.code

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Card):
            return NotImplemented
        return self.rank == other.rank and self.suit == other.suit

    def __hash__(self) -> int:
        return hash((self.rank, self.suit))


def get_rank_value(rank: Rank) -> int:
    return rank.value_int


def is_flush(cards: List[Card]) -> bool:
    if len(cards) < 5:
        return False
    suits = [c.suit for c in cards]
    return len(set(suits)) == 1


def is_straight(cards: List[Card]) -> Tuple[bool, Optional[int]]:
    if len(cards) < 5:
        return False, None

    values = sorted(set(get_rank_value(c.rank) for c in cards))
    if len(values) < 5:
        return False, None

    if values == [2, 3, 4, 5, 14]:
        return True, 5

    for i in range(len(values) - 4):
        if values[i:i+5] == list(range(values[i], values[i] + 5)):
            return True, values[i+4]

    return False, None


HAND_RANK_NAMES = {
    0: "HIGH_CARD",
    1: "ONE_PAIR",
    2: "TWO_PAIR",
    3: "THREE_OF_A_KIND",
    4: "STRAIGHT",
    5: "FLUSH",
    6: "FULL_HOUSE",
    7: "FOUR_OF_A_KIND",
    8: "STRAIGHT_FLUSH",
    9: "ROYAL_FLUSH"
}


def evaluate_hand(hole_cards: List[Card], board_cards: List[Card]) -> Tuple[int, List[int]]:
    all_cards = hole_cards + board_cards
    if len(all_cards) < 5:
        raise ValueError("Need at least 5 cards")

    best_score = None

    for combo in combinations(all_cards, 5):
        score = _evaluate_five_cards(list(combo))
        if best_score is None or _compare_scores(score, best_score) > 0:
            best_score = score

    assert best_score is not None
    return best_score


def _evaluate_five_cards(cards: List[Card]) -> Tuple[int, List[int]]:
    values = [get_rank_value(c.rank) for c in cards]
    suits = [c.suit for c in cards]

    value_counts = Counter(values)
    sorted_counts = sorted(value_counts.values(), reverse=True)
    unique_values = sorted(value_counts.keys(), key=lambda v: (value_counts[v], v), reverse=True)

    is_flush_result = is_flush(cards)
    is_straight_result, high_card = is_straight(cards)

    if is_flush_result and is_straight_result and high_card == 14:
        return (9, [14])

    if is_flush_result and is_straight_result:
        assert high_card is not None
        return (8, [high_card])

    if sorted_counts[0] == 4:
        quad_value = [v for v in unique_values if value_counts[v] == 4][0]
        kicker = max(v for v in unique_values if v != quad_value)
        return (7, [quad_value, kicker])

    if sorted_counts[0] == 3 and sorted_counts[1] == 2:
        trip_value = [v for v in unique_values if value_counts[v] == 3][0]
        pair_value = [v for v in unique_values if value_counts[v] == 2][0]
        return (6, [trip_value, pair_value])

    if is_flush_result:
        return (5, sorted(values, reverse=True))

    if is_straight_result:
        assert high_card is not None
        return (4, [high_card])

    if sorted_counts[0] == 3:
        trip_value = [v for v in unique_values if value_counts[v] == 3][0]
        kickers = sorted([v for v in unique_values if v != trip_value], reverse=True)[:2]
        return (3, [trip_value] + kickers)

    if sorted_counts[0] == 2 and sorted_counts[1] == 2:
        pairs = sorted([v for v in unique_values if value_counts[v] == 2], reverse=True)
        kicker = max(v for v in unique_values if v not in pairs)
        return (2, pairs + [kicker])

    if sorted_counts[0] == 2:
        pair_value = [v for v in unique_values if value_counts[v] == 2][0]
        kickers = sorted([v for v in unique_values if v != pair_value], reverse=True)[:3]
        return (1, [pair_value] + kickers)

    return (0, sorted(values, reverse=True))


def _compare_scores(a: Tuple[int, List[int]], b: Tuple[int, List[int]]) -> int:
    if a[0] != b[0]:
        return -1 if a[0] < b[0] else 1

    for i in range(len(a[1])):
        if i >= len(b[1]):
            return 1
        if a[1][i] != b[1][i]:
            return -1 if a[1][i] < b[1][i] else 1

    return 0
