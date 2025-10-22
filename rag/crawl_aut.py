"""
Web Crawler for aut-edu.uz
Respects robots.txt, handles rate limiting, sitemap parsing
"""
import os
import time
import hashlib
import requests
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser
from typing import Set, List, Dict, Any
from bs4 import BeautifulSoup
from readability import Document
import xml.etree.ElementTree as ET


class AUTCrawler:
    def __init__(
        self,
        start_url: str = None,
        max_pages: int = None,
        delay: float = None,
        allowed_domains: Set[str] = None
    ):
        self.start_url = start_url or os.getenv("SITE_ROOT", "https://aut-edu.uz/")
        self.max_pages = max_pages or int(os.getenv("CRAWL_MAX_PAGES", "1000"))
        self.delay = delay or float(os.getenv("CRAWL_DELAY_SEC", "0.3"))
        
        # Parse start URL
        parsed = urlparse(self.start_url)
        self.allowed_domains = allowed_domains or {parsed.netloc}
        
        # State
        self.visited_urls: Set[str] = set()
        self.visited_hashes: Set[str] = set()
        self.to_visit: List[str] = []
        self.pages: List[Dict[str, Any]] = []
        
        # Robots.txt
        self.robot_parser = RobotFileParser()
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        try:
            self.robot_parser.set_url(robots_url)
            self.robot_parser.read()
        except Exception as e:
            print(f"Warning: Could not read robots.txt: {e}")
        
        # Blocklist patterns
        self.blocked_patterns = [
            "/wp-admin", "/login", "/cart", "/checkout",
            "?add-to-cart", "/account", "/auth",
            ".jpg", ".jpeg", ".png", ".gif", ".pdf",
            ".zip", ".tar", ".gz", ".mp4", ".mp3"
        ]
    
    def crawl(self) -> List[Dict[str, Any]]:
        """
        Main crawl method
        Returns list of pages with content and metadata
        """
        print(f"Starting crawl of {self.start_url}")
        
        # 1. Try to load sitemap first
        sitemap_urls = self._load_sitemap()
        if sitemap_urls:
            print(f"Found {len(sitemap_urls)} URLs in sitemap")
            self.to_visit.extend(sitemap_urls)
        else:
            print("No sitemap found, will crawl from start URL")
            self.to_visit.append(self.start_url)
        
        # 2. Crawl pages
        while self.to_visit and len(self.visited_urls) < self.max_pages:
            url = self.to_visit.pop(0)
            
            # Skip if already visited
            if url in self.visited_urls:
                continue
            
            # Check if allowed
            if not self._is_allowed(url):
                continue
            
            # Fetch and process page
            page_data = self._fetch_page(url)
            if page_data:
                self.pages.append(page_data)
                
                # Extract links for further crawling
                if len(self.visited_urls) < self.max_pages:
                    new_links = self._extract_links(page_data["html"], url)
                    self.to_visit.extend(new_links)
            
            # Mark as visited
            self.visited_urls.add(url)
            
            # Rate limiting
            time.sleep(self.delay)
            
            if len(self.visited_urls) % 10 == 0:
                print(f"Crawled {len(self.visited_urls)} pages, {len(self.pages)} valid")
        
        print(f"Crawl complete: {len(self.pages)} pages")
        return self.pages
    
    def _load_sitemap(self) -> List[str]:
        """Try to load URLs from sitemap.xml"""
        parsed = urlparse(self.start_url)
        sitemap_url = f"{parsed.scheme}://{parsed.netloc}/sitemap.xml"
        
        try:
            response = requests.get(sitemap_url, timeout=10)
            if response.status_code == 200:
                return self._parse_sitemap(response.content)
        except Exception as e:
            print(f"Could not load sitemap: {e}")
        
        return []
    
    def _parse_sitemap(self, xml_content: bytes) -> List[str]:
        """Parse sitemap XML and extract URLs"""
        urls = []
        try:
            root = ET.fromstring(xml_content)
            
            # Handle namespaces
            namespaces = {
                'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'
            }
            
            # Find all <loc> elements
            for loc in root.findall('.//ns:loc', namespaces):
                url = loc.text
                if url and self._is_allowed(url):
                    urls.append(self._normalize_url(url))
            
            # If no namespaced elements, try without namespace
            if not urls:
                for loc in root.findall('.//loc'):
                    url = loc.text
                    if url and self._is_allowed(url):
                        urls.append(self._normalize_url(url))
        
        except Exception as e:
            print(f"Error parsing sitemap: {e}")
        
        return urls
    
    def _fetch_page(self, url: str) -> Dict[str, Any]:
        """Fetch and process a single page"""
        try:
            headers = {
                'User-Agent': 'AUTChatBot/1.0 (Educational crawler)'
            }
            response = requests.get(url, headers=headers, timeout=15)
            
            # Handle rate limiting
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 5))
                print(f"Rate limited, waiting {retry_after}s")
                time.sleep(retry_after)
                response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code != 200:
                return None
            
            # Check content type
            content_type = response.headers.get('Content-Type', '')
            if 'text/html' not in content_type:
                return None
            
            # Clean HTML with readability
            html = response.text
            doc = Document(html)
            title = doc.title()
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(doc.summary(), 'html.parser')
            
            # Remove script, style, nav, footer
            for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
                tag.decompose()
            
            # Extract text
            text = soup.get_text(separator=' ', strip=True)
            
            # Clean whitespace
            text = ' '.join(text.split())
            
            # Skip if too short
            if len(text) < 100:
                return None
            
            # Check for duplicates by content hash
            content_hash = hashlib.sha256(text.encode()).hexdigest()
            if content_hash in self.visited_hashes:
                return None
            self.visited_hashes.add(content_hash)
            
            # Guess language
            lang = self._guess_language(text)
            
            return {
                "url": url,
                "title": title,
                "text": text,
                "html": html,
                "lang": lang,
                "path": urlparse(url).path,
                "content_hash": content_hash
            }
        
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def _extract_links(self, html: str, base_url: str) -> List[str]:
        """Extract and normalize links from HTML"""
        links = []
        try:
            soup = BeautifulSoup(html, 'html.parser')
            for a in soup.find_all('a', href=True):
                href = a['href']
                
                # Resolve relative URLs
                absolute_url = urljoin(base_url, href)
                
                # Normalize
                normalized = self._normalize_url(absolute_url)
                
                # Check if allowed
                if self._is_allowed(normalized) and normalized not in self.visited_urls:
                    links.append(normalized)
        
        except Exception as e:
            print(f"Error extracting links: {e}")
        
        return links
    
    def _normalize_url(self, url: str) -> str:
        """Normalize URL (remove fragments, sort query params)"""
        parsed = urlparse(url)
        
        # Remove fragment
        normalized = urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            parsed.query,
            ''  # Remove fragment
        ))
        
        # Remove trailing slash (except for root)
        if normalized.endswith('/') and parsed.path != '/':
            normalized = normalized[:-1]
        
        return normalized
    
    def _is_allowed(self, url: str) -> bool:
        """Check if URL is allowed to crawl"""
        parsed = urlparse(url)
        
        # Check domain
        if parsed.netloc not in self.allowed_domains:
            return False
        
        # Check blocked patterns
        for pattern in self.blocked_patterns:
            if pattern in url.lower():
                return False
        
        # Check robots.txt
        try:
            if not self.robot_parser.can_fetch("*", url):
                return False
        except Exception:
            pass
        
        return True
    
    def _guess_language(self, text: str) -> str:
        """Guess language from text (simple heuristic)"""
        # Count Cyrillic characters
        cyrillic_count = sum(1 for c in text if '\u0400' <= c <= '\u04FF')
        
        # Count Latin characters
        latin_count = sum(1 for c in text if c.isalpha() and c < '\u0400')
        
        total = cyrillic_count + latin_count
        if total == 0:
            return "unknown"
        
        cyrillic_ratio = cyrillic_count / total
        
        if cyrillic_ratio > 0.3:
            return "ru"  # Russian/Uzbek Cyrillic
        else:
            return "en"  # English or Uzbek Latin


def crawl_site(
    start_url: str = None,
    max_pages: int = None
) -> List[Dict[str, Any]]:
    """Convenience function to crawl a site"""
    crawler = AUTCrawler(start_url=start_url, max_pages=max_pages)
    return crawler.crawl()

