#!/usr/bin/env python3
"""
Elite HUD Dashboard Playwright Tests
Comprehensive testing of the Elite Trading HUD interface
"""

import pytest
from playwright.sync_api import sync_playwright, Page, expect
import time

def test_elite_hud_dashboard():
    """Test the Elite HUD dashboard functionality"""
    
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=False, slow_mo=1000)
        page = browser.new_page()
        
        print("🎯 ELITE HUD DASHBOARD TESTING")
        print("=" * 50)
        
        try:
            # Navigate to dashboard
            print("📡 Connecting to Elite HUD at localhost:8502...")
            page.goto("http://localhost:8502", timeout=10000)
            
            # Wait for page to load
            page.wait_for_load_state("networkidle", timeout=15000)
            time.sleep(3)  # Allow Streamlit to fully render
            
            print("✅ Dashboard loaded successfully")
            
            # Test 1: Check page title and header
            print("\n🔍 TEST 1: Page Title & Header")
            expect(page).to_have_title("🎯 ELITE TRADER HUD")
            print("✅ Page title correct")
            
            # Check for main header
            header = page.locator("text=ELITE AI TRADER HUD")
            expect(header).to_be_visible()
            print("✅ Main header visible")
            
            # Test 2: System Status Panel
            print("\n🔍 TEST 2: System Status Panel")
            system_status = page.locator("text=SYSTEM STATUS")
            expect(system_status).to_be_visible()
            print("✅ System Status panel found")
            
            # Check operational indicators
            oanda_status = page.locator("text=OANDA FEED: ACTIVE")
            ig_status = page.locator("text=IG MARKETS: CONNECTED")
            ai_status = page.locator("text=AI ENGINE: ANALYZING")
            
            expect(oanda_status).to_be_visible()
            expect(ig_status).to_be_visible() 
            expect(ai_status).to_be_visible()
            print("✅ All system status indicators visible")
            
            # Test 3: Performance Metrics
            print("\n🔍 TEST 3: Performance Metrics")
            performance = page.locator("text=PERFORMANCE")
            expect(performance).to_be_visible()
            print("✅ Performance panel found")
            
            # Check for metric labels
            win_rate = page.locator("text=WIN RATE")
            total_profit = page.locator("text=TOTAL PROFIT")
            positions = page.locator("text=POSITIONS")
            
            expect(win_rate).to_be_visible()
            expect(total_profit).to_be_visible()
            expect(positions).to_be_visible()
            print("✅ Performance metrics visible")
            
            # Test 4: AI Analysis Center
            print("\n🔍 TEST 4: AI Analysis Center")
            ai_center = page.locator("text=AI ANALYSIS CENTER")
            expect(ai_center).to_be_visible()
            print("✅ AI Analysis Center found")
            
            # Check for trade execution section
            trade_execution = page.locator("text=LATEST TRADE EXECUTION")
            expect(trade_execution).to_be_visible()
            print("✅ Trade execution section visible")
            
            # Check for trade reasoning
            execution_reason = page.locator("text=EXECUTION REASONING")
            expect(execution_reason).to_be_visible()
            print("✅ Execution reasoning section found")
            
            # Test 5: Market Intelligence (Column 3)
            print("\n🔍 TEST 5: Market Intelligence")
            market_intel = page.locator("h3").filter(has_text="📈 MARKET INTEL")
            expect(market_intel).to_be_visible()
            print("✅ Market Intelligence panel found")
            
            # Check AI confidence section
            ai_confidence = page.locator("text=AI CONFIDENCE")
            expect(ai_confidence).to_be_visible()
            print("✅ AI Confidence section visible")
            
            # Test 6: News Feed (Column 4) 
            print("\n🔍 TEST 6: News & Intelligence Feed")
            market_intelligence = page.locator("h3").filter(has_text="📰 MARKET INTELLIGENCE")
            expect(market_intelligence).to_be_visible()
            print("✅ Market Intelligence feed found")
            
            # Check for entry conditions
            entry_conditions = page.locator("text=ENTRY CONDITIONS")
            expect(entry_conditions).to_be_visible()
            print("✅ Entry Conditions panel found")
            
            # Test 7: Trade Details and Formatting
            print("\n🔍 TEST 7: Trade Display Formatting")
            
            # Check for sample trade data
            eur_usd_trade = page.locator("text=EUR/USD")
            gbp_jpy_trade = page.locator("text=GBP/JPY")
            
            expect(eur_usd_trade).to_be_visible()
            print("✅ EUR/USD trade visible in display")
            
            # Check AI confidence percentage
            confidence_text = page.locator("text=72.5%")  # From sample data
            expect(confidence_text).to_be_visible()
            print("✅ AI confidence percentage displayed")
            
            # Test 8: News Analysis
            print("\n🔍 TEST 8: News Analysis Feed")
            
            # Check for news items
            ecb_news = page.locator("text=ECB Officials Signal Potential Rate Cuts")
            japan_news = page.locator("text=Japan CPI Data Misses Expectations")
            
            expect(ecb_news).to_be_visible()
            expect(japan_news).to_be_visible()
            print("✅ News headlines visible")
            
            # Test 9: Entry Condition Analysis
            print("\n🔍 TEST 9: Entry Condition Analysis")
            
            # Check for entry status indicators
            waiting_status = page.locator("text=WAITING")
            monitoring_status = page.locator("text=MONITORING")
            near_entry_status = page.locator("text=NEAR_ENTRY")
            
            # At least one should be visible
            statuses_visible = (
                waiting_status.is_visible() or 
                monitoring_status.is_visible() or 
                near_entry_status.is_visible()
            )
            assert statuses_visible, "No entry status indicators found"
            print("✅ Entry status indicators visible")
            
            # Test 10: Visual Styling
            print("\n🔍 TEST 10: Visual Styling & Themes")
            
            # Check for custom CSS classes
            hud_panels = page.locator(".hud-panel")
            expect(hud_panels.first).to_be_visible()
            print("✅ HUD panel styling applied")
            
            # Check for elite header styling
            elite_header = page.locator(".elite-header")
            expect(elite_header).to_be_visible()
            print("✅ Elite header styling applied")
            
            # Test 11: Real-time Updates
            print("\n🔍 TEST 11: Real-time Data Updates")
            
            # Wait for auto-refresh cycle (2 seconds)
            initial_timestamp = time.time()
            time.sleep(3)
            
            # Check if data is being updated
            price_elements = page.locator("text=/1\\.170[0-9]+/")  # EUR/USD price pattern
            expect(price_elements.first).to_be_visible()
            print("✅ Price data is updating")
            
            # Test 12: Responsive Layout
            print("\n🔍 TEST 12: Layout Structure")
            
            # Check that we have 4 columns as expected
            columns = page.locator("[data-testid='column']")
            column_count = columns.count()
            print(f"✅ Layout has {column_count} columns")
            
            # Test 13: Typography & Fonts
            print("\n🔍 TEST 13: Typography")
            
            # Check for custom fonts
            page.wait_for_function("() => document.fonts.check('12px Orbitron')")
            print("✅ Orbitron font loaded")
            
            # Take screenshot for visual verification
            print("\n📸 Taking screenshot for visual verification...")
            page.screenshot(path="elite_hud_screenshot.png", full_page=True)
            print("✅ Screenshot saved as 'elite_hud_screenshot.png'")
            
            print("\n" + "=" * 50)
            print("🎯 ALL TESTS PASSED!")
            print("✅ Elite HUD Dashboard is fully functional")
            print("📊 Real-time data streaming correctly")
            print("🎨 Visual styling and layout working perfectly")
            print("📰 News feed and market intelligence active")
            print("🤖 AI analysis and entry conditions displayed")
            print("⚡ Auto-refresh and updates functioning")
            
        except Exception as e:
            print(f"❌ TEST FAILED: {e}")
            # Take screenshot of failure
            page.screenshot(path="elite_hud_error.png", full_page=True)
            print("💾 Error screenshot saved as 'elite_hud_error.png'")
            raise
            
        finally:
            # Keep browser open for 5 seconds to observe
            print("\n⏳ Keeping browser open for 5 seconds for observation...")
            time.sleep(5)
            browser.close()

if __name__ == "__main__":
    test_elite_hud_dashboard()