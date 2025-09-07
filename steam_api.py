import aiohttp
import asyncio
import logging
from typing import Optional, Dict, Any
import time

logger = logging.getLogger(__name__)

class SteamAPI:
    """Steam API client for fetching app details."""
    
    def __init__(self):
        self.base_url = "https://store.steampowered.com/api/appdetails"
        self.session = None
        self.rate_limiter = RateLimiter(max_requests=200, time_window=60)  # 200 requests per minute
        
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30, connect=10)
            self.session = aiohttp.ClientSession(
                timeout=timeout,
                headers={
                    'User-Agent': 'Discord-Steam-Manifest-Bot/1.0'
                }
            )
        return self.session
    
    async def get_app_details(self, app_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch app details from Steam Store API.
        
        Args:
            app_id: Steam App ID as string
            
        Returns:
            Dictionary containing app details or None if not found
        """
        try:
            # Apply rate limiting
            await self.rate_limiter.acquire()
            
            session = await self._get_session()
            
            params = {
                'appids': app_id,
                'format': 'json'
            }
            
            logger.info(f"Fetching Steam app details for App ID: {app_id}")
            
            async with session.get(self.base_url, params=params) as response:
                if response.status != 200:
                    logger.error(f"Steam API returned status {response.status} for App ID: {app_id}")
                    return None
                
                data = await response.json()
                
                # Steam API returns data in format: {app_id: {success: bool, data: {...}}}
                app_data = data.get(app_id)
                if not app_data:
                    logger.warning(f"No data returned for App ID: {app_id}")
                    return None
                
                if not app_data.get('success', False):
                    logger.warning(f"Steam API returned success=False for App ID: {app_id}")
                    return None
                
                app_details = app_data.get('data')
                if not app_details:
                    logger.warning(f"No app details in response for App ID: {app_id}")
                    return None
                
                logger.info(f"Successfully fetched details for App ID: {app_id} - {app_details.get('name', 'Unknown')}")
                return app_details
                
        except asyncio.TimeoutError:
            logger.error(f"Timeout while fetching Steam app details for App ID: {app_id}")
            return None
        except aiohttp.ClientError as e:
            logger.error(f"HTTP client error while fetching App ID {app_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error while fetching App ID {app_id}: {e}")
            return None
    
    async def close(self):
        """Close the aiohttp session."""
        if self.session and not self.session.closed:
            await self.session.close()
    
    def __del__(self):
        """Cleanup when object is destroyed."""
        if self.session and not self.session.closed:
            try:
                asyncio.create_task(self.session.close())
            except RuntimeError:
                # Event loop is already closed
                pass

class RateLimiter:
    """Simple rate limiter for API requests."""
    
    def __init__(self, max_requests: int, time_window: int):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = []
    
    async def acquire(self):
        """Acquire permission to make a request."""
        now = time.time()
        
        # Remove old requests outside the time window
        self.requests = [req_time for req_time in self.requests if now - req_time < self.time_window]
        
        # Check if we can make a request
        if len(self.requests) >= self.max_requests:
            # Calculate how long to wait
            oldest_request = min(self.requests)
            wait_time = self.time_window - (now - oldest_request)
            if wait_time > 0:
                logger.info(f"Rate limit reached. Waiting {wait_time:.2f} seconds...")
                await asyncio.sleep(wait_time)
                return await self.acquire()  # Retry after waiting
        
        # Record this request
        self.requests.append(now)
