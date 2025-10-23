# Telegram Integration Troubleshooting

## Error Summary

Based on your logs, here are the errors you're encountering and how to fix them:

### ✅ Harmless Errors (Can Ignore)

**ChromaDB Telemetry Errors:**
```
Failed to send telemetry event ClientStartEvent: capture() takes 1 positional argument but 3 were given
```

- **Impact**: None - purely cosmetic
- **Cause**: Version mismatch in ChromaDB's PostHog telemetry library
- **Fix**: Not needed - ChromaDB works perfectly despite these warnings
- **To suppress**: You could disable telemetry, but it's not necessary

### ❌ Real Error That Needs Fixing

**Could not find the input entity for PeerChannel:**
```
Could not find the input entity for PeerChannel(channel_id=3117066386) (PeerChannel).
```

**Cause**: Your Telegram account cannot access the channel `-1003117066386`

**Why this happens:**
1. Your Telegram account is not a member of the channel
2. The channel is private and requires an invitation
3. The bot hasn't been properly authenticated

---

## Solution Steps

### Step 1: Join the Channel First

Before you can scrape messages, **your Telegram account must be a member of the channel**.

1. Open Telegram on your phone or desktop
2. Visit: https://web.telegram.org/a/#-1003117066386
3. Click "Join" if prompted
4. Make sure you can see messages in the channel

### Step 2: Verify Your Credentials

Make sure your `.env` file has:

```bash
TELEGRAM_API_ID=12345678        # Your actual API ID (numbers only)
TELEGRAM_API_HASH=abc123def456  # Your actual API Hash
TELEGRAM_PHONE=+1234567890      # Your phone number with country code
```

Get these from: https://my.telegram.org/apps

### Step 3: First-Time Authentication

The first time you run the scraper, you need to authenticate:

**Option A: Run authentication script manually**

```bash
# Create a simple authentication script
python3 << 'EOF'
from telethon import TelegramClient
import os
from dotenv import load_dotenv

load_dotenv()

api_id = os.getenv('TELEGRAM_API_ID')
api_hash = os.getenv('TELEGRAM_API_HASH')
phone = os.getenv('TELEGRAM_PHONE')

client = TelegramClient('telegram_session', api_id, api_hash)

async def main():
    await client.start(phone=phone)
    print("✓ Successfully authenticated!")
    print("✓ Session file created: telegram_session.session")
    me = await client.get_me()
    print(f"✓ Logged in as: {me.first_name}")
    
    # Test channel access
    try:
        channel = await client.get_entity(-1003117066386)
        print(f"✓ Can access channel: {channel.title}")
    except Exception as e:
        print(f"✗ Cannot access channel: {e}")
        print("  Make sure you've joined the channel first!")
    
    await client.disconnect()

import asyncio
asyncio.run(main())
EOF
```

This will:
1. Prompt you for the verification code sent to your phone
2. Create a session file
3. Test if you can access the channel

**Option B: Use the channel username (if public)**

If the channel has a public username, you can use that instead:

```python
# In telegram_scraper.py, replace the channel_id line with:
self.channel_username = os.getenv("TELEGRAM_CHANNEL_USERNAME", "@yourchannelusername")

# Then in fetch_messages, use:
channel = await client.get_entity(self.channel_username)
```

### Step 4: Copy Session File to Docker (if using Docker)

If running in Docker:

```bash
# After authentication, copy the session file to your data directory
cp telegram_session.session data/

# Or mount it in docker-compose.yml:
volumes:
  - ./data:/app/data
  - ./telegram_session.session:/app/telegram_session.session:ro
```

---

## Testing Channel Access

Run this simple test to verify access:

```bash
python3 << 'EOF'
from telethon import TelegramClient
import os
from dotenv import load_dotenv
import asyncio

load_dotenv()

async def test_channel():
    client = TelegramClient(
        'telegram_session',
        os.getenv('TELEGRAM_API_ID'),
        os.getenv('TELEGRAM_API_HASH')
    )
    
    await client.start(phone=os.getenv('TELEGRAM_PHONE'))
    
    try:
        # Try to get channel
        channel = await client.get_entity(-1003117066386)
        print(f"✓ Found channel: {channel.title}")
        
        # Try to get messages
        messages = await client.get_messages(channel, limit=5)
        print(f"✓ Retrieved {len(messages)} messages")
        
        for msg in messages:
            if msg.message:
                print(f"  - Message {msg.id}: {msg.message[:50]}...")
        
        print("\n✓ SUCCESS! You can access the channel.")
        
    except Exception as e:
        print(f"✗ ERROR: {e}")
        print("\nPossible fixes:")
        print("1. Join the channel first on Telegram")
        print("2. Check if the channel ID is correct")
        print("3. Verify your account has permission to view messages")
    
    finally:
        await client.disconnect()

asyncio.run(test_channel())
EOF
```

---

## Common Fixes

### Fix 1: Channel Not Found

**Error**: `Could not find the input entity`

**Solutions**:
- Join the channel on Telegram first
- Use channel username instead of ID (if public)
- Verify the channel ID is correct

### Fix 2: Not Authorized

**Error**: `You are not authorized`

**Solutions**:
- Re-authenticate (delete session file and run auth again)
- Make sure you're using the correct phone number
- Check that your Telegram account isn't restricted

### Fix 3: Session File Issues

**Error**: Session-related errors

**Solutions**:
```bash
# Delete old session and re-authenticate
rm telegram_session.session*

# Run authentication again
python test_telegram.py
```

### Fix 4: Channel is Private

If the channel is private (invite-only):

**Option A**: Join via invite link first

**Option B**: Use the invite hash:
```python
# If channel URL is: https://t.me/+ABC123def
channel = await client.get_entity("https://t.me/+ABC123def")
```

---

## Environment Check Script

Save this as `check_telegram.py`:

```python
#!/usr/bin/env python3
import os
from dotenv import load_dotenv

load_dotenv()

print("=== Telegram Configuration Check ===\n")

# Check environment variables
required = {
    'TELEGRAM_API_ID': os.getenv('TELEGRAM_API_ID'),
    'TELEGRAM_API_HASH': os.getenv('TELEGRAM_API_HASH'),
    'TELEGRAM_PHONE': os.getenv('TELEGRAM_PHONE'),
}

all_set = True
for key, value in required.items():
    if value and value not in ['your_api_id_here', 'your_api_hash_here', '+your_phone_number_here']:
        print(f"✓ {key}: Set")
    else:
        print(f"✗ {key}: NOT SET")
        all_set = False

# Check session file
session_file = os.getenv('TELEGRAM_SESSION', 'telegram_session') + '.session'
if os.path.exists(session_file):
    print(f"✓ Session file exists: {session_file}")
else:
    print(f"✗ Session file missing: {session_file}")
    print("  You need to authenticate first!")
    all_set = False

if all_set:
    print("\n✓ Configuration looks good!")
else:
    print("\n✗ Please fix the issues above")
    print("   See TELEGRAM_SETUP.md for instructions")
```

Run it: `python check_telegram.py`

---

## Quick Reference

| Issue | Quick Fix |
|-------|-----------|
| ChromaDB telemetry errors | Ignore - harmless |
| Channel not found | Join channel first |
| Not authenticated | Delete session file, run auth script |
| Can't access private channel | Get invite link, join via Telegram app |
| Session file missing | Run authentication script |

---

## Still Having Issues?

1. Check you're logged in to Telegram on your phone
2. Make sure 2FA (if enabled) is handled during auth
3. Try using channel username instead of ID
4. Verify the channel exists and you have access
5. Check Docker logs: `docker logs autchatbot-api-1`

