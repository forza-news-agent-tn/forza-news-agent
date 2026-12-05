#!/usr/bin/env python3
"""
ESS news agent (standalone, runs on GitHub Actions for free).

Pipeline: Google News RSS -> filter + sort + write with Gemini (free tier)
-> publish to Blogger -> post the link to the Facebook page.

All configuration comes from environment variables / GitHub Secrets.
State lives in posted.json (committed back to the repo by the workflow).
"""

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import feedparser
import requests

# ---------- configuration ----------
BLOG_ID = os.environ.get("BLOGGER_BLOG_ID", "6152839707014702340")  # forza-ess.net
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")  # free tier
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REFRESH_TOKEN = os.environ.get("GOOGLE_REFRESH_TOKEN", "")
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "")
FB_PAGE_TOKEN = os.environ.get("FB_PAGE_TOKEN", "")
MAX_POSTS = int(os.environ.get("MAX_POSTS_PER_RUN", "2"))
MAX_AGE_HOURS = int(os.environ.get("MAX_AGE_HOURS", "48"))
DRY_RUN = os.environ.get("DRY_RUN", "0") == "1"
STATE_FILE = os.environ.get("STATE_FILE", "posted.json")
QUERIES = [q.strip() for q in os.environ.get(
    "NEWS_QUERIES", "النجم الساحلي|Etoile du Sahel").split("|") if q.strip()]

KEYWORDS = ["النجم الساحلي", "النجم الرياضي الساحلي", "ليتوال",
            "etoile", "étoile", "sahel", " ess "]

WRITING_RULES = """
قواعد الكتابة (ثابتة من صاحب الموقع):
- اكتب بالعربية الفصحى المبسطة، فقرات قصيرة مثل أخبار المواقع الرياضية التونسية.
- إذا كان الخبر بالفرنسية أو الإنجليزية، ترجمه للعربية.
- اكتب اسم المصدر في سطر أخير: <p>المصدر: اسم المصدر</p>
- الأخبار غير الرسمية (إشاعات انتقالات، مفاوضات): لا تقل "رسمي"، واكتب أنها في انتظار تأكيد النادي.
- لا تكرر خبرا موجودا في قائمة "أخبار منشورة سابقا" حتى لو اختلف العنوان (قارن بالمعنى).
- الترتيب: الأهم أولا (مباريات وانتقالات قبل أخبار الفروع الأخرى).
"""


# ---------- helpers ----------
def norm(text):
    t = re.sub(r"\s+", " ", (text or "")).strip().lower()
    for a, b in [("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")]:
        t = t.replace(a, b)
    return t


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"posted": []}


def save_state(state):
    state["posted"] = state.get("posted", [])[-200:]
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


# ---------- 1) collect news from Google News RSS (free, no key) ----------
def fetch_candidates():
    items, seen = [], set()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_HOURS)
    for q in QUERIES:
        url = ("https://news.google.com/rss/search?q="
               + requests.utils.quote(q)
               + "&hl=ar&gl=TN&ceid=TN:ar")
        feed = feedparser.parse(url)
        for e in feed.entries:
            link = e.get("link", "")
            if not link or link in seen:
                continue
            seen.add(link)
            published = e.get("published_parsed")
            dt = (datetime(*published[:6], tzinfo=timezone.utc)
                  if published else datetime.now(timezone.utc))
            if dt < cutoff:
                continue
            title = e.get("title", "")
            text = norm(title + " " + e.get("summary", ""))
            if not any(k in text for k in KEYWORDS):
                continue
            items.append({
                "id": len(items),
                "title": title,
                "source": (e.get("source") or {}).get("title", ""),
                "date": dt.strftime("%Y-%m-%d %H:%M UTC"),
                "link": link,
                "summary": re.sub(r"<[^>]+>", " ", e.get("summary", ""))[:600],
            })
    items.sort(key=lambda x: x["date"], reverse=True)
    return items


# ---------- 2) existing posts on the blog (for dedup) ----------
def fetch_blog_titles():
    titles = set()
    feed = feedparser.parse(
        f"https://www.blogger.com/feeds/{BLOG_ID}/posts/default?max-results=50")
    for e in feed.entries:
        titles.add(norm(e.get("title", "")))
    return titles


# ---------- 3) Gemini: select + write ----------
def gemini_write(candidates, existing_titles):
    if not GEMINI_KEY:
        sys.exit("GEMINI_API_KEY is missing")
    prompt = f"""أنت محرر أخبار في موقع جماهيري للنجم الساحلي التونسي.
{WRITING_RULES}
أخبار منشورة سابقا على الموقع (لا تكررها):
{json.dumps(sorted(existing_titles), ensure_ascii=False)}

الأخبار المرشحة (JSON):
{json.dumps(candidates, ensure_ascii=False)}

اختر على الأكثر {MAX_POSTS} أخبار جديدة مهمة.
أجب بصيغة JSON فقط بهذا الشكل:
{{"posts": [{{"id": <رقم الخبر>, "post_title": "<عنوان>", "post_html": "<فقرات HTML قصيرة>", "fb_caption": "<نص قصير حماسي للفيسبوك بالدارجة التونسية مع إيموجي قليلة>"}}]}}
إذا لا يوجد خبر جديد يستحق، أجب: {{"posts": []}}"""
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
        params={"key": GEMINI_KEY},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"response_mime_type": "application/json",
                                   "temperature": 0.4}},
        timeout=120)
    r.raise_for_status()
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    text = re.sub(r"^```(json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(text).get("posts", [])


# ---------- 4) Blogger publish ----------
def blogger_access_token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "refresh_token": GOOGLE_REFRESH_TOKEN,
        "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def blogger_post(token, title, html):
    r = requests.post(
        f"https://www.googleapis.com/blogger/v3/blogs/{BLOG_ID}/posts/",
        headers={"Authorization": f"Bearer {token}"},
        json={"kind": "blogger#post", "title": title,
              "content": html, "labels": ["أخبار"]},
        timeout=60)
    r.raise_for_status()
    return r.json().get("url", "")


# ---------- 5) Facebook page post ----------
def fb_post(message, link):
    if not (FB_PAGE_ID and FB_PAGE_TOKEN):
        print("Facebook secrets missing, skipping FB. Caption was:")
        print(message)
        return None
    r = requests.post(
        f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/feed",
        data={"message": message, "link": link,
              "access_token": FB_PAGE_TOKEN}, timeout=30)
    r.raise_for_status()
    return r.json().get("id")


# ---------- main ----------
def main():
    state = load_state()
    posted_links = {p.get("link") for p in state.get("posted", [])}
    posted_titles = {norm(p.get("title")) for p in state.get("posted", [])}

    candidates = [c for c in fetch_candidates() if c["link"] not in posted_links]
    print(f"{len(candidates)} fresh candidates")
    if not candidates:
        return

    existing = fetch_blog_titles() | posted_titles
    posts = gemini_write(candidates, existing)
    by_id = {c["id"]: c for c in candidates}

    token = None
    for p in posts[:MAX_POSTS]:
        src = by_id.get(p.get("id"))
        title = p.get("post_title", "").strip()
        html = p.get("post_html", "").strip()
        if not title or not html:
            continue
        if norm(title) in existing:
            print(f"skip duplicate: {title}")
            continue
        if DRY_RUN:
            print(f"DRY RUN: {title}\n{html}\nFB: {p.get('fb_caption','')}\n")
            continue
        if token is None:
            token = blogger_access_token()
        url = blogger_post(token, title, html)
        print(f"published: {title} -> {url}")
        caption = (p.get("fb_caption") or title).strip()
        try:
            fb_post(caption, url)
        except Exception as ex:
            print(f"FB post failed (blog post stays up): {ex}")
        state.setdefault("posted", []).append({
            "link": (src or {}).get("link", url), "title": title,
            "url": url, "time": datetime.now(timezone.utc).isoformat()})
        existing.add(norm(title))
        time.sleep(2)

    save_state(state)


if __name__ == "__main__":
    main()
