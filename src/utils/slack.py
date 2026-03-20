"""
Slack Integration for Stock Tools
"""

import requests
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime


class SlackNotifier:
    """Post updates and alerts to Slack"""
    
    def __init__(self, token: str = None, channel: str = None):
        self.token = token or self._get_token()
        self.channel = channel
        self.session = requests.Session()
    
    def _get_token(self) -> Optional[str]:
        """Read Slack bot token from config"""
        token_file = Path.home() / ".config/slack/bot_token"
        if token_file.exists():
            return token_file.read_text().strip()
        return None
    
    def post_message(self, message: str, channel: str = None) -> bool:
        """Post message to Slack channel"""
        if not self.token:
            print("No Slack token configured")
            return False
        
        channel = channel or self.channel
        if not channel:
            print("No channel specified")
            return False
        
        try:
            url = "https://slack.com/api/chat.postMessage"
            headers = {
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }
            data = {
                "channel": channel,
                "text": message,
                "unfurl_links": False,
                "unfurl_media": False
            }
            
            resp = self.session.post(url, headers=headers, json=data, timeout=15)
            result = resp.json()
            
            if result.get("ok"):
                return True
            else:
                print(f"Slack API error: {result.get('error')}")
                return False
                
        except Exception as e:
            print(f"Error posting to Slack: {e}")
            return False
    
    def format_analysis(self, symbol: str, analysis: Dict, news: Dict = None, position: Dict = None) -> str:
        """Format analysis for Slack"""
        lines = []
        
        # Header
        lines.append(f"*📊 {symbol} Analysis*")
        lines.append(f"_{datetime.now().strftime('%A, %B %d, %Y • %I:%M %p ET')}_")
        lines.append("")
        
        # Price
        if analysis.get("price"):
            price = analysis["price"]
            lines.append(f"*Price:* ${price:.2f}")
            
            if analysis.get("52_week_high") and analysis.get("52_week_low"):
                high = analysis["52_week_high"]
                low = analysis["52_week_low"]
                from_high = ((price / high) - 1) * 100
                lines.append(f"*52W Range:* ${low:.2f} - ${high:.2f}")
                lines.append(f"*From 52W High:* {from_high:.1f}%")
            lines.append("")
        
        # Technical signals
        if analysis.get("signals"):
            overall = analysis.get("overall_signal", "NEUTRAL")
            confidence = analysis.get("confidence", 0)
            emoji = "🟢" if overall == "BULLISH" else "🔴" if overall == "BEARISH" else "🟡"
            lines.append(f"*Overall Signal:* {emoji} {overall} ({confidence:.0f}% confidence)")
            
            for signal in analysis["signals"][:4]:
                s_emoji = "✅" if signal["signal"] in ["BULLISH", "OVERSOLD"] else "⚠️" if signal["signal"] in ["BEARISH", "OVERBOUGHT"] else "➖"
                lines.append(f"{s_emoji} {signal['name']}: {signal['signal']} ({signal['value']})")
            lines.append("")
        
        # Support/Resistance
        if analysis.get("support") and analysis.get("resistance"):
            lines.append(f"*Support:* ${analysis['support']:.2f}")
            lines.append(f"*Resistance:* ${analysis['resistance']:.2f}")
            lines.append("")
        
        # Position context
        if position:
            lines.append("*📍 Your Position:*")
            pos_type = position.get("type", "stock")
            
            if pos_type == "option":
                strike = position.get("strike")
                expiry = position.get("expiry")
                option_type = position.get("option_type", "CALL")
                lines.append(f"• ${strike} {option_type} exp {expiry}")
                
                if analysis.get("price") and strike:
                    dist = ((analysis["price"] / strike) - 1) * 100
                    lines.append(f"• Distance to strike: {dist:+.1f}%")
                
                if position.get("premium"):
                    breakeven = strike + position["premium"]
                    lines.append(f"• Breakeven: ${breakeven:.2f}")
            
            else:
                shares = position.get("shares", 0)
                lines.append(f"• {shares} shares")
            lines.append("")
        
        # News
        if news and news.get("news"):
            lines.append("*📰 Recent News:*")
            for item in news["news"][:3]:
                age_tag = ""
                if item.get("age_warning"):
                    age_tag = f" ⚠️ {item['age_warning']}"
                elif item.get("age_days") is not None:
                    age_tag = f" ({item['age_days']}d ago)"
                lines.append(f"• {item['title'][:70]}{age_tag}")
        
        return "\n".join(lines)
    
    def format_alert(self, symbol: str, price: float, level: float, level_type: str) -> str:
        """Format price alert for Slack"""
        emoji = "🎯" if level_type == "target" else "⚠️" if level_type == "danger" else "📍"
        
        return f"{emoji} *{symbol} ALERT*\n\nPrice: ${price:.2f}\nLevel: ${level:.2f}\nType: {level_type}"
