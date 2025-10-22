#!/usr/bin/env python3
"""
Test the crawler independently without full ingestion
Useful for debugging crawler issues
"""
import sys
import os
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Add project to path
sys.path.insert(0, os.path.dirname(__file__))

from rag.crawl_aut import crawl_site

def main():
    print("🕷️  Testing AUT Crawler")
    print("=" * 60)
    
    # Get URL from args or use default
    url = sys.argv[1] if len(sys.argv) > 1 else os.getenv("SITE_ROOT", "https://aut-edu.uz")
    max_pages = int(sys.argv[2]) if len(sys.argv) > 2 else 10  # Test with just 10 pages
    
    print(f"\n📍 Target URL: {url}")
    print(f"📊 Max pages: {max_pages}")
    print(f"⏱️  Starting crawl...\n")
    
    try:
        pages = crawl_site(start_url=url, max_pages=max_pages)
        
        print("\n" + "=" * 60)
        print(f"✅ Crawl complete!")
        print(f"📄 Pages crawled: {len(pages)}")
        
        if pages:
            print("\n📋 Sample pages:")
            for i, page in enumerate(pages[:5], 1):
                print(f"\n{i}. {page['title'][:60]}...")
                print(f"   URL: {page['url']}")
                print(f"   Language: {page.get('lang', 'unknown')}")
                print(f"   Text length: {len(page['text'])} chars")
                print(f"   Preview: {page['text'][:150]}...")
        
        # Show language distribution
        langs = {}
        for page in pages:
            lang = page.get('lang', 'unknown')
            langs[lang] = langs.get(lang, 0) + 1
        
        print(f"\n🌍 Language distribution:")
        for lang, count in langs.items():
            print(f"   {lang}: {count} pages")
        
        # Show URL patterns
        print(f"\n🔗 URL patterns:")
        paths = set()
        for page in pages:
            path = page.get('path', '/')
            parts = path.split('/')[:3]  # First 2-3 path segments
            paths.add('/'.join(parts))
        
        for path in sorted(paths)[:10]:
            print(f"   {path}")
        
        print("\n" + "=" * 60)
        print("✨ Test completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

