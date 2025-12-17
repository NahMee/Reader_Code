import requests
import re
from ._base_scraper import BaseScraper

class MangaDexScraper(BaseScraper):

    def can_handle(self, url: str) -> bool:
        return "mangadex.org/title" in url

    def extract_id(self, url: str) -> str:
        """
        Extracts the manga UUID from a MangaDex title URL.
        Example: https://mangadex.org/title/<id>/<slug>
        """
        match = re.search(r"/title/([0-9a-fA-F-]+)", url)
        return match.group(1) if match else None

    def scrape(self, url: str) -> dict:
        manga_id = self.extract_id(url)
        if not manga_id:
            return {
                "title": "Unknown",
                "chapter_count": 0,
                "genres": [],
                "thumbnail_url": None,
                "source": url
            }

        # ------------------------------
        # 1. Get Manga Metadata
        # ------------------------------
        meta = requests.get(f"https://api.mangadex.org/manga/{manga_id}").json()
        data = meta.get("data", {})
        attrs = data.get("attributes", {})

        # Title
        title = (
            attrs.get("title", {}).get("en") or
            list(attrs.get("title", {}).values())[0]
            if attrs.get("title") else "Unknown"
        )

        # Genres
        genres = []
        for rel in data.get("relationships", []):
            if rel.get("type") == "tag":
                tag_attr = rel.get("attributes", {})
                name = tag_attr.get("name", {}).get("en")
                if name:
                    genres.append(name)

        # ------------------------------
        # 2. Get Chapter Count
        # ------------------------------
        agg = requests.get(f"https://api.mangadex.org/manga/{manga_id}/aggregate").json()
        chapter_count = 0

        # MangaDex organizes chapters by volume → chapter dicts
        volumes = agg.get("volumes", {})
        for vol in volumes.values():
            for chap_num, chap_data in vol.get("chapters", {}).items():
                try:
                    chapter_count = max(chapter_count, int(float(chap_num)))
                except:
                    pass

        # ------------------------------
        # 3. Get Cover Art
        # ------------------------------
        cover_id = None
        for rel in data.get("relationships", []):
            if rel.get("type") == "cover_art":
                cover_id = rel.get("id")

        thumbnail_url = None
        if cover_id:
            cover_data = requests.get(f"https://api.mangadex.org/cover/{cover_id}").json()
            file_name = cover_data.get("data", {}).get("attributes", {}).get("fileName")
            if file_name:
                thumbnail_url = f"https://uploads.mangadex.org/covers/{manga_id}/{file_name}"

        return {
            "title": title,
            "chapter_count": chapter_count,
            "genres": genres,
            "thumbnail_url": thumbnail_url,
            "source": url
        }
