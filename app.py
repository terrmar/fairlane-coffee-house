
import streamlit as st
import pandas as pd
import altair as alt
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import quote
from collections import Counter
import uuid
import html
import re
import random
import json
import base64
from io import BytesIO
from PIL import Image

# ============================================================
# FAIRLANE COFFEE HOUSE
# ============================================================

st.set_page_config(
    page_title="Fairlane Coffee House",
    page_icon=str(Path(__file__).parent / "fairlane_logo.svg"),
    layout="wide",
    initial_sidebar_state="collapsed",
)

NAVY = "#00274C"
MAIZE = "#FFCB05"
CARD_BLUE = "#07345F"
TIMEZONE = ZoneInfo("America/Detroit")

# ============================================================
# MENU
# ============================================================

MENU = {
    "Seasonal Favorites": {
        "Cherry Mocha Latte": 5.75,
    },
    "Coffee": {
        "Latte": 4.75,
        "Cappuccino": 4.50,
        "Americano": 3.75,
        "Cold Brew": 4.50,
        "Vanilla Cloud Einspänner": 5.50,
        "Caramel Macchiato": 5.25,
    },
    "Tea": {
        "Chai Latte": 4.75,
        "Matcha Latte": 5.00,
        "London Fog Latte": 4.95,
        "Hot Tea": 3.00,
        "Iced Tea": 3.25,
    },
    "Food": {
        "Butter Croissant": 3.50,
        "Blueberry Muffin": 3.25,
        "Bagel with Cream Cheese": 3.75,
        "Breakfast Sandwich": 6.50,
    },
}

DESCRIPTIONS = {
    "Cherry Mocha Latte": "Rich espresso, cherry, and chocolate.",
    "Latte": "Smooth espresso with steamed milk.",
    "Cappuccino": "Espresso with rich, airy milk foam.",
    "Americano": "Espresso with hot water.",
    "Cold Brew": "Slow-steeped, smooth cold coffee.",
    "Vanilla Cloud Einspänner": "Bold espresso over ice, topped with lightly sweetened vanilla cream.",
    "Caramel Macchiato": "Espresso, milk, and sweet caramel.",
    "Chai Latte": "Warm spices and creamy milk.",
    "Matcha Latte": "Earthy matcha blended with milk.",
    "London Fog Latte": "Fragrant Earl Grey tea blended with steamed milk and sweet vanilla.",
    "Hot Tea": "A comforting cup of freshly brewed tea.",
    "Iced Tea": "Refreshing tea served over ice.",
    "Butter Croissant": "A buttery, flaky pastry.",
    "Blueberry Muffin": "A soft muffin packed with blueberries.",
    "Bagel with Cream Cheese": "A toasted bagel with cream cheese.",
    "Breakfast Sandwich": "A satisfying breakfast favorite.",
}

HOURS = {
    day: (10, 22)
    for day in [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
}

# ============================================================
# SESSION STATE
# ============================================================

DEFAULT_STATE = {
    "page": "Home",
    "order_type": None,
    "pending_item": None,
    "order_dialog": False,
    "cart": {},
    "orders": [],
    "messages": [],
    "contact_messages": [],
    "order_category": "Seasonal Favorites",
    "order_item": "Cherry Mocha Latte",
    "last_order": None,
    "demo_orders": [],
    "business_insights": None,
    "insights_signature": None,
    "dashboard_source": "All orders",
    "dashboard_period": "All time",
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ============================================================
# GENERAL FUNCTIONS
# ============================================================

def sync_route():
    page = st.session_state.page
    params = {"page": PAGE_SLUGS[page]}
    if page in ("Menu", "Product"):
        params["section"] = st.session_state.get("visual_menu_section", "Seasonal Favorites")
    if page == "Product":
        params["item"] = item_slug(st.session_state.get("maizie_product", "Cherry Mocha Latte"))
        params["size"] = st.session_state.get("product_size", "Medium")
    if dict(st.query_params) != params:
        st.query_params.from_dict(params)


def navigate(page):
    st.session_state.page = page
    sync_route()
    st.rerun()


def go_home():
    st.session_state.page = "Home"
    sync_route()


def begin_order(item=None):
    if item is None:
        st.session_state.pending_item = None
        st.session_state.order_dialog = False
        navigate("Menu")
    elif not st.session_state.order_type:
        st.session_state.pending_item = item
        st.session_state.order_dialog = True
        navigate("Menu")
    else:
        add_to_cart(item, 1)
        navigate("Order")


def start_cherry_order():
    open_maizie_product("Cherry Mocha Latte")
    st.rerun()


@st.dialog(" ")
def choose_order_type():
    st.markdown(f'''<div style="text-align:center">
    <svg viewBox="0 0 280 175" width="240" xmlns="http://www.w3.org/2000/svg">
    <ellipse cx="145" cy="156" rx="88" ry="9" fill="#00182F"/>
    <path d="M88 38 L100 145 Q140 159 180 145 L192 38 Z" fill="#F5F1E8"/>
    <rect x="82" y="27" width="116" height="17" rx="7" fill="#FFCB05"/>
    <image href="{LOGO_URL}" x="113" y="58" width="54" height="59"/>
    <text x="140" y="133" font-size="10" font-weight="bold" text-anchor="middle" fill="#00274C">FAIRLANE</text>
    <g transform="translate(22 107) rotate(-12)"><path d="M0 32 Q-2 0 40 0 Q82 0 80 32 L63 21 Q40 47 17 21 Z" fill="#D99A30"/><path d="M19 6 Q12 19 17 26 M34 1 Q27 18 32 34 M49 1 Q56 18 49 34 M64 6 Q72 19 63 26" stroke="#B5761F" stroke-width="3" fill="none"/></g>
    </svg></div>''', unsafe_allow_html=True)
    st.markdown('<div style="text-align:center;color:white;font-size:26px;font-weight:800;margin-bottom:18px">What type of order will this be?</div>', unsafe_allow_html=True)
    for option in ("Pickup", "Delivery", "Just browsing"):
        if st.button(option, key=f"fulfillment_{option.replace(chr(32), chr(95))}", use_container_width=True):
            item = st.session_state.pending_item
            st.session_state.pending_item = None
            st.session_state.order_dialog = False
            if option == "Just browsing":
                navigate("Menu")
            st.session_state.order_type = option
            if item:
                add_to_cart(item, 1)
                navigate("Order")
            navigate("Menu")


SIZE_ADJUSTMENTS = {"Small": -0.50, "Medium": 0.0, "Large": 0.50}
SIZE_VOLUMES = {"Small": 12, "Medium": 16, "Large": 20}

def base_item(item):
    return item.split(" · ", 1)[0]

def get_price(item):
    name, _, size = item.partition(" · ")
    item = name
    for products in MENU.values():
        if item in products:
            return round(products[item] + (SIZE_ADJUSTMENTS.get(size, 0) if item not in MENU["Food"] else 0), 2)
    return 0.0


def get_category(item):
    item = base_item(item)
    for category, products in MENU.items():
        if item in products:
            return category
    return "Other"


def cart_total():
    return sum(
        get_price(item) * quantity
        for item, quantity in st.session_state.cart.items()
    )


def add_to_cart(item, quantity):
    st.session_state.cart[item] = (
        st.session_state.cart.get(item, 0) + quantity
    )

    cart_key = f"cart_qty_{item}"

    if cart_key in st.session_state:
        st.session_state[cart_key] = st.session_state.cart[item]


def format_hour(hour):
    return datetime.strptime(
        str(hour % 24), "%H"
    ).strftime("%I:%M %p").lstrip("0")


def business_status():
    now = datetime.now(TIMEZONE)
    day = now.strftime("%A")
    opening, closing = HOURS[day]
    current = now.hour + now.minute / 60

    return day, opening, closing, opening <= current < closing


def format_chat_message(message):
    return re.sub(
        r"(?<!\\)\$",
        lambda match: r"\$",
        str(message),
    )


MENU_SECTIONS = {
        "The Latest": {"Seasonal Favorites": ["Cherry Mocha Latte"]},
        "Coffee & Espresso": {"Hot Coffee & Espresso": ["Latte", "Cappuccino", "Americano"], "Cold Coffee & Espresso": ["Cold Brew", "Caramel Macchiato", "Vanilla Cloud Einspänner"]},
        "Tea": {"Hot Tea & Lattes": ["Chai Latte", "Matcha Latte", "London Fog Latte", "Hot Tea"], "Iced Tea": ["Iced Tea"]},
        "Food": {"Bakery": ["Butter Croissant", "Blueberry Muffin", "Bagel with Cream Cheese"], "Breakfast": ["Breakfast Sandwich"]},
    }

PAGE_SLUGS = {"Home": "home", "Menu": "menu", "Product": "product", "Order": "basket", "Checkout": "checkout", "Confirmation": "confirmation", "About Us": "about", "Contact": "contact", "Management": "management"}


def item_slug(item):
    return item.lower().replace(" ", "-")


def restore_route():
    # Restore only on a new session; normal widget callbacks own navigation.
    if st.session_state.get("route_initialized"):
        return
    st.session_state.route_initialized = True
    pages = {slug: page for page, slug in PAGE_SLUGS.items()}
    page = pages.get(st.query_params.get("page", "home"), "Home")
    sections = {section: items for group in MENU_SECTIONS.values() for section, items in group.items()}
    section = st.query_params.get("section", "Seasonal Favorites")
    st.session_state.visual_menu_section = section if section in sections else "Seasonal Favorites"
    if page == "Product":
        items = {item_slug(item): item for item in DESCRIPTIONS}
        item = items.get(st.query_params.get("item", ""))
        if item:
            st.session_state.maizie_product = item
            st.session_state.visual_menu_section = next(section for section, products in sections.items() if item in products)
            size = st.query_params.get("size", "Medium")
            st.session_state.product_size = size if size in SIZE_ADJUSTMENTS else "Medium"
        else:
            page = "Menu"
    st.session_state.page = page
    sync_route()


restore_route()


@st.cache_data(show_spinner=False, max_entries=128)
def optimized_product_image(path, modified_ns):
    with Image.open(path) as image:
        image = image.convert("RGBA")
        image.thumbnail((640, 640), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        image.save(buffer, format="WEBP", quality=88, method=4)
    return "data:image/webp;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def select_menu_section(label):
    st.session_state.visual_menu_section = label
    st.session_state.pop("maizie_product", None)
    sync_route()


def open_maizie_product(item):
    for group in MENU_SECTIONS.values():
        for section, products in group.items():
            if item in products:
                st.session_state.visual_menu_section = section
                st.session_state.maizie_product = item
                st.session_state.order_dialog = False
                st.session_state.pending_item = None
                st.session_state.page = "Product"
                st.session_state.product_size = "Medium"
                sync_route()
                return


def maizie_product_links(answer, message_index):
    # Match longer menu names first, avoiding nested matches such as Latte.
    names = sorted(DESCRIPTIONS, key=len, reverse=True)
    pattern = r"(?<!\w)(?:" + "|".join(map(re.escape, names)) + r")(?!\w)"
    canonical = {name.casefold(): name for name in names}
    found = list(dict.fromkeys(canonical[m.group().casefold()]
                               for m in re.finditer(pattern, answer, re.I)))
    if found:
        with st.container(key=f"maizie_links_{message_index}"):
            for item in found:
                st.button(f"{item} →", key=f"maizie_product_{message_index}_{item}",
                          on_click=open_maizie_product, args=(item,),
                          use_container_width=True)


def get_openai_client():
    from openai import OpenAI

    api_key = st.secrets.get("OPENAI_API_KEY", None)

    if not api_key:
        raise ValueError("Missing OpenAI API key.")

    return OpenAI(api_key=api_key)


# ============================================================
# MANAGEMENT DASHBOARD FUNCTIONS
# ============================================================

def load_demo_data():

    if st.session_state.demo_orders:
        return

    rng = random.Random(42)

    customer_names = [
        "Alex",
        "Jordan",
        "Taylor",
        "Morgan",
        "Casey",
        "Jamie",
        "Riley",
        "Cameron",
        "Avery",
        "Parker",
    ]

    products = [
        item
        for category in MENU.values()
        for item in category
    ]

    weights = [
        5 if item == "Cherry Mocha Latte"
        else 3 if item in [
            "Latte",
            "Caramel Macchiato",
            "Cold Brew",
        ]
        else 1
        for item in products
    ]

    now = datetime.now(TIMEZONE)
    demo_orders = []

    for i in range(40):

        items = {}
        number_of_items = rng.randint(1, 4)

        for _ in range(number_of_items):

            item = rng.choices(
                products,
                weights=weights,
                k=1,
            )[0]

            items[item] = items.get(item, 0) + 1

        total = sum(
            get_price(item) * qty
            for item, qty in items.items()
        )

        order_date = (
            now - timedelta(days=rng.randint(0, 6))
        ).replace(
            hour=rng.randint(10, 21),
            minute=rng.randint(0, 59),
            second=0,
            microsecond=0,
        )

        if order_date > now:
            order_date = now - timedelta(minutes=i + 1)

        demo_orders.append({
            "order_id": f"DEMO-{i + 1:03d}",
            "name": f"Demo {rng.choice(customer_names)}",
            "pickup": "As soon as possible",
            "instructions": "",
            "items": items,
            "total": round(total, 2),
            "date": order_date.isoformat(),
            "source": "Demo",
        })

    st.session_state.demo_orders = demo_orders
    st.session_state.business_insights = None
    st.session_state.insights_signature = None


def clear_demo_data():

    st.session_state.demo_orders = []
    st.session_state.business_insights = None
    st.session_state.insights_signature = None


def get_dashboard_orders(source, period):

    actual_orders = [
        {**order, "source": "Actual"}
        for order in st.session_state.orders
    ]

    demo_orders = st.session_state.demo_orders

    if source == "Actual orders only":
        orders = actual_orders

    elif source == "Demo orders only":
        orders = demo_orders

    else:
        orders = actual_orders + demo_orders

    today = datetime.now(TIMEZONE).date()
    filtered_orders = []

    for order in orders:

        order_date = datetime.fromisoformat(order["date"])

        if order_date.tzinfo is None:
            order_date = order_date.replace(tzinfo=TIMEZONE)

        order_day = order_date.astimezone(TIMEZONE).date()

        if period == "Today" and order_day != today:
            continue

        if period == "Last 7 days":

            if not (
                today - timedelta(days=6)
                <= order_day
                <= today
            ):
                continue

        filtered_orders.append(order)

    return sorted(
        filtered_orders,
        key=lambda order: order["date"],
        reverse=True,
    )


def calculate_sales_metrics(orders):

    total_revenue = sum(
        order["total"] for order in orders
    )

    total_orders = len(orders)

    units_sold = sum(
        sum(order["items"].values())
        for order in orders
    )

    average_order = (
        total_revenue / total_orders
        if total_orders else 0
    )

    product_sales = Counter()
    category_revenue = Counter()
    daily_revenue = Counter()

    for order in orders:

        order_date = datetime.fromisoformat(order["date"])

        if order_date.tzinfo is None:
            order_date = order_date.replace(tzinfo=TIMEZONE)

        date_label = order_date.astimezone(
            TIMEZONE
        ).date().isoformat()

        daily_revenue[date_label] += order["total"]

        for item, quantity in order["items"].items():

            product_sales[base_item(item)] += quantity

            category = get_category(item)

            category_revenue[category] += (
                get_price(item) * quantity
            )

    return {
        "total_revenue": round(total_revenue, 2),
        "total_orders": total_orders,
        "units_sold": units_sold,
        "average_order": round(average_order, 2),
        "product_sales": dict(
            product_sales.most_common()
        ),
        "category_revenue": {
            category: round(revenue, 2)
            for category, revenue
            in category_revenue.items()
        },
        "daily_revenue": {
            date: round(revenue, 2)
            for date, revenue
            in sorted(daily_revenue.items())
        },
    }


def generate_business_insights(
    metrics,
    source,
    period,
    demo_count,
    actual_count,
):

    client = get_openai_client()

    system_prompt = """
You are FairlaneGPT, a business intelligence assistant
for Fairlane Coffee House.

Analyze the supplied sales data and provide a concise
executive summary for coffee shop management.

Use only the supplied sales data.

Clearly distinguish generated demo transactions from
customer-created test orders. Neither represents real
commercial revenue.

Do not invent costs, profit margins, customer demographics,
customer satisfaction, growth rates, or explanations for
sales fluctuations.

Revenue is gross simulated menu sales, not profit.

Use the following format:

### Sales Performance
Two concise sentences summarizing revenue, orders,
and average order value.

### Product Performance
Two concise sentences identifying leading products
and revenue categories.

### Recommended Actions
Exactly three short bullet points containing practical
management recommendations supported by the data.

### Data Limitations
One short sentence explaining the limitations of
the simulated data.

Keep the entire response under 200 words.

Use ordinary dollar amounts, not LaTeX or mathematical
formatting. Avoid repeating the same statistics.
"""

    data = {
        "data_source": source,
        "reporting_period": period,
        "customer_created_test_orders": actual_count,
        "simulated_demo_orders": demo_count,
        "sales_metrics": metrics,
    }

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": (
                    "Analyze the following sales data:\n"
                    + json.dumps(data, indent=2)
                ),
            },
        ],
        max_tokens=400,
    )

    return (
        response.choices[0].message.content
        or "No business insights were generated."
    )


def dashboard_kpi(label, value, description):

    st.markdown(
        f'<div class="dashboard-kpi">'
        f'<div class="kpi-label">{html.escape(label)}</div>'
        f'<div class="kpi-value">{html.escape(value)}</div>'
        f'<div class="kpi-description">'
        f'{html.escape(description)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def style_dashboard_chart(chart):

    return (
        chart
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor="white",
            titleColor="white",
            gridColor="#315675",
            domainColor="#315675",
            tickColor="#315675",
            labelFont="Nunito Sans",
            titleFont="Nunito Sans",
            labelFontSize=12,
            titleFontSize=13,
        )
        .configure_legend(
            labelColor="white",
            titleColor="white",
        )
        .configure(background=NAVY)
    )


# ============================================================
# FAIRLANE LOGOS
# ============================================================

LOGO_SVG = f"""
<svg xmlns="http://www.w3.org/2000/svg"
     width="100" height="110" viewBox="0 0 100 110">
  <path d="M8 5 L28 19 Q50 9 72 19 L92 5
           L85 58 Q79 91 50 105 Q21 91 15 58 Z"
        fill="{MAIZE}"/>
  <path d="M27 40 L40 34 L50 39 L60 34 L73 40
           L69 72 L50 91 L31 72 Z"
        fill="{NAVY}"/>
  <path d="M31 49 L44 53 L39 60 Z"
        fill="{MAIZE}"/>
  <path d="M69 49 L56 53 L61 60 Z"
        fill="{MAIZE}"/>
  <path d="M43 72 L57 72 L50 81 Z"
        fill="{MAIZE}"/>
</svg>
"""

CHAT_SVG = (
    LOGO_SVG
    .replace(f'fill="{MAIZE}"', 'fill="TEMP"')
    .replace(f'fill="{NAVY}"', f'fill="{MAIZE}"')
    .replace('fill="TEMP"', f'fill="{NAVY}"')
)

LOGO_URL = "data:image/svg+xml," + quote(
    LOGO_SVG.strip()
)

CHAT_LOGO_URL = "data:image/svg+xml," + quote(
    CHAT_SVG.strip()
)

BRAND_SVG = f"""
<svg xmlns="http://www.w3.org/2000/svg"
     width="350" height="85" viewBox="0 0 350 85">

  <g transform="translate(0, 3) scale(0.72)">
    <path d="M8 5 L28 19 Q50 9 72 19 L92 5
             L85 58 Q79 91 50 105 Q21 91 15 58 Z"
          fill="{MAIZE}"/>
    <path d="M27 40 L40 34 L50 39 L60 34 L73 40
             L69 72 L50 91 L31 72 Z"
          fill="{NAVY}"/>
    <path d="M31 49 L44 53 L39 60 Z"
          fill="{MAIZE}"/>
    <path d="M69 49 L56 53 L61 60 Z"
          fill="{MAIZE}"/>
    <path d="M43 72 L57 72 L50 81 Z"
          fill="{MAIZE}"/>
  </g>

  <text x="120" y="39"
        fill="#FFFFFF"
        font-family="Arial, sans-serif"
        font-size="27"
        font-weight="900">FAIRLANE</text>

  <text x="120" y="66"
        fill="{MAIZE}"
        font-family="Arial, sans-serif"
        font-size="11"
        font-weight="900"
        letter-spacing="4">COFFEE HOUSE</text>

</svg>
"""

BRAND_URL = "data:image/svg+xml," + quote(
    BRAND_SVG.strip()
)

# ============================================================
# WEBSITE STYLING
# ============================================================

st.markdown(
    f"""
<style>

@import url('https://fonts.googleapis.com/css2?family=Nunito+Sans:wght@400;500;600;700;800;900&display=swap');

html, body, .stApp {{
    font-family: 'Nunito Sans', sans-serif !important;
}}

.stApp {{
    background-color: {NAVY} !important;
    color: white !important;
}}

[data-testid="stHeader"] {{
    background: {NAVY} !important;
    height: 3rem !important;
}}

[data-testid="stMainBlockContainer"] {{
    max-width: 1800px !important;
    padding-top: 3.5rem !important;
    padding-bottom: 2rem !important;
}}

[data-testid="stMainBlockContainer"]
[data-testid="stHorizontalBlock"] {{
    overflow: visible !important;
}}

h1, h2, h3, h4, p, label {{
    font-family: 'Nunito Sans', sans-serif !important;
}}

h1, h2, h3, h4 {{
    color: white !important;
}}

[data-testid="stMarkdownContainer"] p {{
    color: white;
}}

/* Improved caption contrast */

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p,
[data-testid="stCaptionContainer"] span {{
    color: #D0DFEE !important;
    opacity: 1 !important;
}}

[data-testid="stWidgetLabel"] p {{
    color: #FFFFFF !important;
    font-weight: 700 !important;
}}

.nav-rule {{
    height: 2px;
    background: {MAIZE};
    margin: 12px 0 28px;
}}

/* ============================================================
   BUTTONS
============================================================ */

div.stButton > button,
div.stFormSubmitButton > button,
div.stDownloadButton > button,
[data-testid="stDownloadButton"] button {{
    background-color: {MAIZE} !important;
    color: {NAVY} !important;
    border: none !important;
    border-radius: 30px !important;
    font-weight: 800 !important;
    padding: 0.55rem 1.25rem !important;
    min-height: 43px !important;
    box-shadow: none !important;
}}

div.stButton > button:hover,
div.stFormSubmitButton > button:hover,
div.stDownloadButton > button:hover,
[data-testid="stDownloadButton"] button:hover {{
    background-color: #FFE16A !important;
    color: {NAVY} !important;
}}

div.stButton > button p,
div.stFormSubmitButton > button p,
div.stDownloadButton > button p,
div.stDownloadButton > button span,
[data-testid="stDownloadButton"] button p,
[data-testid="stDownloadButton"] button span {{
    color: {NAVY} !important;
    font-weight: 800 !important;
}}

div.stButton > button:disabled,
div.stFormSubmitButton > button:disabled {{
    background: #355775 !important;
    color: #D0DFEE !important;
    cursor: not-allowed !important;
    opacity: 0.65 !important;
}}

div.stButton > button:disabled p,
div.stFormSubmitButton > button:disabled p {{
    color: #D0DFEE !important;
}}

/* ============================================================
   CLICKABLE HOME LOGO
============================================================ */

.st-key-fairlane_home,
.st-key-fairlane_home [data-testid="stButton"],
.st-key-fairlane_home .stButton {{
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
    margin: 0 !important;
    box-shadow: none !important;
    overflow: visible !important;
}}

.st-key-fairlane_home div.stButton > button,
.st-key-fairlane_home div.stButton > button:hover,
.st-key-fairlane_home div.stButton > button:active,
.st-key-fairlane_home div.stButton > button:focus {{
    display: block !important;
    background: transparent url("{BRAND_URL}")
        no-repeat left center !important;
    background-color: transparent !important;
    background-image: url("{BRAND_URL}") !important;
    background-size: contain !important;
    background-position: left center !important;
    background-repeat: no-repeat !important;
    width: 100% !important;
    max-width: 350px !important;
    min-width: 0 !important;
    height: 85px !important;
    min-height: 85px !important;
    max-height: 85px !important;
    border: none !important;
    border-radius: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
    color: transparent !important;
    box-shadow: none !important;
    outline: none !important;
    cursor: pointer !important;
}}

.st-key-fairlane_home div.stButton > button
[data-testid="stMarkdownContainer"] {{
    opacity: 0 !important;
    color: transparent !important;
    background: transparent !important;
}}

.st-key-fairlane_home div.stButton > button p {{
    color: transparent !important;
    opacity: 0 !important;
}}

.st-key-fairlane_home div.stButton > button:focus:not(:focus-visible) {{
    outline: none !important;
    box-shadow: none !important;
}}

.st-key-fairlane_home div.stButton > button:focus-visible {{
    outline: 2px solid {MAIZE} !important;
    outline-offset: 3px !important;
}}

/* ============================================================
   NAVIGATION
============================================================ */

.st-key-nav_menu button,
.st-key-nav_about button,
.st-key-nav_contact button {{
    background-color: {MAIZE} !important;
    color: {NAVY} !important;
    border-radius: 30px !important;
    font-weight: 900 !important;
    letter-spacing: 1px !important;
}}

.st-key-nav_menu button p,
.st-key-nav_about button p,
.st-key-nav_contact button p {{
    color: {NAVY} !important;
}}

/* ============================================================
   BUSINESS HOURS
============================================================ */

[data-testid="stExpander"] {{
    border: 1px solid {MAIZE} !important;
    border-radius: 12px !important;
    background: transparent !important;
}}

[data-testid="stExpander"] summary {{
    color: white !important;
    font-weight: 800 !important;
    min-height: 46px !important;
}}

[data-testid="stExpander"] summary p {{
    font-size: 13px !important;
    color: white !important;
}}

/* ============================================================
   HOME BANNER
============================================================ */

.st-key-coffee_banner {{
    background: {MAIZE} !important;
    border-radius: 7px !important;
    padding: 14px 20px !important;
}}

.st-key-coffee_banner [data-testid="stHorizontalBlock"] {{
    align-items: center !important;
    justify-content: center !important;
    flex-wrap: wrap !important;
    gap: 16px !important;
}}

.st-key-coffee_banner [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
    flex: 0 1 auto !important;
    width: auto !important;
    min-width: 0 !important;
    margin: 0 !important;
    align-self: center !important;
}}

.st-key-coffee_banner [data-testid="stMarkdownContainer"] {{
    margin: 0 !important;
    padding: 0 !important;
}}

.banner-heading {{
    color: {NAVY} !important;
    font-size: clamp(21px, 2.2vw, 31px);
    font-weight: 900;
    line-height: 1.1;
    text-align: center;
    margin: 0 !important;
    padding: 0 !important;
}}

/* ============================================================
   SOLID NAVY ORDER BUTTON
============================================================ */

.st-key-home_order_pill button,
.st-key-home_order_pill div.stButton > button,
.st-key-home_order_pill button[kind="secondary"],
.st-key-coffee_banner .st-key-home_order_pill button {{
    background: {NAVY} !important;
    background-color: {NAVY} !important;
    color: white !important;
    border: 2px solid {NAVY} !important;
    border-radius: 999px !important;
    min-height: 50px !important;
    padding: 0.65rem 1.4rem !important;
    white-space: nowrap !important;
    box-shadow: none !important;
    font-weight: 900 !important;
}}

.st-key-coffee_banner .st-key-home_order_pill div.stButton > button p,
.st-key-coffee_banner .st-key-home_order_pill div.stButton > button span,
.st-key-coffee_banner .st-key-home_order_pill div.stButton > button [data-testid="stMarkdownContainer"] {{
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}}

.st-key-home_order_pill button:hover,
.st-key-home_order_pill button:focus,
.st-key-home_order_pill button:active {{
    background: {NAVY} !important;
    background-color: {NAVY} !important;
    color: white !important;
    border-color: {NAVY} !important;
}}

.st-key-home_order_pill button:hover p,
.st-key-home_order_pill button:focus p,
.st-key-home_order_pill button:active p {{
    color: white !important;
}}

/* ============================================================
   CHERRY MOCHA PROMOTION
============================================================ */

.st-key-promo_section {{
    border: 2px solid {MAIZE} !important;
    border-radius: 19px !important;
    overflow: hidden !important;
    background: {NAVY} !important;
}}

.st-key-promo_section [data-testid="stHorizontalBlock"] {{
    gap: 0 !important;
    align-items: stretch !important;
}}

.st-key-promo_image {{
    height: 100% !important;
}}

.st-key-promo_image [data-testid="stImage"] {{
    width: 100% !important;
    height: 100% !important;
}}

.st-key-promo_image [data-testid="stImage"] img {{
    display: block !important;
    width: 100% !important;
    height: 100% !important;
    min-height: 430px !important;
    object-fit: cover !important;
    border-radius: 0 !important;
}}

.st-key-promo_copy {{
    padding: 45px 40px !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
}}

.promo-label {{
    color: {MAIZE};
    font-weight: 900;
    font-size: 17px;
    letter-spacing: 4px;
    margin-bottom: 22px;
}}

.promo-title {{
    color: white;
    font-size: clamp(32px, 4vw, 57px);
    font-weight: 900;
    line-height: 1.15;
    margin-bottom: 25px;
}}

.promo-description {{
    color: white;
    font-size: clamp(16px, 1.6vw, 21px);
    line-height: 1.55;
    margin-bottom: 18px;
}}

/* ============================================================
   CONTENT
============================================================ */

.section-title {{
    color: white;
    font-size: clamp(30px, 3vw, 44px);
    font-weight: 900;
    margin-bottom: 16px;
}}

.info-card {{
    background: {CARD_BLUE};
    color: white;
    padding: 20px;
    border-radius: 14px;
    margin: 15px 0;
}}

.cart-heading {{
    background: {CARD_BLUE};
    border: 1px solid {MAIZE};
    border-radius: 16px;
    padding: 20px;
    margin-bottom: 18px;
}}

.cart-heading-title {{
    color: {MAIZE};
    font-size: 25px;
    font-weight: 900;
}}

.cart-item {{
    padding: 12px 0;
    border-bottom: 1px solid #315675;
    color: white;
}}

.cart-total {{
    color: {MAIZE};
    font-size: 27px;
    font-weight: 900;
    margin: 20px 0;
}}

div[data-testid="stForm"] {{
    border: 1px solid #315675;
    border-radius: 15px;
    padding: 20px;
}}

/* ============================================================
   FORM INPUTS
============================================================ */

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] > div > div {{
    background: #F1F3F7 !important;
    color: {NAVY} !important;
    border-radius: 9px !important;
}}

[data-testid="stSelectbox"] [data-baseweb="select"],
[data-testid="stSelectbox"] [data-baseweb="select"] span,
[data-testid="stSelectbox"] [data-baseweb="select"] svg {{
    color: {NAVY} !important;
}}

/* ============================================================
   MANAGEMENT DASHBOARD
============================================================ */

.dashboard-header {{
    border-bottom: 2px solid {MAIZE};
    padding: 8px 0 25px;
    margin-bottom: 20px;
}}

.dashboard-eyebrow {{
    color: {MAIZE};
    font-size: 13px;
    font-weight: 900;
    letter-spacing: 3px;
    margin-bottom: 12px;
}}

.dashboard-title {{
    color: white;
    font-size: clamp(32px, 4vw, 48px);
    font-weight: 900;
    line-height: 1.15;
}}

.dashboard-subtitle {{
    color: #D0DFEE;
    font-size: 16px;
    margin-top: 12px;
}}

.dashboard-kpi {{
    background: {CARD_BLUE};
    border: 1px solid #315675;
    border-top: 4px solid {MAIZE};
    border-radius: 14px;
    padding: 24px 20px;
    min-height: 155px;
    box-sizing: border-box;
}}

.kpi-label {{
    color: #E3EDF6;
    font-size: 15px;
    font-weight: 700;
    margin-bottom: 12px;
}}

.kpi-value {{
    color: {MAIZE};
    font-size: clamp(27px, 3vw, 39px);
    font-weight: 900;
    line-height: 1.1;
    font-variant-numeric: tabular-nums;
}}

.kpi-description {{
    color: #D0DFEE;
    font-size: 12px;
    margin-top: 12px;
}}

.dashboard-section {{
    color: white;
    font-size: 23px;
    font-weight: 900;
    margin-top: 24px;
    margin-bottom: 8px;
}}

.dashboard-ai-header {{
    color: {MAIZE};
    font-size: 25px;
    font-weight: 900;
    margin-bottom: 12px;
}}

.st-key-dashboard_insights {{
    background: {CARD_BLUE} !important;
    border: 1px solid {MAIZE} !important;
    border-radius: 16px !important;
    padding: 25px !important;
}}

.st-key-dashboard_insights p,
.st-key-dashboard_insights li {{
    color: white !important;
    line-height: 1.65 !important;
    overflow-wrap: anywhere !important;
}}

.st-key-dashboard_insights h2,
.st-key-dashboard_insights h3,
.st-key-dashboard_insights h4 {{
    color: {MAIZE} !important;
    font-size: 20px !important;
    font-weight: 800 !important;
    margin-top: 16px !important;
    margin-bottom: 6px !important;
}}

.st-key-dashboard_insights
[data-testid="stCaptionContainer"] p {{
    color: #D0DFEE !important;
}}

.st-key-clear_demo button {{
    background: transparent !important;
    color: {MAIZE} !important;
    border: 1px solid {MAIZE} !important;
}}

.st-key-clear_demo button p {{
    color: {MAIZE} !important;
}}

.st-key-clear_demo button:hover {{
    background: {CARD_BLUE} !important;
    color: {MAIZE} !important;
}}

.st-key-clear_demo button:disabled {{
    background: transparent !important;
    border: 1px solid #66829C !important;
    opacity: 0.55 !important;
}}

.st-key-clear_demo button:disabled p {{
    color: #D0DFEE !important;
}}

/* CSV export button */

.st-key-sales_export button,
.st-key-sales_export button:hover {{
    background-color: {MAIZE} !important;
    color: {NAVY} !important;
    border: none !important;
    border-radius: 30px !important;
    min-height: 43px !important;
    padding: 0.65rem 1.4rem !important;
}}

.st-key-sales_export button p,
.st-key-sales_export button span,
.st-key-sales_export button svg {{
    color: {NAVY} !important;
    fill: currentColor !important;
    font-weight: 800 !important;
}}

.st-key-sales_export button:hover {{
    background-color: #FFE16A !important;
}}

/* ============================================================
   FLOATING FAIRLANEGPT BUTTON
============================================================ */

.st-key-fairlane_chat {{
    position: fixed !important;
    right: 26px !important;
    bottom: 25px !important;
    z-index: 99999 !important;
    width: 76px !important;
    height: 76px !important;
    min-width: 76px !important;
    max-width: 76px !important;
    overflow: visible !important;
}}

.st-key-fairlane_chat [data-testid="stPopover"] {{
    width: 76px !important;
    height: 76px !important;
}}

.st-key-fairlane_chat [data-testid="stPopover"] > button,
.st-key-fairlane_chat button[data-testid="stPopoverButton"] {{
    width: 76px !important;
    min-width: 76px !important;
    max-width: 76px !important;
    height: 76px !important;
    min-height: 76px !important;
    max-height: 76px !important;
    border-radius: 50% !important;
    border: 0 !important;
    background-color: {MAIZE} !important;
    background-image: url("{CHAT_LOGO_URL}") !important;
    background-position: center !important;
    background-size: 48px 54px !important;
    background-repeat: no-repeat !important;
    box-shadow: 0 5px 18px rgba(0,0,0,.25) !important;
    padding: 0 !important;
    font-size: 0 !important;
    color: transparent !important;
    overflow: hidden !important;
}}

.st-key-fairlane_chat [data-testid="stPopover"] > button *,
.st-key-fairlane_chat button[data-testid="stPopoverButton"] * {{
    font-size: 0 !important;
    color: transparent !important;
    opacity: 0 !important;
}}

/* ============================================================
   FAIRLANEGPT CHAT WINDOW
============================================================ */

[data-testid="stPopoverBody"] {{
    background: #FFFFFF !important;
    color: {NAVY} !important;
    border: 1px solid #D7E3F0 !important;
    border-radius: 18px !important;
    max-width: calc(100vw - 32px) !important;
    box-sizing: border-box !important;
    overflow-wrap: anywhere !important;
}}

[data-testid="stPopoverBody"] h1,
[data-testid="stPopoverBody"] h2,
[data-testid="stPopoverBody"] h3,
[data-testid="stPopoverBody"] h4,
[data-testid="stPopoverBody"] p,
[data-testid="stPopoverBody"] label,
[data-testid="stPopoverBody"] span {{
    color: {NAVY} !important;
}}

[data-testid="stPopoverBody"]
[data-testid="stMarkdownContainer"] p {{
    color: {NAVY} !important;
}}

[data-testid="stPopoverBody"]
[data-testid="stCaptionContainer"],
[data-testid="stPopoverBody"]
[data-testid="stCaptionContainer"] p,
[data-testid="stPopoverBody"]
[data-testid="stCaptionContainer"] span {{
    color: #486681 !important;
}}

[data-testid="stPopoverBody"]
[data-testid="stWidgetLabel"] p {{
    color: {NAVY} !important;
}}

[data-testid="stPopoverBody"] [data-testid="stAlert"] {{
    background-color: #E7F0FC !important;
    border-radius: 12px !important;
}}

[data-testid="stPopoverBody"] [data-testid="stAlert"] p {{
    color: {NAVY} !important;
}}

[data-testid="stPopoverBody"] [data-testid="stChatMessage"] {{
    background: #F0F5FB !important;
    border-radius: 12px !important;
    min-width: 0 !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
    overflow-wrap: anywhere !important;
}}

[data-testid="stPopoverBody"]
[data-testid="stChatMessageContent"] {{
    min-width: 0 !important;
    max-width: 100% !important;
    overflow-wrap: anywhere !important;
    word-break: normal !important;
    white-space: normal !important;
}}

[data-testid="stPopoverBody"]
[data-testid="stChatMessage"]
[data-testid="stMarkdownContainer"] {{
    min-width: 0 !important;
    max-width: 100% !important;
    overflow-wrap: anywhere !important;
    white-space: normal !important;
}}

[data-testid="stPopoverBody"] [data-testid="stChatMessage"] p {{
    color: {NAVY} !important;
    white-space: pre-wrap !important;
    overflow-wrap: anywhere !important;
    word-break: normal !important;
    line-height: 1.6 !important;
}}

[data-testid="stPopoverBody"] [data-testid="stChatMessage"] li {{
    color: {NAVY} !important;
    overflow-wrap: anywhere !important;
}}

[data-testid="stPopoverBody"] pre {{
    max-width: 100% !important;
    white-space: pre-wrap !important;
    overflow-wrap: anywhere !important;
}}

[data-testid="stPopoverBody"] input,
[data-testid="stPopoverBody"] textarea {{
    background: #F1F3F7 !important;
    color: {NAVY} !important;
    -webkit-text-fill-color: {NAVY} !important;
}}

[data-testid="stPopoverBody"] input::placeholder,
[data-testid="stPopoverBody"] textarea::placeholder {{
    color: #697587 !important;
    -webkit-text-fill-color: #697587 !important;
}}

[data-testid="stPopoverBody"] div.stButton > button,
[data-testid="stPopoverBody"] div.stFormSubmitButton > button {{
    background: {MAIZE} !important;
    color: {NAVY} !important;
}}

[data-testid="stPopoverBody"] button p {{
    color: {NAVY} !important;
}}

/* ============================================================
   FOOTER
============================================================ */

.footer {{
    border-top: 1px solid #315675;
    padding-top: 23px;
    margin-top: 55px;
    color: #D0DFEE;
    font-size: 14px;
}}

.st-key-management_link div.stButton > button,
.st-key-management_link div.stButton > button:hover,
.st-key-management_link div.stButton > button:active {{
    background: transparent !important;
    background-color: transparent !important;
    color: #D0DFEE !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    padding: 0 !important;
    min-height: 25px !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    text-align: left !important;
}}

.st-key-management_link div.stButton > button p {{
    color: #D0DFEE !important;
    font-size: 13px !important;
    font-weight: 500 !important;
}}

.st-key-management_link div.stButton > button:hover p {{
    color: {MAIZE} !important;
    text-decoration: underline !important;
}}

/* ============================================================
   RESPONSIVE LAYOUT
============================================================ */

@media (max-width: 800px) {{

    .st-key-fairlane_home div.stButton > button {{
        height: 70px !important;
        min-height: 70px !important;
        max-height: 70px !important;
        max-width: 300px !important;
    }}

    .banner-heading {{
        text-align: center;
    }}

    .st-key-promo_copy {{
        padding: 25px 20px !important;
    }}

    .st-key-promo_image [data-testid="stImage"] img {{
        min-height: 250px !important;
    }}

    .st-key-fairlane_chat {{
        right: 14px !important;
        bottom: 16px !important;
    }}

    .dashboard-kpi {{
        min-height: 125px;
        padding: 18px;
    }}

    .st-key-dashboard_insights {{
        padding: 18px !important;
    }}

}}


[data-testid="stDialog"] [role="dialog"], [data-testid="stDialog"] [data-baseweb="modal"] > div > div {{
 background: #00274C !important; color: white !important;
}}
[data-testid="stDialog"] [data-testid="stDialogHeader"] h2 {{color:white !important;}}
[data-testid="stDialog"] button[aria-label="Close"] {{color:white !important;}}
[data-testid="stDialog"] .st-key-fulfillment_Delivery button {{background:transparent !important;border:1px solid #FFCB05 !important;color:white !important;}}
[data-testid="stDialog"] .st-key-fulfillment_Delivery button * {{color:white !important;}}
[data-testid="stDialog"] [class*="st-key-fulfillment_Just"] button {{background:transparent !important;border:0 !important;color:white !important;}}
[data-testid="stDialog"] [class*="st-key-fulfillment_Just"] button * {{color:white !important;}}
/* Floating business hours, isolated from FairlaneGPT */
[data-testid="stColumn"]:has(.fairlane-hours-marker) button[data-testid="stPopoverButton"],
.st-key-business_hours button[data-testid="stPopoverButton"] {{
    background: transparent !important;
    border: 1px solid {MAIZE} !important;
    border-radius: 12px !important;
    color: white !important;
    min-height: 46px !important;
    box-shadow: none !important;
}}
.st-key-business_hours button[data-testid="stPopoverButton"] p {{ color: white !important; font-size: 13px !important; }}
.st-key-business_hours button[data-testid="stPopoverButton"] strong,
.st-key-business_hours button[data-testid="stPopoverButton"] strong span {{ color: {'#4ADE80' if business_status()[3] else '#FF6262'} !important; }}
.st-key-business_hours button[data-testid="stPopoverButton"]:focus:not(:focus-visible) {{ outline: none !important; }}
.st-key-business_hours button[data-testid="stPopoverButton"]:focus-visible {{ outline: 2px solid {MAIZE} !important; }}
[data-testid="stPopoverBody"]:has(.fairlane-hours-marker) {{ background: {NAVY} !important; border: 1px solid {MAIZE} !important; }}
[data-testid="stPopoverBody"]:has(.fairlane-hours-marker) p,
[data-testid="stPopoverBody"]:has(.fairlane-hours-marker) span {{ color: white !important; }}
.fairlane-hours-marker {{ display: none; }}
</style>
""",
    unsafe_allow_html=True,
)

# ============================================================
# HEADER
# ============================================================

(
    header_brand,
    nav_menu,
    nav_about,
    nav_contact,
    header_hours,
    nav_basket,
) = st.columns(
    [2.10, 0.85, 1.10, 0.90, 2.65, 1.15],
    vertical_alignment="center",
)

with header_brand:

    with st.container(key="fairlane_home"):

        st.button(
            "Fairlane Coffee House — Home",
            key="fairlane_home_button",
            on_click=go_home,
            use_container_width=True,
        )

with nav_menu:

    if st.button("MENU", key="nav_menu"):
        navigate("Menu")

with nav_about:

    if st.button("ABOUT US", key="nav_about"):
        navigate("About Us")

with nav_contact:

    if st.button("CONTACT", key="nav_contact"):
        navigate("Contact")

with header_hours:

    day, opening, closing, is_open = business_status()

    status = (
        "Open"
        if is_open
        else "Closed"
    )

    hours_label = (
        f"**:{'green' if is_open else 'red'}[{status}]** · Today "
        f"{format_hour(opening)} – "
        f"{format_hour(closing)}"
    )

    with st.container(key="business_hours"):
        with st.popover(hours_label, use_container_width=True):

            st.markdown('<div class="fairlane-hours-marker"></div>', unsafe_allow_html=True)

            for weekday, times in HOURS.items():

                st.write(
                    f"**{weekday}:** "
                    f"{format_hour(times[0])} – "
                    f"{format_hour(times[1])}"
                )

st.markdown("""<style>
.st-key-nav_basket button {
    width: 48px !important;
    height: 48px !important;
    min-height: 48px !important;
    padding: 0 !important;
    border-radius: 50% !important;
    background: #FFCB05 url('data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2032%2032%22%20fill%3D%22none%22%20stroke%3D%22%2300274C%22%20stroke-width%3D%222.2%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpath%20d%3D%22M7%2011h18l2%2017H5z%22%2F%3E%3Cpath%20d%3D%22M11%2013V8a5%205%200%200%201%2010%200v5%22%2F%3E%3C%2Fsvg%3E') center / 27px 27px no-repeat !important;
    color: transparent !important;
}
.st-key-nav_basket button * { opacity: 0 !important; color: transparent !important; }
.st-key-nav_basket button { font-size: 0 !important; }
.st-key-nav_basket button:hover { background-color: #FFE16A !important; }
.st-key-nav_basket button:focus-visible { outline: 2px solid white !important; outline-offset: 3px; }
</style>""", unsafe_allow_html=True)

basket_item_count = sum(st.session_state.cart.values())
if basket_item_count:
    st.markdown(f"""<style>
    .st-key-nav_basket button {{ position: relative !important; overflow: visible !important; }}
    .st-key-nav_basket button::after {{
        content: "{basket_item_count}";
        position: absolute;
        top: -7px;
        right: -7px;
        min-width: 22px;
        height: 22px;
        padding: 0 4px;
        box-sizing: border-box;
        display: flex;
        align-items: center;
        justify-content: center;
        background: #00274C;
        color: #FFFFFF;
        border: 2px solid #FFCB05;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 900;
        line-height: 1;
        pointer-events: none;
        z-index: 2;
    }}
    </style>""", unsafe_allow_html=True)

with nav_basket:
    if st.button("View order", key="nav_basket"):
        navigate("Order")

st.markdown(
    '<div class="nav-rule"></div>',
    unsafe_allow_html=True,
)

# ============================================================
# HOME PAGE
# ============================================================

if st.session_state.page == "Home":

    with st.container(key="coffee_banner"):

        banner_text, banner_button = st.columns(
            [1, 1],
            vertical_alignment="center",
            gap="small",
        )

        with banner_text:

            st.markdown(
                '<div class="banner-heading">'
                "It's a great day for coffee"
                '</div>',
                unsafe_allow_html=True,
            )

        with banner_button:

            with st.container(key="home_order_pill"):

                if st.button(
                    "Start an order →",
                    key="home_order",
                    type="secondary",
                ):
                    begin_order()

    st.write("")

    with st.container(key="promo_section"):

        image_col, promo_col = st.columns(
            [1, 1],
            gap="small",
            vertical_alignment="center",
        )

        with image_col:

            with st.container(key="promo_image"):

                image_path = (
                    Path(__file__).parent
                    / "fairlane_cherry_mocha_clean.png"
                )

                if image_path.exists():

                    st.image(
                        str(image_path),
                        use_container_width=True,
                    )

                else:

                    st.warning(
                        "Cherry Mocha image not found. "
                        "Place fairlane_cherry_mocha_clean.png "
                        "in the same folder as app.py."
                    )

        with promo_col:

            with st.container(key="promo_copy"):

                st.markdown(
                    '<div class="promo-label">'
                    'SEASONAL FAVORITE'
                    '</div>'
                    '<div class="promo-title">'
                    'Cherry Mocha Latte'
                    '</div>'
                    '<div class="promo-description">'
                    'Rich espresso, cherry, and chocolate '
                    '— a bold twist on a classic.'
                    '</div>',
                    unsafe_allow_html=True,
                )

                if st.button(
                    "Try it today →",
                    key="cherry_button",
                ):
                    start_cherry_order()

# ============================================================
# MENU PAGE
# ============================================================

elif st.session_state.page == "Menu":
    st.markdown("""<style>
    .st-key-visual_menu_nav button[data-testid] {
        background: transparent !important; border: 0 !important;
        box-shadow: none !important; padding: 5px 0 !important;
        justify-content: flex-start !important; min-height: 34px !important;
        text-align: left !important; border-radius: 0 !important;
        color: #B9CDE0 !important;
    }
    .st-key-visual_menu_nav button[data-testid] * {color: inherit !important; font-weight: 500 !important;}
     .st-key-visual_menu_nav div.stButton > button[data-testid],
    .st-key-visual_menu_nav div.stButton > button[data-testid]:hover,
    .st-key-visual_menu_nav div.stButton > button[data-testid]:active,
    .st-key-visual_menu_nav div.stButton > button[data-testid]:focus {
        background: transparent !important;
        background-color: transparent !important;
        box-shadow: none !important;
    }
    .st-key-visual_menu_nav div.stButton > button[data-testid]:hover {color: #FFCB05 !important;}
    .st-key-visual_menu_nav div.stButton > button[data-testid]:focus:not(:focus-visible) {outline: none !important;}
    .st-key-visual_menu_nav div.stButton > button[data-testid]:focus-visible {outline: 1px dashed #FFCB05 !important; outline-offset: 2px;}
    .st-key-visual_menu_nav button[kind="primary"] {color: #FFCB05 !important;}
    .st-key-visual_menu_nav button[data-testid="stBaseButton-primary"] {color: #FFCB05 !important;}
    .menu-group-title {font-size: 23px; font-weight: 800; margin: 20px 0 4px; color: white;}
    .menu-product {text-align: center; min-height: 100px;}
    .menu-product-name {font-size: 21px; font-weight: 800; color: white;}
    .menu-product-price {font-size: 20px; font-weight: 800; color: #FFCB05; margin-top: 8px;}
    .menu-product-description {color: #B9CDE0; font-size: 15px;}
    .st-key-visual_menu_grid [data-testid="stImage"] {display:flex; justify-content:center;}
    .st-key-visual_menu_grid [data-testid="stImage"] img {max-width: 240px; width:100%; border-radius:50%;}
    </style>""", unsafe_allow_html=True)
    sections = MENU_SECTIONS
    if "visual_menu_section" not in st.session_state:
        st.session_state.visual_menu_section = "Seasonal Favorites"
    nav_col, product_col = st.columns([1, 3.5], gap="large")
    with nav_col:
        with st.container(key="visual_menu_nav"):
            for heading, subsections in sections.items():
                st.markdown(f'<div class="menu-group-title">{html.escape(heading)}</div>', unsafe_allow_html=True)
                for label in subsections:
                    st.button(label, key=f"visual_nav_{label}", type="primary" if st.session_state.visual_menu_section == label else "secondary", use_container_width=True, on_click=select_menu_section, args=(label,))
    with product_col:
        active = st.session_state.visual_menu_section
        products = next(items for group in sections.values() for label, items in group.items() if label == active)
        target = st.session_state.get("maizie_product")
        if target in products:
            products = [target] + [item for item in products if item != target]
        st.caption(f"Menu / {active}")
        st.markdown(f'<div class="section-title">{html.escape(active)}</div>', unsafe_allow_html=True)
        with st.container(key="visual_menu_grid"):
            for offset in range(0, len(products), 3):
                columns = st.columns(3, gap="large")
                for column, item in zip(columns, products[offset:offset+3]):
                    with column:
                        photo = Path(__file__).parent / "menu_images" / (base_item(item).lower().replace(" ", "_") + ".png")
                        with st.container(key=f"menu_photo_{offset}_{products.index(item)}"):
                            if photo.exists():
                                image_url = optimized_product_image(str(photo), photo.stat().st_mtime_ns)
                                selector = f".st-key-menu_photo_{offset}_{products.index(item)} div.stButton > button"
                                st.markdown(f"""<style>
                                {selector}, {selector}:hover, {selector}:active, {selector}:focus {{
                                    background: transparent url('{image_url}') center / contain no-repeat !important;
                                    background-color:transparent !important; outline:none !important; clip-path:circle(50%); 
                                    border:0 !important; box-shadow:none !important; border-radius:50% !important;
                                    width:100% !important; aspect-ratio:1; height:auto !important; padding:0 !important;
                                    color:transparent !important; cursor:pointer;
                                }}
                                {selector} * {{opacity:0 !important;}}
                                {selector}:focus-visible {{box-shadow:inset 0 0 0 3px #FFCB05 !important;}}
                                </style>""", unsafe_allow_html=True)
                            st.button(item, key=f"visual_order_{item}", use_container_width=True, on_click=open_maizie_product, args=(item,))
                        st.markdown(f'<div class="menu-product"><div class="menu-product-name">{html.escape(item)}</div><div class="menu-product-description">{html.escape(DESCRIPTIONS.get(item, ""))}</div><div class="menu-product-price">${get_price(item):.2f}</div></div>', unsafe_allow_html=True)

    if st.session_state.order_dialog:
        st.session_state.order_dialog = False
        choose_order_type()

# ============================================================
# ORDER PAGE
# ============================================================

elif st.session_state.page == "Product":
    item = st.session_state.get("maizie_product", "Cherry Mocha Latte")
    if item not in DESCRIPTIONS:
        navigate("Menu")
    section = st.session_state.get("visual_menu_section", "Seasonal Favorites")
    st.caption(f"Menu / {section} / {item}")
    if st.button("← Back to Menu", key="product_back"):
        navigate("Menu")
    st.markdown("""<style>
    .st-key-product_hero {background:#07345F; border-radius:18px; padding:18px 28px;}
    .st-key-product_hero [data-testid="stImage"] {display:flex !important; justify-content:center !important; align-items:center !important; width:100% !important; margin-inline:auto !important;}
    .st-key-product_hero [data-testid="stImage"] > div {margin-inline:auto !important;}
    .st-key-product_hero [data-testid="stImage"] img {display:block !important; margin-inline:auto !important;}
    .st-key-product_hero [data-testid="stColumn"]:first-child [data-testid="stElementContainer"] {width:100% !important;}
    .st-key-product_hero [data-testid="stImage"] img {width:100% !important; max-width:300px !important; height:auto !important; border-radius:50%; object-fit:contain;}
    .product-detail-title {font-size:clamp(26px,3vw,36px); font-weight:800; line-height:1.2; color:white; margin-bottom:12px;}
    .product-detail-description {font-size:18px; color:#D0DFEE; line-height:1.5;}
    .st-key-product_sizes [data-testid="stMarkdownContainer"] {margin:0;}
    @media(max-width:700px) {.st-key-product_hero {padding:12px;} .st-key-product_hero [data-testid="stImage"] img {max-width:220px !important;}}
    .st-key-product_sizes button {min-height:50px!important;}
    .st-key-product_sizes button[kind="secondary"] {background:transparent!important;border:1px solid #FFCB05!important;}
    .st-key-product_sizes button[kind="secondary"] p {color:white!important;}
    </style>""", unsafe_allow_html=True)
    with st.container(key="product_hero"):
        photo = Path(__file__).parent / "menu_images" / (item.lower().replace(" ", "_") + ".png")
        if photo.exists():
            image_url = optimized_product_image(str(photo), photo.stat().st_mtime_ns)
            picture = f'<img src="{image_url}" alt="{html.escape(item)}" style="display:block;width:100%;max-width:300px;height:auto;border-radius:50%;margin:0;">'
        else:
            picture = '<span>Product photo unavailable</span>'
        st.markdown(f'''<style>
        .product-hero-layout {{display:grid;grid-template-columns:minmax(0,300px) minmax(0,1fr);align-items:center;gap:40px;width:100%;margin:0;text-align:left;}}
        .product-hero-photo {{display:flex;align-items:center;justify-content:flex-start;min-width:0;}}
        @media(max-width:700px) {{.product-hero-layout {{grid-template-columns:1fr;gap:18px;text-align:left;}} .product-hero-photo img {{max-width:220px !important;}}}}
        </style><div class="product-hero-layout"><div class="product-hero-photo">{picture}</div><div><div class="product-detail-title">{html.escape(item)}</div><div class="product-detail-description">{html.escape(DESCRIPTIONS[item])}</div></div></div>''', unsafe_allow_html=True)
    is_drink = item not in MENU["Food"]
    selected = st.session_state.get("product_size", "Medium")
    options, summary = st.columns([1.2, 1], gap="large")
    with options:
        if is_drink:
            st.subheader("Size Options")
            with st.container(key="product_sizes"):
                cols = st.columns(3)
                for i, (col, size) in enumerate(zip(cols, SIZE_ADJUSTMENTS)):
                    with col:
                        cup = 35 + i * 9
                        st.markdown(f'''<div style="text-align:center;height:60px;display:flex;align-items:center;justify-content:center"><svg width="{cup}" height="{cup+12}" viewBox="0 0 60 75"><path d="M10 15 H50 L44 69 H16 Z" fill="#F5F1E8" stroke="#FFCB05"/><rect x="7" y="9" width="46" height="8" rx="3" fill="#FFCB05"/><path d="M21 31 L30 35 L39 31 L36 47 L30 53 L24 47 Z" fill="#FFCB05"/></svg></div>''', unsafe_allow_html=True)
                        if st.button(size, key=f"product_size_{size}", type="primary" if selected == size else "secondary", use_container_width=True):
                            st.session_state.product_size = size
                            sync_route()
                            st.rerun()
                        st.markdown(f'<div style="text-align:center;color:#D0DFEE">{SIZE_VOLUMES[size]} fl oz<br>${get_price(item + " · " + size):.2f}</div>', unsafe_allow_html=True)
        else:
            st.subheader("Fresh from Fairlane")
            st.write(DESCRIPTIONS[item])
    order_item = f"{item} · {selected}" if is_drink else item
    with summary:
        st.subheader("Your Selection")
        st.write(selected if is_drink else item)
        st.markdown(f'<div class="cart-total">${get_price(order_item):.2f}</div>', unsafe_allow_html=True)
        if st.button("Add to Order", key="product_add", use_container_width=True):
            begin_order(order_item)

elif st.session_state.page == "Order":
    count = sum(st.session_state.cart.values())
    st.title(f"Review Your Order ({count})")
    st.caption(st.session_state.order_type or "Choose order type at checkout")
    items_col, summary_col = st.columns([1.7, 1], gap="large")
    with items_col:
        if not st.session_state.cart:
            st.info("Your cart is empty. Explore the menu to add your favorites!")
        for item, qty in list(st.session_state.cart.items()):
            photo_col, detail_col, quantity_col = st.columns([1, 2, 1], vertical_alignment="center")
            with photo_col:
                photo = Path(__file__).parent / "menu_images" / (base_item(item).lower().replace(" ", "_") + ".png")
                if photo.exists():
                    st.image(str(photo), use_container_width=True)
            with detail_col:
                st.subheader(item)
                st.markdown(f"\\${get_price(item):.2f} each")
                if st.button("Remove", key=f"basket_remove_{item}"):
                    del st.session_state.cart[item]
                    st.rerun()
            with quantity_col:
                minus, count, plus = st.columns([1, 1, 1], vertical_alignment="center")
                with minus:
                    if st.button("−", key=f"basket_minus_{item}", disabled=qty <= 1):
                        st.session_state.cart[item] -= 1
                        st.rerun()
                with count:
                    st.write(str(qty))
                with plus:
                    if st.button("+", key=f"basket_plus_{item}"):
                        st.session_state.cart[item] += 1
                        st.rerun()
                st.markdown(f"**\\${get_price(item)*qty:.2f}**")
            st.divider()
        if st.button("← Back to Menu", key="basket_continue"):
            navigate("Menu")
    with summary_col:
        st.subheader("Order Summary")
        st.markdown(f"### Subtotal: \\${cart_total():.2f}")
        st.caption("Simulated orders only. No payment or delivery fees are collected.")
        if st.button("Proceed to Checkout →", key="basket_checkout", disabled=not st.session_state.cart, use_container_width=True):
            navigate("Checkout")

elif st.session_state.page == "Checkout":

    st.markdown(
        '<div class="section-title">'
        'Checkout 🛍️'
        '</div>',
        unsafe_allow_html=True,
    )

    if not st.session_state.cart:

        st.warning("Your cart is empty.")

        if st.button("Back to Ordering"):
            navigate("Order")

    else:

        summary_col, checkout_col = st.columns(
            [1, 1.3],
            gap="large",
        )

        with summary_col:

            st.subheader("Order Summary")

            for item, qty in st.session_state.cart.items():

                st.markdown(
                    f"{item} × {qty} — "
                    f"\\${get_price(item) * qty:.2f}"
                )

            st.divider()

            st.markdown(
                f"## Total: \\${cart_total():.2f}"
            )

            st.caption(
                "Classroom demonstration only. "
                "No actual payment is processed."
            )

            if st.button("← Edit Basket"):
                navigate("Order")

        with checkout_col:

            st.subheader("Order Information")
            fulfillment = st.radio("Order type", ["Pickup", "Delivery"], index=int(st.session_state.order_type == "Delivery"))
            st.session_state.order_type = fulfillment

            with st.form("checkout_form"):

                customer_name = st.text_input(
                    "Name",
                    placeholder="Enter your name",
                )

                pickup_time = st.selectbox(
                    "Pickup Time" if fulfillment == "Pickup" else "Requested Delivery Time",
                    [
                        "As soon as possible",
                        "In 15 minutes",
                        "In 30 minutes",
                        "In 45 minutes",
                        "In 1 hour",
                    ],
                )

                if fulfillment == "Delivery":
                    st.caption("Simulated delivery only — no real address is needed.")
                special_instructions = st.text_area(
                    "Special Instructions (Optional)",
                    placeholder="Any special requests?",
                )

                submitted = st.form_submit_button(
                    "Place Demo Order",
                    use_container_width=True,
                )

                if submitted:

                    if not customer_name.strip():

                        st.error(
                            "Please enter your name "
                            "to place the order."
                        )

                    else:

                        order_id = str(
                            uuid.uuid4()
                        )[:8].upper()

                        order = {
                            "order_id": order_id,
                            "name": customer_name.strip(),
                            "pickup": pickup_time,
                            "order_type": fulfillment,
                            "instructions": special_instructions,
                            "items": st.session_state.cart.copy(),
                            "total": round(cart_total(), 2),
                            "date": datetime.now(
                                TIMEZONE
                            ).isoformat(),
                            "source": "Actual",
                        }

                        st.session_state.orders.append(order)

                        st.session_state.last_order = order
                        st.session_state.cart = {}
                        st.session_state.page = "Confirmation"
                        sync_route()
                        st.session_state.business_insights = None
                        st.session_state.insights_signature = None

                        st.rerun()

# ============================================================
# ORDER CONFIRMATION
# ============================================================

elif st.session_state.page == "Confirmation":

    order = st.session_state.last_order

    if order:

        st.success(
            "Your demo order has been placed!"
        )

        st.markdown(
            "## Thank you for choosing Fairlane! 💙💛"
        )

        st.write(
            f"**Order Number:** {order['order_id']}"
        )

        st.write(f"**Name:** {order['name']}")

        st.write(f"**{order.get('order_type', 'Pickup')}:** {order['pickup']}")

        st.subheader("Your Order")

        for item, qty in order["items"].items():

            st.markdown(
                f"{item} × {qty} — "
                f"\\${get_price(item) * qty:.2f}"
            )

        st.markdown(
            f"### Total: \\${order['total']:.2f}"
        )

        st.caption(
            "This is a simulated transaction "
            "for a class project."
        )

        if st.button("Start Another Order"):
            st.session_state.order_type = None
            begin_order()

    else:

        st.info("No recent order to display.")

        if st.button("Return Home"):
            navigate("Home")

# ============================================================
# ABOUT US PAGE
# ============================================================

elif st.session_state.page == "About Us":

    st.markdown(
        '<div class="section-title">'
        'About Fairlane Coffee House'
        '</div>',
        unsafe_allow_html=True,
    )

    st.write(
        "Fairlane Coffee House brings together great coffee, "
        "community, and Michigan spirit."
    )

    st.write(
        "Inspired by the maize-and-blue tradition, Fairlane is "
        "a welcoming place for students, families, and coffee "
        "lovers to connect over their favorite drinks."
    )

    st.write(
        "Whether you're starting your morning with a latte, "
        "grabbing a quick breakfast, or treating yourself to "
        "a seasonal favorite, we're happy to serve you."
    )

    st.markdown(
        "**Great coffee. Great community. Go Blue! 💙💛**"
    )

    st.write("")

    st.subheader("Business Hours")

    for day, (opening, closing) in HOURS.items():

        st.write(
            f"**{day}:** "
            f"{format_hour(opening)} – "
            f"{format_hour(closing)}"
        )

# ============================================================
# CONTACT PAGE
# ============================================================

elif st.session_state.page == "Contact":

    st.markdown(
        '<div class="section-title">'
        'Contact Us'
        '</div>',
        unsafe_allow_html=True,
    )

    st.write(
        "Have a question or suggestion? "
        "We would love to hear from you!"
    )

    with st.form("contact_form"):

        contact_name = st.text_input("Your Name")

        contact_email = st.text_input("Email Address")

        contact_message = st.text_area("Your Message")

        contact_submitted = st.form_submit_button(
            "Send Message"
        )

        if contact_submitted:

            if (
                not contact_name.strip()
                or not contact_email.strip()
                or not contact_message.strip()
            ):

                st.error("Please complete all fields.")

            elif (
                "@" not in contact_email
                or "." not in contact_email.split("@")[-1]
            ):

                st.error(
                    "Please enter a valid email address."
                )

            else:

                st.session_state.contact_messages.append(
                    {
                        "name": contact_name.strip(),
                        "email": contact_email.strip(),
                        "message": contact_message.strip(),
                        "date": datetime.now(
                            TIMEZONE
                        ).isoformat(),
                    }
                )

                st.success(
                    "Thanks for reaching out! "
                    "Your demo message has been received."
                )

# ============================================================
# MANAGEMENT DASHBOARD
# ============================================================

elif st.session_state.page == "Management":

    # Corrected HTML: no indented multiline markup.

    st.markdown(
        '<div class="dashboard-header">'
        '<div class="dashboard-eyebrow">'
        'FAIRLANE COFFEE HOUSE | BUSINESS INTELLIGENCE'
        '</div>'
        '<div class="dashboard-title">'
        'Management Dashboard'
        '</div>'
        '<div class="dashboard-subtitle">'
        'Sales performance, product analytics, '
        'and AI-powered business insights.'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ========================================================
    # DASHBOARD CONTROLS
    # ========================================================

    (
        source_col,
        period_col,
        demo_col,
        clear_col,
    ) = st.columns(
        [1.4, 1.2, 1, 1],
        vertical_alignment="bottom",
    )

    source_options = [
        "All orders",
        "Actual orders only",
        "Demo orders only",
    ]

    period_options = [
        "All time",
        "Today",
        "Last 7 days",
    ]

    with source_col:

        source = st.selectbox(
            "Data Source",
            source_options,
            index=source_options.index(
                st.session_state.dashboard_source
            ),
            key="dashboard_source_widget",
        )

        st.session_state.dashboard_source = source

    with period_col:

        period = st.selectbox(
            "Reporting Period",
            period_options,
            index=period_options.index(
                st.session_state.dashboard_period
            ),
            key="dashboard_period_widget",
        )

        st.session_state.dashboard_period = period

    with demo_col:

        if st.button(
            "Load Demo Data",
            key="load_demo_button",
            use_container_width=True,
            disabled=bool(
                st.session_state.demo_orders
            ),
        ):

            load_demo_data()

            st.toast(
                "40 simulated orders loaded."
            )

            st.rerun()

    with clear_col:

        with st.container(key="clear_demo"):

            if st.button(
                "Clear Demo Data",
                key="clear_demo_button",
                use_container_width=True,
                disabled=not bool(
                    st.session_state.demo_orders
                ),
            ):

                clear_demo_data()

                st.toast(
                    "Demo data removed."
                )

                st.rerun()

    orders = get_dashboard_orders(
        source,
        period,
    )

    metrics = calculate_sales_metrics(orders)

    demo_count = sum(
        order.get("source") == "Demo"
        for order in orders
    )

    actual_count = sum(
        order.get("source") == "Actual"
        for order in orders
    )

    if demo_count:

        st.info(
            f"Report includes {demo_count} generated demo orders "
            f"and {actual_count} customer-created test orders. "
            "All transactions are simulated."
        )

    else:

        st.caption(
            "Showing customer-created test orders "
            "from the current session. "
            "No real payments have been collected."
        )

    st.write("")

    # ========================================================
    # FINANCIAL KPIS
    # ========================================================

    st.markdown(
        '<div class="dashboard-section">'
        'Sales Performance'
        '</div>',
        unsafe_allow_html=True,
    )

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)

    with kpi1:

        dashboard_kpi(
            "Total Revenue",
            f"${metrics['total_revenue']:,.2f}",
            "Gross simulated menu sales",
        )

    with kpi2:

        dashboard_kpi(
            "Total Orders",
            f"{metrics['total_orders']:,}",
            "Completed transactions",
        )

    with kpi3:

        dashboard_kpi(
            "Average Order Value",
            f"${metrics['average_order']:,.2f}",
            "Revenue per transaction",
        )

    with kpi4:

        dashboard_kpi(
            "Units Sold",
            f"{metrics['units_sold']:,}",
            "Total menu items purchased",
        )

    st.write("")

    if not orders:

        st.info(
            "No orders match the selected filters. "
            "Place an order through the website or "
            "select Load Demo Data to explore the dashboard."
        )

    # ========================================================
    # SALES VISUALIZATIONS
    # ========================================================

    if orders:

        chart_left, chart_right = st.columns(
            [1, 1],
            gap="large",
        )

        with chart_left:

            st.markdown(
                '<div class="dashboard-section">'
                'Best-Selling Products'
                '</div>',
                unsafe_allow_html=True,
            )

            st.caption(
                "Ranked by total units sold."
            )

            product_df = pd.DataFrame([
                {
                    "Product": item,
                    "Units Sold": quantity,
                }
                for item, quantity
                in metrics["product_sales"].items()
            ])

            product_chart = (
                alt.Chart(product_df)
                .mark_bar(
                    color=MAIZE,
                    cornerRadiusEnd=5,
                )
                .encode(
                    x=alt.X(
                        "Units Sold:Q",
                        title="Units Sold",
                        axis=alt.Axis(
                            tickMinStep=1,
                        ),
                    ),
                    y=alt.Y(
                        "Product:N",
                        sort="-x",
                        title=None,
                        axis=alt.Axis(
                            labelLimit=220,
                        ),
                    ),
                    tooltip=[
                        alt.Tooltip("Product:N"),
                        alt.Tooltip("Units Sold:Q"),
                    ],
                )
                .properties(
                    height=max(
                        300,
                        len(product_df) * 28,
                    ),
                )
            )

            st.altair_chart(
                style_dashboard_chart(product_chart),
                use_container_width=True,
            )

        with chart_right:

            st.markdown(
                '<div class="dashboard-section">'
                'Revenue by Category'
                '</div>',
                unsafe_allow_html=True,
            )

            st.caption(
                "Gross sales across menu categories."
            )

            category_df = pd.DataFrame([
                {
                    "Category": category,
                    "Revenue": revenue,
                }
                for category, revenue
                in metrics["category_revenue"].items()
            ])

            category_chart = (
                alt.Chart(category_df)
                .mark_bar(
                    color=MAIZE,
                    cornerRadiusEnd=5,
                )
                .encode(
                    x=alt.X(
                        "Category:N",
                        title=None,
                        sort="-y",
                        axis=alt.Axis(
                            labelAngle=0,
                            labelLimit=150,
                        ),
                    ),
                    y=alt.Y(
                        "Revenue:Q",
                        title="Revenue ($)",
                        axis=alt.Axis(
                            format="$,.0f",
                        ),
                    ),
                    tooltip=[
                        alt.Tooltip("Category:N"),
                        alt.Tooltip(
                            "Revenue:Q",
                            format="$,.2f",
                        ),
                    ],
                )
                .properties(
                    height=max(
                        300,
                        len(product_df) * 28,
                    ),
                )
            )

            st.altair_chart(
                style_dashboard_chart(category_chart),
                use_container_width=True,
            )

        # ====================================================
        # DAILY REVENUE
        # ====================================================

        st.markdown(
            '<div class="dashboard-section">'
            'Daily Revenue Trend'
            '</div>',
            unsafe_allow_html=True,
        )

        st.caption(
            "Revenue recorded by transaction date."
        )

        daily_df = pd.DataFrame([
            {
                "Date": date,
                "Revenue": revenue,
            }
            for date, revenue
            in metrics["daily_revenue"].items()
        ])

        daily_df["Date"] = pd.to_datetime(
            daily_df["Date"]
        )

        daily_chart = (
            alt.Chart(daily_df)
            .mark_line(
                color=MAIZE,
                strokeWidth=3,
                point={
                    "filled": True,
                    "size": 80,
                    "color": MAIZE,
                },
            )
            .encode(
                x=alt.X(
                    "Date:T",
                    title=None,
                    axis=alt.Axis(
                        format="%b %d",
                    ),
                ),
                y=alt.Y(
                    "Revenue:Q",
                    title="Revenue ($)",
                    axis=alt.Axis(
                        format="$,.0f",
                    ),
                    scale=alt.Scale(
                        zero=True,
                    ),
                ),
                tooltip=[
                    alt.Tooltip(
                        "Date:T",
                        format="%b %d, %Y",
                    ),
                    alt.Tooltip(
                        "Revenue:Q",
                        format="$,.2f",
                    ),
                ],
            )
            .properties(height=270)
        )

        st.altair_chart(
            style_dashboard_chart(daily_chart),
            use_container_width=True,
        )

    # ========================================================
    # AI BUSINESS INSIGHTS
    # ========================================================

    st.write("")

    with st.container(key="dashboard_insights"):

        st.markdown(
            '<div class="dashboard-ai-header">'
            '✦ FairlaneGPT Business Insights'
            '</div>',
            unsafe_allow_html=True,
        )

        st.write(
            "AI-powered sales analysis and actionable "
            "recommendations for coffee shop management."
        )

        st.caption(
            "Only aggregated sales metrics are sent to the "
            "AI model. Customer information is excluded."
        )

        signature = json.dumps(
            {
                "prompt_version": 2,
                "source": source,
                "period": period,
                "metrics": metrics,
                "demo_count": demo_count,
                "actual_count": actual_count,
            },
            sort_keys=True,
        )

        if st.button(
            "✦ Generate Business Insights",
            key="generate_insights",
            disabled=not bool(orders),
        ):

            with st.spinner(
                "FairlaneGPT is analyzing sales performance..."
            ):

                try:

                    insights = generate_business_insights(
                        metrics,
                        source,
                        period,
                        demo_count,
                        actual_count,
                    )

                    st.session_state.business_insights = insights

                    st.session_state.insights_signature = (
                        signature
                    )

                except Exception as error:

                    st.error(
                        "Business insights could not be generated. "
                        "Please check your OpenAI API configuration."
                    )

                    st.caption(
                        f"Technical detail: "
                        f"{type(error).__name__}"
                    )

        if (
            st.session_state.business_insights
            and st.session_state.insights_signature
            == signature
        ):

            st.divider()

            st.markdown(
                format_chat_message(
                    st.session_state.business_insights
                ),
                unsafe_allow_html=False,
            )

            st.caption(
                "AI-generated recommendations are for "
                "classroom demonstration purposes."
            )

        elif orders:

            st.caption(
                "Generate insights to receive an executive "
                "summary of the selected sales data."
            )

    # ========================================================
    # ORDER HISTORY
    # ========================================================

    st.markdown(
        '<div class="dashboard-section">'
        'Order History'
        '</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Completed transactions matching the current filters."
    )

    if orders:

        order_rows = []

        for order in orders:

            order_date = datetime.fromisoformat(
                order["date"]
            )

            if order_date.tzinfo is None:

                order_date = order_date.replace(
                    tzinfo=TIMEZONE
                )

            order_rows.append({
                "Order ID": order["order_id"],
                "Date": order_date.astimezone(
                    TIMEZONE
                ).strftime(
                    "%m/%d/%Y %I:%M %p"
                ),
                "Customer": order["name"],
                "Items": ", ".join(
                    f"{item} × {qty}"
                    for item, qty
                    in order["items"].items()
                ),
                "Units": sum(
                    order["items"].values()
                ),
                "Total": order["total"],
                "Source": (
                    "Generated demo"
                    if order.get("source") == "Demo"
                    else "Customer test order"
                ),
            })

        order_df = pd.DataFrame(order_rows)

        st.dataframe(
            order_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Total": st.column_config.NumberColumn(
                    "Total",
                    format="$%.2f",
                ),
                "Units": st.column_config.NumberColumn(
                    "Units",
                    format="%d",
                ),
                "Items": st.column_config.TextColumn(
                    "Items",
                    width="large",
                ),
            },
        )

        # CSV export excludes customer names and order IDs.

        export_df = order_df.drop(
            columns=[
                "Customer",
                "Order ID",
            ]
        )

        csv_data = export_df.to_csv(
            index=False
        ).encode("utf-8")

        with st.container(key="sales_export"):

            st.download_button(
                label="Download Sales Report (CSV)",
                data=csv_data,
                file_name="fairlane_sales_report.csv",
                mime="text/csv",
                key="download_sales_report",
            )

    else:

        st.info(
            "No completed transactions to display."
        )

    st.write("")

    st.caption(
        "Classroom demonstration only. Transactions are "
        "simulated and stored temporarily in the current "
        "session. This dashboard is not access-controlled."
    )

    if st.button(
        "← Return to Coffee House",
        key="management_return_home",
    ):
        navigate("Home")

# ============================================================
# MAIZIE CUSTOMER SERVICE CHATBOT
# ============================================================

# Customer chatbot appears only on customer-facing pages.

if st.session_state.page != "Management":

    maizie_avatar = LOGO_URL

    with st.container(key="fairlane_chat"):

        with st.popover(
            " ",
            help="Open Maizie",
        ):

            st.markdown(
                f'<div style="display:flex;align-items:center;gap:12px;margin-bottom:16px;">'
                f'<img src="{maizie_avatar}" alt="" style="width:42px;height:46px;object-fit:contain;flex-shrink:0;">'
                '<div><div style="font-size:28px;font-weight:800;color:#00274C;line-height:1.15;">Maizie</div>'
                '<div style="font-size:14px;color:#486681;margin-top:4px;">Your Fairlane virtual barista</div></div></div>',
                unsafe_allow_html=True,
            )

            # Reserve the conversation area above the input form.
            conversation = st.container()
            with conversation:
                for message_index, message in enumerate(st.session_state.messages):
                    with st.chat_message(message["role"], avatar=maizie_avatar if message["role"] == "assistant" else None):
                        st.markdown(format_chat_message(message["content"]))
                        if message["role"] == "assistant":
                            maizie_product_links(message["content"], message_index)

            st.markdown(
                """<style>
                [data-testid="stPopoverBody"] [class*="st-key-maizie_links_"] div.stButton > button {
                    background: #FFCB05 !important;
                    border: 1px solid #FFCB05 !important;
                    border-radius: 999px !important;
                    white-space: normal !important;
                }
                [data-testid="stPopoverBody"] [class*="st-key-maizie_links_"] div.stButton > button:hover {
                    background: #FFE16A !important;
                }
                [data-testid="stPopoverBody"]:has(.fairlane-maizie-marker) [data-testid="stInputInstructions"] {
                    display: none !important;
                }
                </style><span class="fairlane-maizie-marker" style="display:none"></span>""",
                unsafe_allow_html=True,
            )

            with st.form("fairlane_chat_form", clear_on_submit=True):
                question = st.text_input(
                    "Your Message",
                    placeholder="Ask Maizie anything...",
                )
                send = st.form_submit_button("Send ☕")

            if send and question.strip():
                st.session_state.messages.append(
                    {"role": "user", "content": question.strip()}
                )
                with conversation:
                    with st.chat_message("user"):
                        st.markdown(format_chat_message(question.strip()))
                    with st.chat_message("assistant", avatar=maizie_avatar):
                        reply = st.empty()
                        recommendation_area = st.container()
                        reply.markdown(
                            """<style>
                            @keyframes fairlaneTyping {
                                0%, 60%, 100% { transform: translateY(0); opacity: .45; }
                                30% { transform: translateY(-5px); opacity: 1; }
                            }
                            .fairlane-typing { display:flex; gap:6px; align-items:center; min-height:28px; }
                            .fairlane-typing i { width:8px; height:8px; border-radius:50%; background:#00274C; animation:fairlaneTyping 1.2s infinite; }
                            .fairlane-typing i:nth-child(2) { animation-delay:.15s; }
                            .fairlane-typing i:nth-child(3) { animation-delay:.3s; }
                            @media (prefers-reduced-motion: reduce) { .fairlane-typing i { animation:none; } }
                            </style><div class="fairlane-typing" role="status" aria-label="Maizie is thinking"><i></i><i></i><i></i></div>""",
                            unsafe_allow_html=True,
                        )

                try:

                    client = get_openai_client()

                    menu_context = "\n".join(
                        f"{category}: "
                        + ", ".join(
                            (f"{item} (${price:.2f})" if category == "Food" else f"{item} (Small ${price-0.5:.2f}, Medium ${price:.2f}, Large ${price+0.5:.2f})")
                            for item, price
                            in products.items()
                        )
                        for category, products
                        in MENU.items()
                    )

                    system_prompt = f"""
You are Maizie, the friendly virtual barista
for Fairlane Coffee House.

Be warm, helpful, and concise.

Help customers with menu questions, prices,
drink recommendations, and business hours.

Fairlane Coffee House uses University of Michigan
maize-and-blue colors.

Business hours are 10 AM to 10 PM daily,
America/Detroit time.

Current menu:
{menu_context}

Only recommend items actually on the menu.
Drinks come in Small (12 fl oz), Medium (16 fl oz), and Large (20 fl oz). Specify the size when quoting a price. Food has no size options.
Use exact menu item names so the website can provide clickable product buttons.
Do not generate links or URLs yourself.

Never claim to process payments or place orders
through the chatbot.

Direct customers to the Menu page to add items to their order.

Customers can return to the homepage by clicking
the Fairlane Coffee House logo or business name
in the website header.

Display prices as ordinary US dollar amounts,
such as $5.75 or $3.25.

Do not use LaTeX, mathematical notation,
or mathematical formatting for prices.

Use short paragraphs or simple bullet points
when recommending multiple menu items.

You are the customer service assistant.

Do not claim access to private customer records,
financial reports, or management dashboard data.

This is a classroom demonstration website.
"""

                    messages = [
                        {
                            "role": "system",
                            "content": system_prompt,
                        }
                    ]

                    messages.extend(
                        st.session_state.messages[-10:]
                    )

                    response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=messages,
                        max_tokens=250,
                    )

                    answer = (
                        response.choices[0].message.content
                        or "I'm sorry, could you try again?"
                    )

                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": answer,
                        }
                    )

                    reply.markdown(format_chat_message(answer))
                    with recommendation_area:
                        maizie_product_links(answer, len(st.session_state.messages) - 1)

                except Exception as error:
                    reply.error(
                        "Maizie couldn't connect. Please try again."
                    )

            # Clear chat

            if st.button(
                "Clear Chat History",
                key="clear_chat",
            ):

                st.session_state.messages = []

                st.rerun()

# ============================================================
# FOOTER
# ============================================================

st.markdown(
    '<div class="footer">'
    '© 2026 Fairlane Coffee House | '
    'Maize & Blue Coffee, Made with Michigan Spirit.'
    '</div>',
    unsafe_allow_html=True,
)

# No duplicate return link on the management dashboard.

if st.session_state.page != "Management":

    with st.container(key="management_link"):

        if st.button(
            "Management Dashboard",
            key="footer_management_dashboard",
        ):
            navigate("Management")
