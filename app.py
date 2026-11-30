from flask import Flask, render_template, request, jsonify
import pandas as pd
import difflib
import re
import os

app = Flask(__name__)

# =========================================================
# CONFIGURATION
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_PATH = os.path.join(
    BASE_DIR,
    "datasets",
    "cleaned_market_prices.csv"
)

PRICE_COLUMN = "Price on 28 Nov, 2026"
MSP_COLUMN = "MSP (Rs./Quintal) 2026-27"

TREND_COLUMNS = [
    "Price on 26 Nov, 2026",
    "Price on 27 Nov, 2026",
    "Price on 28 Nov, 2026"
]

DATA_DATE = "28 November 2026"
AGMARKNET_DATASET_PATH = os.path.join(
    BASE_DIR,
    "datasets",
    "agmarknet_market_prices.csv"
)


# =========================================================
# DATASET FUNCTIONS
# =========================================================

def load_market_data():
    if not os.path.exists(DATASET_PATH):
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    return pd.read_csv(DATASET_PATH)


def normalize_text(value):
    value = str(value or "").lower()
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


def prepare_market_data():

    df = load_market_data()

    required = [
        "Commodity",
        "Commodity Group",
        PRICE_COLUMN,
        MSP_COLUMN
    ]

    missing = [
        column for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            "Dataset is missing columns: "
            + ", ".join(missing)
        )

    df["Commodity"] = (
        df["Commodity"]
        .fillna("")
        .astype(str)
    )

    for column in [PRICE_COLUMN, MSP_COLUMN] + TREND_COLUMNS:

        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    return df


# =========================================================
# CROP ALIASES
# =========================================================

CROP_ALIASES = {
    "rice": "Paddy(Common)",
    "paddy": "Paddy(Common)",
    "bajra": "Bajra(Pearl Millet/Cumbu)",
    "pearl millet": "Bajra(Pearl Millet/Cumbu)",
    "cumbu": "Bajra(Pearl Millet/Cumbu)",
    "ragi": "Ragi(Finger Millet)",
    "finger millet": "Ragi(Finger Millet)",
    "wheat": "Wheat",
    "potato": "Potato",
    "cotton": "Cotton",
    "maize": "Maize",
    "corn": "Maize"
}


def find_crop_in_dataset(question, df):

    text = normalize_text(question)

    # Exact aliases
    for alias in sorted(CROP_ALIASES, key=len, reverse=True):

        if re.search(
            r"\b" + re.escape(alias) + r"\b",
            text
        ):

            actual = CROP_ALIASES[alias]

            rows = df[
                df["Commodity"].str.lower() == actual.lower()
            ]

            if not rows.empty:
                return rows.iloc[0]

    # Complete commodity names
    for _, row in df.iterrows():

        name = normalize_text(row["Commodity"])

        if name and re.search(
            r"\b" + re.escape(name) + r"\b",
            text
        ):
            return row

    # Fuzzy matching
    possible_names = list(CROP_ALIASES.keys())

    for commodity in df["Commodity"].tolist():

        name = normalize_text(commodity)

        if name:
            possible_names.append(name)

    ignored = {
        "what", "which", "where", "when", "does",
        "how", "much", "tell", "show", "give",
        "about", "price", "rate", "cost", "market",
        "crop", "crops", "today", "current",
        "please", "the", "and", "for", "with",
        "from", "should", "have"
    }

    for word in text.split():

        if word in ignored or len(word) < 4:
            continue

        similar = difflib.get_close_matches(
            word,
            possible_names,
            n=1,
            cutoff=0.82
        )

        if not similar:
            continue

        matched = similar[0]

        actual = CROP_ALIASES.get(
            matched,
            matched
        )

        rows = df[
            df["Commodity"].apply(
                lambda item:
                normalize_text(item) == normalize_text(actual)
            )
        ]

        if not rows.empty:
            return rows.iloc[0]

    return None


# =========================================================
# BASIC KANNADA QUESTION RECOGNITION
# =========================================================

KANNADA_QUESTION_MAP = {

    # Crop prices
    "ಅಕ್ಕಿ ಬೆಲೆ": "what is the price of rice",
    "ಭತ್ತದ ಬೆಲೆ": "what is the price of rice",
    "ಹತ್ತಿ ಬೆಲೆ": "what is the price of cotton",
    "ಗೋಧಿ ಬೆಲೆ": "what is the price of wheat",
    "ರಾಗಿ ಬೆಲೆ": "what is the price of ragi",
    "ಮೆಕ್ಕೆಜೋಳ ಬೆಲೆ": "what is the price of maize",
    "ಜೋಳದ ಬೆಲೆ": "what is the price of maize",
    "ಆಲೂಗಡ್ಡೆ ಬೆಲೆ": "what is the price of potato",
    "ಹತ್ತಿ": "what is the price of cotton",
    "ಗೋಧಿ": "what is the price of wheat",
    "ಅಕ್ಕಿ": "what is the price of rice",
    "ಭತ್ತ": "what is the price of rice",
    "ರಾಗಿ": "what is the price of ragi",
    "ಮೆಕ್ಕೆಜೋಳ": "what is the price of maize",

    # MSP questions
    "ಎಂಎಸ್ಪಿ ಎಂದರೇನು": "what is msp",
    "ಎಂ ಎಸ್ ಪಿ ಎಂದರೇನು": "what is msp",
    "ಎಂ ಎಸ್ ಪಿ": "what is msp",
    "ಎಂಎಸ್ಪಿ": "what is msp",
    "ಎಂಎಸ್‌ಪಿ ಎಂದರೇನು": "what is msp",
    "ಎಂಎಸ್‌ಪಿ ಪೂರ್ಣ ರೂಪ": "msp full form",

    # Market questions
    "ಅತಿ ಹೆಚ್ಚು ಬೆಲೆ": "which crop has the highest price",
    "ಕಡಿಮೆ ಬೆಲೆ": "which crop has the lowest price",
    "ಬೆಲೆ ಪ್ರವೃತ್ತಿ": "show price trend",
    "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ": "market price",
    "ಅತಿ ಕಮ್ಮಿ ಬೆಲೆ": "which crop has the lowest price",
    "ಅತ್ಯಂತ ಕಡಿಮೆ ಬೆಲೆ": "which crop has the lowest price",
    "ಕಡಿಮೆ ಬೆಲೆಯ ಬೆಳೆ": "which crop has the lowest price",
    "ಯಾವ ಬೆಳೆ ಕಡಿಮೆ ಬೆಲೆ": "which crop has the lowest price",

    # Greetings and help
    "ನಮಸ್ಕಾರ": "hello",
    "ನಮಸ್ತೆ": "hello",
    "ಸಹಾಯ": "help",

    # English transliterations
    "namaskara": "hello",
    "namaste": "hello",
    "help": "help"
}


def translate_kannada_question(question):

    original = str(question or "").strip()
    normalized = normalize_text(original)

    for kannada, english in KANNADA_QUESTION_MAP.items():

        if normalize_text(kannada) in normalized:
            return english

    return original


def is_kannada(language):

    language = str(language or "").lower().strip()

    return (
        "kannada" in language
        or language in ["kn", "kn-in"]
    )


# =========================================================
# KANNADA RESPONSE TRANSLATION
# =========================================================

# FIXED: def starts at the leftmost position.

def kannada_response(english_answer):

    english = str(english_answer or "")

    # Greeting
    if "Namaste!" in english or "Welcome to AgriConnect AI" in english:
        return "ನಮಸ್ಕಾರ! 🌱 AgriConnect AI ಗೆ ಸ್ವಾಗತ."

    # Fallback
    if "still learning" in english:
        return (
            "ಕ್ಷಮಿಸಿ, ಈ ಪ್ರಶ್ನೆಗೆ ಈಗ ಉತ್ತರಿಸಲು ಸಾಧ್ಯವಾಗುತ್ತಿಲ್ಲ. "
            "ಬೆಳೆ ಬೆಲೆ, MSP ಅಥವಾ ಮಾರುಕಟ್ಟೆ ಪ್ರವೃತ್ತಿಗಳ ಬಗ್ಗೆ ಕೇಳಿ."
        )

    # Help
    if "You can ask me" in english or (
        "help" in english.lower() and len(english) < 100
    ):
        return (
            "🌾 AgriConnect AI ಸಹಾಯ\n\n"
            "ನೀವು ಬೆಳೆಗಳ ಮಾರುಕಟ್ಟೆ ಬೆಲೆ, MSP, "
            "ಹೆಚ್ಚು ಮತ್ತು ಕಡಿಮೆ ಬೆಲೆ ಹಾಗೂ ಬೆಲೆ ಪ್ರವೃತ್ತಿಗಳ "
            "ಬಗ್ಗೆ ಪ್ರಶ್ನೆಗಳನ್ನು ಕೇಳಬಹುದು."
        )

    # Complete MSP explanation in Kannada
    if "MSP stands for" in english:
        return (
            "🌾 ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆ (MSP)\n\n"
            "MSP ಎಂದರೆ ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆ.\n\n"
            "ಇದು ಆಯ್ದ ಕೃಷಿ ಬೆಳೆಗಳಿಗೆ ಸರ್ಕಾರ ಘೋಷಿಸುವ "
            "ಬೆಂಬಲ ಬೆಲೆಯಾಗಿದೆ. ಕೃಷಿ ಉತ್ಪನ್ನಗಳಿಗೆ "
            "ಇದು ಒಂದು ಉಲ್ಲೇಖ ಬೆಲೆಯಾಗಿ ಕಾರ್ಯನಿರ್ವಹಿಸುತ್ತದೆ.\n\n"
            "ಪ್ರತಿ ಮಾರುಕಟ್ಟೆಯಲ್ಲೂ ಪ್ರತಿಯೊಬ್ಬ ರೈತರಿಗೆ "
            "ಈ ಬೆಲೆ ಖಚಿತವಾಗಿ ದೊರೆಯುತ್ತದೆ ಎಂದರ್ಥವಲ್ಲ."
        )

    # Kannada translations
    translations = {

        # MSP comparison - complete phrases first
        "The market price is above MSP.":
            "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆಗಿಂತ ಹೆಚ್ಚಾಗಿದೆ.",

        "The market price is below MSP.":
            "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆಗಿಂತ ಕಡಿಮೆಯಾಗಿದೆ.",

        "The market price is equal to MSP.":
            "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆಗೆ ಸಮನಾಗಿದೆ.",

        # General terms
        "Market Information": "ಮಾರುಕಟ್ಟೆ ಮಾಹಿತಿ",
        "Market Price": "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ",
        "Minimum Support Price": "ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆ",
        "MSP": "ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆ (MSP)",
        "per quintal": "ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್‌ಗೆ",
        "Price:": "ಬೆಲೆ:",

        # Crop names
        "Paddy(Common)": "ಭತ್ತ",
        "Potato": "ಆಲೂಗಡ್ಡೆ",
        "Rice": "ಅಕ್ಕಿ",
        "Maize": "ಮೆಕ್ಕೆಜೋಳ",
        "Wheat": "ಗೋಧಿ",
        "Cotton": "ಹತ್ತಿ",
        "Ragi(Finger Millet)": "ರಾಗಿ",
        "Ragi": "ರಾಗಿ",
        "Safflower": "ಕುಸುಬೆ",
        "Sesamum(Sesame,Gingelly,Til)": "ಎಳ್ಳು",
        "Sesamum": "ಎಳ್ಳು",

        # Highest and lowest
        "Highest Priced Crop": "ಅತಿ ಹೆಚ್ಚು ಬೆಲೆಯ ಬೆಳೆ",
        "Lowest Priced Crop": "ಅತಿ ಕಡಿಮೆ ಬೆಲೆಯ ಬೆಳೆ",
        "has the highest market price":
            "ಅತಿ ಹೆಚ್ಚು ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಹೊಂದಿದೆ",
        "has the lowest market price":
            "ಅತಿ ಕಡಿಮೆ ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಹೊಂದಿದೆ",
        "in the available dataset.":
            "ಲಭ್ಯವಿರುವ ಡೇಟಾಸೆಟ್‌ನಲ್ಲಿ.",

        # Dataset date
        "Note: The market price is from the 28 November 2026 dataset.":
            "ಸೂಚನೆ: ಈ ಮಾರುಕಟ್ಟೆ ಬೆಲೆಯ ಮಾಹಿತಿಯು "
            "28 ನವೆಂಬರ್ 2026ರ ಡೇಟಾಸೆಟ್‌ನಿಂದ ಪಡೆಯಲಾಗಿದೆ."
    }

    # Replace longer phrases before shorter words
    for original in sorted(translations, key=len, reverse=True):
        english = english.replace(
            original,
            translations[original]
        )

    # Remove duplicate headings
    english = english.replace("🌾 Market Information:", "")
    english = english.replace("🌾 ಮಾರುಕಟ್ಟೆ ಮಾಹಿತಿ:", "")

    return "🌾 ಮಾರುಕಟ್ಟೆ ಮಾಹಿತಿ:\n\n" + english.strip()
# =========================================================
# ALL CROPS
# =========================================================

@app.route("/api/crops")
def get_crops():

    try:

        df = prepare_market_data()

        result = df.astype(object).where(
            pd.notna(df),
            None
        )

        return jsonify(
            result.to_dict(orient="records")
        )

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 500


# =========================================================
# MARKET SUMMARY
# =========================================================

@app.route("/api/summary")
def market_summary():

    try:

        df = prepare_market_data()

        available = df.dropna(
            subset=[PRICE_COLUMN]
        )

        if available.empty:

            return jsonify({
                "total_crops": int(len(df)),
                "total_categories": int(
                    df["Commodity Group"].nunique()
                ),
                "average_price": None,
                "highest_price_crop": None,
                "highest_price": None,
                "lowest_price_crop": None,
                "lowest_price": None
            })

        highest = available.loc[
            available[PRICE_COLUMN].idxmax()
        ]

        lowest = available.loc[
            available[PRICE_COLUMN].idxmin()
        ]

        return jsonify({

            "total_crops": int(len(df)),

            "total_categories": int(
                df["Commodity Group"].nunique()
            ),

            "average_price": round(
                float(available[PRICE_COLUMN].mean()),
                2
            ),

            "highest_price_crop": highest["Commodity"],

            "highest_price": float(
                highest[PRICE_COLUMN]
            ),

            "lowest_price_crop": lowest["Commodity"],

            "lowest_price": float(
                lowest[PRICE_COLUMN]
            )

        })

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 500


# =========================================================
# MARKET PRICE TRENDS
# =========================================================

def get_price_trend_data():

    df = prepare_market_data()

    columns = [
        column for column in TREND_COLUMNS
        if column in df.columns
    ]

    result = df[
        ["Commodity"] + columns
    ].copy()

    result = result.astype(object).where(
        pd.notna(result),
        None
    )

    return result.to_dict(orient="records")


@app.route("/api/price-trends")
@app.route("/api/market/trends")
def price_trends():

    try:

        result = get_price_trend_data()

        crop_name = request.args.get(
            "crop_name",
            ""
        ).strip()

        if crop_name:

            normalized = normalize_text(crop_name)

            result = [
                row for row in result
                if normalized in normalize_text(
                    row["Commodity"]
                )
            ]

        return jsonify(result)

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 500


# =========================================================
# MSP COMPARISON
# =========================================================

@app.route("/api/msp-comparison")
def msp_comparison():

    try:

        df = prepare_market_data()

        result = df[
            ["Commodity", MSP_COLUMN, PRICE_COLUMN]
        ].dropna(
            subset=[MSP_COLUMN, PRICE_COLUMN]
        ).copy()

        result["Price Status"] = result.apply(

            lambda row: "Above MSP"
            if row[PRICE_COLUMN] > row[MSP_COLUMN]

            else "Below MSP"
            if row[PRICE_COLUMN] < row[MSP_COLUMN]

            else "Equal to MSP",

            axis=1
        )

        result = result.astype(object).where(
            pd.notna(result),
            None
        )

        return jsonify(
            result.to_dict(orient="records")
        )

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 500
# =========================================================
# MARKET RECOMMENDATIONS API
# POST /api/market/recommendations
# =========================================================

@app.route("/api/market/recommendations", methods=["POST"])
def market_recommendations():

    try:
        data = request.get_json(silent=True) or {}

        crop_name = str(data.get("crop_name", "")).strip()
        district = str(data.get("district", "")).strip()

        try:
            quantity = float(data.get("quantity", 0))
        except (ValueError, TypeError):
            return jsonify({
                "error": "Quantity must be a valid number."
            }), 400

        if not crop_name or not district or quantity <= 0:
            return jsonify({
                "error": "Please provide crop name, district and valid quantity."
            }), 400

        df = prepare_market_data()

        crop = find_crop_in_dataset(crop_name, df)

        if crop is None:
            return jsonify({
                "error": "Crop not found in the available dataset."
            }), 404

        price = crop[PRICE_COLUMN]
        msp = crop[MSP_COLUMN]

        if pd.isna(price):
            return jsonify({
                "error": "Market price is unavailable for this crop."
            }), 404

        price = float(price)
        msp = float(msp) if pd.notna(msp) else None

        estimated_value = round(price * quantity, 2)

        # Analyse available three-day price trend
        trend_values = []

        for column in TREND_COLUMNS:
            value = crop[column]

            if pd.notna(value):
                trend_values.append(float(value))

        if len(trend_values) >= 2:

            if trend_values[-1] > trend_values[0]:
                trend = "Increasing"

            elif trend_values[-1] < trend_values[0]:
                trend = "Decreasing"

            else:
                trend = "Stable"

        else:
            trend = "Insufficient data"

        # Compare market price with MSP
        if msp is not None:

            if price > msp:
                price_status = "Above MSP"
                recommendation = (
                    "The available market price is above MSP. "
                    "Compare actual buyer bids before selling."
                )

            elif price < msp:
                price_status = "Below MSP"
                recommendation = (
                    "The available market price is below MSP. "
                    "Consider comparing buyer bids and checking "
                    "local market options before deciding."
                )

            else:
                price_status = "Equal to MSP"
                recommendation = (
                    "The available market price equals MSP. "
                    "Compare buyer bids before making a decision."
                )

        else:
            price_status = "MSP unavailable"
            recommendation = (
                "MSP information is unavailable. "
                "Compare buyer bids before selling."
            )

        return jsonify({

            "crop_name": crop["Commodity"],
            "district": district,
            "quantity_quintals": quantity,

            "market_price_per_quintal": price,
            "msp_per_quintal": msp,

            "estimated_value": estimated_value,

            "price_status": price_status,
            "three_day_trend": trend,

            "recommendation": recommendation,

            "data_date": DATA_DATE,

            "data_note": (
                "Recommendations use the available CSV dataset. "
                "District-specific prices and live market data "
                "are not available."
            )

        })

    except Exception:
        app.logger.exception("Market recommendations error")

        return jsonify({
            "error": "Unable to generate market recommendations."
        }), 500
# =========================================================
# CROP ARRIVAL AND PRICE INSIGHTS
# =========================================================

@app.route("/api/market/arrival-insights", methods=["GET"])
def arrival_insights():

    crop_name = request.args.get("crop_name", "").strip()

    if not crop_name:
        return jsonify({
            "error": "Please provide a crop_name."
        }), 400

    df = prepare_market_data()

    row = find_crop_in_dataset(crop_name, df)

    if row is None:
        return jsonify({
            "error": "Crop not found in dataset."
        }), 404

    price_columns = TREND_COLUMNS

    arrival_columns = [
        "Arrival on 26 Nov, 2026",
        "Arrival on 27 Nov, 2026",
        "Arrival on 28 Nov, 2026"
    ]

    for column in arrival_columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    prices = [
        None if pd.isna(row[col]) else float(row[col])
        for col in price_columns
    ]

    arrivals = [
        None if pd.isna(row[col]) else float(row[col])
        for col in arrival_columns
    ]

    def get_trend(values):
        valid = [v for v in values if v is not None]

        if len(valid) < 2:
            return "Insufficient data"

        if valid[-1] > valid[0]:
            return "Increasing"
        elif valid[-1] < valid[0]:
            return "Decreasing"
        return "Stable"

    price_trend = get_trend(prices)
    arrival_trend = get_trend(arrivals)

    return jsonify({
        "crop_name": row["Commodity"],
        "data_date": DATA_DATE,
        "prices": prices,
        "arrivals": arrivals,
        "price_trend": price_trend,
        "arrival_trend": arrival_trend,
        "insight": (
            f"{row['Commodity']} prices are {price_trend.lower()} "
            f"and arrivals are {arrival_trend.lower()} "
            "across the available three-day dataset."
        ),
        "data_note": (
            "This analysis uses three days of historical data. "
            "It does not establish causation or predict future prices."
        )
    })
# =========================================================
# MARKET COMPARISON DROPDOWN OPTIONS
# GET /api/market-comparison/options
# =========================================================

@app.route("/api/market-comparison/options", methods=["GET"])
def market_comparison_options():
    """Return crop and district options from Karnataka Agmarknet data."""
    try:
        if not os.path.exists(AGMARKNET_DATASET_PATH):
            return jsonify({
                "error": "Agmarknet dataset file not found."
            }), 500

        df = pd.read_csv(AGMARKNET_DATASET_PATH)
        required_columns = ["State", "District", "Commodity"]
        missing = [col for col in required_columns if col not in df.columns]

        if missing:
            return jsonify({
                "error": "Missing dataset columns.",
                "missing_columns": missing
            }), 500

        # The market comparison API is limited to Karnataka.
        karnataka_df = df[
            df["State"].astype(str).str.strip().str.casefold() == "karnataka"
        ].copy()

        crops = sorted({
            value.strip()
            for value in karnataka_df["Commodity"].dropna().astype(str)
            if value.strip()
        }, key=str.casefold)

        districts = sorted({
            value.strip()
            for value in karnataka_df["District"].dropna().astype(str)
            if value.strip()
        }, key=str.casefold)

        return jsonify({
            "crops": crops,
            "districts": districts,
            "state": "Karnataka",
            "data_note": "Options are based on the downloaded Agmarknet dataset, not live data."
        })

    except Exception:
        app.logger.exception("Market comparison dropdown options error")
        return jsonify({
            "error": "Unable to load crop and district options."
        }), 500


# =========================================================
# MARKET-WISE PRICE COMPARISON API
# GET /api/market-comparison
# =========================================================

@app.route("/api/market-comparison", methods=["GET"])
def market_comparison():

    crop_name = request.args.get("crop_name", "").strip()
    district = request.args.get("district", "").strip()

    if not crop_name or not district:
        return jsonify({
            "error": "Please provide crop_name and district."
        }), 400

    try:
        if not os.path.exists(AGMARKNET_DATASET_PATH):
            return jsonify({
                "error": "Agmarknet dataset file not found."
            }), 500

        df = pd.read_csv(AGMARKNET_DATASET_PATH)

        required_columns = [
            "State",
            "District",
            "Market",
            "Commodity",
            "Arrival_Date",
            "Min_x0020_Price",
            "Max_x0020_Price",
            "Modal_x0020_Price"
        ]

        missing = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing:
            return jsonify({
                "error": "Missing dataset columns.",
                "missing_columns": missing
            }), 500

        # Filter Karnataka
        df = df[
            df["State"].astype(str).str.strip().str.lower()
            == "karnataka"
        ].copy()

        # Filter district
        df = df[
            df["District"].astype(str).str.strip().str.lower()
            == district.lower()
        ].copy()

        # Filter crop
        df = df[
            df["Commodity"].astype(str).str.strip().str.lower()
            == crop_name.lower()
        ].copy()

        if df.empty:
            return jsonify({
                "error": (
                    "No records found for this crop "
                    "and district in the dataset."
                ),
                "crop_name": crop_name,
                "district": district
            }), 404

        # Convert dates and prices
        df["Arrival_Date"] = pd.to_datetime(
            df["Arrival_Date"],
            dayfirst=True,
            errors="coerce"
        )

        price_columns = [
            "Min_x0020_Price",
            "Max_x0020_Price",
            "Modal_x0020_Price"
        ]

        for col in price_columns:
            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

        df = df.dropna(
            subset=["Arrival_Date", "Modal_x0020_Price"]
        )

        if df.empty:
            return jsonify({
                "error": "Valid market price records are unavailable."
            }), 404

        # Use the latest available date
        latest_date = df["Arrival_Date"].max()

        df = df[
            df["Arrival_Date"] == latest_date
        ]

        # Calculate market-wise average prices
        market_data = df.groupby("Market").agg(
            min_price=("Min_x0020_Price", "mean"),
            max_price=("Max_x0020_Price", "mean"),
            modal_price=("Modal_x0020_Price", "mean")
        ).reset_index()

        market_data = market_data.sort_values(
            by="modal_price",
            ascending=False
        )

        markets = []

        for _, row in market_data.iterrows():
            markets.append({
                "market": row["Market"],
                "min_price": round(float(row["min_price"]), 2)
                    if pd.notna(row["min_price"]) else None,
                "max_price": round(float(row["max_price"]), 2)
                    if pd.notna(row["max_price"]) else None,
                "modal_price": round(float(row["modal_price"]), 2)
            })

        highest_market = markets[0] if markets else None

        return jsonify({
            "crop_name": crop_name,
            "district": district,
            "state": "Karnataka",
            "recorded_date": latest_date.strftime("%d %B %Y"),
            "total_markets": len(markets),
            "markets": markets,
            "highest_modal_price_market": highest_market,
            "recommendation": (
                "Compare the modal prices, transportation costs, "
                "crop quality and actual buyer bids before choosing "
                "a market."
            ),
            "data_note": (
                "Based on the downloaded Agmarknet dataset. "
                "This is not live market data."
            )
        })

    except Exception:
        app.logger.exception("Market comparison error")

        return jsonify({
            "error": "Unable to compare market prices."
        }), 500
# =========================================================
# DASHBOARD PAGE
# =========================================================

@app.route("/dashboard")
def dashboard():

    return render_template("dashboard.html")


# =========================================================
# ASSISTANT PAGE
# =========================================================

@app.route("/assistant")
def assistant():

    return render_template("assistant.html")


# =========================================================
# CHATBOT RESPONSE GENERATOR
# =========================================================

def generate_assistant_answer(raw_question, df):

    question = normalize_text(raw_question)

    valid = df.dropna(
        subset=[PRICE_COLUMN, MSP_COLUMN]
    )

    crop = find_crop_in_dataset(
        question,
        df
    )

    # GREETINGS
    if question in {
        "hi",
        "hello",
        "hey",
        "namaste",
        "good morning",
        "good afternoon",
        "good evening"
    }:

        return (
            "Namaste! Welcome to AgriConnect AI! 🌱\n\n"
            "I can help you explore crop prices, MSP, market trends "
            "and basic agricultural information.\n\n"
            "Ask me a question to get started!"
        )

    # HELP
    elif question in {
        "help",
        "menu",
        "options",
        "what can you do"
    }:

        return (
            "🌾 Welcome to AgriConnect AI!\n\n"
            "You can ask me:\n\n"
            "• What is the price of rice?\n"
            "• How much does cotton cost?\n"
            "• Which crop has the highest price?\n"
            "• Which crop has the lowest price?\n"
            "• Which crops are above or below MSP?\n"
            "• What does MSP mean?\n"
            "• Show the price trend of wheat.\n"
            "• Which crop should I grow next season?"
        )

    # HIGHEST PRICE
    elif any(p in question for p in [
        "highest price",
        "maximum price",
        "most expensive",
        "costliest",
        "highest rate",
        "top priced",
        "highest market rate",
        "which crop is costly"
    ]):

        available = df.dropna(
            subset=[PRICE_COLUMN]
        )

        if available.empty:
            return "Market price information is unavailable."

        row = available.loc[
            available[PRICE_COLUMN].idxmax()
        ]

        return (
            "🌾 Highest Priced Crop\n\n"
            f"{row['Commodity']} has the highest market price "
            "in the available dataset.\n\n"
            f"Price: ₹{row[PRICE_COLUMN]:,.2f} per quintal."
        )

    # LOWEST PRICE
    elif any(p in question for p in [
        "lowest price",
        "minimum price",
        "cheapest",
        "lowest rate",
        "least expensive",
        "lowest market rate"
    ]):

        available = df.dropna(
            subset=[PRICE_COLUMN]
        )

        if available.empty:
            return "Market price information is unavailable."

        row = available.loc[
            available[PRICE_COLUMN].idxmin()
        ]

        return (
            "🌾 Lowest Priced Crop\n\n"
            f"{row['Commodity']} has the lowest market price "
            "in the available dataset.\n\n"
            f"Price: ₹{row[PRICE_COLUMN]:,.2f} per quintal."
        )

    # CROPS ABOVE MSP
    elif any(p in question for p in [
        "above msp",
        "higher than msp",
        "more than msp",
        "market price exceeds msp"
    ]) and any(w in question for w in [
        "which", "list", "crops", "crop",
        "show", "name", "tell"
    ]):

        rows = valid[
            valid[PRICE_COLUMN] > valid[MSP_COLUMN]
        ]

        names = ", ".join(
            rows["Commodity"].tolist()
        )

        return (
            "🌾 Crops Above MSP\n\n"
            + (names or "No matching crops found.")
        )

    # CROPS BELOW MSP
    elif any(p in question for p in [
        "below msp",
        "lower than msp",
        "less than msp",
        "market price is under msp"
    ]) and any(w in question for w in [
        "which", "list", "crops", "crop",
        "show", "name", "tell"
    ]):

        rows = valid[
            valid[PRICE_COLUMN] < valid[MSP_COLUMN]
        ]

        names = ", ".join(
            rows["Commodity"].tolist()
        )

        return (
            "🌾 Crops Below MSP\n\n"
            + (names or "No matching crops found.")
        )

    # MSP COMPARISON
    elif (
        "msp" in question
        and any(w in question for w in [
            "compare", "comparison",
            "summary", "analysis"
        ])
    ) or question in {"3", "msp comparison"}:

        above = valid[
            valid[PRICE_COLUMN] > valid[MSP_COLUMN]
        ]

        below = valid[
            valid[PRICE_COLUMN] < valid[MSP_COLUMN]
        ]

        equal = valid[
            valid[PRICE_COLUMN] == valid[MSP_COLUMN]
        ]

        return (
            "📊 MSP Comparison Results\n\n"
            f"Crops above MSP: {len(above)}\n"
            f"Crops below MSP: {len(below)}\n"
            f"Crops equal to MSP: {len(equal)}"
        )

    # MEANING OF ABOVE MSP
    elif "above msp" in question:

        return (
            "Above MSP means the market price of a crop is higher "
            "than its Minimum Support Price."
        )

    # MEANING OF BELOW MSP
    elif "below msp" in question:

        return (
            "Below MSP means the market price of a crop is lower "
            "than its Minimum Support Price."
        )

    # WHAT IS MSP?
    elif any(p in question for p in [
        "what is msp",
        "meaning of msp",
        "define msp",
        "explain msp",
        "msp full form",
        "full form of msp",
        "what does msp mean",
        "tell me about msp"
    ]) or question == "msp":

        return (
            "🌾 MSP stands for Minimum Support Price.\n\n"
            "It is a government-announced support price for selected "
            "agricultural crops. It provides a reference price for "
            "agricultural produce.\n\n"
            "MSP does not mean every farmer automatically receives "
            "that price in every market."
        )

    # PRICE TRENDS
    elif any(w in question for w in [
        "trend",
        "history",
        "price change",
        "price movement",
        "increased",
        "decreased",
        "rising",
        "falling"
    ]):

        if crop is not None:

            answer = (
                f"📈 Price Trend: {crop['Commodity']}\n\n"
            )

            for column in TREND_COLUMNS:

                if column not in df.columns:
                    answer += f"{column}: Unavailable\n"
                    continue

                value = crop[column]

                if pd.notna(value):

                    answer += (
                        f"{column}: ₹{value:,.2f} per quintal\n"
                    )

                else:

                    answer += f"{column}: Unavailable\n"

            answer += (
                "\nThis is a three-day comparison based on the "
                "available dataset. It is not a long-term forecast."
            )

            return answer

        return (
            "The available dataset contains crop prices for "
            "26, 27 and 28 November 2026.\n\n"
            "Visit Market Overview and use the Price Trend Analysis "
            "chart to compare crops."
        )

    # CROP GUIDANCE
    elif any(p in question for p in [
        "best crop",
        "which crop should",
        "grow next",
        "cultivate",
        "next season",
        "what should i grow",
        "which crop is suitable"
    ]):

        return (
            "🌱 Choosing a suitable crop depends on:\n\n"
            "• Soil type and soil condition\n"
            "• Local climate and season\n"
            "• Water availability\n"
            "• Growing costs\n"
            "• Local market demand\n\n"
            "The current dataset contains only three days of market "
            "prices. It cannot reliably predict the best crop for the "
            "next season. Please check local agricultural guidance "
            "before deciding."
        )

    # CROP PRICE QUESTION
    elif crop is not None and any(w in question for w in [
        "price", "rate", "cost", "market",
        "worth", "value", "sell", "selling",
        "how much", "today"
    ]):

        price = crop[PRICE_COLUMN]
        msp = crop[MSP_COLUMN]

        answer = (
            f"🌾 Market Information: {crop['Commodity']}\n\n"
        )

        if pd.notna(price):
            answer += (
                f"Market Price: ₹{price:,.2f} per quintal\n"
            )
        else:
            answer += "Market Price: Currently unavailable\n"

        if pd.notna(msp):
            answer += f"MSP: ₹{msp:,.2f} per quintal\n"
        else:
            answer += "MSP: Currently unavailable\n"

        if pd.notna(price) and pd.notna(msp):

            if price > msp:
                answer += "\nThe market price is above MSP."

            elif price < msp:
                answer += "\nThe market price is below MSP."

            else:
                answer += "\nThe market price is equal to MSP."

        answer += (
            f"\n\nNote: The market price is from the "
            f"{DATA_DATE} dataset."
        )

        return answer

    # CROP NAME ONLY
    elif crop is not None:

        price = crop[PRICE_COLUMN]
        msp = crop[MSP_COLUMN]

        answer = f"🌾 {crop['Commodity']}\n\n"

        if pd.notna(price):
            answer += (
                f"Market Price: ₹{price:,.2f} per quintal\n"
            )
        else:
            answer += "Market Price: Unavailable\n"

        if pd.notna(msp):
            answer += f"MSP: ₹{msp:,.2f} per quintal"
        else:
            answer += "MSP: Unavailable"

        return answer

    # FALLBACK
    return (
        "I'm still learning to answer that question. 🌱\n\n"
        "Try asking me:\n\n"
        "• What is the price of rice?\n"
        "• How much does cotton cost?\n"
        "• Which crop has the highest price?\n"
        "• Which crops are below MSP?\n"
        "• What does MSP mean?\n"
        "• Show the price trend of wheat.\n\n"
        "You can also type 'help' to see the available questions."
    )
# =========================================================
# OFFICIAL TEAM CHAT API
# POST /api/assistant/chat
# =========================================================
@app.route("/api/assistant/chat", methods=["POST"])
def assistant_chat():

    data = request.get_json(silent=True) or {}

    raw_question = str(data.get("message", "")).strip()
    language = str(data.get("language", "English")).strip()

    if not raw_question:
        return jsonify({
            "error": "Please enter a question."
        }), 400

    try:
        df = prepare_market_data()

        processed_question = raw_question

        if is_kannada(language):
            processed_question = translate_kannada_question(
                raw_question
            )

        app.logger.info("RAW QUESTION: %s", raw_question)
        app.logger.info("LANGUAGE: %s", language)
        app.logger.info("PROCESSED QUESTION: %s", processed_question)

        answer = generate_assistant_answer(
            processed_question,
            df
        )

        app.logger.info("GENERATED ANSWER: %s", answer)

        if is_kannada(language):
            answer = kannada_response(answer)

        app.logger.info("FINAL ANSWER: %s", answer)

        return jsonify({
            "reply": answer,
            "language": (
                "Kannada" if is_kannada(language)
                else "English"
            )
        })

    except Exception:
        app.logger.exception("Assistant chat error")

        return jsonify({
            "error": "Unable to process your question."
        }), 500

# =========================================================
# BACKWARD-COMPATIBLE CHAT API
# POST /api/assistant
# =========================================================

@app.route("/api/assistant", methods=["POST"])
def agricultural_assistant():

    data = request.get_json(silent=True) or {}

    raw_question = str(
        data.get("question", data.get("message", ""))
    ).strip()

    language = str(
        data.get("language", "English")
    ).strip()

    if not raw_question:

        return jsonify({
            "error": "Please enter a question."
        }), 400

    try:

        df = prepare_market_data()

        processed_question = raw_question

        if is_kannada(language):

            processed_question = translate_kannada_question(
                raw_question
            )

        answer = generate_assistant_answer(
            processed_question,
            df
        )

        if is_kannada(language):

            answer = kannada_response(answer)

        return jsonify({

            # Existing frontend compatibility
            "answer": answer,

            # Team API compatibility
            "reply": answer,

            "language": (
                "Kannada"
                if is_kannada(language)
                else "English"
            )

        })

    except Exception as error:

        app.logger.exception(
            "Agricultural assistant error"
        )

        return jsonify({
            "error": "Unable to process your question."
        }), 500


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )