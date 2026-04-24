from typing import List, Optional
from .card import Card, Rank, Suit


class Deck:
    def __init__(self, seed: Optional[int] = None):
        self.seed = seed
        self._rng = __import__('random').Random(seed)
        self._cards: List[Card] = []
        self._burned: List[Card] = []
        self._reset()

    def _reset(self):
        self._cards = [
            Card(rank, suit)
            for suit in Suit
            for rank in Rank
        ]
        self._burned = []
        self._rng.shuffle(self._cards)

    def draw(self, count: int = 1) -> List[Card]:
        if count > len(self._cards):
            raise ValueError("Not enough cards in deck")
        drawn = self._cards[:count]
        self._cards = self._cards[count:]
        return drawn

    def burn(self) -> Card:
        card = self._cards.pop(0)
        self._burned.append(card)
        return card

    @property
    def remaining(self) -> int:
        return len(self._cards)
