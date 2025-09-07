import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class ManifestGenerator:
    """Generate Steam app manifest files from Steam API data."""
    
    def generate_manifest(self, app_data: Dict[str, Any], app_id: str) -> str:
        """
        Generate a JSON manifest file from Steam app data.
        
        Args:
            app_data: App details from Steam API
            app_id: Steam App ID as string
            
        Returns:
            JSON string of the manifest
        """
        try:
            # Build manifest structure
            manifest = {
                "manifest_version": "1.0",
                "generated_at": datetime.utcnow().isoformat() + "Z",
                "app_id": app_id,
                "basic_info": self._extract_basic_info(app_data),
                "details": self._extract_details(app_data),
                "media": self._extract_media(app_data),
                "requirements": self._extract_requirements(app_data),
                "pricing": self._extract_pricing(app_data),
                "release_info": self._extract_release_info(app_data),
                "categories": self._extract_categories(app_data),
                "genres": self._extract_genres(app_data),
                "developers": self._extract_developers(app_data),
                "publishers": self._extract_publishers(app_data),
                "platforms": self._extract_platforms(app_data),
                "dlc": self._extract_dlc(app_data),
                "achievements": self._extract_achievements(app_data),
                "metacritic": self._extract_metacritic(app_data)
            }
            
            # Convert to formatted JSON
            json_output = json.dumps(manifest, indent=2, ensure_ascii=False)
            
            logger.info(f"Generated manifest for App ID: {app_id}")
            return json_output
            
        except Exception as e:
            logger.error(f"Error generating manifest for App ID {app_id}: {e}")
            raise
    
    def _extract_basic_info(self, app_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract basic app information."""
        return {
            "name": app_data.get("name"),
            "type": app_data.get("type"),
            "steam_appid": app_data.get("steam_appid"),
            "is_free": app_data.get("is_free", False),
            "controller_support": app_data.get("controller_support"),
            "required_age": app_data.get("required_age"),
            "content_descriptors": app_data.get("content_descriptors", {})
        }
    
    def _extract_details(self, app_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract detailed app information."""
        return {
            "short_description": app_data.get("short_description"),
            "detailed_description": app_data.get("detailed_description"),
            "about_the_game": app_data.get("about_the_game"),
            "supported_languages": app_data.get("supported_languages"),
            "header_image": app_data.get("header_image"),
            "website": app_data.get("website"),
            "legal_notice": app_data.get("legal_notice")
        }
    
    def _extract_media(self, app_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract media information (screenshots, movies)."""
        return {
            "screenshots": app_data.get("screenshots", []),
            "movies": app_data.get("movies", []),
            "background": app_data.get("background"),
            "background_raw": app_data.get("background_raw")
        }
    
    def _extract_requirements(self, app_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract system requirements."""
        pc_requirements = app_data.get("pc_requirements", {})
        mac_requirements = app_data.get("mac_requirements", {})
        linux_requirements = app_data.get("linux_requirements", {})
        
        return {
            "pc": {
                "minimum": pc_requirements.get("minimum"),
                "recommended": pc_requirements.get("recommended")
            },
            "mac": {
                "minimum": mac_requirements.get("minimum"),
                "recommended": mac_requirements.get("recommended")
            },
            "linux": {
                "minimum": linux_requirements.get("minimum"),
                "recommended": linux_requirements.get("recommended")
            }
        }
    
    def _extract_pricing(self, app_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract pricing information."""
        price_overview = app_data.get("price_overview")
        if not price_overview:
            return None
        
        return {
            "currency": price_overview.get("currency"),
            "initial": price_overview.get("initial"),
            "final": price_overview.get("final"),
            "discount_percent": price_overview.get("discount_percent"),
            "initial_formatted": price_overview.get("initial_formatted"),
            "final_formatted": price_overview.get("final_formatted")
        }
    
    def _extract_release_info(self, app_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract release information."""
        release_date = app_data.get("release_date", {})
        
        return {
            "coming_soon": release_date.get("coming_soon", False),
            "date": release_date.get("date")
        }
    
    def _extract_categories(self, app_data: Dict[str, Any]) -> list:
        """Extract app categories."""
        categories = app_data.get("categories", [])
        if not isinstance(categories, list):
            return []
        return [
            {
                "id": cat.get("id") if isinstance(cat, dict) else None,
                "description": cat.get("description") if isinstance(cat, dict) else str(cat)
            }
            for cat in categories
        ]
    
    def _extract_genres(self, app_data: Dict[str, Any]) -> list:
        """Extract app genres."""
        genres = app_data.get("genres", [])
        if not isinstance(genres, list):
            return []
        return [
            {
                "id": genre.get("id") if isinstance(genre, dict) else None,
                "description": genre.get("description") if isinstance(genre, dict) else str(genre)
            }
            for genre in genres
        ]
    
    def _extract_developers(self, app_data: Dict[str, Any]) -> list:
        """Extract developer information."""
        return app_data.get("developers", [])
    
    def _extract_publishers(self, app_data: Dict[str, Any]) -> list:
        """Extract publisher information."""
        return app_data.get("publishers", [])
    
    def _extract_platforms(self, app_data: Dict[str, Any]) -> Dict[str, bool]:
        """Extract platform support information."""
        platforms = app_data.get("platforms", {})
        return {
            "windows": platforms.get("windows", False),
            "mac": platforms.get("mac", False),
            "linux": platforms.get("linux", False)
        }
    
    def _extract_dlc(self, app_data: Dict[str, Any]) -> list:
        """Extract DLC information."""
        return app_data.get("dlc", [])
    
    def _extract_achievements(self, app_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract achievements information."""
        achievements = app_data.get("achievements")
        if not achievements:
            return None
        
        return {
            "total": achievements.get("total"),
            "highlighted": achievements.get("highlighted", [])
        }
    
    def _extract_metacritic(self, app_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract Metacritic score information."""
        metacritic = app_data.get("metacritic")
        if not metacritic:
            return None
        
        return {
            "score": metacritic.get("score"),
            "url": metacritic.get("url")
        }
