"""YouTube direct, through yt-dlp. Free. No connector.

PRIVACY RULES (MAX DECIDED Nov 19, 2026), enforced here in code:
  - Only runs on a cloud server. On anyone's own computer it refuses, so YouTube never sees Max's IP.
  - Never signs in. Never loads cookies or a browser profile. Nothing ties a request to an account.
"""
import os, re, json, time, statistics, urllib.parse, urllib.request, concurrent.futures as cf
from . import store, rule

SP = {  # YouTube search filters
    "views": "CAM%3D",              # sort by view count, any date
    "views_year": "CAMSBAgFEAE%3D",   # videos from this year, sort by view count
    "views_month": "CAMSBAgEEAE%3D",  # videos from this month, sort by view count
    "relevance": "EgIQAQ%3D%3D",    # videos only
}
BANNED_OPTS = ("cookiefile", "cookiesfrombrowser", "username", "password", "netrc", "usenetrc")


class NotCloud(RuntimeError):
    pass


def guard():
    if not any(k.startswith("CLAUDE_CODE_REMOTE") for k in os.environ):
        raise NotCloud("Radar only searches YouTube from a cloud session, so YouTube never sees Max's own IP. "
                       "This is not a cloud session, so YouTube-direct is switched off here.")


CLIENTS = [None, "tv", None, "web_embedded", None, "mweb"]   # tried in order; all signed out
ORIGINAL_TEXT = ("web_embedded", "mweb", "web_safari")       # these give the creator's own title; the others may translate it


def _ydl(flat=False, playlistend=None, client=None):
    guard()
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "ignore_no_formats_error": True,
            "socket_timeout": 20, "retries": 2, "extractor_retries": 2, "noprogress": True,
            "cachedir": False, "ignoreerrors": False,
            "extractor_args": {"youtube": {"skip": ["hls", "dash", "translated_subs"]}}}
    if flat:
        opts["extract_flat"] = True
    if playlistend:
        opts["playlistend"] = playlistend
    if client:
        opts["extractor_args"] = {"youtube": {"skip": ["hls", "dash", "translated_subs"], "player_client": [client]}}
    assert not any(k in opts for k in BANNED_OPTS)
    return yt_dlp.YoutubeDL(opts)


EN_WORDS = set("the and you your this that with for what why how are is to of in on i my we our it from can will have has not if".split())

CLEAR_EN = set("the this your you how what why and with that it's".split())     # words other languages do not use in titles


def original_audio(info):
    """The audio track YouTube itself marks as the original. Dubbed videos carry many tracks, and
    info["language"] can name a dub, so it only counts when there is one track or one is marked original."""
    langs, orig = set(), None
    for f in info.get("formats") or []:
        if f.get("acodec") in (None, "none") or not f.get("language"):
            continue
        langs.add(f["language"])
        if "original" in (f.get("format_note") or "").lower() or (f.get("language_preference") or -1) >= 10:
            orig = f["language"]
    if orig:
        return orig
    if len(langs) == 1:
        return langs.pop()
    return info.get("language") if not langs and len(_orig_captions(info)) < 2 else None


def _orig_captions(info):
    """Languages YouTube heard. A dubbed video lists one per dub, alphabetically, so more than one proves nothing."""
    return [k[:-5] for k in (info.get("automatic_captions") or {}) if k.endswith("-orig")]


def _short(lang):
    return "en" if lang.lower().startswith("en") else lang.lower().split("-")[0]


def strong_language(info):
    """(language, note) from evidence that cannot be a dub, or None."""
    lang = original_audio(info)
    if lang:
        return _short(lang), f"audio language {lang}"
    orig = _orig_captions(info)
    if len(orig) == 1:
        return _short(orig[0]), f"speech recognised as {orig[0]}"
    return None


def detect_language(info):
    """From YouTube's own data, never from the title a search tool returned (YouTube auto-translates titles).
    Best evidence first: the original audio track, the speech-recognition language, then the creator's own words."""
    strong = strong_language(info)
    if strong:
        return strong
    orig = _orig_captions(info)
    if orig and not any(o.lower().startswith("en") for o in orig):
        return "xx", "dubbed video with no English track"
    title, desc = info.get("title") or "", (info.get("description") or "")[:800]
    letters = [c for c in f"{title} {desc}" if c.isalpha()]
    if letters:
        non_latin = sum(1 for c in letters if ord(c) > 0x24F) / len(letters)
        if non_latin > 0.2:
            return "xx", f"{non_latin:.0%} non-Latin letters in title and description"
    dw = re.findall(r"[a-zA-Z\u00c0-\u00ff']+", desc.lower())
    if len(dw) >= 20:
        share = sum(1 for w in dw if w in EN_WORDS) / len(dw)
        plain = set(re.findall(r"[a-z']+", title.lower().replace("\u2019", "'")))
        if share < 0.10 and info.get("_original_text") and plain & CLEAR_EN:
            return "en", "description is mostly links or keywords; the creator's own title is in English"
        if share < 0.10:
            return "xx", f"the creator's description is not English ({share:.0%} common English words)"
        if len(orig) > 1 and not info.get("_original_text"):
            return "unknown", "dubbed video, and YouTube only gave a possibly translated description"
        if len(orig) > 1:
            tw = re.findall(r"[a-z\u00c0-\u00ff']+", title.lower())
            if not any(w in EN_WORDS for w in tw):
                return "unknown", "dubbed video, and the creator's own title does not read as English"
            return "en", "dubbed video, original track not given by YouTube; the creator's own title and description are in English"
        return "en", "audio language not given by YouTube; the creator's description is in English"
    return "unknown", "YouTube gave no audio language and the description is too short to tell"


def _one(vid):
    """One video, signed out. If YouTube limits one client for this server, the next client is tried.
    The default client is the only one that marks the original audio track, and it sometimes comes back empty,
    so it gets a second and third try before the language is judged from the creator's own words."""
    url = f"https://www.youtube.com/watch?v={vid}"
    last, best, strong, weak = None, None, None, None
    for client in CLIENTS:
        try:
            with _ydl(client=client) as y:
                info = y.extract_info(url, download=False)
            if info.get("view_count") is None and not (info.get("channel") or info.get("uploader")):
                if not exists(vid):
                    return {"id": vid, "status": "gone", "error": "YouTube has no video with this id"}
                last = "empty result"
                continue
            info["_original_text"] = client in ORIGINAL_TEXT
            strong = strong or strong_language(info)
            guess = detect_language(info)
            if weak is None or info["_original_text"] or weak[0] == "unknown":
                weak = guess if guess[0] != "unknown" or weak is None else weak
            res = {"id": vid, "status": "ok", "title": info.get("title"), "views": info.get("view_count"),
                   "duration_s": info.get("duration"), "upload_date": store.norm_date(info.get("upload_date")),
                   "channel": info.get("channel") or info.get("uploader"), "channel_id": info.get("channel_id"),
                   "handle": info.get("uploader_id"), "subs": info.get("channel_follower_count"),
                   "live": 1 if info.get("live_status") in ("was_live", "is_live", "post_live", "is_upcoming") else 0}
            if best is None or sum(v is not None for v in res.values()) > sum(v is not None for v in best.values()):
                best = res
            elif info["_original_text"] and res["title"]:
                best["title"] = res["title"]        # the creator's own title, never YouTube's translation
            if strong and best["duration_s"] and best["views"] is not None and best["upload_date"]:
                break
        except NotCloud:
            raise
        except Exception as e:
            last = str(e)
            low = last.lower()
            if any(p in low for p in ("private video", "video unavailable", "has been removed", "terminated", "not available", "does not exist", "members-only")):
                return {"id": vid, "status": "gone", "error": last[:200]}
            time.sleep(1)
    if best and best["duration_s"] and best["views"] is not None and best["upload_date"]:
        best["language"], best["lang_note"] = strong or weak
        return best
    return {"id": vid, "status": "error", "error": (last or "YouTube returned partial data on every signed-out route")[:200]}


def verify_many(ids, threads=6, max_age_h=0, deadline=None):
    """Check every id on YouTube and write the real title, views, duration, date and channel to memory.
    Returns {id: status}. A made-up id comes back 'gone' and can never become a card."""
    guard()
    con = store.db()
    todo, out = [], {}
    for vid in dict.fromkeys(ids):
        r = con.execute("SELECT yt_status, yt_checked_at FROM videos WHERE id=?", (vid,)).fetchone()
        if r and max_age_h and r["yt_status"] in ("ok", "gone") and r["yt_checked_at"] and time.time() - r["yt_checked_at"] < max_age_h * 3600:
            out[vid] = r["yt_status"]
        else:
            todo.append(vid)
    con.close()
    with cf.ThreadPoolExecutor(threads) as ex:
        futs = {ex.submit(_one, v): v for v in todo}
        for f in cf.as_completed(futs):
            res = f.result()
            _write(res)
            out[res["id"]] = res["status"]
            if deadline and time.time() > deadline:
                for g in futs:
                    g.cancel()
                break
    for v in todo:
        out.setdefault(v, "error")
    # second look, a few at a time, at anything YouTube answered only partly under load, and at dubbed videos
    # whose original track it held back
    con = store.db()
    again = [r["id"] for r in con.execute(f"SELECT id FROM videos WHERE id IN ({','.join('?' * len(todo))}) AND (yt_status='error' OR (yt_status='ok' AND (lang_note LIKE 'dubbed video%' OR lang_note LIKE 'the creator''s description is not%')))", todo)] if todo else []
    con.close()
    if again and not (deadline and time.time() > deadline):
        with cf.ThreadPoolExecutor(3) as ex:
            for res in ex.map(lambda v: None if deadline and time.time() > deadline else _one(v), again[:40]):
                if res and res["status"] != "error":
                    _write(res)
                    out[res["id"]] = res["status"]
    return out


def _write(res):
    con = store.db()
    vid = res["id"]
    if not con.execute("SELECT 1 FROM videos WHERE id=?", (vid,)).fetchone():
        con.execute("INSERT INTO videos(id, created_at) VALUES(?,?)", (vid, time.time()))
    if res["status"] == "ok":
        con.execute("UPDATE videos SET title=?, views=?, duration_s=?, upload_date=?, channel=?, channel_id=?, handle=?, subs=COALESCE(?,subs),"
                    " language=?, lang_note=?, live=?, yt_status='ok', yt_checked_at=? WHERE id=?",
                    (res["title"], res["views"], res["duration_s"], res["upload_date"], res["channel"], res["channel_id"], res["handle"],
                     res["subs"], res["language"], res["lang_note"], res["live"], time.time(), vid))
        if res["views"] is not None:
            con.execute("INSERT INTO snapshots(video_id,ts,views,source) VALUES(?,?,?,'youtube')", (vid, time.time(), res["views"]))
    else:
        con.execute("UPDATE videos SET yt_status=?, yt_checked_at=?, lang_note=? WHERE id=?", (res["status"], time.time(), res.get("error"), vid))
    con.commit()
    con.close()


def exists(vid):
    """Cheap check that a video id is real."""
    guard()
    try:
        u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}", safe="")
        return urllib.request.urlopen(u, timeout=10).status == 200
    except Exception:
        return False


def search(query, mode="views", depth=40):
    """YouTube's own search. Returns flat entries: id, title, views, duration_s, channel, channel_id."""
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query) + "&sp=" + SP[mode]
    try:
        with _ydl(flat=True, playlistend=depth) as y:
            d = y.extract_info(url, download=False)
    except NotCloud:
        raise
    except Exception as e:
        return [], str(e)[:200]
    rows = []
    for e in (d.get("entries") or []):
        if not e or not e.get("id") or len(e["id"]) != 11:
            continue
        rows.append({"id": e["id"], "title": e.get("title"), "views": e.get("view_count"), "duration_s": int(e["duration"]) if e.get("duration") else None,
                     "channel": e.get("channel") or e.get("uploader"), "channel_id": e.get("channel_id"), "tool": None})
    return rows, None


def fetch_uploads(key, n=31):
    """Network only, no database: safe to run in threads. key is a UC id or @handle."""
    url = f"https://www.youtube.com/channel/{key}/videos" if key.startswith("UC") else f"https://www.youtube.com/{key if key.startswith('@') else '@' + key}/videos"
    try:
        with _ydl(flat=True, playlistend=n) as y:
            d = y.extract_info(url, download=False)
    except NotCloud:
        raise
    except Exception:
        return None
    return [{"id": e["id"], "title": e.get("title"), "views": e.get("view_count"), "duration_s": int(e["duration"]) if e.get("duration") else None}
            for e in (d.get("entries") or []) if e and e.get("id")]


def uploads_many(want, threads=10, max_age_h=24, deadline=None):
    """want: {channel key: how many uploads}. Reads the day-old cache, fetches the rest in threads, writes in one place.
    Returns {key: [uploads]}; a key that could not be read is missing."""
    guard()
    con = store.db()
    out, todo = {}, []
    for key, n in want.items():
        rows = con.execute("SELECT video_id id, title, views, duration_s, ts FROM uploads WHERE channel_key=? ORDER BY pos", (key,)).fetchall()
        if rows and time.time() - rows[0]["ts"] < max_age_h * 3600 and len(rows) >= min(n, 25):
            out[key] = [dict(r) for r in rows]
        else:
            todo.append((key, n))
    con.close()
    got = {}
    ex = cf.ThreadPoolExecutor(threads)
    futs = {ex.submit(fetch_uploads, k, n): k for k, n in todo}
    try:
        for f in cf.as_completed(futs, timeout=max(5, deadline - time.time()) if deadline else None):
            got[futs[f]] = f.result()
    except cf.TimeoutError:
        pass
    ex.shutdown(wait=False, cancel_futures=True)
    con = store.db()
    for key, rows in got.items():
        if rows is None:
            continue
        con.execute("DELETE FROM uploads WHERE channel_key=?", (key,))
        for i, r in enumerate(rows):
            con.execute("INSERT OR REPLACE INTO uploads(channel_key,video_id,title,views,duration_s,pos,ts) VALUES(?,?,?,?,?,?,?)",
                        (key, r["id"], r["title"], r["views"], r["duration_s"], i, time.time()))
        out[key] = rows
    con.commit()
    con.close()
    return out


def recent30(vid, views, ups):
    """views / median views of the channel's last 30 other uploads. None when the channel has under 10 others."""
    others = [u["views"] for u in (ups or []) if u["id"] != vid and u.get("views")]
    if len(others) < 10 or not views:
        return None
    med = statistics.median(others[:30])
    return round(views / med, 2) if med else None


def add_recent30(ids, threads=8, deadline=None):
    """Work out recent-30 for these videos and save it as a multiplier. Channel lists are fetched once each."""
    guard()
    if not ids:
        return 0
    con = store.db()
    vids = [dict(r) for r in con.execute(f"SELECT id, views, channel_id FROM videos WHERE id IN ({','.join('?' * len(ids))})", list(ids))]
    con.close()
    ups = uploads_many({v["channel_id"]: 31 for v in vids if v["channel_id"]}, threads, deadline=deadline)
    con = store.db()
    n = 0
    for v in vids:
        m = recent30(v["id"], v["views"], ups.get(v["channel_id"]))
        if m is not None:
            con.execute("INSERT OR REPLACE INTO multipliers(video_id,tool,value,seen_at,run) VALUES(?,?,?,?,?)", (v["id"], "recent30", m, time.time(), store.active_run()))
            n += 1
    con.commit()
    con.close()
    return n
