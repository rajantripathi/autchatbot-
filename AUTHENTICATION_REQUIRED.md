# Telegram Authentication Required

## The Issue

When you try to scrape Telegram without authenticating first, you'll see this error:

```
⚠️ Not authenticated with Telegram. 
Run 'python authenticate_telegram.py' to complete authentication first.
```

**Why this happens:**
- Telegram requires a valid session file to access channels
- The first time you use Telegram scraping, you need to authenticate interactively
- This means entering a verification code that Telegram sends to your phone
- This can't be done through the web interface - it must be done via command line

---

## Solution: Authenticate Before Scraping

### Step 1: Set Up Credentials

Create or edit your `.env` file with your Telegram API credentials:

```bash
# Get these from https://my.telegram.org/apps
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_PHONE=+1234567890
TELEGRAM_CHANNEL=@heianvx
```

### Step 2: Run the Authentication Script

**On the host machine** (NOT in Docker), run:

```bash
python authenticate_telegram.py
```

This will:
1. Connect to Telegram
2. Send a verification code to your phone/Telegram app
3. Prompt you to enter the code
4. Create a session file (`telegram_session.session`)
5. Test access to the channel

**Example interaction:**
```
==========================================================
Telegram Authentication & Channel Access Test
==========================================================

📱 Connecting to Telegram...
   Phone: +1234567890

Please enter your phone: +1234567890
Please enter the code you received: 12345

✅ Successfully authenticated!

👤 Logged in as: John Doe
   Username: @johndoe
   Phone: 1234567890

🔍 Testing access to channel @heianvx...

✅ Channel found!
   Title: Heian VX
   Username: @heianvx

📨 Fetching recent messages...
✅ Retrieved 5 messages:

   1. Message 12345
      Date: 2025-10-23 16:00:00
      Text: Sample message from the channel...

==========================================================
✅ SUCCESS! Everything is working correctly.
==========================================================

Next steps:
1. Your session has been saved to: telegram_session.session
2. You can now use the Telegram scraping feature
3. Go to /manage and enter '1' in the URL field
```

### Step 3: Copy Session File to Docker (if using Docker)

If running in Docker, the session file needs to be accessible to the container:

**Option A: Mount it in docker-compose.yml**
```yaml
volumes:
  - ./data:/app/data
  - ./telegram_session.session:/app/telegram_session.session:ro
```

**Option B: Copy to data directory**
```bash
cp telegram_session.session data/
```

Then update `.env`:
```bash
TELEGRAM_SESSION=data/telegram_session
```

**Option C: Mount the entire project directory** (if not already)
```yaml
volumes:
  - .:/app
```

### Step 4: Restart Container (if using Docker)

```bash
docker-compose restart
```

### Step 5: Use the Scraping Feature

Now when you go to `/manage` and enter `1`, it will work!

---

## What the Error Looks Like

### In the UI
```
⚠️ Not authenticated with Telegram. 
Run 'python authenticate_telegram.py' to complete authentication first.
```

### In the Logs
```
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - ============================================================
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - NOT AUTHENTICATED WITH TELEGRAM
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - ============================================================
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - You need to authenticate first before scraping.
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - 
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - Steps to authenticate:
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - 1. On the host machine (not in Docker), run:
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR -    python authenticate_telegram.py
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - 
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - 2. Follow the prompts to:
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR -    - Enter your phone number
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR -    - Enter the verification code sent to your Telegram
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - 
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - 3. Once authenticated, the session file will be created
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - 4. Then you can use the scraping feature by entering '1'
2025-10-23 16:49:52,770 - rag.telegram_scraper - ERROR - ============================================================
```

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'telethon'"

You're trying to authenticate from outside the Docker container but don't have telethon installed locally.

**Solution A: Install locally**
```bash
pip install telethon python-dotenv
python authenticate_telegram.py
```

**Solution B: Run inside Docker**
```bash
docker-compose exec api python authenticate_telegram.py
```

Note: Option B might not work well for interactive input. Option A is recommended.

### "Session file not found in Docker"

The session file exists on your host but Docker can't see it.

**Check:**
```bash
ls -la telegram_session.session*
```

**Fix:** Make sure it's mounted in `docker-compose.yml` or copied to a mounted directory.

### "Invalid verification code"

- Make sure you're entering the code Telegram sent (check your Telegram app)
- Don't include spaces or dashes
- Code usually expires after a few minutes - request a new one

### "Phone number banned"

Your phone number might be temporarily restricted by Telegram.

**Solutions:**
- Wait a few hours and try again
- Use a different phone number
- Check if your account has any restrictions on Telegram's website

---

## How Authentication Works

1. **First time:** 
   - No session file exists
   - Telethon asks for phone number
   - Telegram sends verification code
   - You enter the code
   - Session file is created

2. **After authentication:**
   - Session file contains auth token
   - No need to re-authenticate
   - Scraping works immediately

3. **Session expiry:**
   - Sessions can expire after months of inactivity
   - If expired, just re-authenticate
   - Old session file will be replaced

---

## Security Notes

**The session file is like a password!**

- ✅ Keep it secure
- ✅ Don't commit to git (already in .gitignore)
- ✅ Don't share with others
- ❌ Don't delete it (you'll need to re-authenticate)

**What's in the session file:**
- Authentication tokens
- No plaintext password
- Tied to your Telegram account
- Valid until you log out or revoke

---

## Quick Reference

| Problem | Solution |
|---------|----------|
| Not authenticated | Run `python authenticate_telegram.py` |
| Session file missing | Re-run authentication script |
| Code not arriving | Check Telegram app, use "resend code" option |
| Docker can't find session | Mount session file in docker-compose.yml |
| Need to re-authenticate | Delete session file, run auth script again |

---

## Once Authenticated

After successful authentication:

1. **Test the feature:**
   - Go to `/manage`
   - Enter `1` in URL field
   - Click "Add URL"

2. **Expected response:**
   ```
   Telegram channel scraped! 
   10 messages embedded, 5 skipped, 0 errors.
   Latest embedded IDs: [12345, 12344, 12343]
   ```

3. **The last 3 message IDs** are saved to `data/telegram_state.json`

4. **Messages are searchable** via the chatbot immediately!

---

**Need help?** Check [TELEGRAM_TROUBLESHOOTING.md](TELEGRAM_TROUBLESHOOTING.md) for detailed troubleshooting steps.

