from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import httpx
import re

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TARGET_BASE = "https://7043eb19dc52-greflix.baby-beamup.club"
ADDON_NAME = "Greek TV Shows"

# Λέξεις-κλειδιά και είδη που δείχνουν εκπομπές (ψυχαγωγικές, ενημερωτικές, αθλητικές κ.λπ.)
SHOW_KEYWORDS = {
    "entertainment": [
        "ψυχαγωγ", "reality", "talent", "μαγειρικ", "masterchef", "survivor",
        "voice", "gntm", "αρβύλα", "πρωινό", "καλημέρα", "καλύτερα", "buongiorno",
        "super κατερίνα", "τηλεπαιχνίδι", "τροχός", "chase", "deal", "5x5",
        "rouk zouk", "ζαρίφ", "μούτσιν", "αρναούτογλου", "σάτιρα", "talk show",
        "lifestyle", "fay", "σκορδά", "καινούργιου", "χρηστίδου", "μενεγάκη",
        "αυτοψία", "μεσάνυχτα", "ενώπιος", "ταξιδ", "εικόνες", "happy traveller"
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
    ]
}

# Λέξεις/είδη που δείχνουν σειρές μυθοπλασίας (τις κόβουμε αυστηρά)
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

EXCLUDED_GENRES = {"drama", "δράμα", "mystery", "μυστήριο", "crime", "έγκλημα", "sci-fi", "fantasy", "action", "horror", "romance", "ρομαντική"}


def fix_episodes(obj):
    """Διορθώνει το bug του Nuvio όταν τα επεισόδια έρχονται ως float (π.χ. 1.0)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "episode" and isinstance(v, float):
                obj[k] = int(v)
            else:
                fix_episodes(v)
    elif isinstance(obj, list):
        for item in obj:
            fix_episodes(item)


def is_tv_show(item: dict) -> bool:
    """Ελέγχει αν ένα στοιχείο του καταλόγου είναι εκπομπή και ΟΧΙ σειρά."""
    name = (item.get("name") or "").lower()
    desc = (item.get("description") or "").lower()
    genres = [str(g).lower() for g in (item.get("genres") or item.get("genre") or [])]
    text = f"{name} {desc}"

    # 1. Αν χτυπάει σε blocklist σειρών, κόβεται αμέσως
    if any(b in text for b in SERIES_BLOCKLIST):
        return False

    # 2. Αν έχει ρητά είδος σειράς μυθοπλασίας
    if any(eg in g for g in genres for eg in EXCLUDED_GENRES):
        return False

    # 3. Αν περιέχει λέξη-κλειδί εκπομπής, περνάει σίγουρα
    all_show_words = SHOW_KEYWORDS["entertainment"] + SHOW_KEYWORDS["news"] + SHOW_KEYWORDS["sports"]
    if any(w in text for w in all_show_words):
        return True

    # 4. Έλεγχος μέσω genres αν υπάρχουν
    show_genre_markers = ["reality", "talk", "news", "documentary", "ντοκιμαντέρ", "εκπομπ", "ψυχαγωγ", "ενημερ", "αθλητ", "game show", "τηλεπαιχνίδι", "μαγειρικ"]
    if any(m in g for g in genres for m in show_genre_markers):
        return True

    # Αν αναφέρει ρητά τη λέξη "σειρά" χωρίς "εκπομπή", κόβεται
    if re.search(r"\bσειρά\b", text) and "εκπομπ" not in text:
        return False

    # Αν δεν έχουμε κανένα στοιχείο που να δείχνει εκπομπή, προτιμάμε να το κόψουμε για να μην μπουν σειρές
    return False


def matches_category(item: dict, category: str) -> bool:
    if category == "all":
        return True
    name = (item.get("name") or "").lower()
    desc = (item.get("description") or "").lower()
    genres = " ".join(str(g).lower() for g in (item.get("genres") or []))
    text = f"{name} {desc} {genres}"

    keywords = SHOW_KEYWORDS.get(category, [])
    return any(w in text for w in keywords)


async def fetch_upstream_json(client: httpx.AsyncClient, path: str, query: str = "", headers: dict = None):
    url = f"{TARGET_BASE}/{path.lstrip('/')}"
    if query:
        url += f"?{query}"
    resp = await client.get(url, headers=headers or {})
    resp.raise_for_status()
    data = resp.json()
    fix_episodes(data)
    return data


@app.get("/manifest.json")
async def get_manifest(request: Request):
    headers = {k: v for k, v in request.headers.items() if k.lower() not in ["host", "accept-encoding", "connection"]}
    async with httpx.AsyncClient(timeout=25.0, follow_redirects=True) as client:
        try:
            upstream = await fetch_upstream_json(client, "manifest.json", headers=headers)
        except Exception:
            upstream = {}

    # Διατηρούμε τα idPrefixes και τις επιλογές φίλτρων (κανάλια) του GreFlix ώστε να δουλεύουν τα /meta και /stream
    id_prefixes = upstream.get("idPrefixes") or ["greflix:", "tt", "tmdb:"]
    upstream_catalogs = upstream.get("catalogs") or []

    # Βρίσκουμε τα available channels/options από το upstream manifest (αν υπάρχουν)
    channel_options = ["MEGA", "ANT1", "Alpha", "Star", "ΣΚΑΪ", "OPEN", "ΕΡΤ1", "ΕΡΤ2", "ΕΡΤ3"]
    for c in upstream_catalogs:
        if c.get("type") == "series":
            for ex in c.get("extra", []):
                if ex.get("name") == "genre" and ex.get("options"):
                    channel_options = ex["options"]
                    break
            break

    custom_catalogs = [
        {
            "type": "series",
            "id": "greek_shows_all",
            "name": "Greek TV Shows - Όλες οι Εκπομπές",
            "extra": [
                {"name": "genre", "options": channel_options, "isRequired": False},
                {"name": "search", "isRequired": False},
                {"name": "skip", "isRequired": False},
            ],
        },
        {
            "type": "series",
            "id": "greek_shows_entertainment",
            "name": "Greek TV Shows - Ψυχαγωγικές",
            "extra": [
                {"name": "genre", "options": channel_options, "isRequired": False},
                {"name": "skip", "isRequired": False},
            ],
        },
        {
            "type": "series",
            "id": "greek_shows_news",
            "name": "Greek TV Shows - Ενημερωτικές",
            "extra": [
                {"name": "genre", "options": channel_options, "isRequired": False},
                {"name": "skip", "isRequired": False},
            ],
        },
        {
            "type": "series",
            "id": "greek_shows_sports",
            "name": "Greek TV Shows - Αθλητικές",
            "extra": [
                {"name": "genre", "options": channel_options, "isRequired": False},
                {"name": "skip", "isRequired": False},
            ],
        },
    ]

    return {
        "id": "org.pano.greektvshows",
        "version": "3.0.0",
        "name": ADDON_NAME,
        "description": "Ελληνικές τηλεοπτικές εκπομπές ανά κατηγορία και κανάλι (χωρίς σειρές)",
        "resources": ["catalog", "meta", "stream"],
        "types": ["series"],
        "idPrefixes": id_prefixes,
        "catalogs": custom_catalogs,
    }


@app.get("/catalog/{content_type}/{catalog_id}.json")
@app.get("/catalog/{content_type}/{catalog_id}/{extra_str:path}.json")
async def get_catalog(request: Request, content_type: str, catalog_id: str, extra_str: str = ""):
    if content_type != "series":
        return {"metas": []}

    category_map = {
        "greek_shows_all": "all",
        "greek_shows_entertainment": "entertainment",
        "greek_shows_news": "news",
        "greek_shows_sports": "sports",
    }
    target_category = category_map.get(catalog_id, "all")
    headers = {k: v for k, v in request.headers.items() if k.lower() not in ["host", "accept-encoding", "connection"]}

    async with httpx.AsyncClient(timeout=25.0, follow_redirects=True) as client:
        # Βρίσκουμε το πραγματικό ID του series catalog στο GreFlix
        try:
            manifest_data = await fetch_upstream_json(client, "manifest.json", headers=headers)
            series_cats = [c["id"] for c in manifest_data.get("catalogs", []) if c.get("type") == "series"]
        except Exception:
            series_cats = []

        if not series_cats:
            return {"metas": []}

        collected = []
        seen_ids = set()

        # Τραβάμε από τους series καταλόγους του GreFlix (και επόμενες σελίδες αν χρειαστεί για να γεμίσει η κατηγορία)
        for upstream_cat_id in series_cats[:2]:
            for page_skip in ([0, 20, 40] if not extra_str else [0]):
                if extra_str:
                    upstream_path = f"catalog/series/{upstream_cat_id}/{extra_str}.json"
                elif page_skip > 0:
                    upstream_path = f"catalog/series/{upstream_cat_id}/skip={page_skip}.json"
                else:
                    upstream_path = f"catalog/series/{upstream_cat_id}.json"

                try:
                    cat_data = await fetch_upstream_json(client, upstream_path, request.url.query, headers)
                    for item in cat_data.get("metas", []):
                        item_id = item.get("id")
                        if not item_id or item_id in seen_ids:
                            continue
                        if is_tv_show(item) and matches_category(item, target_category):
                            seen_ids.add(item_id)
                            collected.append(item)
                except Exception:
                    continue

                if len(collected) >= 25:
                    break
            if len(collected) >= 25:
                break

    return {"metas": collected}


@app.get("/stream/{content_type}/{stream_id:path}.json")
async def get_stream(request: Request, content_type: str, stream_id: str):
    headers = {k: v for k, v in request.headers.items() if k.lower() not in ["host", "accept-encoding", "connection"]}
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        try:
            data = await fetch_upstream_json(client, f"stream/{content_type}/{stream_id}.json", request.url.query, headers)
            # Μετονομάζουμε την πηγή σε "Greek TV Shows" διατηρώντας το ακριβές stream URL και τον τίτλο ποιότητας/καναλιού
            for st in data.get("streams", []):
                orig_name = st.get("name", "")
                if orig_name and ADDON_NAME.lower() not in orig_name.lower():
                    st["name"] = f"{ADDON_NAME}\n({orig_name})"
                else:
                    st["name"] = ADDON_NAME
            return data
        except Exception as e:
            return {"streams": [], "error": str(e)}


@app.api_route("/{path_name:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_fallback(request: Request, path_name: str):
    """Όλα τα υπόλοιπα requests (όπως /meta/...) περνάνε κατευθείαν με διόρθωση επεισοδίων."""
    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            url = f"{TARGET_BASE}/{path_name}"
            if request.url.query:
                url += f"?{request.url.query}"

            headers = {k: v for k, v in request.headers.items() if k.lower() not in ["host", "accept-encoding", "connection"]}
            response = await client.request(method=request.method, url=url, headers=headers)

            try:
                data = response.json()
                fix_episodes(data)
                return data
            except Exception:
                resp_headers = dict(response.headers)
                resp_headers.pop("content-encoding", None)
                resp_headers.pop("content-length", None)
                resp_headers.pop("transfer-encoding", None)
                return Response(content=response.content, status_code=response.status_code, headers=resp_headers)

    except Exception as e:
        return {"error": True, "message": f"Proxy upstream error: {str(e)}"}
if __name__ == "__main__":
    import os
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
