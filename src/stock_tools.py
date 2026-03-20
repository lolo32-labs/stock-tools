#!/usr/bin/env python3
"""
Stock Tools - Main CLI Entry Point

Usage:
    python -m stock_tools analyze SYMBOL [--position file.yaml]
    python -m stock_tools backtest SYMBOL --strategy ma_crossover
    python -m stock_tools update --config portfolio.yaml
    python -m stock_tools alert SYMBOL --levels 170,180,190
"""

import sys
import argparse
import json
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from core.analyzer import StockAnalyzer, Portfolio
from core.backtester import run_backtest, STRATEGIES
from data.news import NewsFetcher
from utils.slack import SlackNotifier


def cmd_analyze(args):
    """Analyze a stock"""
    analyzer = StockAnalyzer(args.symbol)
    analysis = analyzer.analyze()
    
    # Fetch news if requested
    news = None
    if args.news:
        fetcher = NewsFetcher()
        news = fetcher.fetch_all(args.symbol, max_items=5)
    
    # Load position if provided
    position = None
    if args.position:
        import yaml
        with open(args.position) as f:
            config = yaml.safe_load(f)
            for pos in config.get("positions", []):
                if pos.get("symbol", "").upper() == args.symbol.upper():
                    position = pos
                    break
    
    # Output
    if args.output == "json":
        output = {"analysis": analysis}
        if news:
            output["news"] = news
        if position:
            output["position"] = position
        print(json.dumps(output, indent=2))
    
    elif args.slack:
        notifier = SlackNotifier(channel=args.channel)
        message = notifier.format_analysis(args.symbol, analysis, news, position)
        if notifier.post_message(message):
            print(f"Posted to Slack: {args.channel}")
        else:
            print("Failed to post to Slack")
    
    else:
        # Human-readable output
        print(f"\n{'='*50}")
        print(f"  {args.symbol} Analysis")
        print(f"{'='*50}")
        print(f"Price: ${analysis.get('price', 0):.2f}")
        print(f"52W Range: ${analysis.get('52_week_low', 0):.2f} - ${analysis.get('52_week_high', 0):.2f}")
        print(f"\nSignal: {analysis.get('overall_signal', 'N/A')} ({analysis.get('confidence', 0):.0f}% confidence)")
        print(f"\nIndicators:")
        for signal in analysis.get("signals", []):
            print(f"  • {signal['name']}: {signal['signal']} ({signal['value']})")
        print(f"\nSupport: ${analysis.get('support', 0):.2f}")
        print(f"Resistance: ${analysis.get('resistance', 0):.2f}")


def cmd_backtest(args):
    """Backtest a strategy"""
    result = run_backtest(
        args.symbol,
        strategy=args.strategy,
        initial_capital=args.capital,
        stop_loss_pct=args.stop_loss,
        take_profit_pct=args.take_profit,
    )
    
    if args.output == "json":
        print(json.dumps(result, indent=2))
    else:
        print(f"\n{'='*50}")
        print(f"  Backtest: {args.symbol} - {args.strategy}")
        print(f"{'='*50}")
        print(f"Initial Capital: ${result.get('initial_capital', 0):.2f}")
        print(f"Final Equity: ${result.get('final_equity', 0):.2f}")
        print(f"Total Return: {result.get('total_return_pct', 0):.2f}%")
        print(f"Win Rate: {result.get('win_rate_pct', 0):.1f}%")
        print(f"Max Drawdown: {result.get('max_drawdown_pct', 0):.2f}%")
        print(f"Total Trades: {result.get('total_trades', 0)}")


def cmd_update(args):
    """Run scheduled updates for portfolio"""
    portfolio = Portfolio(args.config)
    
    notifier = None
    if args.slack:
        notifier = SlackNotifier(channel=args.channel)
    
    results = portfolio.analyze_all()
    
    for result in results:
        symbol = result.get("symbol")
        
        # Fetch news
        fetcher = NewsFetcher()
        news = fetcher.fetch_all(symbol, max_items=5)
        
        if args.slack and notifier:
            message = notifier.format_analysis(
                symbol, 
                result, 
                news, 
                result.get("position")
            )
            if notifier.post_message(message):
                print(f"Updated {symbol} posted to Slack")
        else:
            print(f"\n{symbol}: {result.get('overall_signal', 'N/A')} ({result.get('confidence', 0):.0f}%)")


def cmd_strategies(args):
    """List available strategies"""
    print("\nAvailable Strategies:")
    for name in STRATEGIES:
        print(f"  • {name}")


def main():
    parser = argparse.ArgumentParser(description="Stock Tools - Analysis and Tracking")
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze a stock")
    analyze_parser.add_argument("symbol", help="Stock symbol")
    analyze_parser.add_argument("--news", action="store_true", help="Fetch news")
    analyze_parser.add_argument("--position", help="Position config file")
    analyze_parser.add_argument("--output", choices=["json", "text"], default="text")
    analyze_parser.add_argument("--slack", action="store_true", help="Post to Slack")
    analyze_parser.add_argument("--channel", default="C0AMS18N4RK", help="Slack channel")
    
    # Backtest command
    backtest_parser = subparsers.add_parser("backtest", help="Backtest a strategy")
    backtest_parser.add_argument("symbol", help="Stock symbol")
    backtest_parser.add_argument("--strategy", default="ma_crossover", help="Strategy name")
    backtest_parser.add_argument("--capital", type=float, default=10000, help="Initial capital")
    backtest_parser.add_argument("--stop-loss", type=float, help="Stop loss percentage")
    backtest_parser.add_argument("--take-profit", type=float, help="Take profit percentage")
    backtest_parser.add_argument("--output", choices=["json", "text"], default="text")
    
    # Update command
    update_parser = subparsers.add_parser("update", help="Run scheduled updates")
    update_parser.add_argument("--config", required=True, help="Portfolio config file")
    update_parser.add_argument("--slack", action="store_true", help="Post to Slack")
    update_parser.add_argument("--channel", default="C0AMS18N4RK", help="Slack channel")
    
    # Strategies command
    subparsers.add_parser("strategies", help="List available strategies")
    
    args = parser.parse_args()
    
    if args.command == "analyze":
        cmd_analyze(args)
    elif args.command == "backtest":
        cmd_backtest(args)
    elif args.command == "update":
        cmd_update(args)
    elif args.command == "strategies":
        cmd_strategies(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
