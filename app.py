import os
from urllib.parse import unquote
from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

GREFLIX_BASE = os.environ.get(
    "GREFLIX_BASE", "https://7043eb19dc52-greflix.baby-beamup.club"
).rstrip("/")
ADDON_NAME = "Greek TV Shows"

# Λέξεις-κλειδιά για εκπομπές (όχι σειρές)
SHOW_KEYWORDS = {
    "entertainment": [
        "ψυχαγωγ", "reality", "talent", "μαγειρικ", "masterchef", "survivor",
        "voice", "gntm", "αρβύλα", "πρωινό", "καλημέρα", "καλύτερα", "buongiorno",
        "super κατερίνα", "τηλεπαιχνίδι", "τροχός", "chase", "deal", "5x5",
        "rouk zouk", "αρναούτογλου", "σάτιρα", "talk show", "lifestyle",
        "ταξιδ", "εικόνες", "happy traveller"
    ],
    "news": [
        "ενημερ", "ειδήσ", "δελτίο", "live news", "σήμερα", "συνδέσεις",
        "ώρα ελλάδος", "κοινωνία ώρα", "καλημέρα ελλάδα", "αταίριαστοι",
        "πίσω από τις γραμμές", "μεγάλη εικόνα", "αντίθεση", "ρεπορτάζ",
        "έρευνα", "πολιτικ", "επικαιρότητα", "αλήθειες με τη ζήνα", "φως στο τούνελ"
    ],
    "sports": [
        "αθλητ", "κυριακή", "μπάλα", "super μπάλα", "κόσμος των σπορ",
        "sport", "ποδόσφαιρ", "μπάσκετ", "euroleague", "super league",
        "ολυμπιακ", "παναθηναϊκ", "αεκ", "παοκ", "αγών", "γήπεδο", "monobala"
    ],
}

SERIES_BLOCKLIST = [
    "δραματική σειρά", "κωμική σειρά", "αστυνομική σειρά", "τηλενουβέλα",
    "ελληνική σειρά", "ξένη σειρά", "μυθοπλασία", "γης της ελιάς",
    "σασμός", "παράδεισος", "ναυάγιο", "μάγισσα", "άγριες μέλισσες",
    "μουρμούρα", "σοϊ σου", "παρά πέντε", "κωνσταντίνου", "ρετιρέ",
    "απαράδεκτοι", "εγκλήματα", "δύο ξένοι", "σαββατογεννημένες",
    "τι ψυχή", "πολυκατοικία", "ευτυχισμένοι μαζί", "50-50", "νησί",
    "μαέστρο", "maestro", "έτερος εγώ", "άγιος παΐσιος", "grand hotel",
    "τιμωρός", "διάφανη αγάπη", "ταμπού", "αρχελάου", "έχω παιδιά"
]

EXCLUDED_GENRES = {
    "drama", "δράμα", "mystery", "μυστήριο", "crime", "έγκλημα",
    "sci-fi", "fantasy", "action", "horror", "romance", "ρομαντική"
}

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


def fix_episodes(obj):
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if k == "episode" and isinstance(v, float):
                obj[k] = int(v)
            else:
                fix_episodes(v)
    elif isinstance(obj, list):
        for item in obj:
            fix_episodes(item)


def is_tv_show(item: dict) -> bool:
    if not isinstance(item, dict):
        return False
    name = (item.get("name") or "").lower()
    desc = (item.get("description") or "").lower()
    genres = [str(g).lower() for g in (item.get("genres") or item.get("genre") or [])]
    text = f"{name} {desc}"

    if any(b in text for b in SERIES_BLOCKLIST):
        return False
    if any(eg in g for g in genres for eg in EXCLUDED_GENRES):
        return False

    all_words = (
        SHOW_KEYWORDS["entertainment"]
        + SHOW_KEYWORDS["news"]
        + SHOW_KEYWORDS["sports"]
    )
    if any(w in text for w in all_words):
        return True

    show_markers = [
        "reality", "talk", "news", "documentary", "ντοκιμαντέρ",
        "εκπομπ", "ψυχαγωγ", "ενημερ", "αθλητ", "game show",
        "τηλεπαιχνίδι", "μαγειρικ"
    ]
    if any(m in g for g in genres for m in show_markers):
        return True

    return False


def matches_category(item: dict, category: str) -> bool:
    if category == "all":
        return True
    name = (item.get("name") or "").lower()
    desc = (item.get("description") or "").lower()
    genres = " ".join(str(g).lower() for g in (item.get("genres") or []))
    text = f"{name} {desc} {genres}"
    return any(w in text for w in SHOW_KEYWORDS.get(category, []))


def greflix_get(path: str, params=None, timeout=20):
    try:
        r = requests.get(f"{GREFLIX_BASE}/{path.lstrip('/')}", params=params, timeout=timeout)
        if r.status_code != 200:
            return None
        data = r.json()
        fix_episodes(data)
        return data
    except Exception:
        return None


@app.route("/manifest.json")
def manifest():
    upstream = greflix_get("manifest.json", timeout=15) or {}
    id_prefixes = upstream.get("idPrefixes") or ["tt", "greflix_ser", "greflix_ser_ep"]

    catalogs = [
        {
            "type": "series",
            "id": "greek_tv_shows_all",
            "name": "Greek TV Shows - Όλες οι Εκπομπές",
            "extra": [
                {"name": "genre", "options": CHANNELS, "isRequired": False},
                {"name": "search", "isRequired": False},
                {"name": "skip", "isRequired": False},
            ],
        },
        {
            "type": "series",
            "id": "greek_tv_shows_entertainment",
            "name": "Greek TV Shows - Ψυχαγωγία & Reality",
            "extra": [
                {"name": "genre", "options": CHANNELS, "isRequired": False},
                {"name": "skip", "isRequired": False},
            ],
        },
        {
            "type": "series",
            "id": "greek_tv_shows_news",
            "name": "Greek TV Shows - Ενημέρωση",
            "extra": [
                {"name": "genre", "options": CHANNELS, "isRequired": False},
                {"name": "skip", "isRequired": False},
            ],
        },
        {
            "type": "series",
            "id": "greek_tv_shows_sports",
            "name": "Greek TV Shows - Αθλητικά",
            "extra": [
                {"name": "genre", "options": CHANNELS, "isRequired": False},
                {"name": "skip", "isRequired": False},
            ],
        },
    ]

    return jsonify({
        "id": "org.pano.greektvshows.resolver",
        "version": "4.0.0",
        "name": ADDON_NAME,
        "description": "Ελληνικές τηλεοπτικές εκπομπές (χωρίς σειρές) με πηγές Greek TV Shows",
        "resources": ["catalog", "meta", "stream"],
        "types": ["series"],
        "idPrefixes": id_prefixes,
        "catalogs": catalogs,
    })


@app.route("/catalog/<content_type>/<catalog_id>.json")
@app.route("/catalog/<content_type>/<catalog_id>/<extra_str>.json")
def catalog(content_type, catalog_id, extra_str=""):
    if content_type != "series":
        return jsonify({"metas": []})

    cat_map = {
        "greek_tv_shows_all": "all",
        "greek_tv_shows_entertainment": "entertainment",
        "greek_tv_shows_news": "news",
        "greek_tv_shows_sports": "sports",
    }
    target_cat = cat_map.get(catalog_id, "all")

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

    manifest_data = greflix_get("manifest.json", timeout=15) or {}
    series_cats = [
        c.get("id") for c in (manifest_data.get("catalogs") or [])
        if c.get("type") == "series" and c.get("id")
    ]

    collected = []
    seen_ids = set()

    for up_cat in series_cats[:3]:
        skips = [skip] if extra_str else [0, 20, 40, 60]
        for s_val in skips:
            parts = []
            if channel_filter and channel_filter != "Όλα τα κανάλια":
                parts.append(f"genre={channel_filter}")
            if search_query:
                parts.append(f"search={search_query}")
            if s_val > 0:
                parts.append(f"skip={s_val}")

            if parts:
                path = f"catalog/series/{up_cat}/{'&'.join(parts)}.json"
            else:
                path = f"catalog/series/{up_cat}.json"

            data = greflix_get(path, timeout=20) or {}
            for item in data.get("metas") or []:
                item_id = item.get("id")
                if not item_id or item_id in seen_ids:
                    continue
                if is_tv_show(item) and matches_category(item, target_cat):
                    seen_ids.add(item_id)
                    collected.append(item)

            if len(collected) >= 30:
                break
        if len(collected) >= 30:
            break

    return jsonify({"metas": collected})


@app.route("/meta/<content_type>/<meta_id>.json")
def meta(content_type, meta_id):
    data = greflix_get(f"meta/{content_type}/{meta_id}.json", timeout=20)
    if not isinstance(data, dict):
        return jsonify({"meta": {}})
    return jsonify(data)


@app.route("/stream/<content_type>/<path:stream_id>.json")
def stream(content_type, stream_id):
    data = greflix_get(f"stream/{content_type}/{stream_id}.json", timeout=25)
    if not isinstance(data, dict):
        return jsonify({"streams": []})

    streams_out = []
    for st in data.get("streams") or []:
        if not isinstance(st, dict):
            continue
        # Κρατάμε μόνο streams που έχουν πραγματικό μέσο αναπαραγωγής (url ή ytId)
        if not (st.get("url") or st.get("ytId")):
            continue
        new_st = dict(st)
        orig_title = st.get("title") or st.get("name") or "Πηγή"
        new_st["name"] = ADDON_NAME
        if st.get("name") and ADDON_NAME.lower() not in str(st.get("name")).lower():
            new_st["title"] = f"{orig_title} ({st.get('name')})"
        streams_out.append(new_st)

    return jsonify({"streams": streams_out})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
