import os
import time
from flask import Flask, jsonify
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
STREAMS_JSON_URL = os.environ.get("STREAMS_JSON_URL", "").strip()
STREAM_RESOLVER_URL = os.environ.get("STREAM_RESOLVER_URL", "").strip()

TMDB_BASE = "https://api.themoviedb.org/3"
IMG_BASE = "https://image.tmdb.org/t/p/w500"

SOURCE_NAME = "Greek TV Shows"

# Genres που αφορούν σειρές μυθοπλασίας -> αποκλείονται αυστηρά
EXCLUDED_SERIES_GENRES = {18, 9648, 80, 10765, 10759, 10762}

# Genres που αφορούν τηλεοπτικές εκπομπές (Reality, Talk, News, Comedy/Satire)
ALLOWED_SHOW_GENRES = {10764, 10767, 10763, 35}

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
        "fallback_cat": "entertainment",
        "include_genres": "10764,10767,35",
        "exclude_genres": "18,9648,80,10765,10759,10762",
    },
    {
        "id": "greek_shows_news",
        "name": "Greek TV Shows - Ενημέρωση",
        "fallback_cat": "news",
        "include_genres": "10763",
        "exclude_genres": "18,9648,80,10765,10759,10762",
    },
    {
        "id": "greek_shows_sports",
        "name": "Greek TV Shows - Αθλητικά",
        "fallback_cat": "sports",
        "include_genres": "",
        "exclude_genres": "18,9648,80,10765,10759,10762",
    },
    {
        "id": "greek_shows_all",
        "name": "Greek TV Shows - Όλες οι Εκπομπές",
        "fallback_cat": "all",
        "include_genres": "10764,10767,10763,35",
        "exclude_genres": "18,9648,80,10765,10759,10762",
    },
]

# Μόνο εκπομπές (όχι σειρές)
SHOWS_CATALOG = [
    {
        "id": "show:mega-kalytera",
        "name": "Καλύτερα δε Γίνεται",
        "channel": "MEGA",
        "category": "entertainment",
        "year": "2024",
        "description": "Ψυχαγωγική εκπομπή με συνεντεύξεις, στήλες και σχολιασμό.",
    },
    {
        "id": "show:ant1-radio-arvyla",
        "name": "Ράδιο Αρβύλα",
        "channel": "ANT1",
        "category": "entertainment",
        "year": "2024",
        "description": "Σατιρική εκπομπή σχολιασμού επικαιρότητας.",
    },
    {
        "id": "show:ant1-to-proino",
        "name": "Το Πρωινό",
        "channel": "ANT1",
        "category": "entertainment",
        "year": "2024",
        "description": "Πρωινή ψυχαγωγική εκπομπή με θέματα επικαιρότητας.",
    },
    {
        "id": "show:alpha-kalytera-xamos",
        "name": "Καλύτερα Χαμός",
        "channel": "Alpha",
        "category": "entertainment",
        "year": "2024",
        "description": "Ψυχαγωγική εκπομπή του Alpha.",
    },
    {
        "id": "show:star-masterchef",
        "name": "MasterChef Greece",
        "channel": "Star",
        "category": "entertainment",
        "year": "2024",
        "description": "Διαγωνισμός μαγειρικής.",
    },
    {
        "id": "show:star-gntm",
        "name": "Greece's Next Top Model",
        "channel": "Star",
        "category": "entertainment",
        "year": "2024",
        "description": "Reality διαγωνισμός μόδας.",
    },
    {
        "id": "show:skai-survivor",
        "name": "Survivor Greece",
        "channel": "ΣΚΑΪ",
        "category": "entertainment",
        "year": "2024",
        "description": "Reality επιβίωσης.",
    },
    {
        "id": "show:ert1-voice",
        "name": "The Voice of Greece",
        "channel": "ΕΡΤ1",
        "category": "entertainment",
        "year": "2024",
        "description": "Μουσική διαγωνιστική εκπομπή.",
    },
    {
        "id": "show:mega-live-news",
        "name": "Live News",
        "channel": "MEGA",
        "category": "news",
        "year": "2024",
        "description": "Ενημερωτική εκπομπή επικαιρότητας.",
    },
    {
        "id": "show:skai-enimerosi",
        "name": "Ενημερωτικές Εκπομπές ΣΚΑΪ",
        "channel": "ΣΚΑΪ",
        "category": "news",
        "year": "2024",
        "description": "Ενημέρωση και αναλύσεις επικαιρότητας.",
    },
    {
        "id": "show:ert1-enimerosi",
        "name": "Ενημέρωση ΕΡΤ / ERTNews",
        "channel": "ΕΡΤ1",
        "category": "news",
        "year": "2024",
        "description": "Ενημερωτικές εκπομπές και δελτία.",
    },
    {
        "id": "show:ert1-athlitiki-kyriaki",
        "name": "Αθλητική Κυριακή",
        "channel": "ΕΡΤ1",
        "category": "sports",
        "year": "2024",
        "description": "Αθλητική εκπομπή με στιγμιότυπα και ρεπορτάζ.",
    },
    {
        "id": "show:ert3-athlitika",
        "name": "Αθλητική Εκπομπή ΕΡΤ3",
        "channel": "ΕΡΤ3",
        "category": "sports",
        "year": "2024",
        "description": "Αθλητική εκπομπή λόγου και ρεπορτάζ.",
    },
    {
        "id": "show:mega-athlitika",
        "name": "Αθλητική Εκπομπή MEGA",
        "channel": "MEGA",
        "category": "sports",
        "year": "2024",
        "description": "Αθλητική εκπομπή και σχολιασμός αγώνων.",
    },
]

# Στατικά άμεσα streams ανά id εκπομπής ή κανάλι (προαιρετικά)
DIRECT_STREAMS = {}
CHANNEL_DIRECT_STREAMS = {}

# Cache για απομακρυσμένο JSON πηγών (STREAMS_JSON_URL)
_REMOTE_STREAMS_CACHE = {"ts": 0.0, "data": {}}
REMOTE_CACHE_TTL = 300  # 5 λεπτά


def get_remote_streams_map():
    if not STREAMS_JSON_URL:
        return {}
    now = time.time()
    if now - _REMOTE_STREAMS_CACHE["ts"] < REMOTE_CACHE_TTL:
        return _REMOTE_STREAMS_CACHE["data"]
    try:
        r = requests.get(STREAMS_JSON_URL, timeout=8)
        r.raise_for_status()
        parsed = r.json()
        if isinstance(parsed, dict):
            _REMOTE_STREAMS_CACHE["ts"] = now
            _REMOTE_STREAMS_CACHE["data"] = parsed
            return parsed
    except requests.RequestException:
        pass
    return _REMOTE_STREAMS_CACHE["data"] or {}


def resolve_via_external_service(payload):
    """Καλεί προαιρετικό resolver/proxy (STREAM_RESOLVER_URL) που επιστρέφει streams."""
    if not STREAM_RESOLVER_URL:
        return []
    try:
        r = requests.get(STREAM_RESOLVER_URL, params=payload, timeout=8)
        r.raise_for_status()
        data = r.json()
        out = []
        for item in data.get("streams") or []:
            if item.get("url") or item.get("ytId"):
                entry = {
                    "name": SOURCE_NAME,
                    "title": item.get("title") or payload.get("title") or "Direct Stream",
                }
                if item.get("ytId"):
                    entry["ytId"] = item["ytId"]
                elif item.get("url"):
                    entry["url"] = item["url"]
                out.append(entry)
        return out
    except requests.RequestException:
        return []


MANIFEST = {
    "id": "org.madre.greektvshows",
    "version": "1.4.0",
    "name": "Greek TV Shows",
    "description": "Ελληνικές τηλεοπτικές εκπομπές (χωρίς σειρές) με πηγή Greek TV Shows",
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


def is_strict_tv_show(item):
    genre_ids = set(item.get("genre_ids") or [])
    if genre_ids & EXCLUDED_SERIES_GENRES:
        return False
    if genre_ids and not (genre_ids & ALLOWED_SHOW_GENRES):
        return False
    title = (item.get("name") or item.get("original_name") or "").lower()
    if any(k in title for k in ["σειρά", "επεισόδιο", "κύκλος"]):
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


def get_matching_shows(fallback_cat, channel_filter, search_query=None):
    matches = []
    for s in SHOWS_CATALOG:
        if fallback_cat != "all" and s["category"] != fallback_cat:
            continue
        if channel_filter and channel_filter != "Όλα τα κανάλια" and s["channel"] != channel_filter:
            continue
        if search_query:
            q = search_query.lower()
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
                v = requests.utils.unquote(v)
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

        if len(metas) < 6 and page == 1:
            fallbacks = get_matching_shows(cat_cfg["fallback_cat"], channel_filter)
            if not fallbacks and channel_filter and channel_filter != "Όλα τα κανάλια":
                fallbacks = get_matching_shows("all", channel_filter)

            for s in fallbacks:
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
                        "id": f"{show['id']}:1:1",
                        "title": "Επεισόδιο 1",
                        "season": 1,
                        "episode": 1,
                    }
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
                "title": "Επεισόδιο 1",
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


def format_direct_stream(entry, default_title):
    item = {
        "name": SOURCE_NAME,
        "title": entry.get("title") or default_title,
    }
    if entry.get("ytId"):
        item["ytId"] = entry["ytId"]
    elif entry.get("url"):
        item["url"] = entry["url"]
    return item


@app.route("/stream/<content_type>/<stream_id>.json")
def stream(content_type, stream_id):
    streams = []
    remote_map = get_remote_streams_map()

    if stream_id.startswith("show:"):
        base_id = stream_id.split(":1:")[0]
        show = next((s for s in SHOWS_CATALOG if s["id"] == base_id), None)
        title_label = f"{show['name']} ({show['channel']})" if show else base_id

        # 1) Στατικά & Remote JSON streams ανά εκπομπή
        for entry in DIRECT_STREAMS.get(base_id, []) + (remote_map.get(base_id) or []):
            if entry.get("url") or entry.get("ytId"):
                streams.append(format_direct_stream(entry, title_label))

        # 2) Streams ανά κανάλι (αν υπάρχουν)
        if show:
            ch = show["channel"]
            for entry in CHANNEL_DIRECT_STREAMS.get(ch, []) + (remote_map.get(f"channel:{ch}") or []):
                if entry.get("url") or entry.get("ytId"):
                    streams.append(format_direct_stream(entry, f"{show['name']} — {ch}"))

            # 3) Δυναμικός resolver (αν έχει οριστεί STREAM_RESOLVER_URL)
            if not streams:
                streams.extend(
                    resolve_via_external_service({
                        "id": base_id,
                        "title": show["name"],
                        "channel": ch,
                    })
                )

    elif stream_id.startswith("tmdb:"):
        parts = stream_id.split(":")
        tmdb_id = parts[1] if len(parts) > 1 else ""
        s_num = parts[2] if len(parts) > 2 else "1"
        ep_num = parts[3] if len(parts) > 3 else "1"

        data = tmdb_get(f"/tv/{tmdb_id}", {"append_to_response": "videos"})
        show_title = data.get("name") or data.get("original_name") or f"TMDB {tmdb_id}"

        yt_videos = [
            v for v in (data.get("videos", {}).get("results") or [])
            if v.get("site") == "YouTube" and v.get("key")
        ]
        for v in yt_videos[:5]:
            streams.append({
                "name": SOURCE_NAME,
                "title": f"{v.get('name') or show_title} (S{s_num}E{ep_num})",
                "ytId": v["key"],
            })

        for entry in DIRECT_STREAMS.get(f"tmdb:{tmdb_id}", []) + (remote_map.get(f"tmdb:{tmdb_id}") or []):
            if entry.get("url") or entry.get("ytId"):
                streams.append(format_direct_stream(entry, f"{show_title} (S{s_num}E{ep_num})"))

        if not streams:
            streams.extend(
                resolve_via_external_service({
                    "id": f"tmdb:{tmdb_id}",
                    "title": show_title,
                    "season": s_num,
                    "episode": ep_num,
                })
            )

    # Κρίσιμο: Αν δεν βρέθηκε άμεσο stream, επιστρέφουμε placeholder stream με name="Greek TV Shows"
    # ώστε το Nuvio να εμφανίζει κανονικά την πηγή Greek TV Shows αντί να την κρύβει.
    if not streams:
        streams.append({
            "name": SOURCE_NAME,
            "title": "Δεν βρέθηκε διαθέσιμο άμεσο stream για αυτή την εκπομπή/επιλογή",
            "url": "https://www.w3.org/2010/05/video/media/vp8.webm",
        })

    return jsonify({"streams": streams})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
