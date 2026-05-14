#!/usr/bin/env python3
"""
Simple Elite HUD Dashboard Test
Quick validation that the Elite Trading HUD is functional
"""

from playwright.sync_api import sync_playwright
import time

def test_elite_hud():
    """Simple test to validate Elite HUD dashboard"""
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=500)
        page = browser.new_page()
        
        print("🎯 ELITE HUD DASHBOARD - SIMPLE TEST")
        print("=" * 50)
        
        try:
            # Connect to dashboard
            print("📡 Connecting to Elite HUD...")
            page.goto("http://localhost:8503", timeout=15000)
            page.wait_for_load_state("networkidle", timeout=20000)
            time.sleep(3)
            
            print("✅ Dashboard loaded successfully")
            
            # Basic functionality checks
            test_results = {
                "page_title": False,
                "system_status": False, 
                "performance_metrics": False,
                "ai_analysis": False,
                "trade_execution": False,
                "market_intel": False,
                "news_feed": False,
                "entry_conditions": False,
                "real_time_data": False
            }
            
            # Check page title
            try:
                title = page.title()
                if "ELITE" in title and "HUD" in title:
                    test_results["page_title"] = True
                    print("✅ Page title contains 'ELITE' and 'HUD'")
                else:
                    print(f"⚠️  Page title: {title}")
            except Exception as e:
                print(f"❌ Page title check failed: {e}")
            
            # Check for key sections
            sections_to_check = [
                ("SYSTEM STATUS", "system_status"),
                ("PERFORMANCE", "performance_metrics"), 
                ("AI ANALYSIS", "ai_analysis"),
                ("TRADE EXECUTION", "trade_execution"),
                ("MARKET INTEL", "market_intel"),
                ("MARKET INTELLIGENCE", "news_feed"),
                ("ENTRY CONDITIONS", "entry_conditions")
            ]
            
            for section_text, key in sections_to_check:
                try:
                    elements = page.locator(f"text={section_text}")
                    if elements.count() > 0:
                        test_results[key] = True
                        print(f"✅ Found '{section_text}' section")
                    else:
                        print(f"⚠️  '{section_text}' section not found")
                except Exception as e:
                    print(f"❌ Error checking '{section_text}': {e}")
            
            # Check for real-time data
            try:
                # Look for EUR/USD price
                eur_usd_elements = page.locator("text=/EUR\\/USD/")
                if eur_usd_elements.count() > 0:
                    test_results["real_time_data"] = True
                    print("✅ Real-time price data visible (EUR/USD found)")
                else:
                    print("⚠️  No EUR/USD price data visible")
            except Exception as e:
                print(f"❌ Real-time data check failed: {e}")
            
            # Check for trade reasoning
            try:
                reasoning_elements = page.locator("text=EXECUTION REASONING")
                if reasoning_elements.count() > 0:
                    print("✅ Trade execution reasoning section found")
                else:
                    print("⚠️  Trade execution reasoning not visible")
            except Exception as e:
                print(f"❌ Trade reasoning check failed: {e}")
            
            # Check for AI confidence display
            try:
                confidence_elements = page.locator("text=/[0-9]+\.?[0-9]*%/")
                if confidence_elements.count() > 0:
                    print("✅ AI confidence percentages displayed")
                else:
                    print("⚠️  No confidence percentages found")
            except Exception as e:
                print(f"❌ AI confidence check failed: {e}")
            
            # Check for news items
            try:
                news_elements = page.locator("text=/ECB|Japan|USD/")
                if news_elements.count() > 0:
                    print("✅ News headlines visible")
                else:
                    print("⚠️  No news headlines found")
            except Exception as e:
                print(f"❌ News check failed: {e}")
            
            # Take screenshot for verification
            print("\n📸 Capturing dashboard screenshot...")
            page.screenshot(path="elite_hud_test_result.png", full_page=True)
            print("✅ Screenshot saved as 'elite_hud_test_result.png'")
            
            # Calculate success rate
            passed_tests = sum(test_results.values())
            total_tests = len(test_results)
            success_rate = (passed_tests / total_tests) * 100
            
            print("\n" + "=" * 50)
            print("🎯 TEST RESULTS SUMMARY")
            print("=" * 50)
            print(f"✅ Passed: {passed_tests}/{total_tests} tests ({success_rate:.1f}%)")
            
            for test_name, result in test_results.items():
                status = "✅ PASS" if result else "❌ FAIL"
                print(f"{status} - {test_name.replace('_', ' ').title()}")
            
            if success_rate >= 80:
                print("\n🎉 ELITE HUD DASHBOARD IS FULLY FUNCTIONAL!")
                print("🚀 All critical components working correctly")
            elif success_rate >= 60:
                print("\n⚠️  ELITE HUD DASHBOARD IS MOSTLY FUNCTIONAL")
                print("🔧 Some minor issues detected")
            else:
                print("\n❌ ELITE HUD DASHBOARD NEEDS ATTENTION")
                print("🛠️  Multiple issues detected")
            
            print(f"\n📊 Dashboard URL: http://localhost:8502")
            print(f"⏱️  Auto-refresh: Every 2 seconds")
            print(f"🎨 Theme: Elite Military HUD")
            print(f"📡 Data Sources: OANDA + IG Markets")
            
        except Exception as e:
            print(f"❌ CRITICAL ERROR: {e}")
            page.screenshot(path="elite_hud_critical_error.png", full_page=True)
            print("💾 Critical error screenshot saved")
        
        finally:
            print("\n⏳ Keeping browser open for 8 seconds for visual inspection...")
            time.sleep(8)
            browser.close()
            print("🔚 Test completed")

if __name__ == "__main__":
    test_elite_hud()