import os
from urllib.parse import quote
from flask import Flask, jsonify
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
TMDB_BASE = "https://api.themoviedb.org/3"
IMG_BASE = "https://image.tmdb.org/t/p/w500"

SOURCE_NAME = "Greek TV Shows"

# Genres που αφορούν κυρίως σειρές μυθοπλασίας / δράμα -> τα κόβουμε
EXCLUDED_SHOW_GENRES = {18, 9648, 80, 10765, 10759}

# Genres που ταιριάζουν σε εκπομπές (Reality, Talk, News, Comedy/Satire)
SHOW_PREFERRED_GENRES = {10764, 10767, 10763, 35}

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
        "exclude_genres": "18,9648,80,10765,10759",
    },
    {
        "id": "greek_shows_news",
        "name": "Greek TV Shows - Ενημέρωση",
        "fallback_cat": "news",
        "include_genres": "10763",
        "exclude_genres": "18,9648,80,10765,10759",
    },
    {
        "id": "greek_shows_sports",
        "name": "Greek TV Shows - Αθλητικά",
        "fallback_cat": "sports",
        "include_genres": "",
        "exclude_genres": "18,9648,80,10765,10759",
    },
    {
        "id": "greek_shows_all",
        "name": "Greek TV Shows - Όλες οι Εκπομπές",
        "fallback_cat": "all",
        "include_genres": "10764,10767,10763,35",
        "exclude_genres": "18,9648,80,10765,10759",
    },
]

# Μόνο τηλεοπτικές εκπομπές (όχι σειρές)
FALLBACK_SHOWS = [
    {
        "id": "fb:mega-kalytera",
        "name": "Καλύτερα δε Γίνεται",
        "channel": "MEGA",
        "category": "entertainment",
        "year": "2024",
        "description": "Ψυχαγωγική εκπομπή με συνεντεύξεις, στήλες και σχολιασμό.",
    },
    {
        "id": "fb:ant1-radio-arvyla",
        "name": "Ράδιο Αρβύλα",
        "channel": "ANT1",
        "category": "entertainment",
        "year": "2024",
        "description": "Σατιρική τηλεοπτική εκπομπή σχολιασμού επικαιρότητας.",
    },
    {
        "id": "fb:ant1-to-proino",
        "name": "Το Πρωινό",
        "channel": "ANT1",
        "category": "entertainment",
        "year": "2024",
        "description": "Πρωινή ψυχαγωγική εκπομπή με θέματα επικαιρότητας και καλεσμένους.",
    },
    {
        "id": "fb:alpha-kalytera-xamos",
        "name": "Καλύτερα Χαμός",
        "channel": "Alpha",
        "category": "entertainment",
        "year": "2024",
        "description": "Ψυχαγωγική εκπομπή του Alpha με συνεντεύξεις και lifestyle.",
    },
    {
        "id": "fb:star-masterchef",
        "name": "MasterChef Greece",
        "channel": "Star",
        "category": "entertainment",
        "year": "2024",
        "description": "Τηλεοπτικός διαγωνισμός μαγειρικής.",
    },
    {
        "id": "fb:star-gntm",
        "name": "Greece's Next Top Model",
        "channel": "Star",
        "category": "entertainment",
        "year": "2024",
        "description": "Reality εκπομπή μόδας και φωτογραφήσεων.",
    },
    {
        "id": "fb:skai-survivor",
        "name": "Survivor Greece",
        "channel": "ΣΚΑΪ",
        "category": "entertainment",
        "year": "2024",
        "description": "Reality επιβίωσης με αγωνίσματα.",
    },
    {
        "id": "fb:ert1-voice",
        "name": "The Voice of Greece",
        "channel": "ΕΡΤ1",
        "category": "entertainment",
        "year": "2024",
        "description": "Μουσική διαγωνιστική εκπομπή τραγουδιού.",
    },
    # Ενημέρωση
    {
        "id": "fb:mega-live-news",
        "name": "Live News",
        "channel": "MEGA",
        "category": "news",
        "year": "2024",
        "description": "Ενημερωτική εκπομπή επικαιρότητας και ρεπορτάζ.",
    },
    {
        "id": "fb:skai-enimerosi",
        "name": "Ενημερωτικές Εκπομπές ΣΚΑΪ",
        "channel": "ΣΚΑΪ",
        "category": "news",
        "year": "2024",
        "description": "Ενημερωτικές εκπομπές και αναλύσεις επικαιρότητας.",
    },
    {
        "id": "fb:ert1-enimerosi",
        "name": "Ενημέρωση ΕΡΤ / ERTNews",
        "channel": "ΕΡΤ1",
        "category": "news",
        "year": "2024",
        "description": "Ενημερωτικές εκπομπές, συνεντεύξεις και ρεπορτάζ.",
    },
    # Αθλητικά
    {
        "id": "fb:ert1-athlitiki-kyriaki",
        "name": "Αθλητική Κυριακή",
        "channel": "ΕΡΤ1",
        "category": "sports",
        "year": "2024",
        "description": "Αθλητική εκπομπή με στιγμιότυπα, ανάλυση και ρεπορτάζ.",
    },
    {
        "id": "fb:ert3-athlitika",
        "name": "Αθλητική Εκπομπή ΕΡΤ3",
        "channel": "ΕΡΤ3",
        "category": "sports",
        "year": "2024",
        "description": "Αθλητική εκπομπή λόγου και ρεπορτάζ.",
    },
    {
        "id": "fb:mega-athlitika",
        "name": "Αθλητική Εκπομπή MEGA",
        "channel": "MEGA",
        "category": "sports",
        "year": "2024",
        "description": "Αθλητική εκπομπή και σχολιασμός αγώνων.",
    },
]

MANIFEST = {
    "id": "org.madre.greektvshows",
    "version": "1.2.0",
    "name": "Greek TV Shows",
    "description": "Ελληνικές τηλεοπτικές εκπομπές (χωρίς σειρές) με πηγή Greek TV Shows",
    "resources": ["catalog", "meta", "stream"],
    "types": ["series"],
    "idPrefixes": ["tmdb:", "fb:"],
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


def is_tv_show_not_series(item):
    genre_ids = set(item.get("genre_ids") or [])
    if genre_ids & EXCLUDED_SHOW_GENRES:
        return False
    # Αν έχει δηλωμένα genres, απαιτούμε να ανήκει σε είδη εκπομπών
    if genre_ids and not (genre_ids & SHOW_PREFERRED_GENRES):
        return False
    title = (item.get("name") or item.get("original_name") or "").lower()
    if "σειρά" in title and "εκπομπή" not in title:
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


def fallback_to_meta_preview(show):
    return {
        "id": show["id"],
        "type": "series",
        "name": f"{show['name']} ({show['channel']})",
        "poster": None,
        "posterShape": "poster",
        "description": show["description"],
        "releaseInfo": show["year"],
    }


def get_matching_fallbacks(fallback_cat, channel_filter, search_query=None):
    matches = []
    for s in FALLBACK_SHOWS:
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
            if x.get("original_language") == "el" and is_tv_show_not_series(x):
                m = to_meta_preview(x)
                seen_names.add(m["name"].lower())
                metas.append(m)

        for fb in get_matching_fallbacks("all", channel_filter, search_query):
            if fb["name"].lower() not in seen_names:
                metas.append(fallback_to_meta_preview(fb))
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
            if is_tv_show_not_series(item):
                m = to_meta_preview(item)
                seen_names.add(m["name"].lower())
                metas.append(m)

        if len(metas) < 6 and page == 1:
            fallbacks = get_matching_fallbacks(cat_cfg["fallback_cat"], channel_filter)
            if not fallbacks and channel_filter and channel_filter != "Όλα τα κανάλια":
                fallbacks = get_matching_fallbacks("all", channel_filter)

            for fb in fallbacks:
                if fb["name"].lower() not in seen_names:
                    metas.append(fallback_to_meta_preview(fb))

    return jsonify({"metas": metas})


@app.route("/meta/<content_type>/<meta_id>.json")
def meta(content_type, meta_id):
    if meta_id.startswith("fb:"):
        show = next((s for s in FALLBACK_SHOWS if s["id"] == meta_id), None)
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
    if not data or not data.get("id"):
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


@app.route("/stream/<content_type>/<stream_id>.json")
def stream(content_type, stream_id):
    streams = []

    if stream_id.startswith("fb:"):
        base_id = stream_id.split(":1:")[0]
        show = next((s for s in FALLBACK_SHOWS if s["id"] == base_id), None)
        query_text = f"{show['name']} {show['channel']}" if show else base_id
        streams.append({
            "name": SOURCE_NAME,
            "title": f"{query_text} — Αναζήτηση επεισοδίου στο YouTube",
            "externalUrl": f"https://www.youtube.com/results?search_query={quote(query_text)}",
        })
        return jsonify({"streams": streams})

    if stream_id.startswith("tmdb:"):
        parts = stream_id.split(":")
        tmdb_id = parts[1] if len(parts) > 1 else ""
        s_num = parts[2] if len(parts) > 2 else "1"
        ep_num = parts[3] if len(parts) > 3 else "1"

        data = tmdb_get(f"/tv/{tmdb_id}", {"append_to_response": "videos"})
        show_title = data.get("name") or data.get("original_name") or f"TMDB {tmdb_id}"

        # Αν υπάρχουν YouTube videos στο TMDB για την εκπομπή, τα επιστρέφουμε ως πηγές Greek TV Shows
        yt_videos = [
            v for v in (data.get("videos", {}).get("results") or [])
            if v.get("site") == "YouTube" and v.get("key")
        ]
        for v in yt_videos[:5]:
            streams.append({
                "name": SOURCE_NAME,
                "title": v.get("name") or f"{show_title} - S{s_num}E{ep_num}",
                "ytId": v["key"],
            })

        # Επιπλέον πηγή Greek TV Shows για το συγκεκριμένο επεισόδιο
        search_q = f"{show_title} επεισόδιο {ep_num}"
        streams.append({
            "name": SOURCE_NAME,
            "title": f"{show_title} (S{s_num}E{ep_num}) — Εύρεση στο YouTube",
            "externalUrl": f"https://www.youtube.com/results?search_query={quote(search_q)}",
        })

    return jsonify({"streams": streams})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
