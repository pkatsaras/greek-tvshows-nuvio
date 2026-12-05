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
    "description": "Ελληνικές τηλεοπτικές εκπομπ
