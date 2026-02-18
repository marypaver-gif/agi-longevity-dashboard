import streamlit as st
import feedparser
import requests
import pandas as pd
from datetime import datetime, timezone

st.set_page_config(page_title="AGI + Longevity Radar", layout="wide")
st.title("AGI + Longevity Radar")
st.caption("Hosted dashboard • auto-refreshes every 3 minutes")

# -----------------------
# Sources (you can edit later)
# -----------------------
RSS_FEEDS = {
    "80,000 Hours (AI-tagged feed)": "https://80000hours.org/feed/",
}

METACULUS_POSTS_API = "https://www.metaculus.com/api/posts/"

def render_items(df: pd.DataFrame, title: str):
    st.subheader(title)
    if df.empty:
        st.info("No items found.")
        return
    for _, row in df.iterrows():
        st.markdown(f"**{row.get('title','')}**")
        if row.get("published"):
            st.caption(str(row.get("published")))
        link = row.get("link") or row.get("url")
        if link:
            st.markdown(link)
        st.divider()

@st.cache_data(ttl=180)
def fetch_rss(url: str, limit: int = 15) -> pd.DataFrame:
    feed = feedparser.parse(url)
    items = []
    for entry in feed.entries[:limit]:
        items.append({
            "title": entry.get("title", ""),
            "link": entry.get("link", ""),
            "published": entry.get("published", "") or entry.get("updated", ""),
        })
    return pd.DataFrame(items)

@st.cache_data(ttl=180)
def fetch_metaculus_posts(limit: int = 20) -> pd.DataFrame:
    r = requests.get(METACULUS_POSTS_API, params={"limit": limit}, timeout=20)
    r.raise_for_status()
    data = r.json()
    items = []
    for post in data.get("results", []):
        items.append({
            "title": post.get("title", ""),
            "url": "https://www.metaculus.com" + post.get("url", ""),
            "published": post.get("created_time", ""),
            "type": post.get("post_type", ""),
        })
    return pd.DataFrame(items)

left, right = st.columns(2)

with left:
    try:
        df_meta = fetch_metaculus_posts(limit=25)
        render_items(df_meta, "Metaculus: Latest forecasting / AI posts")
    except Exception as e:
        st.error(f"Metaculus load failed: {e}")

with right:
    all_rss = []
    for name, url in RSS_FEEDS.items():
        try:
            df = fetch_rss(url, limit=15)
            if not df.empty:
                df.insert(0, "source", name)
                all_rss.append(df)
        except Exception as e:
            st.warning(f"RSS failed for {name}: {e}")

    df_rss = pd.concat(all_rss, ignore_index=True) if all_rss else pd.DataFrame()
    render_items(df_rss, "High-signal RSS feeds")

st.caption(f"Last updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")

# Auto-refresh every 3 minutes
st.markdown(
    """
    <script>
      setTimeout(function(){ window.location.reload(); }, 180000);
    </script>
    """,
    unsafe_allow_html=True
)
