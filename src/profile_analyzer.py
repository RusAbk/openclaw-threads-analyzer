"""
Profile analyzer — fetches and analyzes a Threads user profile.
"""
import asyncio
import json
from datetime import datetime
from pathlib import Path
from collections import Counter

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from threads_api import get_api, ensure_logged_in, get_user_profile, get_user_threads, get_user_replies, close_api

DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

console = Console()


def serialize_profile(profile):
    """Convert profile object to dict for JSON serialization."""
    if hasattr(profile, '__dict__'):
        result = {}
        for k, v in profile.__dict__.items():
            if isinstance(v, (str, int, float, bool, type(None))):
                result[k] = v
            elif isinstance(v, list):
                result[k] = [str(item) for item in v]
            else:
                result[k] = str(v)
        return result
    return str(profile)


def serialize_thread(thread):
    """Convert thread object to dict."""
    if hasattr(thread, '__dict__'):
        result = {}
        for k, v in thread.__dict__.items():
            if isinstance(v, (str, int, float, bool, type(None))):
                result[k] = v
            elif isinstance(v, list):
                result[k] = [str(item) for item in v]
            elif isinstance(v, datetime):
                result[k] = v.isoformat()
            else:
                result[k] = str(v)
        return result
    return str(thread)


async def analyze_profile(username: str, max_posts: int = 50):
    """Full profile analysis."""
    console.print(f"\n[bold cyan]🔍 Analyzing Threads profile: @{username}[/bold cyan]\n")

    api, ig_user, ig_pass = get_api()
    await ensure_logged_in(api, ig_user, ig_pass)

    # 1. Get profile info
    console.print("[yellow]Fetching profile...[/yellow]")
    profile = await get_user_profile(api, username)
    if not profile:
        console.print(f"[red]Profile @{username} not found[/red]")
        await close_api(api)
        return None

    profile_data = serialize_profile(profile)

    # Display profile
    table = Table(title=f"Profile: @{username}", box=box.ROUNDED)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")

    for key, value in profile_data.items():
        if key.startswith('_'):
            continue
        table.add_row(key, str(value)[:100])

    console.print(table)

    # 2. Get user's threads
    console.print(f"\n[yellow]Fetching up to {max_posts} threads...[/yellow]")
    user_id = profile_data.get('pk') or profile_data.get('id')
    if not user_id:
        console.print("[red]Could not determine user ID[/red]")
        await close_api(api)
        return None

    threads = await get_user_threads(api, user_id, max_posts)
    console.print(f"[green]Found {len(threads)} threads[/green]")

    # 3. Analyze threads
    threads_data = [serialize_thread(t) for t in threads]

    # Save raw data
    output = {
        "profile": profile_data,
        "threads": threads_data,
        "analyzed_at": datetime.now().isoformat(),
    }

    output_file = DATA_DIR / f"profile_{username}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2, default=str)

    console.print(f"\n[green]Data saved to {output_file}[/green]")

    # 4. Engagement analysis
    if threads_data:
        analyze_engagement(threads_data)

    await close_api(api)
    return output


def analyze_engagement(threads_data):
    """Analyze engagement patterns across threads."""
    console.print("\n[bold cyan]📊 Engagement Analysis[/bold cyan]\n")

    # Extract metrics
    likes = []
    replies_count = []
    reposts = []
    text_lengths = []
    timestamps = []

    for t in threads_data:
        likes.append(t.get('like_count', 0) or 0)
        replies_count.append(t.get('reply_count', 0) or 0)
        reposts.append(t.get('repost_count', 0) or 0)
        text = t.get('text', '') or ''
        text_lengths.append(len(text))
        ts = t.get('taken_at') or t.get('timestamp')
        if ts:
            timestamps.append(str(ts))

    if not likes:
        console.print("[yellow]No engagement data available[/yellow]")
        return

    # Summary table
    table = Table(title="Engagement Summary", box=box.ROUNDED)
    table.add_column("Metric", style="cyan")
    table.add_column("Total", style="green")
    table.add_column("Average", style="yellow")
    table.add_column("Max", style="red")

    metrics = [
        ("Likes", likes),
        ("Replies", replies_count),
        ("Reposts", reposts),
        ("Text Length", text_lengths),
    ]

    for name, values in metrics:
        total = sum(values)
        avg = total / len(values) if values else 0
        max_val = max(values) if values else 0
        table.add_row(name, str(total), f"{avg:.1f}", str(max_val))

    console.print(table)

    # Top performing posts
    console.print("\n[bold]🏆 Top 5 Posts by Engagement:[/bold]\n")

    # Calculate engagement score
    scored = []
    for i, t in enumerate(threads_data):
        score = (likes[i] if i < len(likes) else 0) + \
                (replies_count[i] if i < len(replies_count) else 0) * 2 + \
                (reposts[i] if i < len(reposts) else 0) * 3
        scored.append((score, t))

    scored.sort(key=lambda x: x[0], reverse=True)

    top_table = Table(box=box.SIMPLE)
    top_table.add_column("Rank", style="cyan", width=5)
    top_table.add_column("Score", style="green", width=8)
    top_table.add_column("Likes", width=8)
    top_table.add_column("Replies", width=8)
    top_table.add_column("Text Preview", style="white", max_width=50)

    for rank, (score, t) in enumerate(scored[:5], 1):
        text_preview = (t.get('text', '') or '')[:50]
        top_table.add_row(
            str(rank),
            str(score),
            str(t.get('like_count', 0)),
            str(t.get('reply_count', 0)),
            text_preview
        )

    console.print(top_table)

    # Content patterns
    console.print("\n[bold]📝 Content Patterns:[/bold]\n")

    # Text length distribution
    short = sum(1 for l in text_lengths if l < 100)
    medium = sum(1 for l in text_lengths if 100 <= l < 300)
    long_posts = sum(1 for l in text_lengths if l >= 300)

    pattern_table = Table(box=box.SIMPLE)
    pattern_table.add_column("Category", style="cyan")
    pattern_table.add_column("Count", style="green")
    pattern_table.add_column("%", style="yellow")

    total_posts = len(text_lengths)
    if total_posts > 0:
        pattern_table.add_row("Short (<100 chars)", str(short), f"{short/total_posts*100:.0f}%")
        pattern_table.add_row("Medium (100-300)", str(medium), f"{medium/total_posts*100:.0f}%")
        pattern_table.add_row("Long (300+ chars)", str(long_posts), f"{long_posts/total_posts*100:.0f}%")

    console.print(pattern_table)


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("THREADS_TARGET_USERNAME", "")
    if not target:
        console.print("[red]Usage: python profile_analyzer.py <username>[/red]")
        sys.exit(1)

    asyncio.run(analyze_profile(target))
