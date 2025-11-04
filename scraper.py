import requests
from bs4 import BeautifulSoup
import re
import cache_manager
import random
import asyncio
from playwright.async_api import async_playwright
import time

# User agents to rotate
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0'
]


def get_headers():
    """Get random headers for requests"""
    return {
        'User-Agent': random.choice(USER_AGENTS),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }


def search_card(card_name, game_type):
    """
    Main search function - coordinates image and price scraping
    """
    # Check cache first
    cache_key = f"{game_type}_{card_name.lower()}"
    cached = cache_manager.get_cached_data(cache_key)

    if cached:
        print(f"[CACHE HIT] Returning cached data for {card_name}")
        return cached

    print(f"[SEARCHING] Looking for {card_name} in {game_type}...")

    # TASK 1: Get card image from Google Images (always do this first)
    image_url = get_card_image_from_google(card_name, game_type)

    # TASK 2: Get prices from PriceCharting using Playwright
    prices_data = asyncio.run(scrape_pricecharting_playwright(card_name, game_type))

    if prices_data:
        # We got real prices, combine with image
        card_data = {
            'name': prices_data.get('name', card_name.title()),
            'price': prices_data.get('price', 0.0),
            'market_price': prices_data.get('market_price', 0.0),
            'last_sold': prices_data.get('last_sold', 0.0),
            'image_url': image_url,  # Always use Google image
            'game': game_type
        }
    else:
        # Couldn't scrape prices, use mock data
        print(f"[MOCK DATA] Generating prices for {card_name}")
        card_data = create_mock_card_data(card_name, game_type, image_url)

    # Cache the result
    cache_manager.save_to_cache(cache_key, card_data)

    return card_data


def get_card_image_from_google(card_name, game_type):
    """
    Scrape Google Images for card photo
    Searches: "{card_name} {game} card photo"
    """
    try:
        # Build Google Images search query
        game_names = {
            "magic": "Magic The Gathering",
            "yugioh": "Yu-Gi-Oh",
            "pokemon": "Pokemon"
        }
        game_name = game_names.get(game_type, "")

        # Search query: "card name game card photo"
        search_query = f"{card_name} {game_name} card photo".replace(' ', '+')
        google_url = f"https://www.google.com/search?q={search_query}&tbm=isch"

        print(f"[IMAGE] Searching Google Images: {search_query}")

        headers = get_headers()
        response = requests.get(google_url, headers=headers, timeout=10)

        if response.status_code == 200:
            html = response.text

            # Method 1: Find image URLs in JavaScript data
            pattern = r'\["(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)",\d+,\d+\]'
            matches = re.findall(pattern, html)

            if matches:
                for url in matches:
                    # Skip Google's own images
                    if 'gstatic.com' not in url and 'google.com' not in url and 'googleusercontent' not in url:
                        print(f"[IMAGE] ✓ Found: {url[:80]}...")
                        return url

            # Method 2: Alternative pattern
            pattern2 = r'"(https?://[^"]+\.(?:jpg|jpeg|png|webp))"'
            matches2 = re.findall(pattern2, html)

            for url in matches2:
                if 'gstatic.com' not in url and 'google.com' not in url and 'googleusercontent' not in url:
                    if len(url) < 500:  # Reasonable URL length
                        print(f"[IMAGE] ✓ Found (alt): {url[:80]}...")
                        return url

        print(f"[IMAGE] ✗ Could not find image from Google")

    except Exception as e:
        print(f"[IMAGE] ✗ Error: {e}")

    # Return None if failed - we'll use placeholder
    return None


async def scrape_pricecharting_playwright(card_name, game_type):
    """
    Use Playwright to scrape PriceCharting in headless mode
    """
    try:
        print(f"[PRICES] Starting headless browser for {card_name}...")

        # Map game types
        game_categories = {
            "magic": "mtg",
            "yugioh": "yugioh",
            "pokemon": "pokemon-card"
        }

        category = game_categories.get(game_type, "mtg")
        search_query = card_name.replace(" ", "+")
        search_url = f"https://www.pricecharting.com/search-products?q={search_query}&type={category}"

        async with async_playwright() as p:
            # Launch browser in headless mode
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            # Go to search page
            print(f"[PRICES] Navigating to: {search_url}")
            await page.goto(search_url, wait_until='networkidle', timeout=30000)

            # Wait a bit for content to load
            await page.wait_for_timeout(2000)

            # Try to find the first product link
            product_link = None

            # Try multiple selectors
            selectors = [
                'a.title',
                'a[href*="/game/"]',
                'table tr:nth-child(2) a',  # Second row of table
                'td a'
            ]

            for selector in selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        product_link = await element.get_attribute('href')
                        if product_link:
                            print(f"[PRICES] ✓ Found product link via: {selector}")
                            break
                except:
                    continue

            if not product_link:
                print(f"[PRICES] ✗ No product found")
                await browser.close()
                return None

            # Make sure URL is absolute
            if not product_link.startswith('http'):
                product_link = 'https://www.pricecharting.com' + product_link

            print(f"[PRICES] Opening product page...")
            await page.goto(product_link, wait_until='networkidle', timeout=30000)

            # Wait for page to load
            await page.wait_for_timeout(2000)

            # Get page content
            content = await page.content()
            soup = BeautifulSoup(content, 'html.parser')

            # Extract card name
            title = soup.select_one('h1')
            name = title.get_text(strip=True) if title else card_name

            # Extract prices
            prices = extract_prices_from_page(soup)

            # Extract last sold
            last_sold = extract_last_sold_from_page(soup)

            # Extract graded prices
            graded_prices = extract_graded_prices(soup)

            # If no graded prices found, generate mock based on current price
            if all(v == 0 for v in graded_prices.values()) and prices.get('current'):
                base = prices['current']
                graded_prices = {
                    'ungraded': base,
                    'grade_7': round(base * random.uniform(1.3, 1.6), 2),
                    'grade_8': round(base * random.uniform(1.6, 2.2), 2),
                    'grade_9': round(base * random.uniform(2.2, 3.5), 2),
                    'psa_10': round(base * random.uniform(3.5, 6.0), 2)
                }
                print(f"[GRADED] Generated mock graded prices based on ${base}")

            await browser.close()

            if prices.get('current') or prices.get('market'):
                print(
                    f"[PRICES] ✓ Found prices - Current: ${prices.get('current', 0)}, Market: ${prices.get('market', 0)}")
                return {
                    'name': name,
                    'price': prices.get('current', 0.0),
                    'market_price': prices.get('market', prices.get('current', 0.0)),
                    'last_sold': last_sold or prices.get('current', 0.0),
                    'graded_prices': graded_prices
                }

            print(f"[PRICES] ✗ No prices found on page")
            return None

    except Exception as e:
        print(f"[PRICES] ✗ Error: {e}")
        return None


def extract_prices_from_page(soup):
    """Extract prices from PriceCharting page HTML"""
    prices = {}

    try:
        # Look for price table
        price_tables = soup.select('table')

        for table in price_tables:
            rows = table.select('tr')
            for row in rows:
                cells = row.select('th, td')
                if len(cells) >= 2:
                    label = cells[0].get_text(strip=True).lower()
                    value = cells[-1].get_text(strip=True)

                    # Extract dollar amount
                    price_match = re.search(r'\$\s*(\d+\.?\d*)', value)
                    if price_match:
                        price_val = float(price_match.group(1))

                        # Categorize price
                        if 'market' in label or 'average' in label:
                            prices['market'] = price_val
                        elif any(word in label for word in ['ungraded', 'loose', 'used', 'price']):
                            if not prices.get('current'):
                                prices['current'] = price_val

        # Look for any price elements
        if not prices:
            price_elements = soup.select('[class*="price"]')
            for elem in price_elements:
                text = elem.get_text(strip=True)
                price_match = re.search(r'\$\s*(\d+\.?\d*)', text)
                if price_match:
                    price_val = float(price_match.group(1))
                    if not prices.get('current'):
                        prices['current'] = price_val
                        break

        # Fill in missing prices
        if prices.get('current') and not prices.get('market'):
            prices['market'] = round(prices['current'] * random.uniform(0.95, 1.15), 2)
        elif prices.get('market') and not prices.get('current'):
            prices['current'] = round(prices['market'] * random.uniform(0.95, 1.15), 2)

    except Exception as e:
        print(f"[PRICES] Price extraction error: {e}")

    return prices


def extract_last_sold_from_page(soup):
    """Extract last sold price from sales history"""
    try:
        # Look for sales table
        sales_tables = soup.select('table')

        for table in sales_tables:
            # Check if this looks like a sales table
            table_text = table.get_text().lower()
            if 'sale' in table_text or 'sold' in table_text:
                rows = table.select('tr')
                for row in rows[1:]:  # Skip header
                    cells = row.select('td')
                    for cell in cells:
                        price_match = re.search(r'\$\s*(\d+\.?\d*)', cell.get_text())
                        if price_match:
                            return float(price_match.group(1))
    except:
        pass

    return None


def extract_graded_prices(soup):
    """Extract graded card prices from the price boxes at bottom of PriceCharting page"""
    graded = {
        'ungraded': 0,
        'grade_7': 0,
        'grade_8': 0,
        'grade_9': 0,
        'psa_10': 0
    }

    try:
        # Method 1: Look for the specific price box structure
        # These are usually in divs or sections with headers like "Ungraded", "Grade 7", etc.

        # Find all headings that might contain grade labels
        all_text_elements = soup.find_all(['h2', 'h3', 'h4', 'strong', 'b', 'div', 'span'])

        for element in all_text_elements:
            text = element.get_text(strip=True).lower()

            # Look for the grade label
            grade_type = None
            if text == 'ungraded':
                grade_type = 'ungraded'
            elif 'grade 7' in text or text == 'grade 7':
                grade_type = 'grade_7'
            elif 'grade 8' in text or text == 'grade 8':
                grade_type = 'grade_8'
            elif 'grade 9' in text or text == 'grade 9':
                grade_type = 'grade_9'
            elif 'psa 10' in text or text == 'psa 10':
                grade_type = 'psa_10'

            if grade_type:
                # Found a grade label, now look for the price nearby
                # Check siblings, parent, and nearby elements
                parent = element.find_parent()
                if parent:
                    # Search in parent for price
                    price_text = parent.get_text()
                    price_match = re.search(r'\$\s*(\d+\.?\d*)', price_text)
                    if price_match:
                        price_val = float(price_match.group(1))
                        if price_val > 0:
                            graded[grade_type] = price_val
                            print(f"[GRADED] Found {grade_type}: ${price_val}")

        # Method 2: Look for price patterns in the entire page with context
        # Pattern: "Grade X $Y.ZZ" or "Ungraded $Y.ZZ"
        page_text = soup.get_text()

        patterns = [
            (r'Ungraded\s+\$(\d+\.?\d*)', 'ungraded'),
            (r'Grade\s*7[:\s]+\$(\d+\.?\d*)', 'grade_7'),
            (r'Grade\s*8[:\s]+\$(\d+\.?\d*)', 'grade_8'),
            (r'Grade\s*9[:\s]+\$(\d+\.?\d*)', 'grade_9'),
            (r'PSA\s*10[:\s]+\$(\d+\.?\d*)', 'psa_10'),
        ]

        for pattern, grade_key in patterns:
            if graded[grade_key] == 0:  # Only if not already found
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    price_val = float(match.group(1))
                    graded[grade_key] = price_val
                    print(f"[GRADED] Pattern match {grade_key}: ${price_val}")

        print(f"[GRADED] Final extracted: {graded}")

    except Exception as e:
        print(f"[GRADED] Error: {e}")
        import traceback
        traceback.print_exc()

    return graded


def create_mock_card_data(card_name, game_type, image_url):
    """
    Create mock price data (image already obtained from Google)
    """
    card_lower = card_name.lower()

    # Generate realistic base price
    if any(word in card_lower for word in ['dragon', 'dark', 'blue-eyes', 'exodia']):
        base_price = round(random.uniform(15.0, 150.0), 2)
    elif any(word in card_lower for word in ['legendary', 'ultimate', 'secret']):
        base_price = round(random.uniform(20.0, 200.0), 2)
    elif any(word in card_lower for word in ['rare', 'ultra', 'super']):
        base_price = round(random.uniform(8.0, 80.0), 2)
    else:
        base_price = round(random.uniform(0.25, 25.0), 2)

    # Generate related prices
    market_price = round(base_price * random.uniform(0.95, 1.15), 2)
    last_sold = round(base_price * random.uniform(0.85, 1.05), 2)

    # Generate mock graded prices (progressively higher)
    graded_prices = {
        'ungraded': base_price,
        'grade_7': round(base_price * random.uniform(1.2, 1.5), 2),
        'grade_8': round(base_price * random.uniform(1.5, 2.0), 2),
        'grade_9': round(base_price * random.uniform(2.0, 3.0), 2),
        'psa_10': round(base_price * random.uniform(3.0, 5.0), 2)
    }

    return {
        'name': card_name.title(),
        'price': base_price,
        'market_price': market_price,
        'last_sold': last_sold,
        'image_url': image_url or get_fallback_image(game_type),
        'game': game_type,
        'graded_prices': graded_prices
    }


def get_fallback_image(game_type):
    """Return placeholder if all else fails"""
    fallbacks = {
        "magic": "https://cards.scryfall.io/large/front/4/7/47e7aa7d-f5c9-4c9b-8a6b-9f8e8e6e4c0d.jpg",
        "yugioh": "https://images.ygoprodeck.com/images/cards/89631139.jpg",
        "pokemon": "https://images.pokemontcg.io/base1/4_hires.png"
    }
    return fallbacks.get(game_type)