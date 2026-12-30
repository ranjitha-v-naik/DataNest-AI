
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from io import BytesIO
from pathlib import Path

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="DataNest AI",
    page_icon="D",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ---------------- SESSION STATE ----------------

defaults = {
    "analytics": None,
    "uploaded_data": None,
    "restoring_dataset": False,
    "uploaded_name": None,
    "dataset_history": [],
    "profile_name": "DataNest User",
    "profile_email": "user@example.com",
    "theme": "Light",
    "current_page": "Dashboard",
    "last_main_selection": "Dashboard",
    "last_account_selection": None,
    "access_token": None,
    "auth_user": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------- AUTHENTICATION ----------------

if not st.session_state.access_token:

    st.markdown(
        "<h1 style='text-align:center;'>&#128202; DataNest AI</h1>",
        unsafe_allow_html=True
    )




    _, auth_col, _ = st.columns([1, 1.4, 1])

    with auth_col:

        login_tab, register_tab = st.tabs(["Login", "Register"])

        with login_tab:

            st.subheader("Welcome Back")

            with st.form("login_form"):

                login_email = st.text_input("Email Address")
                login_password = st.text_input(
                    "Password",
                    type="password"
                )

                login_submit = st.form_submit_button(
                    "Login",
                    type="primary",
                    width="stretch"
                )

            if login_submit:

                try:
                    response = requests.post(
                        f"{API_URL}/auth/login",
                        json={
                            "email": login_email.strip(),
                            "password": login_password
                        },
                        timeout=20
                    )

                    if response.status_code == 200:

                        result = response.json()

                        st.session_state.access_token = (
                            result["access_token"]
                        )

                        st.session_state.auth_user = result.get(
                            "user", {}
                        )

                        st.session_state.profile_name = (
                            st.session_state.auth_user.get(
                                "full_name", "DataNest User"
                            )
                        )

                        st.session_state.profile_email = (
                            st.session_state.auth_user.get(
                                "email", login_email.strip()
                            )
                        )

                        st.success("Login successful!")
                        st.rerun()

                    else:
                        try:
                            message = response.json().get(
                                "detail", "Login failed."
                            )
                        except ValueError:
                            message = "Login failed."

                        st.error(message)

                except requests.RequestException as e:
                    st.error(f"Connection error: {e}")

        with register_tab:

            st.subheader("Create Your Account")

            with st.form("register_form"):

                register_name = st.text_input("Full Name")
                register_email = st.text_input("Email Address")
                register_password = st.text_input(
                    "Create Password",
                    type="password"
                )
                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                register_submit = st.form_submit_button(
                    "Create Account",
                    type="primary",
                    width="stretch"
                )

            if register_submit:

                if not all([
                    register_name.strip(),
                    register_email.strip(),
                    register_password,
                    confirm_password
                ]):
                    st.error("Please complete all fields.")

                elif register_password != confirm_password:
                    st.error("Passwords do not match.")

                elif len(register_password) < 8:
                    st.error("Password must contain at least 8 characters.")

                else:

                    try:
                        response = requests.post(
                            f"{API_URL}/auth/register",
                            json={
                                "full_name": register_name.strip(),
                                "email": register_email.strip(),
                                "password": register_password
                            },
                            timeout=20
                        )

                        if response.status_code in (200, 201):

                            st.success(
                                "Account created successfully! "
                                "Please log in."
                            )

                        else:
                            try:
                                message = response.json().get(
                                    "detail", "Registration failed."
                                )
                            except ValueError:
                                message = "Registration failed."

                            st.error(message)

                    except requests.RequestException as e:
                        st.error(f"Connection error: {e}")

    st.stop()


# Load saved theme only once per authenticated session
token = st.session_state.get("access_token")

if token and st.session_state.get("theme_loaded_for_token") != token:
    try:
        settings_response = requests.get(
            f"{API_URL}/settings",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        settings_response.raise_for_status()

        saved_theme = settings_response.json().get("theme", "Light")

        if saved_theme in ["Light", "Dark"]:
            st.session_state.theme = saved_theme
            st.session_state["persistent_theme_selector"] = saved_theme

        st.session_state["theme_loaded_for_token"] = token

    except (requests.RequestException, ValueError):
        st.warning("Could not load saved theme. Please try again.")


# ---------------- THEME CONFIGURATION ----------------

is_dark = st.session_state.theme == "Dark"

if is_dark:
    BG = "#111827"
    TEXT = "#F9FAFB"
    MUTED = "#CBD5E1"
    CARD = "#1F2937"
    BORDER = "#374151"
    INPUT = "#273449"
    TITLE = "#93C5FD"
    CARD_TITLE = "#F9FAFB"
    SIDEBAR_HELP = "#E2E8F0"
else:
    BG = "#F5F7FB"
    TEXT = "#1F2937"
    MUTED = "#64748B"
    CARD = "#FFFFFF"
    BORDER = "#E2E8F0"
    INPUT = "#FFFFFF"
    TITLE = "#163A5F"
    CARD_TITLE = "#163A5F"
    SIDEBAR_HELP = "#E2E8F0"


# ---------------- PROFESSIONAL UI ----------------

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {{
    --dn-primary: #2563EB;
    --dn-primary-dark: #1D4ED8;
    --dn-accent: #14B8A6;
}}

html, body, [class*="css"] {{
    font-family: 'DM Sans', sans-serif;
}}

.stApp {{
    background: {BG};
    color: {TEXT};
}}

.block-container {{
    padding-top: 3.5rem;
    padding-bottom: 2.5rem;
    max-width: 1500px;
}}

.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp p, .stApp li, .stApp label {{
    color: {TEXT};
}}

[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #10243A 0%, #142F4B 100%);
    border-right: 1px solid rgba(148,163,184,.18);
}}

[data-testid="stSidebar"] > div:first-child {{
    padding-top: 1.2rem;
}}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] small {{
    color: #F8FAFC;
}}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
    color: #CBD5E1;
}}

[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {{
    background: #1B3550 !important;
    border: 1px dashed #64809B !important;
    border-radius: 12px;
}}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] * {{
    color: #FFFFFF !important;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] > div {{
    gap: .25rem;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label {{
    background: rgba(255,255,255,.045);
    border: 1px solid rgba(255,255,255,.055);
    border-radius: 9px;
    padding: .38rem .55rem;
    transition: background .15s ease, border .15s ease;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
    background: rgba(59,130,246,.22);
    border-color: rgba(147,197,253,.35);
}}

.main-title {{
    color: {TITLE} !important;
    font-size: 1.9rem;
    font-weight: 800;
    letter-spacing: -.7px;
    line-height: 1.2;
}}
.subtitle {{
    color: {MUTED} !important;
    font-size: .92rem;
    margin-top: .25rem;
}}
.page-description {{
    color: {TEXT} !important;
    font-size: 1rem;
    margin: .35rem 0 1.2rem;
}}
.page-description-muted {{
    color: {MUTED} !important;
    font-size: .9rem;
    margin: 0 0 1rem;
}}

.quick-card {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 15px;
    padding: 1.2rem;
    min-height: 135px;
    box-shadow: 0 5px 18px rgba(15,23,42,.045);
    transition: transform .15s ease, box-shadow .15s ease;
}}
.quick-card:hover {{
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(15,23,42,.09);
}}
.quick-card-title {{
    color: {CARD_TITLE} !important;
    font-size: 1rem;
    font-weight: 700;
    margin-bottom: .65rem;
}}
.quick-card-description {{
    color: {MUTED} !important;
    font-size: .88rem;
    line-height: 1.6;
}}

div[data-testid="stMetric"] {{
    background: {CARD};
    color: {TEXT};
    padding: 1rem 1.1rem;
    border-radius: 14px;
    border: 1px solid {BORDER};
    box-shadow: 0 4px 14px rgba(15,23,42,.035);
}}
div[data-testid="stMetric"] label,
div[data-testid="stMetric"] [data-testid="stMetricValue"],
div[data-testid="stMetric"] [data-testid="stMetricLabel"] {{
    color: {TEXT} !important;
}}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {{
    font-weight: 800;
}}

.stTextInput input, .stTextArea textarea, .stNumberInput input {{
    background: {INPUT} !important;
    color: {TEXT} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
}}
.stSelectbox div[data-baseweb="select"] {{
    background: {INPUT} !important;
    color: {TEXT} !important;
    border-radius: 10px !important;
}}
.stSelectbox div[data-baseweb="select"] * {{ color: {TEXT} !important; }}
[data-baseweb="popover"], [data-baseweb="menu"] {{ background: {CARD} !important; }}
[data-baseweb="menu"] * {{ color: {TEXT} !important; }}

.stButton > button, .stDownloadButton > button,
.stFormSubmitButton > button {{
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
    border: 1px solid {BORDER};
    transition: all .15s ease;
}}
.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {{
    background: #2563EB;
    color: white;
    border-color: #2563EB;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
    border-color: #60A5FA;
    transform: translateY(-1px);
}}

[data-testid="stAlert"] {{ border-radius: 12px; }}
[data-testid="stAlert"] p {{ color: {TEXT} !important; }}
[data-testid="stDataFrame"] {{
    border: 1px solid {BORDER};
    border-radius: 12px;
    overflow: hidden;
}}
.validation-issue {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-left: 4px solid #DC6B45;
    border-radius: 10px;
    padding: 12px 16px;
    margin: 8px 0;
    color: {TEXT};
}}
.validation-issue strong {{ color: {TEXT}; }}
.validation-count {{ color: {MUTED}; font-size: 13px; margin-top: 4px; }}
hr {{ border-color: {BORDER}; }}

[data-testid="stTabs"] button {{
    font-weight: 700;
}}
[data-testid="stProgressBar"] > div > div {{
    background: #2563EB;
}}

@media (max-width: 768px) {{
    .block-container {{ padding: 1rem 1rem 2rem; }}
    .main-title {{ font-size: 1.55rem; }}
}}
</style>
""", unsafe_allow_html=True)


def get_auth_headers():
    token = st.session_state.get("access_token")
    if not token:
        raise ValueError("Please log in to continue.")
    return {"Authorization": f"Bearer {token}"}


# ---------------- NAVIGATION ----------------

MAIN_PAGES = [
    "Dashboard",
    "Data Upload",
    "Dataset History",
    "Analytics",
    "Sales Forecast",
    "Anomaly Detection",
    "AI Business Analyst",
    "Document AI Chat",
    "Reports"
]

ACCOUNT_PAGES = ["Profile", "Settings"]

with st.sidebar:

    st.markdown("""
    <div style="
        display:flex; align-items:center; gap:12px;
        padding:12px 10px 16px; margin-bottom:8px;
        border-bottom:1px solid rgba(203,213,225,.22);">
        <div style="
            width:42px;height:42px;border-radius:13px;
            display:flex;align-items:center;justify-content:center;
            background:linear-gradient(135deg,#3B82F6,#14B8A6);
            color:white;font-size:22px;font-weight:800;">
            D
        </div>
        <div>
            <div style="font-size:20px;font-weight:800;color:#FFFFFF;letter-spacing:-.5px;">
                DataNest AI
            </div>
            <div style="font-size:11px;color:#CBD5E1;letter-spacing:.6px;">
                BUSINESS INTELLIGENCE
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    st.markdown("### MAIN MENU")

    selected_main = st.radio(
        "Main Navigation",
        MAIN_PAGES,
        index=(
            MAIN_PAGES.index(st.session_state.current_page)
            if st.session_state.current_page in MAIN_PAGES
            else 0
        ),
        label_visibility="collapsed",
        key="main_navigation"
    )

    st.divider()
    st.markdown("### ACCOUNT")

    selected_account = st.radio(
        "Account Navigation",
        ACCOUNT_PAGES,
        index=(
            ACCOUNT_PAGES.index(st.session_state.current_page)
            if st.session_state.current_page in ACCOUNT_PAGES
            else None
        ),
        label_visibility="collapsed",
        key="account_navigation"
    )

    if selected_account != st.session_state.last_account_selection:
        st.session_state.last_account_selection = selected_account
        st.session_state.last_main_selection = selected_main
        st.session_state.current_page = selected_account

    elif selected_main != st.session_state.last_main_selection:
        st.session_state.last_main_selection = selected_main
        st.session_state.last_account_selection = selected_account
        st.session_state.current_page = selected_main

    page = st.session_state.current_page

    st.divider()
    
    st.markdown("### DATA SOURCE")

    uploaded_file = st.file_uploader(
        "Upload CSV or Excel",
        type=["csv", "xlsx"],
        max_upload_size=20,
        key=f"dataset_file_uploader_{st.session_state.get('uploader_version', 0)}"
    )

    # USER DATASET UPLOAD

    if st.session_state.get("restoring_dataset", False):
        st.session_state.restoring_dataset = False

    elif uploaded_file is not None:
        new_file_bytes = uploaded_file.getvalue()

        if (
            st.session_state.uploaded_name != uploaded_file.name
            or st.session_state.uploaded_data != new_file_bytes
        ):
            try:
                response = requests.post(
                    f"{API_URL}/upload",
                    headers=get_auth_headers(),
                    files={
                        "file": (
                            uploaded_file.name,
                            new_file_bytes,
                            uploaded_file.type
                        )
                    },
                    timeout=60
                )

                response.raise_for_status()

                st.session_state.analytics = response.json()
                st.session_state.uploaded_data = new_file_bytes
                st.session_state.uploaded_name = uploaded_file.name

                st.success("Dataset loaded!")

            except requests.RequestException as e:
                st.error(f"Upload failed: {e}")

    # SAMPLE DATASET

    if st.button("Load Sample Dataset", width="stretch"):
        try:
            sample_path = (
                Path(__file__).resolve().parent.parent
                / "data"
                / "sample_sales.csv"
            )

            if not sample_path.exists():
                st.error("Sample dataset file was not found.")

            else:
                response = requests.get(
                    f"{API_URL}/analyze-sample",
                    headers=get_auth_headers(),
                    timeout=60
                )

                response.raise_for_status()

                with open(sample_path, "rb") as sample_file:
                    sample_bytes = sample_file.read()

                st.session_state.analytics = response.json()
                st.session_state.uploaded_data = sample_bytes
                st.session_state.uploaded_name = "sample_sales.csv"

                st.success("Sample dataset loaded successfully!")
                st.rerun()

        except (requests.RequestException, OSError) as e:
            st.error(f"Could not load sample dataset: {e}")

    
    # POWER BI EXPORT

    st.divider()
    st.markdown("### POWER BI")

    if st.session_state.get("uploaded_data"):

        try:
            export_response = requests.post(
                f"{API_URL}/powerbi/export",
                headers=get_auth_headers(),
                files={
                    "file": (
                        st.session_state.uploaded_name,
                        st.session_state.uploaded_data,
                        "application/octet-stream"
                    )
                },
                timeout=120
            )

            export_response.raise_for_status()

            st.download_button(
                label="Download Power BI Excel",
                data=export_response.content,
                file_name="DataNest_AI_PowerBI_Export.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch"
            )

        except requests.RequestException as e:
            st.error(f"Power BI export failed: {e}")

    else:
        st.info("Upload or load a dataset first.")



    # LOGOUT

    st.divider()

    st.caption(f"Signed in as {st.session_state.profile_name}")

    if st.button("Logout", width="stretch"):
        for key in [
            "access_token",
            "auth_user",
            "analytics",
            "uploaded_data",
            "uploaded_name"
        ]:
            st.session_state[key] = None

        st.session_state.current_page = "Dashboard"
        st.rerun()

    st.divider()


# ---------------- SHARED DATA ----------------

analytics = st.session_state.analytics
file_bytes = st.session_state.uploaded_data
file_name = st.session_state.uploaded_name


# ---------------- API UPLOAD FUNCTION ----------------


def get_auth_headers():

    token = st.session_state.get("access_token")

    if not token:
        raise ValueError("Please log in to continue.")

    return {
        "Authorization": f"Bearer {token}"
    }


def upload_to_api(endpoint):

    if not file_bytes or not file_name:
        raise ValueError("Please load a dataset first.")

    return requests.post(
        f"{API_URL}/{endpoint}",
        headers=get_auth_headers(),
        files={
            "file": (
                file_name,
                file_bytes,
                "application/octet-stream"
            )
        },
        timeout=60
    )



# ---------------- DATA QUALITY COMPONENT ----------------

def show_data_quality():

    if not analytics:
        return

    quality = analytics.get("data_quality")

    if not quality:
        st.info(
            "Data quality information is not available for this dataset."
        )
        return

    st.markdown("### Data Quality & Validation")

    total = quality.get("total_rows", 0)
    valid = quality.get("valid_rows", 0)
    invalid = quality.get("invalid_rows", 0)
    duplicates = quality.get("duplicate_rows", 0)
    skipped = quality.get("skipped_rows", 0)

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total Rows", total)
    c2.metric("Valid Rows", valid)
    c3.metric("Invalid Rows", invalid)
    c4.metric("Duplicate Rows", duplicates)
    c5.metric("Skipped Rows", skipped)

    if quality.get("status") == "warning":

        st.warning(
            quality.get(
                "message",
                "Some rows were excluded during data validation."
            )
        )

    else:

        st.success(
            quality.get(
                "message",
                "All rows passed data validation."
            )
        )

    issues = quality.get("issues", {})

    st.markdown("#### Validation Issues")

    if issues and isinstance(issues, dict):

        for issue, count in issues.items():

            st.markdown(
                f"""
                <div class="validation-issue">
                    <strong>Warning: {issue}</strong>
                    <div class="validation-count">
                        {count} affected row(s)
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    else:
        st.success("No validation issues found.")


# ---------------- DASHBOARD CHART DATA ----------------

def get_dashboard_chart_data(date_range="All Time"):

    try:
        if not file_bytes or not file_name:
            return None

        if file_name.lower().endswith(".csv"):
            df = pd.read_csv(BytesIO(file_bytes))
        else:
            df = pd.read_excel(BytesIO(file_bytes))

        required = ["Date", "Product", "Quantity", "UnitPrice", "Cost"]

        if not all(col in df.columns for col in required):
            return None

        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

        for col in ["Quantity", "UnitPrice", "Cost"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df["Product"] = df["Product"].astype("string").str.strip()

        df = df.dropna(subset=required).copy()

        df = df[
            (df["Product"] != "") &
            (df["Quantity"] > 0) &
            (df["UnitPrice"] >= 0) &
            (df["Cost"] >= 0)
        ].copy()

        if df.empty:
            return None

        df["Revenue"] = df["Quantity"] * df["UnitPrice"]
        df["Profit"] = df["Quantity"] * (
            df["UnitPrice"] - df["Cost"]
        )

        max_date = df["Date"].max()

        if date_range == "Last 7 Days":
            df = df[
                df["Date"] >= max_date - pd.Timedelta(days=6)
            ]

        elif date_range == "Last 30 Days":
            df = df[
                df["Date"] >= max_date - pd.Timedelta(days=29)
            ]

        if df.empty:
            return None

        daily = (
            df.groupby(df["Date"].dt.normalize())
            .agg(
                Revenue=("Revenue", "sum"),
                Profit=("Profit", "sum")
            )
            .reset_index()
        )

        daily.columns = ["Date", "Revenue", "Profit"]

        products = (
            df.groupby("Product")["Revenue"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )

        total_revenue = df["Revenue"].sum()
        total_orders = len(df)

        metrics = {
            "revenue": total_revenue,
            "profit": df["Profit"].sum(),
            "orders": total_orders,
            "units": df["Quantity"].sum(),
            "aov": total_revenue / total_orders if total_orders else 0,
            "top_product": products.iloc[0]["Product"]
        }

        return daily, products, metrics

    except Exception as e:
        st.error(f"Dashboard error: {e}")
        return None


# ---------------- DASHBOARD COMPONENT ----------------

def show_overview():

    if not analytics:
        return


    date_range = st.selectbox(
        "Dashboard Date Range",
        ["Last 7 Days", "Last 30 Days", "All Time"],
        index=2,
        key="dashboard_date_filter"
    )

    chart_data = get_dashboard_chart_data(date_range)

    if chart_data is None:
        st.warning("No valid data available for this date range.")
        show_data_quality()
        return

    daily, products, metrics = chart_data

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Revenue", f"INR {metrics['revenue']:,.2f}")
    c2.metric("Total Profit", f"INR {metrics['profit']:,.2f}")
    c3.metric("Total Orders", metrics["orders"])

    c4, c5, c6 = st.columns(3)

    c4.metric("Units Sold", f"{metrics['units']:,.0f}")
    c5.metric("Average Order Value", f"INR {metrics['aov']:,.2f}")
    c6.metric("Top Product", metrics["top_product"])

    st.divider()

    st.markdown("### Daily Revenue Trend")

    revenue_chart = daily.copy()
    revenue_chart["Date"] = revenue_chart["Date"].dt.strftime("%d-%b")

    st.plotly_chart(
        px.line(
            revenue_chart,
            x="Date",
            y="Revenue",
            title="Daily Revenue",
            markers=True
        ),
        use_container_width=True
    )

    st.markdown("### Daily Profit Trend")

    profit_chart = daily.copy()
    profit_chart["Date"] = profit_chart["Date"].dt.strftime("%d-%b")

    st.plotly_chart(
        px.line(
            profit_chart,
            x="Date",
            y="Profit",
            title="Daily Profit",
            markers=True
        ),
        use_container_width=True
    )

    st.markdown("### Product-wise Revenue")

    st.plotly_chart(
        px.bar(
            products,
            x="Product",
            y="Revenue",
            title="Product-wise Revenue",
            text_auto=True
        ),
        use_container_width=True
    )

    

    st.caption("Charts are calculated from valid records in the selected date range.")

    st.divider()
    show_data_quality()


# ---------------- HEADER ----------------

header_left, header_right = st.columns([4, 1])
with header_left:
    st.markdown(
        '<div class="main-title">DataNest AI <span style="'
        'font-size:12px;vertical-align:middle;padding:5px 9px;'
        'border-radius:20px;background:#DBEAFE;color:#1D4ED8;'
        'letter-spacing:.3px;">ANALYTICS WORKSPACE</span></div>',
        unsafe_allow_html=True
    )

st.write("")


# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.markdown(
        '<div style="font-size:25px;font-weight:800;letter-spacing:-.5px;'
        f'color:{TITLE};margin-top:4px;">Business Overview</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="page-description">'
        'Monitor your business performance in one place.'
        '</div>',
        unsafe_allow_html=True
    )

    if not analytics:
        st.markdown(
            '<div class="page-description-muted">'
            'Upload a dataset or load the sample dataset from the sidebar.'
            '</div>',
            unsafe_allow_html=True
        )

    show_overview()

    st.divider()
    st.markdown("### Quick Access")

    q1, q2, q3 = st.columns(3)

    with q1:
        st.markdown("""
        <div class="quick-card">
            <div class="quick-card-title">📈 Sales forecasting</div>
            <div class="quick-card-description">
                Explore future revenue patterns.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with q2:
        st.markdown("""
        <div class="quick-card">
            <div class="quick-card-title">🚨 Anomaly detection</div>
            <div class="quick-card-description">
                Identify unusual sales patterns.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with q3:
        st.markdown("""
        <div class="quick-card">
            <div class="quick-card-title">🤖 AI Analyst</div>
            <div class="quick-card-description">
                Ask questions about your data.
            </div>
        </div>
        """, unsafe_allow_html=True)


# ---------------- DATA UPLOAD ----------------


elif page == "Data Upload":

    st.subheader("Data Management")

    st.write(
        "Upload your business data in CSV or Excel format using the sidebar."
    )

    if file_name:

        st.success(f"Current dataset: {file_name}")

        show_data_quality()

        try:

            preview = (
                pd.read_csv(BytesIO(file_bytes))
                if file_name.lower().endswith(".csv")
                else pd.read_excel(BytesIO(file_bytes))
            )

            st.markdown("### Data Preview")

            st.dataframe(
                preview.head(20),
                width="stretch",
                hide_index=True
            )

            st.caption(
                f"Rows: {len(preview)} | Columns: {len(preview.columns)}"
            )

        except Exception as e:
            st.error(f"Could not preview dataset: {e}")

    else:
        st.info("No dataset uploaded yet.")


# ---------------- ANALYTICS ----------------

elif page == "Analytics":

    st.subheader("Business Analytics")
    show_overview()

# ---------------- DATASET HISTORY ----------------

elif page == "Dataset History":

    st.subheader("Previously Uploaded Datasets")

    st.write(
        "View your saved datasets and restore their analytics."
    )

    try:
        response = requests.get(
            f"{API_URL}/datasets",
            headers=get_auth_headers(),
            timeout=30
        )

        if response.status_code == 200:

            datasets = response.json().get("datasets", [])

            if datasets:

                st.success(f"{len(datasets)} saved dataset(s) found.")

                for dataset in datasets:

                    dataset_id = dataset["id"]
                    filename = dataset["filename"]
                    uploaded_at = dataset["uploaded_at"]

                    with st.container(border=True):

                        col1, col2 = st.columns([3, 1])

                        with col1:
                            st.markdown(f"**{filename}**")
                            st.caption(f"Uploaded: {uploaded_at}")
                            st.caption(f"Dataset ID: {dataset_id}")

                        with col2:

                            if st.button(
                                "Load Dataset",
                                key=f"load_dataset_{dataset_id}",
                                type="primary"
                            ):

                                try:
                                    with st.spinner("Restoring dataset..."):

                                        load_response = requests.get(
                                            f"{API_URL}/datasets/{dataset_id}/load",
                                            headers=get_auth_headers(),
                                            timeout=60
                                        )

                                    if load_response.status_code == 200:

                                        restored_data = load_response.json()

                                        st.session_state.uploader_version = (
                                            st.session_state.get("uploader_version", 0) + 1
                                        )
                                        st.session_state.analytics = restored_data
                                        st.session_state.uploaded_name = filename
                                        st.session_state.uploaded_data = None
                                        st.session_state.restoring_dataset = True

                                        st.success(
                                            f"{filename} loaded successfully!"
                                        )

                                        st.rerun()

                                    else:
                                        st.error(
                                            f"Could not load dataset: "
                                            f"{load_response.text}"
                                        )

                                except requests.RequestException as e:
                                    st.error(f"Connection error: {e}")

                # Show restored analytics

                analytics = st.session_state.analytics

                if (
                    analytics
                    and analytics.get("dataset_id") is not None
                ):

                    st.divider()
                    st.markdown("### Restored Dataset Analytics")

                    st.info(
                        f"Current dataset: "
                        f"{analytics.get('filename', 'Unknown')}"
                    )

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Total Revenue",
                        f"INR {analytics.get('total_revenue', 0):,.2f}"
                    )

                    col2.metric(
                        "Total Profit",
                        f"INR {analytics.get('total_profit', 0):,.2f}"
                    )

                    col3.metric(
                        "Total Orders",
                        analytics.get("total_orders", 0)
                    )

            else:
                st.info("No saved datasets found. Upload a dataset first.")

        else:
            st.error(
                f"Could not retrieve dataset history: {response.text}"
            )

    except requests.RequestException as e:
        st.error(f"Backend connection error: {e}")



# ---------------- SALES FORECAST ----------------

elif page == "Sales Forecast":

    st.subheader("Sales Forecasting")

    st.write(
        "Predict future business revenue using historical sales data."
    )

    if file_bytes and file_name:

        st.markdown("### Forecast Configuration")

        forecast_days = st.selectbox(
            "Forecast Period",
            [7, 14, 30],
            index=0,
            format_func=lambda x: f"{x} Days"
        )

        if st.button("Generate Revenue Forecast", type="primary"):

            try:
                with st.spinner("Generating revenue forecast..."):

                    response = upload_to_api("forecast")

                if response.status_code != 200:
                    try:
                        error = response.json().get(
                            "detail", "Forecast generation failed."
                        )
                    except ValueError:
                        error = "Forecast generation failed."

                    st.error(error)

                else:
                    result = response.json()
                    forecast_records = result.get("forecast", [])

                    if not forecast_records:
                        st.warning("No forecast records returned.")
                    else:
                        forecast_df = pd.DataFrame(forecast_records)

                        required = ["date", "predicted_revenue"]

                        if not all(
                            col in forecast_df.columns
                            for col in required
                        ):
                            st.error(
                                "Unexpected forecast response format. "
                                "Expected date and predicted_revenue."
                            )
                        else:
                            forecast_df["date"] = pd.to_datetime(
                                forecast_df["date"],
                                errors="coerce"
                            )

                            forecast_df["predicted_revenue"] = pd.to_numeric(
                                forecast_df["predicted_revenue"],
                                errors="coerce"
                            )

                            forecast_df = forecast_df.dropna(
                                subset=required
                            ).sort_values("date")

                            if forecast_df.empty:
                                st.warning(
                                    "Forecast contains no valid predictions."
                                )
                            else:
                                forecast_df["predicted_revenue"] = (
                                    forecast_df["predicted_revenue"].clip(lower=0)
                                )

                                st.session_state["forecast_result"] = {
                                    "data": forecast_df.to_dict("records"),
                                    "method": result.get("method", "Forecast model")
                                }

            except requests.RequestException as e:
                st.error(f"Forecast API error: {e}")

        # DISPLAY SAVED FORECAST

        saved_forecast = st.session_state.get("forecast_result")

        if saved_forecast:

            forecast_df = pd.DataFrame(saved_forecast["data"])

            forecast_df["date"] = pd.to_datetime(forecast_df["date"])

            st.success(
                f"Forecast generated successfully | "
                f"Method: {saved_forecast['method']}"
            )

            total_forecast = forecast_df["predicted_revenue"].sum()
            average_forecast = forecast_df["predicted_revenue"].mean()
            peak_forecast = forecast_df["predicted_revenue"].max()

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Predicted Total Revenue",
                f"INR {total_forecast:,.2f}"
            )

            c2.metric(
                "Average Daily Revenue",
                f"INR {average_forecast:,.2f}"
            )

            c3.metric(
                "Highest Predicted Revenue",
                f"INR {peak_forecast:,.2f}"
            )

            st.divider()

            st.markdown("### Historical vs Predicted Revenue")

            historical = get_dashboard_chart_data("All Time")

            if historical is not None:

                historical_df = historical[0][["Date", "Revenue"]].copy()

                historical_df["Date"] = pd.to_datetime(
                    historical_df["Date"]
                )

                historical_df = historical_df.rename(
                    columns={"Revenue": "Historical Revenue"}
                )

                predicted_df = forecast_df[
                    ["date", "predicted_revenue"]
                ].copy()

                predicted_df = predicted_df.rename(
                    columns={
                        "date": "Date",
                        "predicted_revenue": "Predicted Revenue"
                    }
                )

                combined = pd.concat(
                    [
                        historical_df.set_index("Date"),
                        predicted_df.set_index("Date")
                    ],
                    axis=1
                ).sort_index()

                st.plotly_chart(
    px.line(
        combined.reset_index(),
        x="Date",
        y=["Historical Revenue", "Predicted Revenue"],
        title="Historical vs Predicted Revenue",
        markers=True
    ),
    use_container_width=True
)

            else:
                st.plotly_chart(
    px.line(
        forecast_df,
        x="date",
        y="predicted_revenue",
        title="Predicted Revenue",
        markers=True
    ),
    use_container_width=True
)
            st.markdown("### Forecast Details")

            display_df = forecast_df.rename(
                columns={
                    "date": "Forecast Date",
                    "predicted_revenue": "Predicted Revenue (INR)"
                }
            )

            st.dataframe(
                display_df,
                width="stretch",
                hide_index=True
            )

            csv_data = display_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Forecast CSV",
                data=csv_data,
                file_name="DataNest_AI_Sales_Forecast.csv",
                mime="text/csv"
            )

    else:
        st.info("Upload a dataset to generate a sales forecast.")



# ---------------- ANOMALY DETECTION ----------------

elif page == "Anomaly Detection":

    st.subheader("Sales Anomaly Detection")

    st.write(
        "Identify unusual changes in daily business revenue."
    )

    if file_bytes and file_name:

        if st.button("Detect Sales Anomalies"):

            try:

                with st.spinner("Analyzing sales patterns..."):
                    response = upload_to_api("anomalies")

                if response.status_code == 200:

                    result = response.json()

                    c1, c2, c3 = st.columns(3)

                    c1.metric(
                        "Days Analyzed",
                        result["days_analyzed"]
                    )

                    c2.metric(
                        "Anomalies Found",
                        result["anomalies_found"]
                    )

                    c3.metric(
                        "Normal Days",
                        result["normal_days"]
                    )

                    daily_df = pd.DataFrame(
                        result["daily_revenue"]
                    )

                    daily_df["date"] = pd.to_datetime(
                        daily_df["date"]
                    )

                    st.markdown("### Daily Revenue")

                    st.plotly_chart(
    px.line(
        daily_df,
        x="date",
        y="revenue",
        title="Daily Revenue and Anomalies",
        markers=True
    ),
    use_container_width=True
)
                    if result["anomalies"]:

                        st.warning(
                            "Unusual sales patterns detected."
                        )

                        st.dataframe(
                            pd.DataFrame(result["anomalies"]),
                            width="stretch"
                        )

                    else:
                        st.success(
                            "No unusual sales patterns detected."
                        )

                    st.caption(
                        "Anomaly alerts indicate unusual patterns, "
                        "not proof of fraud."
                    )

                else:

                    try:
                        error_message = response.json().get(
                            "detail", "Analysis failed."
                        )
                    except ValueError:
                        error_message = "Analysis failed."

                    st.warning(error_message)

            except (
                requests.RequestException,
                ValueError,
                KeyError
            ) as e:

                st.error(f"Anomaly detection error: {e}")

    else:
        st.info("Upload a dataset to detect anomalies.")


# ---------------- AI BUSINESS ANALYST ----------------

elif page == "AI Business Analyst":

    st.subheader("AI Business Analyst")

    st.write(
        "Ask questions about your business data and receive "
        "data-based answers and recommendations."
    )

    if file_bytes and file_name:

        question = st.text_input(
            "Your business question",
            placeholder="Which product generates the highest revenue?"
        )

        if st.button("Analyze My Question"):

            if not question.strip():

                st.warning("Please enter a question.")

            else:

                try:

                    with st.spinner(
                        "Analyzing your business data..."
                    ):

                        response = requests.post(
                            f"{API_URL}/ask",
headers=get_auth_headers(),
                            files={
                                "file": (
                                    file_name,
                                    file_bytes,
                                    "application/octet-stream"
                                )
                            },
                            data={"question": question},
                            timeout=60
                        )

                    response.raise_for_status()

                    result = response.json()["analysis"]

                    st.success("Analysis completed!")

                    st.markdown("### Answer")
                    st.write(result["answer"])

                    st.markdown("### Analysis Tool Used")
                    st.info(result["tool_used"])

                    if result.get("product_revenue"):

                        product_df = pd.DataFrame(
                            list(
                                result["product_revenue"].items()
                            ),
                            columns=["Product", "Revenue"]
                        )

                        st.markdown(
                            "### Product Revenue Breakdown"
                        )

                        st.plotly_chart(
    px.bar(
        product_df,
        x="Product",
        y="Revenue",
        title="Product Revenue Breakdown",
        text_auto=True
    ),
    use_container_width=True
)

                        st.dataframe(
                            product_df,
                            width="stretch"
                        )

                    st.markdown("### Recommendation")
                    st.write(result["recommendation"])

                    st.caption(
                        "This MVP uses a lightweight, rule-based "
                        "tool-selection workflow."
                    )

                except (
                    requests.RequestException,
                    KeyError,
                    ValueError
                ) as e:

                    st.error(
                        f"Business analysis failed: {e}"
                    )

    else:
        st.info(
            "Upload a dataset to use the Business Analyst."
        )



# ---------------- DOCUMENT AI CHAT ----------------

elif page == "Document AI Chat":

    st.subheader("Document AI Chat")
    st.write(
        "Upload PDF, TXT or CSV documents and ask questions "
        "using information from your documents."
    )

    st.divider()

    # DOCUMENT UPLOAD
    st.markdown("### Upload Documents")

    uploaded_document = st.file_uploader(
        "Choose a document",
        type=["pdf", "txt", "csv"],
        max_upload_size=20,
        key=f"rag_document_uploader_{st.session_state.get('rag_upload_version', 0)}"
    )

    if uploaded_document is not None:

        if st.button("Upload Document", key="rag_upload_button"):

            try:
                with st.spinner("Processing document..."):

                    response = requests.post(
                        f"{API_URL}/rag/documents/upload",
                        headers=get_auth_headers(),
                        files={
                            "file": (
                                uploaded_document.name,
                                uploaded_document.getvalue(),
                                uploaded_document.type
                            )
                        },
                        timeout=120
                    )

                response.raise_for_status()
                result = response.json()

                st.success(
                    f"Uploaded {result['filename']} successfully!"
                )
                st.info(
                    f"Text chunks created: {result['chunks_created']}"
                )

                st.session_state.rag_upload_version = (
                    st.session_state.get("rag_upload_version", 0) + 1
                )
                st.rerun()

            except requests.RequestException as e:
                st.error(f"Document upload failed: {e}")

    st.divider()

    # DOCUMENT LIBRARY
    st.markdown("### Your Documents")

    try:
        response = requests.get(
            f"{API_URL}/rag/documents",
            headers=get_auth_headers(),
            timeout=30
        )
        response.raise_for_status()

        documents = response.json().get("documents", [])

        if documents:
            for document in documents:
                st.markdown(
                    f"**{document['filename']}**"
                )
                st.caption(
                    f"Uploaded: {document['uploaded_at']}"
                )

            document_options = {
                f"{document['filename']} ? {document['uploaded_at']} (ID: {document['id']})": document["id"]
                for document in documents
            }

            selected_document = st.selectbox(
                "Choose a document to ask about",
                list(document_options.keys()),
                key="rag_document_selection"
            )

            selected_document_id = document_options[selected_document]

        else:
            st.info("No documents uploaded yet.")
            selected_document = "All documents"
            selected_document_id = None

    except requests.RequestException as e:
        st.error(f"Could not load documents: {e}")

    st.divider()

   
    # DOCUMENT QUESTION ANSWERING
    st.markdown("### Ask Your Documents")

    if "rag_chat_history" not in st.session_state:
        st.session_state.rag_chat_history = []

    for message in st.session_state.rag_chat_history:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            if message["role"] == "assistant":

                sources = message.get("sources", [])
                

                if sources:
                    with st.expander("View document sources"):

                        for source in sources:

                            st.markdown(
                                f"**Document:** {source['document']}"
                            )

                            if source.get("page") is not None:
                                st.caption(
                                    f"Page: {source['page']}"
                                )

                            st.caption(
                                f"Relevance score: "
                                f"{source.get('relevance_score', 'N/A')}"
                            )

    question = st.text_input(
        "Enter your question",
        placeholder="Example: What are the advantages of AES?",
        key="rag_question_input"
    )

    col1, col2 = st.columns(2)

    with col1:
        ask_clicked = st.button(
            "Ask Document AI",
            use_container_width=True
        )

    with col2:
        if st.button("Clear Chat", use_container_width=True):
            st.session_state.rag_chat_history = []
            st.rerun()

    if ask_clicked:

        if not question.strip():
            st.warning("Please enter a question.")

        else:
            try:
                with st.spinner("Searching your documents..."):

                    response = requests.post(
                        f"{API_URL}/rag/ask",
                        headers=get_auth_headers(),
                        json={
                            "question": question.strip(),
                            "document_id": selected_document_id
                        },
                        timeout=120
                    )

                response.raise_for_status()
                result = response.json()

                answer = result.get(
                    "answer",
                    "No answer returned."
                )

                st.session_state.rag_chat_history.append({
                    "role": "user",
                    "content": question.strip()
                })

                st.session_state.rag_chat_history.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": result.get("sources", [])
                })

                st.rerun()

            except requests.RequestException as e:
                st.error(
                    f"Question answering failed: {e}"
                )


# ---------------- REPORTS ----------------

elif page == "Reports":


    st.subheader("Business Reports")

    st.write(
        "Generate downloadable Excel reports with business metrics "
        "and product performance."
    )

    # ---------------- GENERATE EXCEL REPORT ----------------

    if file_bytes and file_name:

        if st.button("Generate Excel Report"):

            try:
                with st.spinner("Preparing Excel report..."):
                    response = upload_to_api("report")

                response.raise_for_status()

                st.download_button(
                    label="Download DataNest AI Report",
                    data=response.content,
                    file_name="DataNest_AI_Business_Report.xlsx",
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    )
                )

                st.success("Excel report generated successfully!")

            except (
                requests.RequestException,
                ValueError
            ) as e:

                st.error(f"Report generation failed: {e}")

    else:
        st.info(
            "Upload a dataset to generate a report."
        )

    # ---------------- REPORT HISTORY ----------------

    st.divider()

    st.markdown("### Previously Generated Reports")

    st.write(
        "View your previously generated Excel report records."
    )

    try:
        history_response = requests.get(
            f"{API_URL}/reports/history",
            headers=get_auth_headers(),
            timeout=30
        )

        history_response.raise_for_status()

        reports = history_response.json().get("reports", [])

        if reports:

            st.success(
                f"{len(reports)} report(s) found."
            )

            for report in reports:

                with st.container(border=True):

                    st.markdown(
                        f"**{report['report_name']}**"
                    )

                    st.caption(
                        f"Report ID: {report['id']}"
                    )

                    st.caption(
                        f"Generated: {report['created_at']}"
                    )

        else:
            st.info(
                "No reports generated yet. Generate your first Excel report."
            )

    except requests.RequestException as e:

        st.error(
            f"Could not retrieve report history: {e}"
        )


# ---------------- PROFILE ----------------




# ---------------- PROFILE ----------------

elif page == "Profile":

    st.subheader("User Profile")

    st.markdown("### Personal Information")

    # Load latest profile from database
    try:
        profile_response = requests.get(
            f"{API_URL}/profile",
            headers=get_auth_headers(),
            timeout=20
        )
        profile_response.raise_for_status()
        profile_data = profile_response.json()

        st.session_state.profile_name = profile_data["full_name"]
        st.session_state.profile_email = profile_data["email"]

    except requests.RequestException as e:
        st.error(f"Could not load profile: {e}")

    with st.form("profile_form"):

        name = st.text_input(
            "Full Name",
            value=st.session_state.profile_name
        )

        email = st.text_input(
            "Email Address",
            value=st.session_state.profile_email
        )

        submitted = st.form_submit_button("Save Profile")

        if submitted:

            if not name.strip() or not email.strip():
                st.error("Name and email cannot be empty.")

            else:
                try:
                    response = requests.put(
                        f"{API_URL}/profile",
                        headers=get_auth_headers(),
                        json={
                            "full_name": name.strip(),
                            "email": email.strip()
                        },
                        timeout=20
                    )

                    if response.status_code == 200:
                        result = response.json()

                        st.session_state.profile_name = result["full_name"]
                        st.session_state.profile_email = result["email"]

                        if st.session_state.auth_user:
                            st.session_state.auth_user["full_name"] = result["full_name"]
                            st.session_state.auth_user["email"] = result["email"]

                        st.success("Profile permanently updated!")
                    else:
                        try:
                            message = response.json().get(
                                "detail", "Profile update failed."
                            )
                        except ValueError:
                            message = "Profile update failed."

                        st.error(message)

                except requests.RequestException as e:
                    st.error(f"Profile update failed: {e}")



# ---------------- SETTINGS ----------------

elif page == "Settings":

    st.subheader("Application Settings")

    st.markdown("### Appearance")

    theme = st.selectbox(
        "Preferred Theme",
        ["Light", "Dark"],
        index=["Light", "Dark"].index(
            st.session_state.theme
        ),
        key="persistent_theme_selector"
    )

    if st.button("Save Settings"):

        try:
            response = requests.put(
                f"{API_URL}/settings",
                headers=get_auth_headers(),
                json={"theme": theme},
                timeout=20
            )

            if response.status_code == 200:
                st.session_state.theme = theme
                st.success(
                    f"{theme} theme permanently saved!"
                )
                st.rerun()
            else:
                st.error(response.text)

        except requests.RequestException as e:
            st.error(f"Settings update failed: {e}")

    st.divider()

    st.markdown("### Account Preferences")

    st.write("Current profile:", st.session_state.profile_name)
    st.write("Email:", st.session_state.profile_email)

    st.success("Your preferences are stored in the database.")



# ---------------- FOOTER ----------------

st.divider()



