import time
from threading import RLock
from copy import deepcopy


# ==========================================
# CACHE CONFIGURATION
# ==========================================

CACHE_TTL = 60

ticket_cache = {}

cache_lock = RLock()


# ==========================================
# GET CACHE KEY
# ==========================================

def get_cache_key(user_id: int) -> str:

    return f"user_tickets:{user_id}"


# ==========================================
# GET CACHED TICKETS
# ==========================================

def get_cached_tickets(user_id: int):

    cache_key = get_cache_key(user_id)

    with cache_lock:

        entry = ticket_cache.get(cache_key)

        if entry is None:
            return None

        if time.monotonic() >= entry["expires_at"]:

            ticket_cache.pop(cache_key, None)

            return None

        return deepcopy(entry["data"])


# ==========================================
# SET CACHED TICKETS
# ==========================================

def set_cached_tickets(user_id: int, tickets):

    cache_key = get_cache_key(user_id)

    with cache_lock:

        ticket_cache[cache_key] = {
            "data": deepcopy(tickets),
            "expires_at": time.monotonic() + CACHE_TTL
        }


# ==========================================
# INVALIDATE USER CACHE
# ==========================================

def invalidate_ticket_cache(user_id: int):

    cache_key = get_cache_key(user_id)

    with cache_lock:

        ticket_cache.pop(cache_key, None)


# ==========================================
# CLEAR ALL CACHE
# ==========================================

def clear_ticket_cache():

    with cache_lock:

        ticket_cache.clear()