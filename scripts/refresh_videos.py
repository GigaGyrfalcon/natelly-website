"""Refresh Eleventy's video data from the channel's public Atom feed."""

import json
import os
import re
import time
from datetime import datetime
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree

CHANNEL = "UCAm-gOBmmzwMddO3JXKGZHA"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"
PUBLISHED = "https://natelly.com/videos.json"
DATA = Path(__file__).resolve().parents[1] / "src/_data/videos.json"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def latest_videos(xml):
    uploads = {}
    for entry in ElementTree.fromstring(xml).findall("a:entry", NS):
        if entry.findtext("yt:channelId", namespaces=NS) != CHANNEL:
            continue
        video_id = entry.findtext("yt:videoId", "", NS)
        title = entry.findtext("a:title", "", NS).strip()
        if not VIDEO_ID.fullmatch(video_id) or not title:
            continue
        timestamp = entry.findtext("a:published", "", NS)
        published = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        short = any("/shorts/" in link.get("href", "") for link in entry.findall("a:link", NS))
        uploads[video_id] = (published, {"id": video_id, "title": title, "short": short})
    if not uploads:
        raise ValueError("No valid Natelly Animations uploads in feed")
    newest = sorted(uploads.values(), key=lambda item: item[0], reverse=True)
    return [video for _, video in newest[:3]]


def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=15) as response:
                return response.read()
        except (OSError, HTTPException):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def published_videos():
    videos = json.loads(fetch(PUBLISHED))
    if not isinstance(videos, list) or not 1 <= len(videos) <= 3 or not all(
        isinstance(video, dict)
        and isinstance(video.get("id"), str) and VIDEO_ID.fullmatch(video["id"])
        and isinstance(video.get("title"), str)
        and isinstance(video.get("short"), bool)
        for video in videos
    ):
        raise ValueError("Invalid published video list")
    return videos


def main():
    scheduled = os.getenv("GITHUB_EVENT_NAME") == "schedule"
    try:
        videos = latest_videos(fetch(FEED))
    except (OSError, HTTPException, ValueError, ElementTree.ParseError) as error:
        # A failed scheduled check must leave the current deployment untouched.
        if scheduled or not os.getenv("GITHUB_ACTIONS"):
            raise
        print(f"::warning::YouTube unavailable ({error}). Keeping published videos.")
        videos = None

    previous = None
    if scheduled or videos is None:
        try:
            previous = published_videos()
        except (OSError, HTTPException, ValueError) as error:
            print(f"::warning::Cannot read published video list ({error}).")

    if videos is not None or previous:
        DATA.write_text(json.dumps(videos or previous, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if os.getenv("GITHUB_OUTPUT"):
        deploy = not scheduled or videos != previous
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print(f"deploy={str(deploy).lower()}", file=output)


if __name__ == "__main__":
    main()
