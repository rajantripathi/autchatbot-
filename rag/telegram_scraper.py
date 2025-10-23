"""
Telegram Channel Scraper
Fetches messages from Telegram channels using Telethon
"""
import os
import json
import asyncio
import logging
from typing import List, Dict, Any
from datetime import datetime
from telethon import TelegramClient
from telethon.tl.functions.messages import GetHistoryRequest
from dotenv import load_dotenv

load_dotenv()

# Set up logger
logger = logging.getLogger(__name__)


class TelegramScraper:
    def __init__(self):
        # Load Telegram credentials from environment
        self.api_id = os.getenv("TELEGRAM_API_ID")
        self.api_hash = os.getenv("TELEGRAM_API_HASH")
        self.phone = os.getenv("TELEGRAM_PHONE")
        self.session_name = os.getenv("TELEGRAM_SESSION", "telegram_session")
        
        # Channel username (public channels are easier to access)
        # Using public channel: https://t.me/heianvx
        self.channel_username = os.getenv("TELEGRAM_CHANNEL", "@heianvx")
        
        # File to store last processed message IDs
        self.state_file = os.getenv("TELEGRAM_STATE_FILE", "./data/telegram_state.json")
        
        if not self.api_id or not self.api_hash:
            raise ValueError("TELEGRAM_API_ID and TELEGRAM_API_HASH must be set in environment")
    
    def _load_state(self) -> Dict[str, Any]:
        """Load the state file containing last processed message IDs"""
        if os.path.exists(self.state_file):
            with open(self.state_file, 'r') as f:
                return json.load(f)
        return {"last_embedded_ids": []}
    
    def _save_state(self, state: Dict[str, Any]):
        """Save the state file"""
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)
    
    async def fetch_messages(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Fetch messages from the Telegram channel
        
        Args:
            limit: Maximum number of messages to fetch
            
        Returns:
            List of message dictionaries
        """
        messages = []
        
        # Create client
        client = TelegramClient(self.session_name, self.api_id, self.api_hash)
        
        try:
            # Connect to Telegram
            await client.connect()
            
            # Check if user is authorized (has valid session)
            if not await client.is_user_authorized():
                await client.disconnect()
                logger.error("=" * 60)
                logger.error("NOT AUTHENTICATED WITH TELEGRAM")
                logger.error("=" * 60)
                logger.error("You need to authenticate first before scraping.")
                logger.error("")
                logger.error("Steps to authenticate:")
                logger.error("1. On the host machine (not in Docker), run:")
                logger.error("   python authenticate_telegram.py")
                logger.error("")
                logger.error("2. Follow the prompts to:")
                logger.error("   - Enter your phone number")
                logger.error("   - Enter the verification code sent to your Telegram")
                logger.error("")
                logger.error("3. Once authenticated, the session file will be created")
                logger.error("4. Then you can use the scraping feature by entering '1'")
                logger.error("=" * 60)
                raise RuntimeError(
                    "Not authenticated with Telegram. "
                    "Run 'python authenticate_telegram.py' to complete authentication first."
                )
            
            # Get the channel entity using username (works for public channels)
            try:
                logger.info(f"Attempting to connect to channel: {self.channel_username}")
                channel = await client.get_entity(self.channel_username)
                logger.info(f"Successfully connected to channel: {channel.title}")
            except Exception as e:
                # If username doesn't work, you might need to:
                # 1. Check if the channel exists
                # 2. Join the channel first (if private)
                # 3. Use the correct username format (@channelname)
                logger.error(f"Could not get channel {self.channel_username}: {e}", exc_info=True)
                logger.error("Tip: Make sure the channel username is correct!")
                logger.error("You can change it by setting TELEGRAM_CHANNEL in .env (e.g., '@heianvx')")
                raise
            
            # Fetch messages
            history = await client(GetHistoryRequest(
                peer=channel,
                limit=limit,
                offset_date=None,
                offset_id=0,
                max_id=0,
                min_id=0,
                add_offset=0,
                hash=0
            ))
            
            logger.info(f"Fetched {len(history.messages)} messages from API")
            
            for message in history.messages:
                if message.message:  # Only text messages
                    msg_dict = {
                        "id": message.id,
                        "text": message.message,
                        "date": message.date.isoformat() if message.date else None,
                        "views": message.views if hasattr(message, 'views') else 0,
                        "forwards": message.forwards if hasattr(message, 'forwards') else 0,
                    }
                    messages.append(msg_dict)
            
            logger.info(f"Returning {len(messages)} text messages (filtered from {len(history.messages)} total)")
            return messages
        
        except Exception as e:
            logger.error(f"Error fetching messages: {e}", exc_info=True)
            raise
        
        finally:
            await client.disconnect()
            logger.info("Disconnected from Telegram")
    
    def fetch_messages_sync(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Synchronous wrapper for fetch_messages"""
        try:
            # Try to get the current event loop
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is already running (e.g., in FastAPI), run in a thread
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(self._run_in_new_loop, limit)
                    return future.result()
            else:
                return loop.run_until_complete(self.fetch_messages(limit))
        except RuntimeError as e:
            # Check if it's an authentication error or event loop error
            error_msg = str(e)
            if "Not authenticated" in error_msg or "authenticate" in error_msg:
                # Re-raise authentication errors as-is
                raise
            # Otherwise it's likely "no event loop" - create one
            return asyncio.run(self.fetch_messages(limit))
    
    def _run_in_new_loop(self, limit: int) -> List[Dict[str, Any]]:
        """Run fetch_messages in a new event loop (for use in threads)"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.fetch_messages(limit))
        finally:
            loop.close()
    
    def process_and_save_latest(self, messages: List[Dict[str, Any]], n_latest: int = 3) -> List[int]:
        """
        Save the IDs of the n latest messages to state file
        
        Args:
            messages: List of message dictionaries
            n_latest: Number of latest message IDs to save
            
        Returns:
            List of the latest message IDs
        """
        if not messages:
            return []
        
        # Sort by ID descending (newest first)
        sorted_messages = sorted(messages, key=lambda x: x["id"], reverse=True)
        
        # Get the n latest IDs
        latest_ids = [msg["id"] for msg in sorted_messages[:n_latest]]
        
        # Save to state
        state = self._load_state()
        state["last_embedded_ids"] = latest_ids
        state["last_update"] = datetime.now().isoformat()
        self._save_state(state)
        
        return latest_ids


def get_scraper() -> TelegramScraper:
    """Factory function to get scraper instance"""
    return TelegramScraper()

