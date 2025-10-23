# Channel Change: Now Scraping @heianvx

## Summary

The Telegram scraping functionality has been updated to scrape the **public channel @heianvx** (https://t.me/heianvx) instead of the private channel. This should work much better because:

✅ **Public channel** - No need to join or have special access  
✅ **Username-based** - More reliable than numeric IDs  
✅ **Easier authentication** - Just needs API credentials, no channel membership required  

## What Changed

### Code Changes

1. **`rag/telegram_scraper.py`**
   - Changed from channel ID `-1003117066386` to username `@heianvx`
   - Updated to use `TELEGRAM_CHANNEL` environment variable (default: `@heianvx`)
   - Better error messages with channel username

2. **`rag/ingest.py`**
   - Updated source URL from `telegram://channel/-1003117066386/message/{id}` 
   - To: `telegram://channel/heianvx/message/{id}`

3. **`authenticate_telegram.py`**
   - Tests the new channel `@heianvx` by default
   - Uses `TELEGRAM_CHANNEL` environment variable

### Documentation Updates

1. **`TELEGRAM_SETUP.md`** - Updated to reflect @heianvx as default
2. **`TELEGRAM_IMPLEMENTATION.md`** - Updated target channel info
3. **`README.md`** - Added `TELEGRAM_CHANNEL` variable to config table
4. **`env.example`** - Added `TELEGRAM_CHANNEL=@heianvx`

## How to Use

### 1. Set up credentials in `.env`

```bash
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash
TELEGRAM_PHONE=+1234567890
TELEGRAM_CHANNEL=@heianvx
```

Get API credentials from: https://my.telegram.org/apps

### 2. Authenticate

```bash
python authenticate_telegram.py
```

This will:
- Connect to Telegram (asks for verification code from your phone)
- Test access to @heianvx channel
- Show you sample messages if successful

### 3. Scrape messages

Go to `/manage` and enter `1` in the URL field, then click "Add URL"

Or use the API:
```bash
curl -X POST "http://localhost:8000/add_url?url=1"
```

## Why @heianvx is Better

| Aspect | Old (-1003117066386) | New (@heianvx) |
|--------|---------------------|----------------|
| **Type** | Private channel | Public channel |
| **Access** | Must join first | Anyone can read |
| **Format** | Numeric ID (can change) | Username (stable) |
| **Setup** | More complex | Simpler |
| **Reliability** | Entity not found errors | Should work reliably |

## Changing to a Different Channel

Want to scrape a different channel? Just set the environment variable:

```bash
# For public channels with username
TELEGRAM_CHANNEL=@yourchannel

# Or use the full URL
TELEGRAM_CHANNEL=https://t.me/yourchannel
```

Then restart the application and enter `1` in the admin panel.

## Testing

To verify everything works:

```bash
# 1. Check configuration
python test_telegram.py

# 2. Test authentication and channel access
python authenticate_telegram.py

# 3. If both pass, you're ready to scrape!
```

## Expected Output

When you enter `1` in the admin panel, you should see:

```
Telegram channel scraped! 
10 messages embedded, 5 skipped, 0 errors. 
Latest embedded IDs: [12345, 12344, 12343]
```

The last 3 message IDs are automatically saved to `data/telegram_state.json`.

## Troubleshooting

If you still get "Could not find the input entity" error:

1. **Check the channel exists**: Visit https://t.me/heianvx in your browser
2. **Verify credentials**: Run `python authenticate_telegram.py`
3. **Check environment**: Make sure `TELEGRAM_CHANNEL=@heianvx` is set
4. **Try different format**: Some channels work better with different formats:
   - `@heianvx`
   - `heianvx` (without @)
   - `https://t.me/heianvx`

See [TELEGRAM_TROUBLESHOOTING.md](TELEGRAM_TROUBLESHOOTING.md) for detailed help.

## What Gets Scraped

- **Up to 100 recent messages** from the channel
- **Only text messages** (media captions not included yet)
- **Messages > 50 characters** (shorter ones are skipped)
- **Deduplicated** (won't re-embed existing messages)

## Where Data is Stored

1. **ChromaDB** - Vector embeddings of messages
2. **`data/index.json`** - Metadata about all embedded messages
3. **`data/telegram_state.json`** - Last 3 embedded message IDs

All data persists across container restarts if you've mounted the `/data` volume.

---

**Ready to test?** Run `python authenticate_telegram.py` to get started! 🚀

