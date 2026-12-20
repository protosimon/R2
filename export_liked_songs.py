#!/usr/bin/env python3
"""Export your Spotify Liked Songs to liked_songs.txt and liked_songs.csv.

Credentials are read from the environment:
  SPOTIPY_CLIENT_ID, SPOTIPY_CLIENT_SECRET
"""
import csv
import os
import sys

import spotipy
from spotipy.oauth2 import SpotifyOAuth

REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPE = "user-library-read"


def main():
    client_id = os.environ.get("SPOTIPY_CLIENT_ID")
    client_secret = os.environ.get("SPOTIPY_CLIENT_SECRET")
    missing = [name for name, val in (("SPOTIPY_CLIENT_ID", client_id),
                                      ("SPOTIPY_CLIENT_SECRET", client_secret)) if not val]
    if missing:
        sys.exit(f"Missing environment variable(s): {', '.join(missing)}")

    auth = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=REDIRECT_URI,
        scope=SCOPE,
        open_browser=False,
        cache_path=os.environ.get("SPOTIPY_CACHE_PATH", ".cache"),
    )

    # Non-interactive two-step login:
    #   --url               print the login URL and exit
    #   --redirect <URL>    exchange the pasted redirect URL for a token, then export
    args = sys.argv[1:]
    if args[:1] == ["--url"]:
        print(auth.get_authorize_url())
        return
    if args[:1] == ["--redirect"] and len(args) > 1:
        code = auth.parse_response_code(args[1])
        auth.get_access_token(code, as_dict=False, check_cache=False)

    sp = spotipy.Spotify(auth_manager=auth)

    rows = []
    offset = 0
    while True:
        page = sp.current_user_saved_tracks(limit=50, offset=offset)
        items = page.get("items", [])
        for item in items:
            track = item.get("track") or {}
            if not track:
                continue
            artists = ", ".join(a["name"] for a in track.get("artists", []))
            album = track.get("album") or {}
            rows.append({
                "added_at": item.get("added_at", ""),
                "song": track.get("name", ""),
                "artists": artists,
                "album": album.get("name", ""),
                "release_date": album.get("release_date", ""),
            })
        print(f"Fetched {len(rows)} songs...", flush=True)
        if not page.get("next"):
            break
        offset += 50

    with open("liked_songs.txt", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(f"{r['song']} - {r['artists']}\n")

    with open("liked_songs.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["added_at", "song", "artists", "album", "release_date"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Exported {len(rows)} songs to liked_songs.txt and liked_songs.csv")


if __name__ == "__main__":
    main()
