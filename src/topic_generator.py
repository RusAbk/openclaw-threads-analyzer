"""
Topic and content recommendation generator.
Analyzes profile data and suggests topics, theses, and content strategies.
"""
import json
import asyncio
import os
from datetime import datetime
from pathlib import Path
from collections import Counter
import re

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from rich.markdown import Markdown

from threads_client import (
    close_api,
    ensure_logged_in,
    get_api,
    get_timeline,
    get_user_profile,
    get_user_threads,
    thread_to_post_data,
    to_plain,
)

DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)
console = Console()


def extract_keywords(texts, top_n=20):
    """Extract most common meaningful words from texts."""
    # Common stop words (Russian + English)
    stop_words = {
        'и', 'в', 'не', 'на', 'я', 'что', 'это', 'с', 'он', 'она', 'мы', 'они',
        'как', 'но', 'да', 'нет', 'от', 'до', 'по', 'за', 'для', 'из', 'о', 'об',
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'shall', 'can', 'need', 'dare', 'ought',
        'used', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by', 'from',
        'as', 'into', 'through', 'during', 'before', 'after', 'above', 'below',
        'between', 'out', 'off', 'over', 'under', 'again', 'further', 'then',
        'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all', 'each',
        'every', 'both', 'few', 'more', 'most', 'other', 'some', 'such', 'no',
        'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very',
        'just', 'because', 'but', 'and', 'or', 'if', 'while', 'about', 'up',
        'что', 'это', 'как', 'так', 'его', 'её', 'их', 'мой', 'твой', 'наш',
        'ваш', 'свой', 'тот', 'этот', 'весь', 'все', 'всё', 'тоже', 'также',
        'уже', 'ещё', 'очень', 'просто', 'только', 'даже', 'вот', 'ну', 'же',
    }

    word_counts = Counter()
    for text in texts:
        if not text:
            continue
        # Extract words (Russian + English)
        words = re.findall(r'[a-zA-Zа-яА-ЯёЁ]+', text.lower())
        for word in words:
            if len(word) > 2 and word not in stop_words:
                word_counts[word] += 1

    return word_counts.most_common(top_n)


def categorize_content(threads_data):
    """Categorize threads by content type."""
    categories = {
        'question': 0,      # Posts asking questions
        'opinion': 0,       # Opinion/expression posts
        'informational': 0, # Info/educational posts
        'personal': 0,      # Personal life updates
        'promotional': 0,   # Promo/ads
        'discussion': 0,    # Discussion starters
        'other': 0,
    }

    question_markers = ['?', 'как', 'что', 'где', 'когда', 'почему', 'зачем', 'кто']
    opinion_markers = ['считаю', 'думаю', 'мне кажется', 'по-моему', 'имхо', 'на мой взгляд']
    info_markers = ['знаете', 'интересно', 'факт', 'исследование', 'данные', 'статистика']
    personal_markers = ['я сегодня', 'мой день', 'у меня', 'я решил', 'я сделал']
    promo_markers = ['скидка', 'акция', 'купить', 'заказать', 'ссылка', 'реклама']

    for t in threads_data:
        text = (t.get('text', '') or '').lower()

        if any(m in text for m in question_markers) and '?' in text:
            categories['question'] += 1
        elif any(m in text for m in opinion_markers):
            categories['opinion'] += 1
        elif any(m in text for m in info_markers):
            categories['informational'] += 1
        elif any(m in text for m in personal_markers):
            categories['personal'] += 1
        elif any(m in text for m in promo_markers):
            categories['promotional'] += 1
        elif '?' in text:
            categories['discussion'] += 1
        else:
            categories['other'] += 1

    return categories


def generate_topic_suggestions(profile_data, threads_data, keywords, categories):
    """Generate topic suggestions based on analysis."""
    suggestions = []

    # Based on top-performing content types
    top_category = max(categories, key=categories.get)
    category_tips = {
        'question': "Вопросы аудитории работают хорошо. Попробуйте серии 'спросите меня о...' или опросы.",
        'opinion': "Мнения и горячие темы — ваша сила. Берите спорные темы и аргументируйте позицию.",
        'informational': "Образовательный контент заходит. Делайте подборки, гайды, 'как это работает'.",
        'personal': "Личные истории резонируют. Делитесь опытом, ошибками, инсайтами.",
        'promotional': "Промо-контент есть, но разбавляйте его полезным/развлекательным.",
        'discussion': "Обсуждения стартуют хорошо. Задавайте провокационные вопросы.",
        'other': "Разнообразьте форматы: вопросы, мнения, истории, подборки.",
    }

    suggestions.append(("📌 Формат", category_tips.get(top_category, "")))

    # Based on keywords
    if keywords:
        top_keywords = [k[0] for k in keywords[:5]]
        suggestions.append(("🔥 Ключевые темы", f"Ваши топ-темы: {', '.join(top_keywords)}"))

    # Based on engagement patterns
    likes = [t.get('like_count', 0) or 0 for t in threads_data]
    replies = [t.get('reply_count', 0) or 0 for t in threads_data]

    avg_likes = sum(likes) / len(likes) if likes else 0
    avg_replies = sum(replies) / len(replies) if replies else 0

    if avg_replies > avg_likes * 0.1:
        suggestions.append(("💬 Вовлечение", "Высокий уровень комментариев — вы умеете запускать дискуссии"))
    else:
        suggestions.append(("💬 Вовлечение", "Добавляйте call-to-action: 'Что думаете?', 'Согласны?'"))

    # Posting frequency
    suggestions.append(("⏰ Частота", "Постите регулярно, лучше 1-2 раза в день в активные часы"))

    return suggestions


def generate_thread_theses(profile_data, threads_data, keywords, topic=None):
    """Generate specific thread theses/topics."""
    theses = []

    top_keywords = [k[0] for k in keywords[:10]] if keywords else []

    if topic:
        # Generate theses for specific topic
        theses.append(f"Почему {topic} — это важнее, чем кажется (личный опыт)")
        theses.append(f"5 вещей, которые я узнал о {topic}")
        theses.append(f"Как {topic} изменил мой подход к работе/жизни")
        theses.append(f"Мифы о {topic}, в которые все верят")
        theses.append(f"Что будет с {topic} через 5 лет? Мой прогноз")
    else:
        # Generate based on profile's themes
        if top_keywords:
            main_theme = top_keywords[0] if top_keywords else "ваша тема"
            theses.append(f"Почему {main_theme} — это не то, что вы думаете")
            theses.append(f"3 ошибки, которые я допустил в {main_theme}")
            theses.append(f"Как я принял решение по {main_theme}")
            theses.append(f"Что никто не говорит о {main_theme}")
            theses.append(f"Мой честный взгляд на {main_theme}")

    # Universal high-performing formats
    theses.append("История моей самой большой ошибки (и чему она научила)")
    theses.append("Одна привычка, которая изменила всё")
    theses.append("Спорное мнение: почему [тема] — переоценена")

    return theses


async def analyze_and_recommend(username: str, topic: str = None):
    """Full analysis + recommendations."""
    console.print(f"\n[bold cyan]🧠 Content Analysis & Recommendations for @{username}[/bold cyan]\n")

    api, ig_user, ig_pass = get_api()
    try:
        await ensure_logged_in(api, ig_user, ig_pass)

        # Get data
        console.print("[yellow]Fetching profile data...[/yellow]")
        profile = await get_user_profile(api, username)
        if not profile:
            console.print(f"[red]Profile @{username} not found[/red]")
            return

        raw_profile_data = to_plain(profile)
        profile_data = raw_profile_data if isinstance(raw_profile_data, dict) else {}

        user_id = profile_data.get('pk') or profile_data.get('id')
        threads = await get_user_threads(api, user_id, 100) if user_id else []
        threads_data = [thread_to_post_data(t) for t in threads]

        # Also get timeline for trend analysis
        console.print("[yellow]Fetching timeline for trends...[/yellow]")
        timeline = await get_timeline(api, 30)
        timeline_texts = []
        for t in timeline:
            item = to_plain(t)
            posts = item.get("posts", []) if isinstance(item, dict) else []
            for post in posts:
                caption = post.get("caption") or {}
                text = caption.get("text", "") or ""
                timeline_texts.append(text)

        # Extract keywords from user's posts
        user_texts = [t.get('text', '') or '' for t in threads_data]
        keywords = extract_keywords(user_texts)

        # Categorize content
        categories = categorize_content(threads_data)

        # Display content categories
        console.print("\n[bold cyan]📊 Content Categories[/bold cyan]\n")
        cat_table = Table(box=box.ROUNDED)
        cat_table.add_column("Category", style="cyan")
        cat_table.add_column("Count", style="green")
        cat_table.add_column("Bar", style="yellow")

        for cat, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
            bar = "█" * count
            cat_table.add_row(cat, str(count), bar)

        console.print(cat_table)

        # Display top keywords
        if keywords:
            console.print("\n[bold cyan]🔑 Top Keywords[/bold cyan]\n")
            kw_table = Table(box=box.ROUNDED)
            kw_table.add_column("Keyword", style="cyan")
            kw_table.add_column("Frequency", style="green")

            for word, count in keywords[:15]:
                kw_table.add_row(word, str(count))

            console.print(kw_table)

        # Generate suggestions
        suggestions = generate_topic_suggestions(profile_data, threads_data, keywords, categories)

        console.print("\n[bold cyan]💡 Recommendations[/bold cyan]\n")
        for title, text in suggestions:
            console.print(Panel(text, title=title, box=box.ROUNDED))

        # Generate theses
        theses = generate_thread_theses(profile_data, threads_data, keywords, topic)

        console.print("\n[bold cyan]✍️ Suggested Thread Topics[/bold cyan]\n")
        for i, thesis in enumerate(theses, 1):
            console.print(f"  {i}. {thesis}")

        # If specific topic requested, generate detailed outline
        if topic:
            console.print(f"\n[bold cyan]📋 Detailed Outline: {topic}[/bold cyan]\n")
            outline = generate_detailed_outline(topic, keywords, categories)
            console.print(Markdown(outline))

        # Save analysis
        analysis = {
            "username": username,
            "analyzed_at": datetime.now().isoformat(),
            "keywords": keywords,
            "categories": categories,
            "suggestions": suggestions,
            "theses": theses,
        }

        output_file = DATA_DIR / f"analysis_{username}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2, default=str)

        console.print(f"\n[green]Analysis saved to {output_file}[/green]")

        return analysis
    finally:
        await close_api(api)


def generate_detailed_outline(topic, keywords, categories):
    """Generate a detailed thread outline for a specific topic."""
    top_kw = [k[0] for k in keywords[:5]] if keywords else []

    outline = f"""
## Thread: {topic}

### 🎯 Цель треда
Привлечь внимание аудитории, показать экспертность, вовлечь в обсуждение.

### 📝 Структура

**1. Хук (первое предложение)**
- Провокационный вопрос или неожиданный факт
- Пример: "90% людей неправильно понимают {topic}. Вот почему..."

**2. Контекст (2-3 предложения)**
- Почему это важно прямо сейчас
- Связь с вашим опытом: "Я разбирался в этом [срок]..."

**3. Основная часть (5-7 тезисов)**
- Тезис 1: Самое важное наблюдение
- Тезис 2: Конкретный пример или кейс
- Тезис 3: Данные/факты (если есть)
- Тезис 4: Распространённое заблуждение
- Тезис 5: Практический вывод

**4. Заключение**
- Главный инсайт одним предложением
- Call-to-action: "А вы как думаете? Делитесь в комментариях"

### 📏 Оптимальная длина
- 150-250 слов для максимального охвата
- Короткие абзацы (2-3 предложения)
- Эмодзи для структурирования

### ⏰ Лучшее время для публикации
- Вторник-четверг, 9:00-11:00 или 19:00-21:00
- Избегайте понедельника утра и пятницы вечером

### 🔑 Ключевые слова для использования
{', '.join(top_kw) if top_kw else 'Определите по контексту'}

### 📊 На что обратить внимание
- Следите за реакцией первых 30 минут
- Отвечайте на все комментарии в первый час
- Если тред залетел — сделайте продолжение на следующий день
"""
    return outline


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("THREADS_TARGET_USERNAME", "")
    topic = sys.argv[2] if len(sys.argv) > 2 else None

    if not target:
        console.print("[red]Usage: python topic_generator.py <username> [topic][/red]")
        sys.exit(1)

    asyncio.run(analyze_and_recommend(target, topic))
