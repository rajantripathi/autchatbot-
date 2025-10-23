# Telegram Channel Scraping Setup

This document explains how to set up Telegram channel scraping functionality for the AUT Chatbot.

## Overview

The chatbot can now scrape messages from Telegram channels and embed them into the knowledge base. By default, it scrapes the public channel https://t.me/heianvx. The system will track the IDs of the last 3 successfully embedded messages.

You can change the channel by setting the `TELEGRAM_CHANNEL` environment variable.

## Prerequisites

1. A Telegram account with access to the target channel
2. Telegram API credentials (API ID and API Hash)

## Getting Telegram API Credentials

1. Visit https://my.telegram.org/apps
2. Log in with your phone number
3. Create a new application (if you haven't already)
4. Note down your:
   - `api_id` (numeric)
   - `api_hash` (alphanumeric string)

## Configuration

Add the following environment variables to your `.env` file:

```bash
# Telegram Configuration
TELEGRAM_API_ID=your_api_id_here
TELEGRAM_API_HASH=your_api_hash_here
TELEGRAM_PHONE=+your_phone_number_here
TELEGRAM_CHANNEL=@heianvx
TELEGRAM_SESSION=telegram_session
TELEGRAM_STATE_FILE=./data/telegram_state.json
```

### Environment Variables Explained

- `TELEGRAM_API_ID`: Your API ID from my.telegram.org
- `TELEGRAM_API_HASH`: Your API Hash from my.telegram.org
- `TELEGRAM_PHONE`: Your phone number in international format (e.g., +1234567890)
- `TELEGRAM_CHANNEL`: Channel username (default: @heianvx) - use @username format
- `TELEGRAM_SESSION`: Name of the session file (default: telegram_session)
- `TELEGRAM_STATE_FILE`: Path to store the last embedded message IDs (default: ./data/telegram_state.json)

## Usage

### Method 1: Via Admin Panel UI

1. Navigate to `/manage` in your browser
2. In the "Add URLs" section, enter `1` in the URL input field
3. Click "Add URL"
4. The system will immediately start scraping the Telegram channel
5. You'll see a success message showing:
   - Number of messages embedded
   - Number of messages skipped (duplicates)
   - Any errors
   - The IDs of the last 3 embedded messages

### Method 2: Via API

```bash
curl -X POST "http://localhost:8000/add_url?url=1"
```

Response:
```json
{
  "status": "success",
  "url": "1",
  "message": "Telegram channel scraped! 10 messages embedded, 5 skipped, 0 errors. Latest embedded IDs: [12345, 12344, 12343]",
  "telegram_results": {
    "success": 10,
    "skipped": 5,
    "error": 0,
    "messages": [...],
    "latest_embedded_ids": [12345, 12344, 12343]
  }
}
```

## How It Works

1. **Trigger**: When you enter `1` as the URL in the admin panel, it triggers the Telegram scraping functionality
2. **Fetch**: The system fetches up to 100 recent messages from the channel using the Telethon library
3. **Process**: Each message is:
   - Checked for duplicates (by source and content hash)
   - Skipped if too short (< 50 characters)
   - Chunked into smaller pieces for embedding
   - Embedded using the configured embedding model
   - Stored in the ChromaDB vector store
4. **Track**: The IDs of the 3 most recently embedded messages are saved to `telegram_state.json`
5. **Index**: All embedded messages are tracked in `data/index.json` for future reference

## Message Metadata

Each Telegram message is stored with the following metadata:

- `source`: Unique identifier (e.g., `telegram://channel/-1003117066386/message/12345`)
- `type`: `telegram`
- `message_id`: The Telegram message ID
- `date`: When the message was posted
- `views`: Number of views (if available)
- `forwards`: Number of forwards (if available)
- `title`: Display name (e.g., "Telegram Message 12345")

## First-Time Setup

The first time you run the Telegram scraper, Telethon will:

1. Create a session file (e.g., `telegram_session.session`)
2. Prompt you to enter a verification code sent to your phone (via console)
3. Save the session for future use (no need to authenticate again)

**Note**: Make sure the session file is persistent if running in Docker. Mount the directory or copy the session file to your container.

## Troubleshooting

### Quick Authentication Test

Run the authentication helper script to verify your setup:

```bash
python authenticate_telegram.py
```

This will:
- Check your credentials
- Authenticate with Telegram
- Test access to the channel
- Show sample messages if successful

### Common Errors

**"Could not find the input entity for PeerChannel"**
- **Cause**: The channel username is incorrect or you don't have access
- **Fix**: 
  - Verify the channel exists: https://t.me/heianvx
  - Make sure you can view it in Telegram
  - Check the `TELEGRAM_CHANNEL` value in your .env

**ChromaDB telemetry errors**
- **Cause**: Version mismatch in ChromaDB's telemetry
- **Fix**: None needed - these are harmless and can be ignored

**Authentication Error**
- Check that `TELEGRAM_API_ID` and `TELEGRAM_API_HASH` are correct
- Ensure `TELEGRAM_PHONE` is in international format
- Delete the session file and try again (you'll need to re-authenticate)

**Channel Access Error**
- Make sure the channel username is correct (@heianvx)
- For private channels, you must join them first
- Verify you can view the channel in your Telegram app

**No Messages Found**
- Verify the channel ID
- Check if the channel has any text messages
- Ensure your account has permission to view message history

### Detailed Troubleshooting

For comprehensive troubleshooting steps, see [TELEGRAM_TROUBLESHOOTING.md](TELEGRAM_TROUBLESHOOTING.md)

## Security Notes

- **Never commit** your `.env` file with real credentials
- Keep your `api_hash` and session files secure
- The session file contains authentication tokens - treat it like a password
- Consider using environment variables or secrets management in production

## Technical Details

### Files Created

- `rag/telegram_scraper.py`: Telegram scraping module
- `data/telegram_state.json`: Stores the last 3 embedded message IDs
- `telegram_session.session`: Telethon authentication session

### Dependencies

- `telethon==1.36.0` (already in requirements.txt)

### API Endpoints Modified

- `POST /add_url`: Now detects URL="1" and triggers Telegram scraping

### Database Integration

Messages are stored in:
- **ChromaDB**: Vector embeddings for semantic search
- **Index**: `data/index.json` tracks all ingested documents
- **State**: `data/telegram_state.json` tracks last embedded message IDs

