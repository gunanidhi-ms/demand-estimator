from pathlib import Path
import pandas as pd
import streamlit as st
import estimator as E

VOLUMES_FILE = Path(__file__).parent / "volumes.csv"

st.set_page_config(page_title="AI question demand", layout="wide")
st.title("How often do people in India ask AI this?")
st.caption("Modelled estimates. No AI platform publishes how often a question is asked.")

with st.sidebar:
    st.header("Assumptions")
    st.caption("AI prompts per Google search, by question feature")
    rubric = {k: st.slider(k, 0.0, 0.3, v, 0.01) for k, v in E.RUBRIC.items()}
    st.caption("Trust in each signal")
    weights = {"volume": st.slider("Keyword volume", 0.1, 1.0, 0.85),
               "autocomplete": st.slider("Autocomplete", 0.0, 1.0, 0.15)}
    st.caption("Assumed India platform split")
    shares = {n: st.number_input(n, 0.0, 1.0, v, 0.01) for n, v in E.SHARES}

text = st.text_area("Questions, one per line", height=130, value=
    "Which is the best mattress in India?\nWhich mattress is good for back pain?\n"
    "Is Wakefit better than Sleepwell?\nWhich mattress should I buy under ₹20,000?")
questions = list(dict.fromkeys(q.strip() for q in text.splitlines() if E.clean(q)))
if not questions:
    st.info("Add at least one question to get an estimate.")
    st.stop()

st.subheader("Search phrases")
st.caption("Edit, add or delete rows before estimating.")
base = pd.DataFrame([(q, p) for q in questions for p in E.phrases(q)], columns=["question", "phrase"])
table = st.data_editor(base, num_rows="dynamic", hide_index=True, width="stretch", key=text)
table = table.dropna(subset=["question", "phrase"]).copy()
table = table[table["question"].astype(str).str.strip().ne("") & table["phrase"].astype(str).str.strip().ne("")].copy()

st.download_button("Download phrase list", table[["phrase"]].to_csv(index=False), "phrases.csv")
use_default = VOLUMES_FILE.exists() and st.checkbox("Use bundled India keyword volumes (volumes.csv)", value=True)
upload = st.file_uploader("Keyword volumes CSV with columns: phrase, volume (monthly, India)", type="csv")

@st.cache_data(ttl=86400, show_spinner=False)
def suggest(phrase):
    value = E.autocomplete(phrase)
    if value is None:
        raise ConnectionError
    return value

def safe_suggest(phrase):
    try:
        return suggest(phrase)
    except ConnectionError:
        return float("nan")

def read_volumes(src):
    csv = pd.read_csv(src)
    csv.columns = csv.columns.str.strip().str.lower()
    if not {"phrase", "volume"} <= set(csv.columns):
        st.error("The CSV needs columns named phrase and volume.")
        st.stop()
    csv["volume"] = pd.to_numeric(csv.volume, errors="coerce")
    return {E.clean(str(p)): v for p, v in zip(csv.phrase, csv.volume) if pd.notna(v)}

if st.button("Estimate demand", type="primary"):
    volumes = {}
    if use_default:
        volumes.update(read_volumes(VOLUMES_FILE))
    if upload:
        volumes.update(read_volumes(upload))
    table["volume"] = [volumes.get(E.clean(p), float("nan")) for p in table.phrase]
    with st.spinner("Checking Google autocomplete"):
        table["autocomplete"] = [safe_suggest(p) for p in table.phrase]
    try:
        result = E.estimate(table, rubric, weights)
    except ValueError as err:
        st.error(str(err))
        st.stop()

    if not volumes or table["volume"].isna().all():
        st.warning("Autocomplete only: treat this ranking as weak. Add keyword volumes for a usable estimate.")
    st.subheader("Relative demand (top question = 100)")
    st.bar_chart(result, x="Question", y="Demand index", horizontal=True, sort="-Demand index")
    st.dataframe(result, hide_index=True, width="stretch")

    total = result.dropna(subset=["AI prompts/month"])
    if len(total):
        st.subheader("Monthly prompts by platform")
        split = total[["Question"]].copy()
        norm = sum(shares.values()) or 1
        for name, share in shares.items():
            split[name] = (total["AI prompts/month"] * share / norm).round()
        st.dataframe(split, hide_index=True, width="stretch")
        st.caption("Order of magnitude only (read as roughly half to 1.5 times). Counts prompts, not people.")
    st.download_button("Download results", result.to_csv(index=False), "results.csv")
    st.download_button("Download signal data", table.to_csv(index=False), "signals.csv")
