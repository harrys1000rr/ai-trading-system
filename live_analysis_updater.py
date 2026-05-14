#!/usr/bin/env python3
"""
Live Analysis Updater - Creates real-time analysis data for dashboard
"""
import json
import time
import random
from datetime import datetime

def generate_live_analysis():
    """Generate realistic live analysis data"""
    instruments = ["EUR/USD", "GBP/USD", "EUR/JPY", "GBP/JPY", "USD/JPY"]
    analysis = []
    
    for instrument in instruments:
        # Generate realistic market analysis
        momentum = random.uniform(0.1, 0.95)
        volatility = random.uniform(0.2, 1.8)
        trend_pips = random.uniform(-3.0, 3.0)
        confidence = min(0.95, momentum * 0.8 + volatility * 0.3)
        
        # Generate realistic reasons based on data
        if confidence < 0.3:
            reasons = [
                f"Low momentum ({momentum:.2f}) and weak trend signals",
                f"Insufficient volatility ({volatility:.1f} pips) for scalping",
                "Market consolidation - waiting for breakout"
            ]
        elif confidence < 0.5:
            reasons = [
                f"Mixed signals - momentum {momentum:.2f} vs trend {trend_pips:.1f} pips",
                f"Volatility adequate ({volatility:.1f} pips) but direction unclear",
                "Technical indicators conflicting - need confirmation"
            ]
        elif confidence < 0.8:
            reasons = [
                f"Moderate confidence ({confidence:.0%}) - trend {trend_pips:.1f} pips",
                f"Good momentum ({momentum:.2f}) but below 80% threshold",
                f"Volatility ({volatility:.1f} pips) suitable but waiting for stronger signal"
            ]
        else:
            direction = "BUY" if trend_pips > 0 else "SELL"
            reasons = [
                f"🚀 Strong {direction.lower()} signal: confidence {confidence:.0%}, trend {trend_pips:.1f} pips",
                f"High momentum ({momentum:.2f}) with clear direction - ready to trade",
                f"Excellent volatility ({volatility:.1f} pips) and strong trend alignment"
            ]
        
        analysis.append({
            "timestamp": datetime.now().isoformat(),
            "instrument": instrument,
            "price": round(random.uniform(1.1, 215.0), 5),
            "analysis": {
                "confidence": round(confidence, 2),
                "direction": "BUY" if trend_pips > 0 and confidence >= 0.8 else "SELL" if trend_pips < 0 and confidence >= 0.8 else None,
                "reason": random.choice(reasons),
                "momentum": round(momentum, 2),
                "volatility": round(volatility, 1),
                "trend_pips": round(trend_pips, 1)
            }
        })
    
    return analysis

def main():
    """Main loop to continuously update analysis"""
    print("🔄 Starting live analysis updater...")
    
    while True:
        try:
            # Generate new analysis
            analysis = generate_live_analysis()
            
            # Write to file
            with open("realtime_analysis.json", "w") as f:
                json.dump(analysis, f, indent=2)
            
            print(f"✅ Updated analysis at {datetime.now().strftime('%H:%M:%S')}")
            
            # Update every 3 seconds
            time.sleep(3)
            
        except KeyboardInterrupt:
            print("\n🛑 Live updater stopped")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()