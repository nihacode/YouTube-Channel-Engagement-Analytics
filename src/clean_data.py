# src/clean_data.py
"""
Basic cleaning and feature engineering.
Saves: data/youtube_channels_clean.csv and data/youtube_videos_clean.csv
"""

import os
import pandas as pd
import numpy as np

CHANNELS_IN = "data/youtube_channels.csv"
VIDEOS_IN = "data/youtube_videos.csv"
CHANNELS_OUT = "data/youtube_channels_clean.csv"
VIDEOS_OUT = "data/youtube_videos_clean.csv"

os.makedirs("data", exist_ok=True)

# Load
ch = pd.read_csv(CHANNELS_IN)
vid = pd.read_csv(VIDEOS_IN)

# CHANNELS: basic cleaning
ch.drop_duplicates(subset=["channelId"], inplace=True)
ch["subscriberCount"] = pd.to_numeric(ch.get("subscriberCount", 0), errors="coerce").fillna(0).astype(int)
ch["viewCount"] = pd.to_numeric(ch.get("viewCount", 0), errors="coerce").fillna(0).astype(int)
ch["videoCount"] = pd.to_numeric(ch.get("videoCount", 0), errors="coerce").fillna(0).astype(int)
ch.to_csv(CHANNELS_OUT, index=False)

# VIDEOS: basic cleaning
vid.drop_duplicates(subset=["videoId"], inplace=True)
vid["viewCount"] = pd.to_numeric(vid.get("viewCount", 0), errors="coerce").fillna(0).astype(int)
vid["likeCount"] = pd.to_numeric(vid.get("likeCount", 0), errors="coerce").fillna(0).astype(int)
vid["commentCount"] = pd.to_numeric(vid.get("commentCount", 0), errors="coerce").fillna(0).astype(int)

# Derived features
vid["publishDate"] = pd.to_datetime(vid["publishedAt"], errors="coerce")
vid["days_since_publish"] = (pd.Timestamp.utcnow() - vid["publishDate"]).dt.days
vid["views_per_day"] = vid["viewCount"] / vid["days_since_publish"].replace(0, 1)
vid["like_rate"] = vid["likeCount"] / vid["viewCount"].replace(0, 1)
vid["comment_rate"] = vid["commentCount"] / vid["viewCount"].replace(0, 1)

vid.to_csv(VIDEOS_OUT, index=False)
print("Cleaned channel and video files saved to data/")
