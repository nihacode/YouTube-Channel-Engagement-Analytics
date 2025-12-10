# src/yt_collect.py
"""
Main data collection pipeline (channel-level + video-level).
Usage:
  YOUTUBE_API_KEY=your_key python src/yt_collect.py --max-channels 10 --max-videos 20
"""

import os
import time
import argparse
from googleapiclient.discovery import build
import pandas as pd
from tqdm import tqdm
from utils import chunked, safe_execute

# Configuration (customize)
SEED_CHANNELS = {
    "gaming": ["UC-lHJZR3Gqxm24_Vd_AJ5Yw"],  # example: PewDiePie (channel id)
    "tech": ["UCBJycsmduvYEL83R_U4JriQ"],   # example: MKBHD
    "vlogging": []
}
GENRE_QUERIES = {
    "gaming": ["gameplay", "lets play"],
    "tech": ["tech review", "gadgets"],
    "vlogging": ["vlog", "daily vlog"]
}

MAX_CHANNELS_PER_GENRE = 30
MAX_VIDEOS_PER_CHANNEL = 50

CHANNELS_OUT = "data/youtube_channels.csv"
VIDEOS_OUT = "data/youtube_videos.csv"

API_KEY_ENV = "YOUTUBE_API_KEY"


def build_youtube(api_key):
    return build("youtube", "v3", developerKey=api_key)


def find_channel_id_by_username(youtube, username):
    try:
        req = youtube.channels().list(part="id", forUsername=username)
        res = safe_execute(req)
        items = res.get("items", [])
        if items:
            return items[0]["id"]
    except Exception:
        return None
    return None


def search_channels(youtube, query, max_results=20):
    results = []
    try:
        req = youtube.search().list(
            part="snippet",
            q=query,
            type="channel",
            maxResults=min(50, max_results)
        )
        res = safe_execute(req)
        for it in res.get("items", []):
            results.append({
                "channelId": it["id"]["channelId"],
                "title": it["snippet"]["channelTitle"]
            })
    except Exception:
        pass
    return results


def get_channel_details(youtube, channel_ids):
    out = []
    for chunk in chunked(channel_ids, 50):
        req = youtube.channels().list(
            part="snippet,statistics,contentDetails",
            id=",".join(chunk),
            maxResults=50
        )
        res = safe_execute(req)
        for item in res.get("items", []):
            stats = item.get("statistics", {})
            snippet = item.get("snippet", {})
            cd = item.get("contentDetails", {})
            out.append({
                "channelId": item.get("id"),
                "title": snippet.get("title"),
                "description": snippet.get("description"),
                "publishedAt": snippet.get("publishedAt"),
                "country": snippet.get("country"),
                "viewCount": int(stats.get("viewCount", 0)),
                "subscriberCount": int(stats.get("subscriberCount", 0)) if stats.get("subscriberCount") is not None else None,
                "videoCount": int(stats.get("videoCount", 0)),
                "uploadsPlaylistId": cd.get("relatedPlaylists", {}).get("uploads")
            })
        time.sleep(0.2)
    return out


def get_videos_from_playlist(youtube, playlist_id, max_items=50):
    videos = []
    next_page_token = None
    fetched = 0
    while fetched < max_items:
        req = youtube.playlistItems().list(
            part="contentDetails,snippet",
            playlistId=playlist_id,
            maxResults=min(50, max_items - fetched),
            pageToken=next_page_token
        )
        res = safe_execute(req)
        items = res.get("items", [])
        for it in items:
            videos.append({
                "videoId": it["contentDetails"]["videoId"],
                "publishedAt": it["contentDetails"].get("videoPublishedAt"),
                "title": it["snippet"].get("title")
            })
        fetched += len(items)
        next_page_token = res.get("nextPageToken")
        if not next_page_token:
            break
        time.sleep(0.1)
    return videos


def get_video_stats(youtube, video_ids):
    out = []
    for chunk in chunked(video_ids, 50):
        req = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(chunk),
            maxResults=50
        )
        res = safe_execute(req)
        for it in res.get("items", []):
            stats = it.get("statistics", {})
            snip = it.get("snippet", {})
            cd = it.get("contentDetails", {})
            out.append({
                "videoId": it.get("id"),
                "title": snip.get("title"),
                "publishedAt": snip.get("publishedAt"),
                "duration": cd.get("duration"),
                "viewCount": int(stats.get("viewCount", 0)),
                "likeCount": int(stats.get("likeCount", 0)) if stats.get("likeCount") is not None else None,
                "commentCount": int(stats.get("commentCount", 0)) if stats.get("commentCount") is not None else None,
                "tags": "|".join(snip.get("tags", [])) if snip.get("tags") else None,
                "categoryId": snip.get("categoryId")
            })
        time.sleep(0.2)
    return out


def main(max_channels_per_genre=MAX_CHANNELS_PER_GENRE, max_videos_per_channel=MAX_VIDEOS_PER_CHANNEL):
    api_key = os.getenv(API_KEY_ENV)
    if not api_key:
        raise RuntimeError(f"Set environment variable {API_KEY_ENV} with your YouTube API key")

    youtube = build_youtube(api_key)

    discovered = []
    for genre, seeds in SEED_CHANNELS.items():
        ids = []
        for s in seeds:
            if s.startswith("UC"):
                ids.append(s)
            else:
                resolved = find_channel_id_by_username(youtube, s)
                if resolved:
                    ids.append(resolved)

        if len(ids) < max_channels_per_genre:
            queries = GENRE_QUERIES.get(genre, [])
            for q in queries:
                search_res = search_channels(youtube, q, max_results=max(5, max_channels_per_genre // max(1, len(queries))))
                for r in search_res:
                    ids.append(r["channelId"])
                    if len(ids) >= max_channels_per_genre:
                        break
                if len(ids) >= max_channels_per_genre:
                    break

        ids = list(dict.fromkeys(ids))[:max_channels_per_genre]
        for cid in ids:
            discovered.append({"channelId": cid, "genre": genre})

    channel_ids = [c["channelId"] for c in discovered]
    print(f"Total channels discovered: {len(channel_ids)}")

    channels = get_channel_details(youtube, channel_ids)
    channels_df = pd.DataFrame(channels)
    os.makedirs("data", exist_ok=True)
    channels_df.to_csv(CHANNELS_OUT, index=False)
    print(f"Saved channels to {CHANNELS_OUT}")

    all_videos = []
    for ch in tqdm(channels, desc="channels"):
        upl = ch.get("uploadsPlaylistId")
        if not upl:
            continue
        vids = get_videos_from_playlist(youtube, upl, max_items=max_videos_per_channel)
        if not vids:
            continue
        video_ids = [v["videoId"] for v in vids]
        vid_stats = get_video_stats(youtube, video_ids)
        for v in vid_stats:
            v["channelId"] = ch["channelId"]
            v["channelTitle"] = ch.get("title")
        all_videos.extend(vid_stats)

    videos_df = pd.DataFrame(all_videos)
    videos_df.to_csv(VIDEOS_OUT, index=False)
    print(f"Saved videos to {VIDEOS_OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-channels", type=int, default=MAX_CHANNELS_PER_GENRE)
    parser.add_argument("--max-videos", type=int, default=MAX_VIDEOS_PER_CHANNEL)
    args = parser.parse_args()
    main(args.max_channels, args.max_videos)
