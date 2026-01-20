# 🎴 Card Bard

> *Where an active database and marketplace meet*
<img width="1536" height="1024" alt="ChatGPT Image Oct 28, 2025, 11_43_13 PM" src="https://github.com/user-attachments/assets/ce563c58-1abf-4ae8-9458-394c705974cd" />

**Card Bard** is a desktop trading card price tracker and database hub built with Python. Search for cards across Magic: The Gathering, Yu-Gi-Oh!, and Pokémon TCG, and get real-time pricing data with visual analytics—all wrapped in a retro-inspired terminal aesthetic.
---

## ✨ Features

### 🎮 Multi-Game Support
- **Magic: The Gathering**
- **Yu-Gi-Oh!**
- **Pokémon TCG**

### 📊 Price Analytics
- **Current Market Price** — Live pricing pulled from PriceCharting
- **Market Average** — Track market trends
- **Last Sold Price** — See recent transaction data
- **Graded Card Prices** — PSA 7, 8, 9, and 10 valuations

### 📈 Visual Data
- Interactive bar charts comparing current, market, and last-sold prices
- Line charts tracking graded card price tiers
- Chart.js-inspired styling with a dark terminal aesthetic

### 🖼️ Card Images
- Automatic card image fetching via Google Images
- Fallback images for each TCG when results aren't found

### ⚡ Smart Caching
- 24-hour cache system to minimize redundant API calls
- MD5-hashed cache keys for quick lookups
- Automatic cache cleanup for expired entries

---

## 📦 Dependencies

```
tkinter          # GUI framework (included with Python)
Pillow           # Image processing & GIF handling
requests         # HTTP requests
beautifulsoup4   # HTML parsing
playwright       # Headless browser automation
matplotlib       # Data visualization
```

### requirements.txt

```
Pillow>=9.0.0
requests>=2.28.0
beautifulsoup4>=4.11.0
playwright>=1.30.0
matplotlib>=3.6.0
```

---

## ⚠️ Disclaimer

Card Bard is an independent project and is not affiliated with, endorsed by, or sponsored by Wizards of the Coast (Magic: The Gathering), Konami (Yu-Gi-Oh!), The Pokémon Company, or PriceCharting.

This tool is intended for personal use to help collectors track their cards. Please be mindful of website terms of service when using web scraping features.

---
## 🙏 Acknowledgments

- [PriceCharting](https://www.pricecharting.com/) — Pricing data source
- [Scryfall](https://scryfall.com/) — MTG card database reference
- [YGOPRODeck](https://ygoprodeck.com/) — Yu-Gi-Oh! card database reference
- [Pokémon TCG API](https://pokemontcg.io/) — Pokémon card reference

---
