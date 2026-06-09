import logging
import aiohttp

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"

class TelegramSender:
    
    def __init__(self, token: str, channel_id: str):
        self.token = token
        self.channel_id = channel_id
        self.session = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def send_message(self, text: str) -> bool:
        """إرسال رسالة إلى القناة"""
        session = await self._get_session()
        url = f"{TELEGRAM_API}/bot{self.token}/sendMessage"
        
        payload = {
            "chat_id": self.channel_id,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }
        
        try:
            async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                result = await resp.json()
                if result.get("ok"):
                    logger.info(f"✅ تم إرسال التنبيه إلى {self.channel_id}")
                    return True
                else:
                    logger.error(f"❌ فشل الإرسال: {result}")
                    return False
        except Exception as e:
            logger.error(f"❌ خطأ في إرسال الرسالة: {e}")
            return False
    
    async def send_photo(self, photo_url: str, caption: str = "") -> bool:
        """إرسال صورة مع تعليق"""
        session = await self._get_session()
        url = f"{TELEGRAM_API}/bot{self.token}/sendPhoto"
        
        payload = {
            "chat_id": self.channel_id,
            "photo": photo_url,
            "caption": caption,
            "parse_mode": "Markdown"
        }
        
        try:
            async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                result = await resp.json()
                return result.get("ok", False)
        except Exception as e:
            logger.error(f"خطأ في إرسال الصورة: {e}")
            return False
