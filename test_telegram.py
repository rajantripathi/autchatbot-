#!/usr/bin/env python3
"""
Test script for Telegram scraping functionality
This script verifies that the Telegram scraping setup is correct
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def check_environment():
    """Check if required environment variables are set"""
    print("=== Checking Environment Variables ===")
    
    required_vars = ["TELEGRAM_API_ID", "TELEGRAM_API_HASH", "TELEGRAM_PHONE"]
    missing_vars = []
    
    for var in required_vars:
        value = os.getenv(var)
        if value and value != "your_api_id_here" and value != "your_api_hash_here" and value != "+your_phone_number_here":
            print(f"✓ {var}: {'*' * 10} (set)")
        else:
            print(f"✗ {var}: Not set or using placeholder")
            missing_vars.append(var)
    
    if missing_vars:
        print("\n⚠️  Missing required variables. Please set them in .env file.")
        print("   See TELEGRAM_SETUP.md for instructions.")
        return False
    
    print("\n✓ All required environment variables are set")
    return True


def test_imports():
    """Test if required modules can be imported"""
    print("\n=== Testing Imports ===")
    
    try:
        from rag.telegram_scraper import get_scraper
        print("✓ telegram_scraper module imported")
    except Exception as e:
        print(f"✗ Failed to import telegram_scraper: {e}")
        return False
    
    try:
        from rag.ingest import get_ingester
        print("✓ ingest module imported")
    except Exception as e:
        print(f"✗ Failed to import ingest: {e}")
        return False
    
    try:
        from telethon import TelegramClient
        print("✓ Telethon library imported")
    except Exception as e:
        print(f"✗ Failed to import Telethon: {e}")
        return False
    
    print("\n✓ All imports successful")
    return True


def test_scraper_initialization():
    """Test if TelegramScraper can be initialized"""
    print("\n=== Testing Scraper Initialization ===")
    
    try:
        from rag.telegram_scraper import get_scraper
        scraper = get_scraper()
        print("✓ TelegramScraper initialized")
        print(f"  - Channel ID: {scraper.channel_id}")
        print(f"  - Session name: {scraper.session_name}")
        print(f"  - State file: {scraper.state_file}")
        return True
    except ValueError as e:
        print(f"✗ Configuration error: {e}")
        return False
    except Exception as e:
        print(f"✗ Failed to initialize scraper: {e}")
        return False


def test_ingester_method():
    """Test if DocumentIngester has the telegram method"""
    print("\n=== Testing Ingester Method ===")
    
    try:
        from rag.ingest import get_ingester
        ingester = get_ingester()
        
        if hasattr(ingester, 'ingest_telegram_channel'):
            print("✓ ingest_telegram_channel method exists")
            return True
        else:
            print("✗ ingest_telegram_channel method not found")
            return False
    except Exception as e:
        print(f"✗ Failed to test ingester: {e}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("Telegram Scraping Configuration Test")
    print("=" * 60)
    
    results = []
    
    # Test 1: Environment variables
    results.append(("Environment Variables", check_environment()))
    
    # Test 2: Imports
    results.append(("Module Imports", test_imports()))
    
    # Test 3: Scraper initialization
    results.append(("Scraper Initialization", test_scraper_initialization()))
    
    # Test 4: Ingester method
    results.append(("Ingester Method", test_ingester_method()))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! You can now use Telegram scraping.")
        print("\nTo test live scraping, enter '1' in the URL field at /manage")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")
        print("   See TELEGRAM_SETUP.md for setup instructions.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

