import json
from typing import List, Dict, Tuple
from dataclasses import dataclass, asdict


@dataclass
class LadderStep:
    """Represents one step in the ladder betting strategy"""
    level: int
    favorite_odds: float
    favorite_stake: float
    underdog_odds: float
    underdog_stake: float
    profit_if_underdog_wins: float
    cumulative_loss: float
    roi: float


class LadderHedgeCalculator:
    """
    Calculates optimal hedge bets for ladder betting strategy.
    
    Strategy:
    - BK1: Place ladder bets on favorites with small odds (1.09-1.20)
    - BK2: Place hedge bets on underdogs to ensure profit if ladder breaks
    """
    
    def __init__(self, initial_stake: float, min_profit_margin: float = 0.0):
        """
        Args:
            initial_stake: Starting bet amount in first level
            min_profit_margin: Minimum profit required (default 0 = break-even)
        """
        self.initial_stake = initial_stake
        self.min_profit_margin = min_profit_margin
        self.steps: List[LadderStep] = []
        self.cumulative_loss = 0
    
    def calculate_hedge_bet(self, ladder_stake: float, underdog_odds: float) -> float:
        """
        Calculate optimal hedge bet amount.
        
        Formula: hedge_bet = ladder_stake / (underdog_odds - 1)
        
        This ensures that when underdog wins:
        hedge_payout = hedge_bet * underdog_odds
        profit = hedge_payout - ladder_stake (which is lost)
        """
        if underdog_odds <= 1:
            raise ValueError("Underdog odds must be > 1")
        
        hedge_bet = ladder_stake / (underdog_odds - 1)
        return hedge_bet
    
    def calculate_profit_on_underdog_win(self, ladder_stake: float, 
                                        hedge_bet: float, 
                                        underdog_odds: float) -> float:
        """
        Calculate profit if underdog wins at this level.
        
        When underdog wins:
        - Lose ladder bet: -ladder_stake
        - Win hedge bet: +hedge_bet * underdog_odds
        - Net profit: (hedge_bet * underdog_odds) - ladder_stake
        """
        hedge_payout = hedge_bet * underdog_odds
        profit = hedge_payout - ladder_stake
        return profit
    
    def add_level(self, favorite_odds: float, underdog_odds: float) -> LadderStep:
        """
        Add one level to the ladder.
        
        Args:
            favorite_odds: Coefficient for favorite (e.g., 1.18)
            underdog_odds: Coefficient for underdog (e.g., 6.0)
        
        Returns:
            LadderStep: Calculated step data
        """
        level = len(self.steps) + 1
        
        # Calculate stake for this level
        if level == 1:
            favorite_stake = self.initial_stake
        else:
            # Previous level's payout becomes this level's stake
            prev_level = self.steps[-1]
            favorite_stake = prev_level.favorite_stake * prev_level.favorite_odds
        
        # Calculate hedge bet
        hedge_bet = self.calculate_hedge_bet(favorite_stake, underdog_odds)
        
        # Calculate profit if underdog wins
        profit_if_underdog = self.calculate_profit_on_underdog_win(
            favorite_stake, hedge_bet, underdog_odds
        )
        
        # Accumulate losses
        if level == 1:
            self.cumulative_loss = favorite_stake
        else:
            self.cumulative_loss += favorite_stake
        
        # Calculate ROI
        total_invested = self.initial_stake + (hedge_bet if level == 1 else sum(s.underdog_stake for s in self.steps) + hedge_bet)
        roi = (profit_if_underdog / total_invested * 100) if total_invested > 0 else 0
        
        step = LadderStep(
            level=level,
            favorite_odds=favorite_odds,
            favorite_stake=favorite_stake,
            underdog_odds=underdog_odds,
            underdog_stake=hedge_bet,
            profit_if_underdog_wins=profit_if_underdog,
            cumulative_loss=self.cumulative_loss,
            roi=roi
        )
        
        self.steps.append(step)
        return step
    
    def get_summary(self) -> Dict:
        """Get summary statistics of the ladder"""
        if not self.steps:
            return {"error": "No levels added yet"}
        
        total_hedge_invested = sum(step.underdog_stake for step in self.steps)
        total_ladder_profit_potential = sum(step.favorite_stake * (step.favorite_odds - 1) for step in self.steps)
        
        return {
            "total_levels": len(self.steps),
            "initial_stake": self.initial_stake,
            "total_hedge_invested": round(total_hedge_invested, 2),
            "total_capital_at_risk": round(self.initial_stake + total_hedge_invested, 2),
            "max_profit_if_all_favorites_win": round(total_ladder_profit_potential, 2),
            "breakeven_level": self._find_breakeven_level(),
            "best_level_to_hedge": self._find_best_hedge_level()
        }
    
    def _find_breakeven_level(self) -> int:
        """Find the level where hedge profit is minimal but still positive"""
        if not self.steps:
            return 0
        
        best_level = 1
        min_negative = float('inf')
        
        for step in self.steps:
            if step.profit_if_underdog_wins >= 0:
                if step.profit_if_underdog_wins < min_negative or min_negative == float('inf'):
                    min_negative = step.profit_if_underdog_wins
                    best_level = step.level
        
        return best_level
    
    def _find_best_hedge_level(self) -> int:
        """Find the level with best profit-to-hedge ratio"""
        if not self.steps:
            return 0
        
        best_level = 1
        best_ratio = 0
        
        for step in self.steps:
            if step.underdog_stake > 0:
                ratio = step.profit_if_underdog_wins / step.underdog_stake
                if ratio > best_ratio and step.profit_if_underdog_wins > 0:
                    best_ratio = ratio
                    best_level = step.level
        
        return best_level if best_ratio > 0 else 1
    
    def to_json(self) -> str:
        """Export ladder data to JSON"""
        data = {
            "summary": self.get_summary(),
            "steps": [asdict(step) for step in self.steps]
        }
        return json.dumps(data, indent=2)
    
    def print_table(self):
        """Print ladder in table format"""
        if not self.steps:
            print("No levels added yet")
            return
        
        print("\n" + "="*130)
        print(f"{'Lvl':<4} {'Favorite Odds':<15} {'Bet on Fav':<15} {'Underdog Odds':<15} {'Hedge Bet':<15} {'Profit if Upset':<18} {'Cumul Loss':<15} {'ROI %':<10}")
        print("="*130)
        
        for step in self.steps:
            print(f"{step.level:<4} {step.favorite_odds:<15.2f} {step.favorite_stake:<15.2f}р "
                  f"{step.underdog_odds:<15.2f} {step.underdog_stake:<15.2f}р "
                  f"{step.profit_if_underdog_wins:<18.2f}р {step.cumulative_loss:<15.2f}р {step.roi:<10.2f}")
        
        print("="*130)
        print(f"\nSummary: {json.dumps(self.get_summary(), indent=2)}")


# Example usage
if __name__ == "__main__":
    # Initialize calculator with 10р starting bet
    calculator = LadderHedgeCalculator(initial_stake=10.0)
    
    # Add ladder levels (from your example: Det vs Ind, Den vs Chi, etc)
    matches = [
        {"favorite_odds": 1.18, "underdog_odds": 6.0, "match": "Det vs Ind"},
        {"favorite_odds": 1.09, "underdog_odds": 8.0, "match": "Den vs Chi"},
        {"favorite_odds": 1.12, "underdog_odds": 7.5, "match": "Lal vs Hou"},
        {"favorite_odds": 1.15, "underdog_odds": 6.5, "match": "Mia vs Orl"},
        {"favorite_odds": 1.20, "underdog_odds": 5.5, "match": "Bos vs Was"},
    ]
    
    print("\n🎯 LADDER BETTING CALCULATOR WITH UNDERDOG HEDGING\n")
    print("Strategy: Ladder on favorites (BK1) + Hedging on underdogs (BK2)\n")
    
    for match in matches:
        calculator.add_level(match["favorite_odds"], match["underdog_odds"])
        print(f"Added Level {len(calculator.steps)}: {match['match']}")
        print(f"  → Bet on favorite: {calculator.steps[-1].favorite_stake:.2f}р @ {match['favorite_odds']}")
        print(f"  → Hedge on underdog: {calculator.steps[-1].underdog_stake:.2f}р @ {match['underdog_odds']}")
        print(f"  → Profit if upset: +{calculator.steps[-1].profit_if_underdog_wins:.2f}р\n")
    
    calculator.print_table()
