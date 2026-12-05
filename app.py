import os
import re
from urllib.parse import unquote
from flask import Flask, jsonify
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
TMDB_BASE = "https://api.themoviedb.org/3"
IMG_BASE = "https://image.tmdb.org/t/p/w500"

SOURCE_NAME = "Greek TV Shows"

# Public Piped / Invidious instances για δυναμική εύρεση βίντεο χωρίς έξτρα API key
PIPED_INSTANCES = [
    "https://pipedapi.kavin.rocks",
    "https://pipedapi.adminforge.de",
    "https://api.piped.yt",
]

INVIDIOUS_INSTANCES = [
    "https://inv.nadeko.net",
    "https://invidious.nerdvpn.de",
    "https://yewtu.be",
]

# Αποκλείουμε αυστηρά σειρές μυθοπλασίας, δράμα, animation, παιδικά
EXCLUDED_GENRES = {18, 9648, 80, 10765, 10759, 10762, 10751, 16}

# Κρατάμε μόνο genres εκπομπών (Reality=10764, Talk=10767, News=10763, Comedy=35)
SHOW_GENRES = {10764, 10767, 10763, 35}

CHANNELS = [
    "Όλα τα κανάλια",
    "MEGA",
    "ANT1",
    "Alpha",
    "Star",
    "ΣΚΑΪ",
    "OPEN",
    "ΕΡΤ1",
    "ΕΡΤ2",
    "ΕΡΤ3",
]

NETWORKS = {
    "MEGA": "3127",
    "ANT1": "2384",
    "Alpha": "2828",
    "Star": "2744",
    "ΣΚΑΪ": "3128",
    "OPEN": "3698",
    "ΕΡΤ1": "1163",
    "ΕΡΤ2": "2827",
    "ΕΡΤ3": "2829",
}

CATALOGS = [
    {
        "id": "greek_shows_entertainment",
        "name": "Greek TV Shows - Ψυχαγωγία & Reality",
        "category": "entertainment",
        "include_genres": "10764,10767,35",
        "exclude_genres": "18,9648,80,10765,10759,10762,10751,16",
    },
    {
        "id": "greek_shows_news",
        "name": "Greek TV Shows - Ενημέρωση",
        "category": "news",
        "include_genres": "10763",
        "exclude_genres": "18,9648,80,10765,10759,10762,10751,16",
    },
    {
        "id": "greek_shows_sports",
        "name": "Greek TV Shows - Αθλητικά",
        "category": "sports",
        "include_genres": "10767,10763",
        "exclude_genres": "18,9648,80,10765,10759,10762,10751,16",
    },
    {
        "id": "greek_shows_all",
        "name": "Greek TV Shows - Όλες οι Εκπομπές",
        "category": "all",
        "include_genres": "10764,10767,10763,35",
        "exclude_genres": "18,9648,80,10765,10759,10762,10751,16",
    },
]

# Μόνο τηλεοπτικές εκπομπές (καμία σειρά)
SHOWS_CATALOG = [
    {
        "id": "show:mega-kalytera",
        "name": "Καλύτερα δε Γίνεται",
        "channel": "MEGA",
        "category": "entertainment",
        "year": "2025",
        "description": "Ψυχαγωγική εκπομπή με συνεντεύξεις, στήλες και σχολιασμό.",
    },
    {
        "id": "show:mega-buongiorno",
        "name": "Buongiorno",
        "channel": "MEGA",
        "category": "entertainment",
        "year": "2025",
        "description": "Πρωινή ψυχαγωγική εκπομπή του MEGA.",
    },
    {
        "id": "show:ant1-radio-arvyla",
        "name": "Ράδιο Αρβύλα",
        "channel": "ANT1",
        "category": "entertainment",
        "year": "2025",
        "description": "Σατιρική εκπομπή σχολιασμού επικαιρότητας.",
    },
    {
        "id": "show:ant1-to-proino",
        "name": "Το Πρωινό",
        "channel": "ANT1",
        "category": "entertainment",
        "year": "2025",
        "description": "Πρωινή ψυχαγωγική εκπομπή με θέματα επικαιρότητας.",
    },
    {
        "id": "show:alpha-super-katerina",
        "name": "Super Κατερίνα",
        "channel": "Alpha",
        "category": "entertainment",
        "year": "2025",
        "description": "Πρωινή ψυχαγωγική εκπομπή του Alpha.",
    },
    {
        "id": "show:star-masterchef",
        "name": "MasterChef Greece",
        "channel": "Star",
        "category": "entertainment",
        "year": "2025",
        "description": "Διαγωνισμός μαγειρικής.",
    },
    {
        "id": "show:star-gntm",
        "name": "Greece's Next Top Model",
        "channel": "Star",
        "category": "entertainment",
        "year": "2025",
        "description": "Reality διαγωνισμός μόδας.",
    },
    {
        "id": "show:skai-survivor",
        "name": "Survivor Greece",
        "channel": "ΣΚΑΪ",
        "category": "entertainment",
        "year": "2025",
        "description": "Reality επιβίωσης.",
    },
    {
        "id": "show:ert1-voice",
        "name": "The Voice of Greece",
        "channel": "ΕΡΤ1",
        "category": "entertainment",
        "year": "2025",
        "description": "Μουσική διαγωνιστική εκπομπή.",
    },
    {
        "id": "show:mega-live-news",
        "name": "Live News",
        "channel": "MEGA",
        "category": "news",
        "year": "2025",
        "description": "Ενημερωτική εκπομπή επικαιρότητας.",
    },
    {
        "id": "show:skai-simera",
        "name": "Σήμερα",
        "channel": "ΣΚΑΪ",
        "category": "news",
        "year": "2025",
        "description": "Πρωινή ενημερωτική εκπομπή του ΣΚΑΪ.",
    },
    {
        "id": "show:ert1-syndeseis",
        "name": "Συνδέσεις",
        "channel": "ΕΡΤ1",
        "category": "news",
        "year": "2025",
        "description": "Πρωινή ενημερωτική εκπομπή της ΕΡΤ.",
    },
    {
        "id": "show:ert1-athlitiki-kyriaki",
        "name": "Αθλητική Κυριακή",
        "channel": "ΕΡΤ1",
        "category": "sports",
        "year": "2025",
        "description": "Αθλητική εκπομπή με στιγμιότυπα, ανάλυση και ρεπορτάζ.",
    },
    {
        "id": "show:ert3-o-kosmos-ton-spor",
        "name": "Ο Κόσμος των Σπορ",
        "channel": "ΕΡΤ3",
        "category": "sports",
        "year": "2025",
        "description": "Καθημερινή αθλητική εκπομπή της ΕΡΤ3.",
    },
    {
        "id": "show:mega-super-mpala",
        "name": "Super Μπάλα Live",
        "channel": "MEGA",
        "category": "sports",
        "year": "2025",
        "description": "Αθλητική εκπομπή με σχολιασμό αγώνων.",
    },
]

MANIFEST = {
    "id": "org.greek.tvshows.nuvio",
    "version": "2.0.0",
    "name": "Greek TV Shows",
    "description": "Ελληνικές τηλεοπτικές εκπομπές (χωρίς σειρές) με active resolver",
    "resources": ["catalog", "meta", "stream"],
    "types": ["series"],
    "idPrefixes": ["tmdb:", "show:"],
    "catalogs": [
        {
            "type": "series",
            "id": cat["id"],
            "name": cat["name"],
            "extra": [
                {"name": "genre", "options": CHANNELS, "isRequired": False},
                {"name": "skip", "isRequired": False},
                {"name": "search", "isRequired": False},
            ],
        }
        for cat in CATALOGS
    ],
}


def format_duration(seconds):
    if not seconds or not isinstance(seconds, (int, float)) or seconds <= 0:
        return ""
    mins = int(seconds) // 60
    hrs = mins // 60
    rem = mins % 60
    if hrs > 0:
        return f"{hrs}ω {rem:02d}λ"
    return f"{mins}λ"


def extract_yt_id(url_or_id):
    if not url_or_id:
        return None
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url_or_id):
        return url_or_id
    m = re.search(r"(?:v=|/watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})", url_or_id)
    return m.group(1) if m else None


def search_active_streams(query_text, limit=6):
    """Active resolver: αναζητά πραγματικά playable βίντεο για την εκπομπή."""
    found = []
    seen_ids = set()

    # 1. Δοκιμή μέσω Piped APIs
    for base in PIPED_INSTANCES:
        try:
            r = requests.get(
                f"{base}/search",
                params={"q": query_text, "filter": "videos"},
                timeout=6,
            )
            if r.status_code != 200:
                continue
            items = r.json().get("items") or []
            for it in items:
                vid = extract_yt_id(it.get("url") or "")
                if not vid or vid in seen_ids:
                    continue
                seen_ids.add(vid)
                title = it.get("title") or query_text
                uploader = it.get("uploaderName") or ""
                dur = format_duration(it.get("duration"))
                meta_info = " | ".join(p for p in [uploader, dur] if p)
                found.append({
                    "name": SOURCE_NAME,
                    "title": f"{title}\n{meta_info}" if meta_info else title,
                    "ytId": vid,
                })
                if len(found) >= limit:
                    return found
            if found:
                return found
        except requests.RequestException:
            continue

    # 2. Fallback μέσω Invidious APIs αν το Piped δεν απαντήσει
    for base in INVIDIOUS_INSTANCES:
        try:
            r = requests.get(
                f"{base}/api/v1/search",
                params={"q": query_text, "type": "video"},
                timeout=6,
            )
            if r.status_code != 200:
                continue
            items = r.json() if isinstance(r.json(), list) else []
            for it in items:
                vid = extract_yt_id(it.get("videoId") or "")
                if not vid or vid in seen_ids:
                    continue
                seen_ids.add(vid)
                title = it.get("title") or query_text
                author = it.get("author") or ""
                dur = format_duration(it.get("lengthSeconds"))
                meta_info = " | ".join(p for p in [author, dur] if p)
                found.append({
                    "name": SOURCE_NAME,
                    "title": f"{title}\n{meta_info}" if meta_info else title,
                    "ytId": vid,
                })
                if len(found) >= limit:
                    return found
            if found:
                return found
        except requests.RequestException:
            continue

    return found


def is_strict_tv_show(item):
    raw_genres = item.get("genre_ids")
    if raw_genres is None:
        raw_genres = [g.get("id") for g in (item.get("genres") or []) if isinstance(g, dict)]
    genre_ids = set(raw_genres or [])

    if genre_ids & EXCLUDED_GENRES:
        return False
    if not (genre_ids & SHOW_GENRES):
        return False

    title = (item.get("name") or item.get("original_name") or "").lower()
    overview = (item.get("overview") or "").lower()
    blocked_words = [
        "σειρά",
        "δραματική",
        "κωμική σειρά",
        "τηλενουβέλα",
        "κύκλος",
        "σεζόν",
        "πρωταγωνιστούν",
        "υπόθεση της σειράς",
    ]
    if any(w in title or w in overview for w in blocked_words):
        return False
    return True


def tmdb_get(path, params=None):
    if not TMDB_API_KEY:
        return {}
    q = {"api_key": TMDB_API_KEY, "language": "el-GR"}
    if params:
        q.update(params)
    try:
        r = requests.get(f"{TMDB_BASE}{path}", params=q, timeout=10)
        r.raise_for_status()
        return r.json()
    except requests.RequestException:
        return {}


def to_meta_preview(item):
    poster = f"{IMG_BASE}{item['poster_path']}" if item.get("poster_path") else None
    return {
        "id": f"tmdb:{item['id']}",
        "type": "series",
        "name": item.get("name") or item.get("original_name") or "Χωρίς τίτλο",
        "poster": poster,
        "posterShape": "poster",
        "description": item.get("overview") or "",
        "releaseInfo": (item.get("first_air_date") or "")[:4],
    }


def show_to_meta_preview(show):
    return {
        "id": show["id"],
        "type": "series",
        "name": f"{show['name']} ({show['channel']})",
        "poster": None,
        "posterShape": "poster",
        "description": show["description"],
        "releaseInfo": show["year"],
    }


def get_matching_shows(category, channel_filter, search_query=None):
    matches = []
    for s in SHOWS_CATALOG:
        if category and category != "all" and s["category"] != category:
            continue
        if channel_filter and channel_filter != "Όλα τα κανάλια" and s["channel"] != channel_filter:
            continue
        if search_query:
            q = search_query.lower().strip()
            haystack = f"{s['name']} {s['channel']} {s['description']}".lower()
            if q not in haystack:
                continue
        matches.append(s)
    return matches


@app.route("/manifest.json")
def manifest():
    return jsonify(MANIFEST)


@app.route("/catalog/<content_type>/<catalog_id>.json")
@app.route("/catalog/<content_type>/<catalog_id>/<extra_str>.json")
def catalog(content_type, catalog_id, extra_str=""):
    cat_cfg = next((c for c in CATALOGS if c["id"] == catalog_id), None)
    if not cat_cfg or content_type != "series":
        return jsonify({"metas": []})

    channel_filter = None
    search_query = None
    skip = 0

    if extra_str:
        for part in extra_str.split("&"):
            if "=" in part:
                k, v = part.split("=", 1)
                v = unquote(v)
                if k == "genre":
                    channel_filter = v
                elif k == "search":
                    search_query = v
                elif k == "skip":
                    try:
                        skip = int(v)
                    except ValueError:
                        skip = 0

    page = (skip // 20) + 1
    metas = []
    seen_names = set()

    if search_query:
        data = tmdb_get("/search/tv", {"query": search_query, "page": page})
        for x in data.get("results", []):
            if x.get("original_language") == "el" and is_strict_tv_show(x):
                m = to_meta_preview(x)
                seen_names.add(m["name"].lower())
                metas.append(m)

        for s in get_matching_shows("all", channel_filter, search_query):
            m = show_to_meta_preview(s)
            if m["name"].lower() not in seen_names:
                metas.append(m)
    else:
        params = {
            "with_original_language": "el",
            "sort_by": "popularity.desc",
            "page": page,
        }
        if cat_cfg["include_genres"]:
            params["with_genres"] = cat_cfg["include_genres"]
        if cat_cfg["exclude_genres"]:
            params["without_genres"] = cat_cfg["exclude_genres"]

        net_id = NETWORKS.get(channel_filter or "")
        if net_id:
            params["with_networks"] = net_id

        data = tmdb_get("/discover/tv", params)
        for item in data.get("results", []):
            if is_strict_tv_show(item):
                m = to_meta_preview(item)
                seen_names.add(m["name"].lower())
                metas.append(m)

        if page == 1:
            shows = get_matching_shows(cat_cfg["category"], channel_filter)
            if not shows and channel_filter and channel_filter != "Όλα τα κανάλια":
                shows = get_matching_shows("all", channel_filter)
            if not shows:
                shows = get_matching_shows(cat_cfg["category"], None)

            for s in shows:
                m = show_to_meta_preview(s)
                if m["name"].lower() not in seen_names:
                    metas.append(m)

    return jsonify({"metas": metas})


@app.route("/meta/<content_type>/<meta_id>.json")
def meta(content_type, meta_id):
    if meta_id.startswith("show:"):
        show = next((s for s in SHOWS_CATALOG if s["id"] == meta_id), None)
        if not show:
            return jsonify({"meta": {}})
        return jsonify({
            "meta": {
                "id": show["id"],
                "type": "series",
                "name": f"{show['name']} ({show['channel']})",
                "description": show["description"],
                "genres": [show["channel"], "Ελληνική Εκπομπή"],
                "videos": [
                    {
                        "id": f"{show['id']}:1:{ep}",
                        "title": "Πρόσφατη Εκπομπή / Επεισόδιο" if ep == 1 else f"Εκπομπή #{ep}",
                        "season": 1,
                        "episode": ep,
                    }
                    for ep in range(1, 6)
                ],
            }
        })

    if not meta_id.startswith("tmdb:"):
        return jsonify({"meta": {}})

    tmdb_id = meta_id.split(":", 1)[1]
    data = tmdb_get(f"/tv/{tmdb_id}", {"append_to_response": "videos"})
    if not data or not data.get("id") or not is_strict_tv_show(data):
        return jsonify({"meta": {}})

    poster = f"{IMG_BASE}{data['poster_path']}" if data.get("poster_path") else None
    background = f"{IMG_BASE}{data['backdrop_path']}" if data.get("backdrop_path") else poster

    videos = []
    for season in data.get("seasons", []):
        s_num = season.get("season_number", 0)
        if s_num <= 0:
            continue
        ep_count = season.get("episode_count", 0)
        for ep in range(1, min(ep_count, 20) + 1):
            videos.append({
                "id": f"tmdb:{tmdb_id}:{s_num}:{ep}",
                "title": f"Επεισόδιο {ep}",
                "season": s_num,
                "episode": ep,
            })

    if not videos:
        videos = [
            {
                "id": f"tmdb:{tmdb_id}:1:1",
                "title": "Πρόσφατο Επεισόδιο",
                "season": 1,
                "episode": 1,
            }
        ]

    return jsonify({
        "meta": {
            "id": f"tmdb:{tmdb_id}",
            "type": "series",
            "name": data.get("name") or data.get("original_name") or "Εκπομπή",
            "poster": poster,
            "background": background,
            "description": data.get("overview") or "",
            "genres": [g["name"] for g in data.get("genres", [])],
            "videos": videos,
        }
    })


@app.route("/stream/<content_type>/<stream_id>.json")
def stream(content_type, stream_id):
    streams = []

    if stream_id.startswith("show:"):
        parts = stream_id.split(":")
        base_id = f"{parts[0]}:{parts[1]}" if len(parts) > 1 else stream_id
        ep_num = parts[3] if len(parts) > 3 else "1"
        show = next((s for s in SHOWS_CATALOG if s["id"] == base_id), None)
        if show:
            q = (
                f"{show['name']} {show['channel']} ολόκληρη εκπομπή"
                if ep_num == "1"
                else f"{show['name']} {show['channel']} επεισόδιο {ep_num}"
            )
            streams = search_active_streams(q, limit=6)
            if not streams:
                streams = search_active_streams(f"{show['name']} {show['channel']}", limit=6)

    elif stream_id.startswith("tmdb:"):
        parts = stream_id.split(":")
        tmdb_id = parts[1] if len(parts) > 1 else ""
        s_num = parts[2] if len(parts) > 2 else "1"
        ep_num = parts[3] if len(parts) > 3 else "1"

        data = tmdb_get(f"/tv/{tmdb_id}", {"append_to_response": "videos"})
        show_title = data.get("name") or data.get("original_name") or ""

        if show_title:
            q = (
                f"{show_title} ολόκληρη εκπομπή"
                if ep_num == "1"
                else f"{show_title} επεισόδιο {ep_num}"
            )
            streams = search_active_streams(q, limit=6)
            if not streams:
                streams = search_active_streams(f"{show_title} S{s_num}E{ep_num}", limit=6)

    return jsonify({"streams": streams})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
