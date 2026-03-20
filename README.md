# Stock Tools

A robust, extensible stock analysis and tracking toolkit. Not tied to any single stock.

## Features

- **Multi-Symbol Support**: Track any number of stocks simultaneously
- **Modular Architecture**: Plug-and-play analyzers, strategies, and data sources
- **Technical Analysis**: Comprehensive TA library (SMA, EMA, RSI, MACD, etc.)
- **Backtesting**: Test strategies on historical data
- **News Integration**: Multi-source news fetching with fact-checking
- **Options Tracking**: Track options positions with Greeks (coming soon)
- **Alert System**: Configurable price and signal alerts
- **Extensible**: Easy to add new analyzers, strategies, and data sources

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Quick Start

```python
from stock_tools import StockAnalyzer, Backtester

# Analyze any stock
analyzer = StockAnalyzer("AAPL")
signals = analyzer.analyze()
print(signals)

# Backtest a strategy
backtester = Backtester("AAPL", strategy="ma_crossover")
results = backtester.run()
print(results)
```

## Project Structure

```
stock-tools/
├── src/
│   ├── core/           # Core library
│   │   ├── analyzer.py     # Base analyzer class
│   │   ├── backtester.py   # Backtesting engine
│   │   └── portfolio.py    # Portfolio management
│   ├── analyzers/      # Analysis modules
│   │   ├── technical.py    # Technical analysis
│   │   ├── fundamental.py  # Fundamental analysis (future)
│   │   └── sentiment.py    # News sentiment (future)
│   ├── strategies/     # Trading strategies
│   │   ├── ma_crossover.py
│   │   ├── rsi.py
│   │   └── custom.py       # Your custom strategies
│   ├── data/           # Data sources
│   │   ├── yahoo.py        # Yahoo Finance
│   │   ├── alpha_vantage.py # Alpha Vantage (future)
│   │   └── news.py         # News fetcher
│   └── utils/          # Utilities
│       ├── alerts.py       # Alert system
│       └── slack.py        # Slack integration
├── positions/          # Position configurations (JSON)
├── tests/              # Unit tests
├── notebooks/          # Jupyter notebooks for exploration
└── config.yaml         # Global configuration
```

## Configuration

Create `positions/portfolio.yaml`:

```yaml
positions:
  - symbol: NVDA
    type: option
    option_type: CALL
    strike: 190
    expiry: 2026-07-17
    contracts: 1
    premium: 16.00
    
  - symbol: AAPL
    type: stock
    shares: 50

alerts:
  - symbol: NVDA
    levels: [170, 175, 185, 190, 206]
    notify: slack
    
schedule:
  pre_market: "09:00"
  midday: "12:00"
  pre_close: "15:00"
```

## Adding Custom Strategies

```python
# src/strategies/custom.py
from stock_tools.strategies.base import BaseStrategy

class MyStrategy(BaseStrategy):
    def generate_signal(self, df, index):
        # Your logic here
        if condition:
            return 'BUY'
        elif other_condition:
            return 'SELL'
        return 'HOLD'
```

## Extending Analyzers

```python
# src/analyzers/custom.py
from stock_tools.analyzers.base import BaseAnalyzer

class MyAnalyzer(BaseAnalyzer):
    def analyze(self):
        # Custom analysis
        return results
```

## CLI Usage

```bash
# Analyze a stock
python -m stock_tools analyze NVDA

# Backtest a strategy
python -m stock_tools backtest NVDA --strategy ma_crossover --period 1y

# Run scheduled updates
python -m stock_tools schedule --config positions/portfolio.yaml

# Set up alerts
python -m stock_tools alert NVDA --levels 170,175,185,190
```

## Supported Data Sources

- Yahoo Finance (free, no API key)
- Alpha Vantage (requires API key)
- IEX Cloud (requires API key)
- Polygon.io (requires API key)

## Coming Soon

- [ ] Options Greeks calculator
- [ ] Machine learning signals
- [ ] Portfolio optimization
- [ ] Risk metrics (VaR, Sharpe, etc.)
- [ ] More data sources
- [ ] Web dashboard

## License

MIT
