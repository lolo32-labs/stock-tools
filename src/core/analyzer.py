"""
Stock Tools Core - Base Classes and Main API
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np
import requests
import yaml
from pathlib import Path


class DataSource:
    """Base class for data sources"""
    
    def fetch_ohlcv(self, symbol: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """Fetch OHLCV data for a symbol"""
        raise NotImplementedError
    
    def fetch_quote(self, symbol: str) -> Dict:
        """Fetch current quote"""
        raise NotImplementedError


class YahooFinanceDataSource(DataSource):
    """Yahoo Finance data source (free, no API key required)"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    
    def fetch_ohlcv(self, symbol: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """Fetch historical OHLCV data from Yahoo Finance"""
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
            params = {"interval": interval, "range": period}
            
            resp = self.session.get(url, params=params, timeout=15)
            data = resp.json()
            
            result = data["chart"]["result"][0]
            quote = result["indicators"]["quote"][0]
            timestamps = result["timestamp"]
            
            df = pd.DataFrame({
                "date": [datetime.fromtimestamp(t) for t in timestamps],
                "open": quote["open"],
                "high": quote["high"],
                "low": quote["low"],
                "close": quote["close"],
                "volume": quote["volume"],
            })
            df.set_index("date", inplace=True)
            df.dropna(inplace=True)
            
            return df
            
        except Exception as e:
            print(f"Error fetching data for {symbol}: {e}")
            return pd.DataFrame()
    
    def fetch_quote(self, symbol: str) -> Dict:
        """Fetch current quote from Yahoo Finance"""
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
            params = {"interval": "1m", "range": "1d"}
            
            resp = self.session.get(url, params=params, timeout=10)
            data = resp.json()
            
            meta = data["chart"]["result"][0]["meta"]
            
            return {
                "symbol": symbol,
                "price": meta.get("regularMarketPrice"),
                "previous_close": meta.get("chartPreviousClose"),
                "52_week_high": meta.get("fiftyTwoWeekHigh"),
                "52_week_low": meta.get("fiftyTwoWeekLow"),
                "currency": meta.get("currency", "USD"),
                "exchange": meta.get("exchangeName"),
                "timestamp": datetime.now().isoformat(),
            }
            
        except Exception as e:
            print(f"Error fetching quote for {symbol}: {e}")
            return {}


class TechnicalIndicators:
    """Technical analysis indicators"""
    
    @staticmethod
    def sma(data: pd.Series, period: int) -> pd.Series:
        """Simple Moving Average"""
        return data.rolling(window=period).mean()
    
    @staticmethod
    def ema(data: pd.Series, period: int) -> pd.Series:
        """Exponential Moving Average"""
        return data.ewm(span=period, adjust=False).mean()
    
    @staticmethod
    def rsi(data: pd.Series, period: int = 14) -> pd.Series:
        """Relative Strength Index"""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def macd(data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """MACD Indicator"""
        ema_fast = TechnicalIndicators.ema(data, fast)
        ema_slow = TechnicalIndicators.ema(data, slow)
        macd_line = ema_fast - ema_slow
        signal_line = TechnicalIndicators.ema(macd_line, signal)
        histogram = macd_line - signal_line
        return {
            "macd": macd_line,
            "signal": signal_line,
            "histogram": histogram,
        }
    
    @staticmethod
    def bollinger_bands(data: pd.Series, period: int = 20, std_dev: float = 2) -> Dict[str, pd.Series]:
        """Bollinger Bands"""
        middle = TechnicalIndicators.sma(data, period)
        std = data.rolling(window=period).std()
        return {
            "upper": middle + (std * std_dev),
            "middle": middle,
            "lower": middle - (std * std_dev),
        }
    
    @staticmethod
    def atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
        """Average True Range"""
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(window=period).mean()
    
    @staticmethod
    def stochastic(high: pd.Series, low: pd.Series, close: pd.Series, k_period: int = 14, d_period: int = 3) -> Dict[str, pd.Series]:
        """Stochastic Oscillator"""
        lowest_low = low.rolling(window=k_period).min()
        highest_high = high.rolling(window=k_period).max()
        k = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d = k.rolling(window=d_period).mean()
        return {"k": k, "d": d}


class StockAnalyzer:
    """Main analyzer class for any stock"""
    
    def __init__(self, symbol: str, data_source: DataSource = None):
        self.symbol = symbol.upper()
        self.data_source = data_source or YahooFinanceDataSource()
        self._data = None
        self._quote = None
    
    @property
    def data(self) -> pd.DataFrame:
        """Lazy load historical data"""
        if self._data is None:
            self._data = self.data_source.fetch_ohlcv(self.symbol)
        return self._data
    
    @property
    def quote(self) -> Dict:
        """Lazy load current quote"""
        if self._quote is None:
            self._quote = self.data_source.fetch_quote(self.symbol)
        return self._quote
    
    def analyze(self, indicators: List[str] = None) -> Dict:
        """Run full technical analysis"""
        if self.data.empty:
            return {"error": "No data available"}
        
        close = self.data["close"]
        high = self.data["high"]
        low = self.data["low"]
        
        indicators = indicators or ["sma", "ema", "rsi", "macd", "bollinger"]
        results = {
            "symbol": self.symbol,
            "timestamp": datetime.now().isoformat(),
            "price": float(close.iloc[-1]),
            "52_week_high": float(high.tail(252).max()),
            "52_week_low": float(low.tail(252).min()),
            "indicators": {},
            "signals": [],
        }
        
        # Calculate indicators
        if "sma" in indicators:
            for period in [20, 50, 200]:
                if len(close) >= period:
                    sma = TechnicalIndicators.sma(close, period).iloc[-1]
                    results["indicators"][f"sma_{period}"] = float(sma)
                    results["signals"].append({
                        "name": f"SMA_{period}",
                        "value": f"${sma:.2f}",
                        "signal": "BULLISH" if close.iloc[-1] > sma else "BEARISH",
                    })
        
        if "ema" in indicators:
            for period in [9, 21]:
                if len(close) >= period:
                    ema = TechnicalIndicators.ema(close, period).iloc[-1]
                    results["indicators"][f"ema_{period}"] = float(ema)
        
        if "rsi" in indicators:
            rsi = TechnicalIndicators.rsi(close).iloc[-1]
            results["indicators"]["rsi"] = float(rsi)
            signal = "OVERSOLD" if rsi < 30 else "OVERBOUGHT" if rsi > 70 else "NEUTRAL"
            results["signals"].append({
                "name": "RSI",
                "value": f"{rsi:.1f}",
                "signal": signal,
            })
        
        if "macd" in indicators:
            macd = TechnicalIndicators.macd(close)
            results["indicators"]["macd"] = float(macd["macd"].iloc[-1])
            results["indicators"]["macd_signal"] = float(macd["signal"].iloc[-1])
            results["signals"].append({
                "name": "MACD",
                "value": f"{macd['macd'].iloc[-1]:.2f}",
                "signal": "BULLISH" if macd["macd"].iloc[-1] > macd["signal"].iloc[-1] else "BEARISH",
            })
        
        if "bollinger" in indicators:
            bb = TechnicalIndicators.bollinger_bands(close)
            results["indicators"]["bb_upper"] = float(bb["upper"].iloc[-1])
            results["indicators"]["bb_middle"] = float(bb["middle"].iloc[-1])
            results["indicators"]["bb_lower"] = float(bb["lower"].iloc[-1])
        
        # Support/Resistance
        recent = close.tail(20)
        results["support"] = float(recent.min())
        results["resistance"] = float(recent.max())
        
        # Overall signal
        bullish = sum(1 for s in results["signals"] if s["signal"] in ["BULLISH", "OVERSOLD"])
        bearish = sum(1 for s in results["signals"] if s["signal"] in ["BEARISH", "OVERBOUGHT"])
        total = len(results["signals"])
        
        if bullish > bearish:
            results["overall_signal"] = "BULLISH"
            results["confidence"] = bullish / total * 100
        elif bearish > bullish:
            results["overall_signal"] = "BEARISH"
            results["confidence"] = bearish / total * 100
        else:
            results["overall_signal"] = "NEUTRAL"
            results["confidence"] = 50
        
        return results
    
    def get_price_change(self, period: str = "1d") -> Dict:
        """Get price change over a period"""
        quote = self.quote
        if not quote:
            return {}
        
        current = quote.get("price")
        prev = quote.get("previous_close", current)
        
        if period == "1d":
            change = current - prev
            change_pct = (change / prev) * 100 if prev else 0
            return {
                "current": current,
                "previous": prev,
                "change": change,
                "change_pct": change_pct,
            }
        
        return {"current": current}


class Portfolio:
    """Portfolio management for multiple positions"""
    
    def __init__(self, config_path: str = None):
        self.positions = []
        self.config_path = config_path
        if config_path:
            self.load_config(config_path)
    
    def load_config(self, path: str):
        """Load portfolio configuration from YAML"""
        try:
            with open(path, 'r') as f:
                config = yaml.safe_load(f)
            
            self.positions = config.get("positions", [])
            self.alerts = config.get("alerts", [])
            self.schedule = config.get("schedule", {})
            
        except Exception as e:
            print(f"Error loading config: {e}")
    
    def add_position(self, position: Dict):
        """Add a position to the portfolio"""
        self.positions.append(position)
    
    def analyze_all(self) -> List[Dict]:
        """Analyze all positions"""
        results = []
        for pos in self.positions:
            symbol = pos.get("symbol")
            analyzer = StockAnalyzer(symbol)
            analysis = analyzer.analyze()
            analysis["position"] = pos
            results.append(analysis)
        return results
