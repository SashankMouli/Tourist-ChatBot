from flask import Flask, request, jsonify
from flask_cors import CORS
from sentence_transformers import SentenceTransformer, util
import pandas as pd
from tqdm import tqdm
import re
import requests
from functools import lru_cache
from urllib.parse import quote

app = Flask(__name__)
CORS(app)

API_USER_AGENT = "TourismAI-Chatbot/1.0"
API_TIMEOUT = 25
LIST_PLACES_PATTERNS = re.compile(
    r"(all|list|every|top|main|popular|best|show me|what are|name).{0,40}"
    r"(tourist|attraction|place|spot|destination|sight|see in|visit in|places in)",
    re.IGNORECASE,
)
CITY_IN_QUESTION = re.compile(
    r"\b(?:in|at|about|for|visit|explore|help(?:\s+me)?\s+with)\s+"
    r"([A-Za-z][A-Za-z\s\-]{2,40}?)(?:\?|$|,|\.)",
    re.IGNORECASE,
)


def is_list_places_query(user_question):
    if LIST_PLACES_PATTERNS.search(user_question):
        return True
    return bool(
        re.search(
            r"\b(tourist places|tourist spots|attractions|places to visit)\s+in\b",
            user_question,
            re.IGNORECASE,
        )
    )


@lru_cache(maxsize=64)
def geocode_place(name):
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": name, "format": "json", "limit": 1},
            headers={"User-Agent": API_USER_AGENT},
            timeout=API_TIMEOUT,
        )
        response.raise_for_status()
        results = response.json()
        if not results:
            return None
        item = results[0]
        return float(item["lat"]), float(item["lon"]), item.get("display_name", name)
    except (requests.RequestException, KeyError, ValueError, TypeError) as exc:
        print(f"Geocode error: {exc}")
        return None


@lru_cache(maxsize=64)
def fetch_osm_attractions(city, limit=18):
    geo = geocode_place(city)
    if not geo:
        return []
    lat, lon, _ = geo
    query = (
        f"[out:json][timeout:25];"
        f"("
        f'node["tourism"](around:25000,{lat},{lon});'
        f'way["tourism"](around:25000,{lat},{lon});'
        f'node["historic"](around:25000,{lat},{lon});'
        f'way["historic"](around:25000,{lat},{lon});'
        f");"
        f"out center {limit * 2};"
    )
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data={"data": query},
            headers={"User-Agent": API_USER_AGENT},
            timeout=API_TIMEOUT,
        )
        response.raise_for_status()
        elements = response.json().get("elements", [])
    except requests.RequestException as exc:
        print(f"Overpass error: {exc}")
        return []

    places, seen = [], set()
    for element in elements:
        tags = element.get("tags") or {}
        name = tags.get("name") or tags.get("name:en")
        if not name:
            continue
        key = name.lower().strip()
        if key in seen:
            continue
        seen.add(key)
        kind = (tags.get("tourism") or tags.get("historic") or "attraction").replace("_", " ")
        if kind in ("hotel", "hostel", "guest house", "motel", "apartment"):
            continue
        places.append({"name": name.strip(), "kind": kind})
        if len(places) >= limit:
            break
    return places


@lru_cache(maxsize=128)
def wikipedia_intro(topic):
    try:
        slug = quote(topic.replace(" ", "_"))
        response = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}",
            headers={"User-Agent": API_USER_AGENT},
            timeout=API_TIMEOUT,
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        data = response.json()
        if data.get("type") == "disambiguation":
            return None
        return data.get("extract")
    except requests.RequestException:
        return None


def wiki_search(query):
    try:
        response = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json",
                "srlimit": 1,
            },
            headers={"User-Agent": API_USER_AGENT},
            timeout=API_TIMEOUT,
        )
        response.raise_for_status()
        hits = response.json().get("query", {}).get("search", [])
        return wikipedia_intro(hits[0]["title"]) if hits else None
    except requests.RequestException:
        return None


def get_live_attractions(city, limit=18):
    places = fetch_osm_attractions(city, limit)
    return places[:limit]


def extract_city_name(question):
    if VIZAG_PATTERN.search(question):
        return None
    match = CITY_IN_QUESTION.search(question)
    if match:
        candidate = match.group(1).strip()
        if len(candidate) > 2 and geocode_place(candidate):
            return candidate.title()
    for token in reversed(re.findall(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b", question)):
        if VIZAG_PATTERN.search(token):
            continue
        if geocode_place(token):
            return token
    return None


def format_live_places_list(city, places):
    city_title = city.title()
    if not places:
        intro = wikipedia_intro(city_title) or wiki_search(f"{city_title} tourism")
        if intro:
            return f"Overview of {city_title}:\n\n{intro[:500]}"
        return f"Could not load places for {city_title} right now. Try again shortly."
    lines = [f"Popular places in {city_title} (OpenStreetMap / Wikipedia):\n"]
    for i, place in enumerate(places, 1):
        lines.append(f"{i}. {place['name']} ({place.get('kind', 'attraction')})")
    example = places[0]["name"]
    lines.append(f'\nAsk: "tell me about {example} in {city_title}" for more.')
    lines.append("\n(Source: live API - verify timings/fees before visiting.)")
    return "\n".join(lines)


def answer_for_city(question, city):
    city_title = city.title()
    if is_list_places_query(question):
        return format_live_places_list(city, get_live_attractions(city))
    places = get_live_attractions(city, 8)
    parts = []
    if places:
        parts.append("Known attractions: " + ", ".join(p["name"] for p in places[:6]) + ".")
    wiki = wiki_search(f"{question} {city_title}") or wikipedia_intro(city_title)
    if wiki:
        parts.append(wiki[:600])
    if not parts:
        return f'No details for {city_title}. Try: "tourist places in {city_title}".'
    return (
        f"About {city_title}:\n\n"
        + "\n\n".join(parts)
        + "\n\n(From live APIs - verify before visiting.)"
    )

VIZAG_PATTERN = re.compile(r"\b(vizag|visakhapatnam|waltair)\b", re.IGNORECASE)
OTHER_CITIES_PATTERN = re.compile(
    r"\b(hyderabad|secunderabad|bangalore|bengaluru|chennai|mumbai|delhi|"
    r"kolkata|vijayawada|tirupati|pune|goa|kochi|kerala|jaipur|lucknow)\b",
    re.IGNORECASE,
)
TRAVEL_FROM_VIZAG_PATTERN = re.compile(
    r"\b(bus|buses|train|travel|reach|get to|how to go|transport|apsrtc|"
    r"from vizag|from visakhapatnam)\b",
    re.IGNORECASE,
)
MIN_MATCH_SCORE = 0.42
LOCATION_EXCLUDE = re.compile(
    r"hospital|theatre|theater|mall|bus station|medicover|kims|"
    r"king george|care hospital|anil neerukonda|inox|cmr central|"
    r"svc likhita|leelamahal|jagadamba|kinnera|airport|novotel|radisson|hotel daspalla",
    re.IGNORECASE,
)
LOCATION_INCLUDE = re.compile(
    r"beach|park|temple|araku|kailasagiri|zoo|museum|cave|valley|hill|lake|"
    r"fort|iskcon|simhachalam|dolphin|yarada|rushikonda|bheemili|borra|"
    r"lambasingi|submarine|war memorial|eco park|biodiversity|thotlakonda|"
    r"gangavaram|appikonda|mudasarlova|tenneti|vuda|visakha|church|stadium",
    re.IGNORECASE,
)

# Load the sentence transformer model
def load_model():
    return SentenceTransformer('paraphrase-MiniLM-L6-v2')

model = load_model()

# Load and prepare the Excel file
import os
excel_path = 'tourist.xlsx'
if not os.path.exists(excel_path):
    excel_path = r'C:\Users\Public\Enhancing tourist satisfaction with conversation25D0134\sreekanth\tourist.xlsx'
df = pd.read_excel(excel_path)
df["question"] = df["Category"] + " " + df["Location"]  # Combine for similarity search

# Encode all questions
def encode_questions(df, _model):
    tqdm.pandas()
    df['question_embedding'] = df['question'].progress_apply(lambda x: _model.encode(x, convert_to_tensor=True))
    return df

df = encode_questions(df, model)


def build_tourist_places(dataframe):
    places = set()
    for loc in dataframe["Location"].dropna().unique():
        name = str(loc).strip()
        if not name or LOCATION_EXCLUDE.search(name):
            continue
        if LOCATION_INCLUDE.search(name):
            places.add(name)
    for loc in dataframe.loc[
        dataframe["Category"].str.contains("nearby attractions", case=False, na=False),
        "Location",
    ].dropna().unique():
        name = str(loc).strip()
        if name and not LOCATION_EXCLUDE.search(name):
            places.add(name)
    return sorted(places, key=str.lower)


TOURIST_PLACES = build_tourist_places(df)


def detect_other_city(user_question):
    """Return a non-Vizag city name when the user asks about another destination."""
    match = OTHER_CITIES_PATTERN.search(user_question)
    if match:
        other_city = match.group(1)
        if VIZAG_PATTERN.search(user_question):
            if TRAVEL_FROM_VIZAG_PATTERN.search(user_question):
                return other_city
            return None
        return other_city
    return extract_city_name(user_question)


def travel_info_to_city(city_name):
    rows = df[df["Details"].astype(str).str.contains(city_name, case=False, na=False)]
    if rows.empty:
        return None
    return str(rows.iloc[0]["Details"])


def filter_rows_for_query(user_question, rows):
    if VIZAG_PATTERN.search(user_question):
        mask = ~rows["Location"].astype(str).str.contains("vizianagaram", case=False, na=False)
        rows = rows[mask]
    return rows


def list_tourist_places_response():
    if not TOURIST_PLACES:
        return "I could not find tourist places in the database."
    numbered = "\n".join(f"{i}. {place}" for i, place in enumerate(TOURIST_PLACES, 1))
    return (
        f"Here are tourist places in and around Visakhapatnam ({len(TOURIST_PLACES)}):\n\n"
        f"{numbered}\n\n"
        "Ask about any place for details (timings, entry fee, how to reach, etc.)."
    )


# Find the most similar answer from Excel
def find_most_similar_answer(user_question):
    user_question_embedding = model.encode(user_question, convert_to_tensor=True)
    candidates = filter_rows_for_query(user_question, df)
    if candidates.empty:
        candidates = df

    similarities = candidates["question_embedding"].apply(
        lambda x: util.pytorch_cos_sim(user_question_embedding, x).item()
    )
    best_idx = similarities.idxmax()
    best_score = similarities.loc[best_idx]
    most_similar_row = candidates.loc[best_idx]
    details = most_similar_row["Details"]
    if pd.isna(details):
        details = "I don't have specific details for that."
    return str(most_similar_row["question"]), str(details), float(best_score)

def generate_response(chat_history, retrieved_answer=None, match_score=0.0):
    if retrieved_answer and match_score >= 0.45:
        location_match = re.search(
            r"\b(at|near|in)\s+([A-Za-z][\w\s\-']+)",
            retrieved_answer,
            re.IGNORECASE,
        )
        prefix = ""
        if location_match:
            prefix = f"About {location_match.group(2).strip()}: "
        return f"{prefix}{retrieved_answer}"

    if retrieved_answer:
        return str(retrieved_answer)

    return (
        "I don't have reliable information on that in the current database. "
        "Try asking about a specific place or city."
    )


# Flask route for chatbot interaction
@app.route('/ask', methods=['POST'])
def ask_question():
    try:
        data = request.json or {}
        user_question = data.get('question', '').strip()

        if not user_question:
            return jsonify({'error': 'No question provided'}), 400

        chat_history = data.get('chat_history', [])
        if not chat_history or chat_history[-1].get('user') != user_question:
            chat_history.append({'user': user_question, 'bot': ''})

        other_city = detect_other_city(user_question)

        if is_list_places_query(user_question):
            if other_city:
                bot_response = answer_for_city(user_question, other_city)
            elif VIZAG_PATTERN.search(user_question) or not extract_city_name(user_question):
                bot_response = list_tourist_places_response()
            else:
                bot_response = answer_for_city(user_question, other_city)
        elif other_city:
            if (
                TRAVEL_FROM_VIZAG_PATTERN.search(user_question)
                and VIZAG_PATTERN.search(user_question)
            ):
                travel_info = travel_info_to_city(other_city)
                if travel_info:
                    bot_response = (
                        f"From Visakhapatnam to {other_city.title()}: {travel_info} "
                        "For more, ask about RTC Complex Bus Station in Vizag."
                    )
                else:
                    bot_response = answer_for_city(user_question, other_city)
            else:
                bot_response = answer_for_city(user_question, other_city)
        else:
            _, retrieved_answer, match_score = find_most_similar_answer(user_question)
            if match_score < MIN_MATCH_SCORE:
                fallback_city = extract_city_name(user_question)
                if fallback_city:
                    bot_response = answer_for_city(user_question, fallback_city)
                else:
                    bot_response = (
                        "I don't have reliable information on that in my Vizag database. "
                        "Try a city name, e.g. \"tourist places in Hyderabad\" or "
                        "\"beaches in vizag\"."
                    )
            else:
                bot_response = generate_response(
                    chat_history, retrieved_answer, match_score
                )
        chat_history[-1]['bot'] = bot_response

        return jsonify({'response': bot_response, 'chat_history': chat_history})
    except Exception as e:
        print(f"Error in /ask: {e}")
        return jsonify({'error': str(e)}), 500

# Run the Flask app
if __name__ == '__main__':
    app.run(debug=False)
