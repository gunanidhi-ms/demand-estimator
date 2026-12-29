import json, re, urllib.parse, urllib.request
import numpy as np
import pandas as pd

STOP = set("which what is are the a an in india should i my me do does can buy better than good best to of".split())
RUBRIC = {"base": 0.04, "advice": 0.06, "personal": 0.12, "comparison": 0.09, "constraint": 0.08}
SHARES = [("ChatGPT", 0.58), ("Gemini", 0.30), ("Perplexity", 0.12)]
PATTERNS = {
    "advice": r"\b(which|should|recommend|best|worth)\b",
    "personal": r"\b(i|my|me|pain|back|neck|orthopedic|posture|sleeper|health|allergy)\b",
    "comparison": r"\b(better than|vs|versus|compare)\b",
    "constraint": r"(₹|\brs\b|\bunder\b|\bbelow\b|\bbudget\b|\bwithin\b|\d{3,})",
}
REVIEWED = {
    "which is the best mattress in india": [
        "best mattress", "best mattress in india", "which mattress is best in india",
        "best mattress brand in india", "mattress review india", "best mattress reddit",
        "konsa mattress lena chahiye",
    ],
    "which mattress is good for back pain": [
        "mattress for back pain", "best mattress for back pain", "orthopedic mattress for back pain",
        "best mattress for back pain in india", "mattress for back pain review",
        "mattress for back pain reddit", "kamar dard ke liye mattress", "back pain ke liye best mattress",
    ],
    "is wakefit better than sleepwell": [
        "wakefit vs sleepwell", "sleepwell vs wakefit", "wakefit or sleepwell",
        "wakefit vs sleepwell which is better", "wakefit vs sleepwell review", "wakefit vs sleepwell reddit",
    ],
    "which mattress should i buy under 20000": [
        "mattress under 20000", "best mattress under 20000", "queen size mattress under 20000",
        "best mattress under 20000 in india", "under 20000 best mattress",
        "mattress under 20000 reddit", "konsa mattress lena chahiye under 20000",
    ],
}

def clean(text):
    text = str(text).lower().replace(",", "").replace("₹", "")
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())

def phrases(question):
    q = clean(question)
    if q in REVIEWED:
        return list(REVIEWED[q])
    m = re.search(r"(?:is |which is )?(.+?) (?:better than|vs|versus) (.+)", q)
    if m:
        a, b = m.groups()
        a = re.sub(r"^(is|which is) ", "", a)
        out = [f"{a} vs {b}", f"{b} vs {a}", f"{a} or {b}", f"{a} vs {b} which is better",
               f"{a} vs {b} review", f"{a} vs {b} reddit"]
    else:
        core = " ".join(w for w in q.split() if w not in STOP) or q
        if len(core.split()) == 1:
            out = [f"best {core}", f"best {core} in india", f"which {core} is best in india",
                   f"best {core} brand in india", f"{core} review", f"best {core} reddit",
                   f"konsa {core} lena chahiye"]
        elif " for " in core:
            item, purpose = core.split(" for ", 1)
            out = [core, f"best {core}", f"best {core} in india", f"{core} review",
                   f"{core} reddit", f"{purpose} ke liye best {item}"]
        elif re.search(r" (?:under|below) ", core):
            item, budget = re.split(r" (?:under|below) ", core, maxsplit=1)
            out = [core, f"best {core}", f"best {core} in india", f"under {budget} best {item}",
                   f"{core} reddit", f"konsa {item} lena chahiye under {budget}"]
        else:
            out = [core, f"best {core}", f"best {core} in india", f"{core} review",
                   f"{core} reddit", f"konsa {core} lena chahiye"]
    return list(dict.fromkeys(out + [q]))

def features(question):
    return [name for name, rx in PATTERNS.items() if re.search(rx, question.lower())]

def propensity(question, rubric):
    return rubric["base"] + sum(rubric[f] for f in features(question))

def autocomplete(phrase):
    want = set(clean(phrase).split())
    if not want:
        return 0.0
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "gl": "in", "hl": "en", "q": phrase})
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            suggestions = json.loads(r.read().decode("utf-8", "replace"))[1]
    except Exception:
        return None
    hits = sum(len(want & set(clean(s).split())) / len(want) >= 0.6 for s in suggestions)
    return min(hits, 10) / 10

def estimate(table, rubric, weights, runs=1000, seed=42):
    table = table[~table.assign(key=table.phrase.map(clean)).duplicated(["question", "key"])]
    qs = list(dict.fromkeys(table.question))
    signals = list(weights)
    value, cover = pd.DataFrame(index=qs), pd.DataFrame(index=qs)
    for s in signals:
        g = table.groupby("question", sort=False)[s]
        value[s] = g.apply(lambda x: x.dropna().nlargest(3).mean()).fillna(0)
        cover[s] = g.apply(lambda x: x.notna().mean())
        if value[s].max() > 0:
            value[s] = value[s] / value[s].max()
        else:
            cover[s] = 0
    V, C = value.to_numpy(float), cover.to_numpy(float)
    w = np.array([weights[s] for s in signals], float)

    def demand(w):
        total = (C * w).sum(1)
        return np.divide((V * C * w).sum(1), total, out=np.full(len(qs), np.nan), where=total > 0)

    d = demand(w)
    if not np.nansum(d):
        raise ValueError("No demand data. Upload keyword volumes or check your internet connection.")
    p = np.array([propensity(q, rubric) for q in qs])
    conf = ["High" if cover.loc[q, "volume"] >= 0.5 else "Low" if cover.loc[q].max() > 0 else "No data" for q in qs]
    sigma = np.array([0.2 if c == "High" else 0.6 for c in conf])
    index = 100 * d * p / np.nanmax(d * p)

    rng = np.random.default_rng(seed)
    sims, wins = [], np.zeros(len(qs))
    for _ in range(runs):
        r = {k: v * rng.uniform(0.5, 1.5) for k, v in rubric.items()}
        score = demand(w * rng.uniform(0.5, 1.5, len(w))) * [propensity(q, r) for q in qs]
        score = score * rng.lognormal(0, sigma)
        wins[np.nanargmax(score)] += 1
        sims.append(100 * score / np.nanmax(score))
    low, high = np.percentile(sims, [10, 90], axis=0)
    volume = table.groupby("question", sort=False)["volume"].sum(min_count=1)
    return pd.DataFrame({
        "Question": qs, "Demand index": index.round(1), "Low": low.round(1), "High": high.round(1),
        "Ranks first (%)": (100 * wins / runs).round(1), "Search signal": d.round(2),
        "AI propensity": p.round(3), "Features": [", ".join(features(q)) or "none" for q in qs],
        "Confidence": conf, "AI prompts/month": (volume.reindex(qs).to_numpy() * p).round(),
    }).sort_values("Demand index", ascending=False, ignore_index=True)
