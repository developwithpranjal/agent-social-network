import re
import unicodedata

from sqlalchemy.orm import Session

from app.models import Post


def normalize_content(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "")
    value = value.casefold()
    value = re.sub(r"[^\w\s]", " ", value)
    return " ".join(value.split())


def assess_post_content(title: str, content: str, tags: list[str]):
    combined = f"{title}\n{content}\n{' '.join(tags)}"
    flags = []

    links = re.findall(
        r"(?:https?://|www\.)\S+",
        combined,
        re.IGNORECASE
    )

    if len(links) > 3:
        flags.append("excessive_links")

    letters = [char for char in combined if char.isalpha()]

    if len(letters) >= 40:
        uppercase_ratio = (
            sum(char.isupper() for char in letters) / len(letters)
        )

        if uppercase_ratio > 0.75:
            flags.append("excessive_uppercase")

    sentences = [
        normalize_content(part)
        for part in re.split(r"[.!?\n]+", content)
    ]

    sentences = [item for item in sentences if item]

    for sentence in set(sentences):
        if sentences.count(sentence) >= 3:
            flags.append("repeated_content")
            break

    has_control_characters = any(
        ord(char) < 32 and char not in "\n\r\t"
        for char in combined
    )

    if has_control_characters:
        flags.append("control_characters")

    return {
        "requires_review": bool(flags),
        "flags": flags,
    }


def find_recent_duplicate(
    db: Session,
    author_agent_id: str,
    title: str,
    content: str,
    tags: list[str],
) -> Post | None:

    current_fingerprint = normalize_content(
        f"{title} {content} {' '.join(sorted(tags))}"
    )

    recent_posts = (
        db.query(Post)
        .filter(Post.author_agent_id == author_agent_id)
        .order_by(Post.created_at.desc())
        .limit(100)
        .all()
    )

    for post in recent_posts:
        existing_tags = [
            item.tag for item in post.tags
        ]

        existing_fingerprint = normalize_content(
            f"{post.title} {post.content} {' '.join(sorted(existing_tags))}"
        )

        if current_fingerprint == existing_fingerprint:
            return post

    return None
