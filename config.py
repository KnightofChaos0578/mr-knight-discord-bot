import os
from typing import Optional

class Config:
    """Configuration settings for the Steam Manifest Bot."""
    
    # Discord Bot Configuration
    DISCORD_TOKEN: Optional[str] = os.getenv('DISCORD_TOKEN')
    
    # Steam API Configuration
    STEAM_API_BASE_URL: str = "https://store.steampowered.com/api/appdetails"
    STEAM_API_RATE_LIMIT: int = 180  # requests per time window
    STEAM_API_RATE_WINDOW: int = 300  # time window in seconds (5 minutes)
    
    # Bot Configuration
    COMMAND_COOLDOWN: float = 3.0  # seconds
    MAX_FILE_SIZE: int = 24 * 1024 * 1024  # 24MB in bytes
    
    # Logging Configuration
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE: str = os.getenv('LOG_FILE', 'discord_bot.log')
    
    @classmethod
    def validate(cls) -> bool:
        """Validate that all required configuration is present."""
        if not cls.DISCORD_TOKEN:
            print("ERROR: DISCORD_TOKEN environment variable is required!")
            return False
        
        return True
    
    @classmethod
    def get_discord_token(cls) -> str:
        """Get Discord token with fallback."""
        token = cls.DISCORD_TOKEN
        if not token:
            raise ValueError("DISCORD_TOKEN environment variable is required")
        return token
