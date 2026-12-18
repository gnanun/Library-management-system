import streamlit as st

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@600&display=swap');

:root{
  --bg:#F2F6FA;
  --surface:#FFFFFF;
  --ink:#0F172A;
  --muted:#64748B;
  --blue:#0284C7;
  --blue-2:#0EA5E9;
  --teal:#14B8A6;
  --border:#E2E8F0;
  --r:16px;
}

html, body, [class*="css"]{
  font-family:'Inter',system-ui,-apple-system,sans-serif;
  color-scheme:light;
}
.stApp{
  background:var(--bg)!important;
  color:var(--ink);
}
[data-testid="stHeader"]{ background:transparent!important; }

.block-container{
  max-width:1320px!important;
  padding-top:1.2rem!important;
  padding-bottom:2.5rem!important;
}

/* Headings */
.stApp h1,.stApp h2,.stApp h3{
  font-family:'Inter',sans-serif!important;
  color:var(--ink)!important;
  font-weight:800!important;
  letter-spacing:-.02em;
}

/* Cards: forms, expanders, dataframes */
[data-testid="stForm"],[data-testid="stExpander"] details,[data-testid="stDataFrame"]{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:var(--r);
  box-shadow:0 4px 20px rgba(15,23,42,.04);
}

/* Buttons */
.stApp button{
  border-radius:12px!important;
  font-weight:600!important;
  transition:all .18s ease!important;
}
.stButton>button{
  background:linear-gradient(135deg,#0284C7,#0EA5E9);
  color:#fff!important;
  border:none!important;
  padding:.55rem 1.15rem!important;
  box-shadow:0 4px 12px rgba(2,132,199,.22);
}
.stButton>button:hover{
  transform:translateY(-1px);
  box-shadow:0 8px 20px rgba(2,132,199,.32);
}

/* Inputs */
.stTextInput input, .stSelectbox div[data-baseweb="select"]>div,
.stNumberInput input, .stTextArea textarea{
  background:#F8FAFC!important;
  border:1px solid var(--border)!important;
  border-radius:12px!important;
  padding:.55rem .8rem!important;
  color:var(--ink)!important;
}
.stTextInput input:focus{
  border-color:var(--blue-2)!important;
  box-shadow:0 0 0 3px rgba(14,165,233,.18)!important;
}

/* Stats grid */
.stats{
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
  gap:16px;
  margin-top:8px;
}
.stats div{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:18px;
  padding:20px 22px;
  box-shadow:0 6px 20px rgba(15,23,42,.04);
  font-size:.75rem;
  font-weight:700;
  color:var(--muted);
  text-transform:uppercase;
  letter-spacing:.06em;
  display:flex;
  flex-direction:column;
  gap:6px;
}
.stats b{
  display:block;
  font-family:'JetBrains Mono',monospace;
  font-weight:700;
  font-size:2rem;
  color:var(--ink);
  line-height:1.1;
  letter-spacing:-.02em;
  animation:rise .4s ease-out;
}

/* Hero banner */
.tech-hero{
  background:linear-gradient(125deg,#0072CE 0%,#0A99E8 45%,#1BC8B5 100%);
  border-radius:22px;
  padding:36px 40px;
  color:#fff;
  margin-bottom:24px;
  box-shadow:0 12px 32px rgba(2,132,199,.22);
}
.tech-hero h1{
  color:#061426!important;
  font-size:2.2rem!important;
  font-weight:800!important;
  margin:0 0 8px 0!important;
}
.tech-hero .sub{
  font-size:1.05rem;
  font-weight:500;
  color:#08243B;
  margin-bottom:6px;
}
.tech-hero .desc{
  font-size:.92rem;
  color:rgba(255,255,255,.92);
}

/* Section title */
.sec-title{
  display:flex;
  align-items:center;
  gap:8px;
  font-size:1rem;
  font-weight:700;
  color:var(--ink);
  margin:22px 0 12px;
}

@keyframes rise{ from{ opacity:0; transform:translateY(8px); } }
@media(prefers-reduced-motion:reduce){ .stApp *{ animation:none!important; transition:none!important; } }
</style>"""


def theme():
    st.markdown(CSS, unsafe_allow_html=True)


def effects(calm=False, burst=None):
    """No-op hook kept so app.py calls remain compatible."""
    pass


def stats(totals):
    icons = {
        "books": "📚",
        "members": "👥",
        "issued": "📤",
        "overdue": "⏰",
        "available": "✅",
        "returned": "🔄",
    }
    cards = []
    for label, value in totals.items():
        key = str(label).lower().replace(" ", "_")
        icon = icons.get(key, "📊")
        cards.append(
            f'<div>'
            f'<span style="font-size:1.25rem">{icon}</span>'
            f'<span>{str(label).title()}</span>'
            f'<b>{int(value)}</b>'
            f'</div>'
        )
    st.html(f'<section class="stats">{"".join(cards)}</section>')