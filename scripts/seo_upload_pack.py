#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
PyxisMetafora v4.3 — Human-Sounding SEO Upload Pack Generator (EN / ID)
Produces natural, non-robotic YouTube Shorts / Reels / TikTok metadata:
- High-CTR Title
- Conversational human Description (zero AI clichés) + strictly lowercase hashtags
- YouTube Studio comma-separated Tags
- Ready-to-paste Pinned Comment (1-word debate/relatability + Easter Egg rewatch bait)
"""
import os


def format_lowercase_hashtags(tags):
    cleaned = []
    for t in tags:
        s = "".join(ch for ch in t.lower().strip() if ch.isalnum())
        if s:
            cleaned.append(f"#{s}")
    return " ".join(dict.fromkeys(cleaned))


def generate_upload_pack(
    out_path,
    title,
    hook_paragraph,
    body_paragraph,
    takeaway_line,
    cta_line,
    hashtags,
    seo_tags,
    sources_line="",
    pinned_comment="",
):
    """Write a clean, ready-to-paste upload_pack.txt with strictly lowercase hashtags & pinned comment."""
    hash_str = format_lowercase_hashtags(hashtags)
    tag_str = ", ".join(dict.fromkeys(t.strip().lower() for t in seo_tags if t.strip()))

    desc_parts = [hook_paragraph.strip(), body_paragraph.strip(), takeaway_line.strip(), cta_line.strip()]
    if sources_line.strip():
        desc_parts.append(sources_line.strip())
    desc_parts.append(hash_str)
    description = "\n\n".join(p for p in desc_parts if p)

    sections = [
        f"TITLE\n{title.strip()}",
        f"DESCRIPTION\n{description}",
        f"TAGS (YouTube Studio)\n{tag_str}",
    ]
    if pinned_comment.strip():
        sections.append(f"PINNED COMMENT (Post & Pin within 5 mins of upload)\n{pinned_comment.strip()}")
    content = "\n\n".join(sections) + "\n"

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return content
