"""
Threads API wrapper — handles authentication and data fetching.
Uses the unofficial threads-api Python library.
"""
import asyncio
import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

TOKEN_CACHE = Path(__file__).parent.parent / "data" / ".token"


def get_api():
    """Create and return authenticated ThreadsAPI instance."""
    from threads_api.src.threads_api import ThreadsAPI

    username = os.environ.get("INSTAGRAM_USERNAME")
    password = os.environ.get("INSTAGRAM_PASSWORD")

    if not username or not password:
        raise ValueError(
            "INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD must be set in .env file"
        )

    api = ThreadsAPI()
    return api, username, password


async def ensure_logged_in(api, username, password):
    """Login if not already authenticated."""
    if TOKEN_CACHE.exists():
        try:
            await api.login(username, password, cached_token_path=str(TOKEN_CACHE))
        except Exception:
            # Token expired, re-login
            TOKEN_CACHE.unlink(missing_ok=True)
            await api.login(username, password, cached_token_path=str(TOKEN_CACHE))
    else:
        await api.login(username, password, cached_token_path=str(TOKEN_CACHE))


async def get_user_profile(api, username):
    """Get user profile information."""
    user_id = await api.get_user_id_from_username(username)
    if not user_id:
        return None

    profile = await api.get_user_profile(user_id)
    return profile


async def get_user_threads(api, user_id, max_posts=50):
    """Get user's threads (posts)."""
    threads = await api.get_user_threads(user_id)
    return threads[:max_posts] if threads else []


async def get_user_replies(api, user_id, max_replies=50):
    """Get user's replies."""
    replies = await api.get_user_replies(user_id)
    return replies[:max_replies] if replies else []


async def get_post_replies(api, post_id):
    """Get replies to a specific post."""
    replies = await api.get_post_replies(post_id)
    return replies


async def get_thread_likes(api, post_id):
    """Get users who liked a post."""
    likes = await api.get_thread_likes(post_id)
    return likes


async def search_users(api, query, max_results=20):
    """Search for users by username or name."""
    results = await api.search_users(query)
    return results[:max_results] if results else []


async def get_timeline(api, max_posts=30):
    """Get recommended timeline posts."""
    timeline = await api.get_timeline()
    return timeline[:max_posts] if timeline else []


async def close_api(api):
    """Gracefully close the API connection."""
    await api.close_gracefully()
