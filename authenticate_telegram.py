#!/usr/bin/env python3
"""
Telegram Authentication Helper Script
Run this to authenticate your Telegram account and test channel access
"""
import os
import sys
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

try:
    from telethon import TelegramClient
except ImportError:
    print("Error: telethon is not installed")
    print("Install it with: pip install telethon")
    sys.exit(1)


async def authenticate_and_test():
    """Authenticate with Telegram and test channel access"""
    
    # Get credentials
    api_id = os.getenv('TELEGRAM_API_ID')
    api_hash = os.getenv('TELEGRAM_API_HASH')
    phone = os.getenv('TELEGRAM_PHONE')
    
    # Validate
    if not api_id or not api_hash or not phone:
        print("❌ Missing Telegram credentials in .env file")
        print("\nRequired variables:")
        print("  TELEGRAM_API_ID=your_api_id")
        print("  TELEGRAM_API_HASH=your_api_hash")
        print("  TELEGRAM_PHONE=+your_phone_number")
        print("\nGet credentials from: https://my.telegram.org/apps")
        return False
    
    if api_id in ['your_api_id_here'] or api_hash in ['your_api_hash_here']:
        print("❌ Please replace placeholder values in .env file")
        return False
    
    print("=" * 60)
    print("Telegram Authentication & Channel Access Test")
    print("=" * 60)
    print()
    
    # Create client
    session_name = os.getenv('TELEGRAM_SESSION', 'telegram_session')
    client = TelegramClient(session_name, api_id, api_hash)
    
    try:
        print(f"📱 Connecting to Telegram...")
        print(f"   Phone: {phone}")
        print()
        
        # Start client (this will prompt for code if needed)
        await client.start(phone=phone)
        
        print("✅ Successfully authenticated!")
        print()
        
        # Get user info
        me = await client.get_me()
        print(f"👤 Logged in as: {me.first_name} {me.last_name or ''}")
        print(f"   Username: @{me.username}" if me.username else "   (no username)")
        print(f"   Phone: {me.phone}")
        print()
        
        # Test channel access
        channel_username = os.getenv("TELEGRAM_CHANNEL", "@heianvx")
        print(f"🔍 Testing access to channel {channel_username}...")
        print()
        
        try:
            channel = await client.get_entity(channel_username)
            print(f"✅ Channel found!")
            print(f"   Title: {channel.title}")
            print(f"   Username: @{channel.username}" if hasattr(channel, 'username') and channel.username else "   (private channel)")
            print()
            
            # Try to fetch messages
            print("📨 Fetching recent messages...")
            messages = await client.get_messages(channel, limit=5)
            
            if messages:
                print(f"✅ Retrieved {len(messages)} messages:")
                print()
                for i, msg in enumerate(messages, 1):
                    if msg.message:
                        preview = msg.message[:60].replace('\n', ' ')
                        if len(msg.message) > 60:
                            preview += "..."
                        print(f"   {i}. Message {msg.id}")
                        print(f"      Date: {msg.date}")
                        print(f"      Text: {preview}")
                        print()
            else:
                print("⚠️  No messages found (channel might be empty)")
                print()
            
            print("=" * 60)
            print("✅ SUCCESS! Everything is working correctly.")
            print("=" * 60)
            print()
            print("Next steps:")
            print("1. Your session has been saved to:", session_name + ".session")
            print("2. You can now use the Telegram scraping feature")
            print("3. Go to /manage and enter '1' in the URL field")
            print()
            return True
            
        except Exception as e:
            print(f"❌ Cannot access channel: {e}")
            print()
            print("Possible reasons:")
            print("1. You haven't joined the channel yet")
            print("2. The channel is private and you don't have access")
            print("3. The channel ID is incorrect")
            print()
            print("To fix:")
            print(f"1. Open Telegram and visit: https://t.me/{channel_username.lstrip('@')}")
            print("2. Click 'Join Channel' if prompted (if private)")
            print("3. Run this script again")
            print()
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        print()
        return False
        
    finally:
        await client.disconnect()
        print("👋 Disconnected from Telegram")


def main():
    """Main entry point"""
    try:
        result = asyncio.run(authenticate_and_test())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

