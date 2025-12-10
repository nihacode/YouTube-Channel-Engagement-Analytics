# src/analysis.py
"""
Compute engagement metrics and export final dataset for Tableau.
Saves: data/engagement_for_tableau.csv
"""

import os
import pandas as pd
import numpy as np

CHANNELS_IN = "data/youtube_channels_clean.csv"
VIDEOS_IN = "data/youtube_videos_clean.csv"
OUT = "data/engagement_for_tableau.csv"

ch = pd.read_csv(CHANNELS_IN)
vid = pd.read_csv(VIDEOS_IN)

# Per-channel aggregates from video-level data
agg = vid.groupby("channelId").agg(
    total_videos=("videoId", "count"),
    total_views=("viewCount", "sum"),
    total_likes=("likeCount", "sum"),
    total_comments=("commentCount", "sum"),
    avg_views_per_video=("viewCount", "mean"),
    median_like_rate=("like_rate", "median")
).reset_index()

# Merge with channel-level counters
df = ch.merge(agg, left_on="channelId", right_on="channelId", how="left")

def safe_div(a, b):
    return a / b if b and not pd.isna(b) else 0

# Engagement metrics
df["engagement_rate"] = (df["total_likes"].fillna(0) + df["total_comments"].fillna(0)) / df["total_views"].replace(0, 1)

# views per subscriber
df["views_per_subscriber"] = df.apply(lambda r: safe_div(r.get("total_views", 0), r.get("subscriberCount", 0)), axis=1)

# Momentum: ratio of median views in last N videos to previous N
N = 10
momentum_list = []
vid["publishDate"] = pd.to_datetime(vid.get("publishDate", vid.get("publishedAt")), errors="coerce")

for cid, g in vid.groupby("channelId"):
    sorted_g = g.sort_values("publishDate", ascending=False)
    recent = sorted_g.head(N)["viewCount"]
    prev = sorted_g.head(2 * N).tail(N)["viewCount"]
    if len(recent) >= 1 and len(prev) >= 1:
        momentum = (recent.median() + 1) / (prev.median() + 1)
    else:
        momentum = 1.0
    momentum_list.append({"channelId": cid, "momentum": momentum})

mom_df = pd.DataFrame(momentum_list)
df = df.merge(mom_df, on="channelId", how="left")

# Final cleaning
df.fillna(0, inplace=True)
os.makedirs("data", exist_ok=True)
df.to_csv(OUT, index=False)
print(f"Saved engagement dataset to {OUT}")
