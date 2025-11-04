import json
import os
from datetime import datetime, timedelta
import hashlib

CACHE_DIR = "cache"
CACHE_DURATION = timedelta(hours=24)


def ensure_cache_dir():
    """Create cache directory if it doesn't exist"""
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)


def get_cache_filename(key):
    """Generate cache filename from key"""
    hash_key = hashlib.md5(key.encode()).hexdigest()
    return os.path.join(CACHE_DIR, f"{hash_key}.json")


def is_cache_valid(cache_file):
    """Check if cache file exists and is less than 24 hours old"""
    if not os.path.exists(cache_file):
        return False

    # Get file modification time
    mod_time = datetime.fromtimestamp(os.path.getmtime(cache_file))
    age = datetime.now() - mod_time

    return age < CACHE_DURATION


def get_cached_data(key):
    """Retrieve cached data if valid"""
    ensure_cache_dir()
    cache_file = get_cache_filename(key)

    if is_cache_valid(cache_file):
        try:
            with open(cache_file, 'r') as f:
                data = json.load(f)
                return data
        except:
            return None

    return None


def save_to_cache(key, data):
    """Save data to cache"""
    ensure_cache_dir()
    cache_file = get_cache_filename(key)

    try:
        with open(cache_file, 'w') as f:
            json.dump(data, f)
        return True
    except:
        return False


def cache_page(url, game_type):
    """Cache a TCGPlayer page (placeholder for future implementation)"""
    # This can be expanded to actually fetch and cache the page
    cache_key = f"page_{game_type}"
    data = {
        "url": url,
        "game": game_type,
        "cached_at": datetime.now().isoformat()
    }
    save_to_cache(cache_key, data)


def clear_old_cache():
    """Remove cache files older than 24 hours"""
    ensure_cache_dir()

    for filename in os.listdir(CACHE_DIR):
        filepath = os.path.join(CACHE_DIR, filename)
        if not is_cache_valid(filepath):
            try:
                os.remove(filepath)
            except:
                pass