"""
Threads API wrapper: authentication and data fetching.
Uses the unofficial threads-api Python library.
"""
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
TOKEN_CACHE = DATA_DIR / ".token"
SETTINGS_CACHE = DATA_DIR / ".session.json"

load_dotenv(ROOT_DIR / ".env")


def get_api():
    """Create and return an authenticated ThreadsAPI dependency instance."""
    from threads_api.src.threads_api import ThreadsAPI

    username = os.environ.get("INSTAGRAM_USERNAME")
    password = os.environ.get("INSTAGRAM_PASSWORD")

    if not username or not password:
        raise ValueError(
            "INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD must be set in .env file"
        )

    DATA_DIR.mkdir(exist_ok=True)
    api = ThreadsAPI(settings_path=str(SETTINGS_CACHE))
    return api, username, password


async def ensure_logged_in(api, username, password):
    """Log in using a cached encrypted token when possible."""
    DATA_DIR.mkdir(exist_ok=True)

    if TOKEN_CACHE.exists():
        try:
            return await api.login(
                username,
                password,
                cached_token_path=str(TOKEN_CACHE),
            )
        except Exception:
            TOKEN_CACHE.unlink(missing_ok=True)

    return await api.login(username, password, cached_token_path=str(TOKEN_CACHE))


def _as_list(value: Any, attr_name: str) -> list:
    """Normalize threads-api response containers to plain lists."""
    if value is None:
        return []

    nested = getattr(value, attr_name, None)
    if nested is not None:
        return list(nested or [])

    if isinstance(value, list):
        return value

    return []


def to_plain(value: Any) -> Any:
    """Convert pydantic models and nested objects to JSON-friendly data."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, list):
        return [to_plain(item) for item in value]

    if isinstance(value, tuple):
        return [to_plain(item) for item in value]

    if isinstance(value, dict):
        return {key: to_plain(item) for key, item in value.items()}

    if hasattr(value, "model_dump"):
        return to_plain(value.model_dump())

    if hasattr(value, "dict"):
        return to_plain(value.dict())

    if hasattr(value, "__dict__"):
        return {
            key: to_plain(item)
            for key, item in value.__dict__.items()
            if not key.startswith("_")
        }

    return str(value)


def thread_to_post_data(thread: Any) -> dict:
    """Extract the first post from a ThreadsAPI Thread response."""
    data = to_plain(thread)
    if not isinstance(data, dict):
        return {"raw": data}

    thread_items = data.get("thread_items") or []
    if not thread_items:
        return data

    first_item = thread_items[0] or {}
    post = first_item.get("post") or {}
    caption = post.get("caption") or {}
    text_info = post.get("text_post_app_info") or {}
    share_info = text_info.get("share_info") or {}

    return {
        "id": post.get("id"),
        "pk": post.get("pk"),
        "code": post.get("code"),
        "text": caption.get("text") or "",
        "taken_at": post.get("taken_at"),
        "like_count": post.get("like_count") or 0,
        "reply_count": text_info.get("direct_reply_count") or 0,
        "repost_count": share_info.get("repost_count") or 0,
        "quote_count": share_info.get("quote_count") or 0,
        "raw": data,
    }


async def get_user_profile(api, username):
    """Get user profile information."""
    user_id = await api.get_user_id_from_username(username)
    if not user_id:
        return None

    return await api.get_user_profile(user_id)


async def get_user_threads(api, user_id, max_posts=50):
    """Get user's threads (posts)."""
    threads = _as_list(await api.get_user_threads(user_id, count=max_posts), "threads")
    return threads[:max_posts]


async def get_user_replies(api, user_id, max_replies=50):
    """Get user's replies."""
    replies = _as_list(await api.get_user_replies(user_id, count=max_replies), "threads")
    return replies[:max_replies]


async def get_post_replies(api, post_id):
    """Get replies to a specific post."""
    return await api.get_post(post_id)


async def get_thread_likes(api, post_id):
    """Get users who liked a post."""
    return await api.get_post_likes(post_id)


async def search_users(api, query, max_results=20):
    """Search for users by username or name."""
    results = await api.search_user(query)
    users = results.get("users", []) if isinstance(results, dict) else _as_list(results, "users")
    return users[:max_results]


async def get_timeline(api, max_posts=30):
    """Get recommended timeline posts."""
    timeline = await api.get_timeline()
    items = _as_list(timeline, "items")
    return items[:max_posts]


async def close_api(api):
    """Gracefully close the API connection."""
    await api.close_gracefully()
