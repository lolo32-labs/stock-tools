"""
Backtesting Engine for Trading Strategies
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Callable, Optional
from enum import Enum

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.analyzer import StockAnalyzer, TechnicalIndicators


class Signal(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class BacktestEngine:
    """Backtesting engine for testing trading strategies"""
    
    def __init__(
        self,
        symbol: str,
        initial_capital: float = 10000,
        position_size_pct: float = 1.0,
        stop_loss_pct: Optional[float] = None,
        take_profit_pct: Optional[float] = None,
    ):
        self.symbol = symbol
        self.initial_capital = initial_capital
        self.position_size_pct = position_size_pct
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        
        self.analyzer = StockAnalyzer(symbol)
    
    def run(
        self,
        strategy: Callable[[pd.DataFrame, int], Signal],
        period: str = "1y",
    ) -> Dict:
        """
        Run backtest with given strategy
        
        Args:
            strategy: Function that takes (df, index) and returns Signal
            period: Historical period to test
        
        Returns:
            Dict with backtest results
        """
        df = self.analyzer.data_source.fetch_ohlcv(self.symbol, period=period)
        
        if df.empty:
            return {"error": "No data available"}
        
        capital = self.initial_capital
        position = 0  # shares held
        entry_price = 0
        trades = []
        equity_curve = []
        
        for i in range(len(df)):
            current_price = df['close'].iloc[i]
            date = df.index[i]
            
            # Generate signal
            signal = strategy(df, i)
            
            # Execute trades
            if signal == Signal.BUY and position == 0:
                shares = (capital * self.position_size_pct) / current_price
                cost = shares * current_price
                if cost <= capital:
                    position = shares
                    entry_price = current_price
                    capital -= cost
                    trades.append({
                        'date': date.isoformat(),
                        'action': 'BUY',
                        'price': float(current_price),
                        'shares': float(shares),
                        'capital': float(capital),
                    })
            
            elif signal == Signal.SELL and position > 0:
                revenue = position * current_price
                capital += revenue
                pnl_pct = (current_price - entry_price) / entry_price
                trades.append({
                    'date': date.isoformat(),
                    'action': 'SELL',
                    'price': float(current_price),
                    'shares': float(position),
                    'pnl_pct': float(pnl_pct),
                    'capital': float(capital),
                })
                position = 0
                entry_price = 0
            
            # Check stop loss / take profit
            if position > 0 and self.stop_loss_pct:
                pnl_pct = (current_price - entry_price) / entry_price
                
                if self.stop_loss_pct and pnl_pct <= -self.stop_loss_pct:
                    revenue = position * current_price
                    capital += revenue
                    trades.append({
                        'date': date.isoformat(),
                        'action': 'STOP_LOSS',
                        'price': float(current_price),
                        'shares': float(position),
                        'pnl_pct': float(pnl_pct),
                        'capital': float(capital),
                    })
                    position = 0
                    entry_price = 0
                
                elif self.take_profit_pct and pnl_pct >= self.take_profit_pct:
                    revenue = position * current_price
                    capital += revenue
                    trades.append({
                        'date': date.isoformat(),
                        'action': 'TAKE_PROFIT',
                        'price': float(current_price),
                        'shares': float(position),
                        'pnl_pct': float(pnl_pct),
                        'capital': float(capital),
                    })
                    position = 0
                    entry_price = 0
            
            # Track equity
            equity = capital + (position * current_price)
            equity_curve.append({
                'date': date.isoformat(),
                'equity': float(equity),
            })
        
        # Close remaining position
        if position > 0:
            final_price = df['close'].iloc[-1]
            capital += position * final_price
            trades.append({
                'date': df.index[-1].isoformat(),
                'action': 'CLOSE',
                'price': float(final_price),
                'shares': float(position),
                'capital': float(capital),
            })
        
        # Calculate metrics
        final_equity = capital
        total_return = (final_equity - self.initial_capital) / self.initial_capital
        
        # Win rate
        closed_trades = [t for t in trades if 'pnl_pct' in t]
        winning_trades = [t for t in closed_trades if t['pnl_pct'] > 0]
        losing_trades = [t for t in closed_trades if t['pnl_pct'] <= 0]
        win_rate = len(winning_trades) / len(closed_trades) if closed_trades else 0
        
        # Max drawdown
        equity_series = [e['equity'] for e in equity_curve]
        peak = equity_series[0]
        max_dd = 0
        for eq in equity_series:
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak
            if dd > max_dd:
                max_dd = dd
        
        return {
            'symbol': self.symbol,
            'period': period,
            'initial_capital': self.initial_capital,
            'final_equity': float(final_equity),
            'total_return_pct': float(total_return * 100),
            'total_trades': len(trades),
            'closed_trades': len(closed_trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate_pct': float(win_rate * 100),
            'max_drawdown_pct': float(max_dd * 100),
            'trades': trades,
        }


# Built-in strategies
def ma_crossover_strategy(df: pd.DataFrame, i: int) -> Signal:
    """Simple MA crossover strategy"""
    if i < 50:
        return Signal.HOLD
    
    close = df['close']
    sma_20 = close.rolling(window=20).mean().iloc[i]
    sma_50 = close.rolling(window=50).mean().iloc[i]
    prev_sma_20 = close.rolling(window=20).mean().iloc[i-1]
    prev_sma_50 = close.rolling(window=50).mean().iloc[i-1]
    
    # Golden cross
    if sma_20 > sma_50 and prev_sma_20 <= prev_sma_50:
        return Signal.BUY
    
    # Death cross
    if sma_20 < sma_50 and prev_sma_20 >= prev_sma_50:
        return Signal.SELL
    
    return Signal.HOLD


def rsi_strategy(df: pd.DataFrame, i: int) -> Signal:
    """RSI oversold/overbought strategy"""
    if i < 14:
        return Signal.HOLD
    
    close = df['close']
    rsi = TechnicalIndicators.rsi(close)
    
    current_rsi = rsi.iloc[i]
    prev_rsi = rsi.iloc[i-1]
    
    # Buy on oversold
    if current_rsi < 30 and prev_rsi >= 30:
        return Signal.BUY
    
    # Sell on overbought
    if current_rsi > 70 and prev_rsi <= 70:
        return Signal.SELL
    
    return Signal.HOLD


def bollinger_strategy(df: pd.DataFrame, i: int) -> Signal:
    """Bollinger Bands strategy"""
    if i < 20:
        return Signal.HOLD
    
    close = df['close']
    bb = TechnicalIndicators.bollinger_bands(close)
    
    current_price = close.iloc[i]
    prev_price = close.iloc[i-1]
    upper = bb['upper'].iloc[i]
    lower = bb['lower'].iloc[i]
    prev_lower = bb['lower'].iloc[i-1]
    
    # Buy at lower band
    if prev_price <= prev_lower and current_price > lower:
        return Signal.BUY
    
    # Sell at upper band (if holding)
    if current_price >= upper:
        return Signal.SELL
    
    return Signal.HOLD


STRATEGIES = {
    "ma_crossover": ma_crossover_strategy,
    "rsi": rsi_strategy,
    "bollinger": bollinger_strategy,
}


def run_backtest(symbol: str, strategy: str = "ma_crossover", **kwargs) -> Dict:
    """Convenience function to run a backtest"""
    if isinstance(strategy, str):
        strategy_func = STRATEGIES.get(strategy)
        if not strategy_func:
            return {"error": f"Unknown strategy: {strategy}"}
    else:
        strategy_func = strategy
    
    engine = BacktestEngine(symbol, **kwargs)
    return engine.run(strategy_func)
