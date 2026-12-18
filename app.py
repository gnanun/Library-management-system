import streamlit as st

import admin
import auth
import circulation
import db
import ui
import views

st.set_page_config(
    page_title="Library AI",
    page_icon="📖",
    initial_sidebar_state="collapsed",
    layout="wide",
)
URL = st.secrets["DATABASE_URL"]


@st.cache_resource
def setup(url):
    db.init(url)
    auth.create_first_admin(
        url, st.secrets["ADMIN_USERNAME"], st.secrets["ADMIN_PASSWORD"]
    )


setup(URL)
ui.theme()

# Hide Streamlit chrome + sidebar completely
st.markdown(
    """
    <style>
      header[data-testid="stHeader"]{ display:none!important; }
      [data-testid="stSidebar"]{ display:none!important; }

      /* Top status bar */
      .topbar{
        display:flex; align-items:center; justify-content:space-between;
        background:#FFFFFF; border:1px solid #E2E8F0; border-radius:16px;
        padding:12px 20px; margin-bottom:12px;
        box-shadow:0 4px 18px rgba(15,23,42,.04);
      }
      .topbar-left{ display:flex; align-items:center; gap:12px; }
      .topbar-brand{
        font-weight:800; font-size:1.15rem; color:#0F172A;
        display:flex; align-items:center; gap:8px;
      }
      .topbar-badge{
        background:#E0F2FE; color:#0284C7; font-size:.7rem; font-weight:700;
        padding:4px 10px; border-radius:999px; letter-spacing:.05em;
      }
      .topbar-right{ display:flex; align-items:center; gap:8px; }
      .chip{
        display:inline-flex; align-items:center; gap:6px;
        background:#F8FAFC; border:1px solid #E2E8F0; border-radius:999px;
        padding:6px 12px; font-size:.8rem; font-weight:600; color:#334155;
      }
      .chip .dot{
        width:8px; height:8px; border-radius:50%; background:#10B981;
      }

      /* Pill nav row */
      .st-key-navbar{
        background:#FFFFFF;
        border:1px solid #E2E8F0;
        border-radius:16px;
        padding:10px 14px;
        margin-bottom:22px;
        box-shadow:0 4px 18px rgba(15,23,42,.04);
      }
      .st-key-navbar .stButton>button{
        background:transparent!important;
        color:#475569!important;
        border:none!important;
        border-radius:12px!important;
        padding:.5rem .85rem!important;
        font-weight:600!important;
        font-size:.9rem!important;
        box-shadow:none!important;
        width:100%;
      }
      .st-key-navbar .stButton>button:hover{
        background:#F1F5F9!important;
        color:#0F172A!important;
        transform:none!important;
      }
      .nav-active .stButton>button{
        background:linear-gradient(135deg,#0284C7,#0EA5E9)!important;
        color:#FFFFFF!important;
        box-shadow:0 4px 12px rgba(2,132,199,.28)!important;
      }
      .nav-active .stButton>button:hover{
        background:linear-gradient(135deg,#0369A1,#0284C7)!important;
        color:#FFFFFF!important;
      }

      /* User pill in navbar */
      .user-pill{
        display:inline-block;
        background:#E0F2FE; color:#0369A1;
        font-size:.78rem; font-weight:700;
        padding:6px 12px; border-radius:999px; white-space:nowrap;
      }

      /* Responsive */
      @media (max-width: 960px){
        .topbar{ flex-wrap:wrap; gap:8px; }
        .topbar-right{ flex-wrap:wrap; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------- AUTH GATE ----------------
user_id = st.session_state.get("user_id")
user = auth.get_user(URL, user_id) if user_id else None
if user and st.session_state.get("stamp") != user["stamp"]:
    user = None

if not user:
    _, mid, _ = st.columns([1, 1.15, 1])
    with mid:
        st.markdown(
            """
            <div class="tech-hero" style="text-align:left;margin-bottom:18px;">
              <h1 style="font-size:1.8rem!important;">📖 Library AI</h1>
              <div class="sub">Smart Collection & Circulation System</div>
              <div class="desc">Sign in to manage books, members, and circulation.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form("login"):
            name = st.text_input("Username", key="login_name")
            password = st.text_input("Password", type="password", key="login_pw")
            if st.form_submit_button("Sign in", use_container_width=True):
                found = auth.login(URL, name, password)
                if found:
                    st.session_state.user_id = found
                    st.session_state.stamp = auth.get_user(URL, found)["stamp"]
                    st.rerun()
                st.error("Invalid username or password.")
    st.stop()

# ---------------- ROUTING / MENU ----------------
menu = ["Home", "Books", "Members", "Issue and Return", "Charges", "Reports"]
if user["role"] == "admin":
    menu.append("Admin")

if "page" not in st.session_state:
    st.session_state.page = "Home"

# ---------------- TOP STATUS BAR ----------------
st.markdown(
    f"""
    <div class="topbar">
      <div class="topbar-left">
        <div class="topbar-brand">📖 Library AI</div>
        <span class="topbar-badge">DASHBOARD</span>
      </div>
      <div class="topbar-right">
        <span class="chip"><span class="dot"></span> Local system</span>
        <span class="chip">🗄️ Database active</span>
        <span class="chip">🔐 {user['role'].title()} mode</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------- PILL NAVBAR ----------------
with st.container(key="navbar"):
    cols = st.columns([1.05] * len(menu) + [0.3, 1.35, 0.85], vertical_alignment="center")

    chosen = st.session_state.page
    for i, item in enumerate(menu):
        with cols[i]:
            if item == st.session_state.page:
                st.markdown('<div class="nav-active">', unsafe_allow_html=True)
            if st.button(item, key=f"nav_{item}", use_container_width=True):
                chosen = item
            if item == st.session_state.page:
                st.markdown("</div>", unsafe_allow_html=True)

    with cols[-2]:
        st.markdown(
            f'<div class="user-pill">{user["username"]} · {user["role"].title()}</div>',
            unsafe_allow_html=True,
        )

    with cols[-1]:
        if st.button("Logout", key="nav_logout", use_container_width=True):
            chosen = "__logout__"

if chosen == "__logout__":
    st.session_state.clear()
    st.rerun()

if chosen != st.session_state.page:
    st.session_state.page = chosen
    st.rerun()

page = st.session_state.page

# ---------------- FLASH ----------------
notice = st.session_state.pop("notice", None)
if notice:
    st.success(notice)

# ---------------- ROUTE ----------------
if page != "Home":
    if page == "Books":
        views.books_page(URL)
    elif page == "Members":
        views.members_page(URL)
    elif page == "Charges":
        views.charges_page(URL, user)
    elif page == "Reports":
        views.reports_page(URL)
    elif page == "Admin":
        views.admin_page(URL, user)
    else:
        views.circulation_page(URL, user)
    st.stop()

# ---------------- HOME ----------------
st.markdown(
    f"""
    <div class="tech-hero">
      <h1>📖 Welcome to Library AI, {user['username']}</h1>
      <div class="sub">Smart Library Management System</div>
      <div class="desc">Track books, members, issues, returns, and fines from one unified dashboard.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="sec-title">📊 Project Overview</div>', unsafe_allow_html=True)

totals = admin.counts(URL, circulation.today())
ui.stats(totals)

st.markdown('<div class="sec-title">⚙️ Account & Security</div>', unsafe_allow_html=True)
with st.expander("Change password"):
    with st.form("password", clear_on_submit=True):
        old = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        if st.form_submit_button("Save"):
            try:
                auth.change_password(URL, user["id"], old, new)
                st.session_state.stamp = auth.get_user(URL, user["id"])["stamp"]
                st.success("Password changed.")
            except ValueError as error:
                st.error(str(error))