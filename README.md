# AI Question Demand Estimator (India)

Estimates the relative monthly demand—and order-of-magnitude prompt split across **ChatGPT**, **Gemini**, and **Perplexity**—for any set of questions in India using public search signals, question-feature AI propensity, and Monte Carlo simulation.

## Setup & Usage

```bash
pip install -r requirements.txt
streamlit run app.py
```

Run tests:

```bash
python -m unittest -v
```

### Workflow
1. Enter questions (one per line) and review or edit the generated search phrase clusters in the table.
2. Keep the bundled India monthly keyword volumes (`volumes.csv`) enabled, or upload a custom CSV with columns `phrase,volume` from Google Keyword Planner.
3. Click **Estimate demand** to combine keyword volumes with live Google India autocomplete (`gl=in`) and run 1,000 Monte Carlo simulations.

---

## Approach

1. **Phrase Clustering & Hinglish Expansion:** Turns each question into search phrases—including natural Hinglish forms (`konsa ... lena chahiye`, `... ke liye best ...`) for non-comparison questions and bidirectional `A vs B` / `B vs A` forms for comparisons—while deduplicating normalized phrases so identical variants are never counted twice.
2. **Coverage-Weighted Public Signals:** Measures search demand using the **mean of the top 3 phrases** per question across Google Keyword Planner volumes (`0.85` weight) and Google India autocomplete (`0.15` weight), automatically down-weighting missing data.
3. **Adaptive Feature Propensity:** Multiplies search signal by an AI propensity score built from question features (`base + advice + personal + comparison + constraint`) to reflect how likely a query is to be asked to conversational AI rather than traditional web search.
4. **Uncertainty Simulation:** Perturbs rubric and signal weights by `±50%` and adds coverage-dependent lognormal noise (`σ = 0.2` High confidence, `σ = 0.6` Low confidence) across 1,000 runs to report **Demand index** (top = 100), **Low–High (P10–P90)** range, **Ranks first (%)**, and **Confidence**.

---

## Calibrated India Assumptions

| Parameter | Value | Basis |
| :--- | :---: | :--- |
| `base` | `0.04` | SparkToro/Datos (2025–26): commercial share in GenAI prompts (~7%) vs Google Search (~14–15%) on ~15–20% overall prompt-to-search volume. |
| `advice` | `+0.06` | BCG–CII India GenAI study: 43% of Indian shoppers trust AI for recommendations; 71% discover unconsidered brands via AI advice. |
| `personal` | `+0.12` | BCG & Bain (*How India Shops Online*): 32–33% of urban Indian online shoppers (1.7× global avg) use AI for personal/health fit (e.g., back pain). |
| `comparison` | `+0.09` | Bain (2025–26): head-to-head brand pros/cons synthesis (*Wakefit vs Sleepwell*) is a core zero-click LLM use case. |
| `constraint` | `+0.08` | Price-capped multi-criteria prompts (*under ₹20,000*) favor conversational shortlisting, balanced against marketplace price filters. |
| Signal weights | `0.85 / 0.15` | Keyword volume (`0.85`) vs Autocomplete (`0.15`), preventing autocomplete saturation (`1.0` across 700–27,000/mo terms) from compressing rank gaps. |
| Platform split | `58 / 30 / 12%` | **ChatGPT `0.58`**, **Gemini `0.30`**, **Perplexity `0.12`** — Similarweb direct GenAI traffic adjusted for India Android/Jio Gemini distribution and Airtel–Perplexity Pro adoption. |

---

## Sample Results (Wakefit India Questions)

| Rank | Question | Demand index | Low–High (P10–P90) | Ranks first (%) | Search signal | AI propensity | Confidence | AI prompts/mo | ChatGPT | Gemini | Perplexity |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | Which mattress is good for back pain? | **100.0** | 91.8 – 100.0 | **82.8%** | 0.77 | 0.220 | High | 6,767 | 3,925 | 2,030 | 812 |
| **2** | Which mattress should I buy under ₹20,000? | **73.6** | 50.3 – 100.0 | **13.5%** | 0.42 | 0.300 | High | 4,266 | 2,474 | 1,280 | 512 |
| **3** | Which is the best mattress in India? | **58.8** | 36.0 – 86.0 | **3.7%** | 1.00 | 0.100 | High | 4,151 | 2,408 | 1,245 | 498 |
| **4** | Is Wakefit better than Sleepwell? | **17.3** | 9.7 – 28.3 | **0.0%** | 0.23 | 0.130 | High | 723 | 419 | 217 | 87 |

*Monthly prompt counts are order-of-magnitude estimates (`~0.5× to 1.5×`) and measure prompts, not unique users.*

---

## Limitations (What's Left Out)

- **Template & Hinglish limits:** Generated phrases come from rule templates and should be reviewed for new categories. Numeric Hinglish budget queries score near zero on Google Search even though Indian users ask Hinglish voice/chat prompts natively in ChatGPT and Gemini.
- **No Google Trends seasonality:** Static monthly keyword volumes do not capture festive sales (Diwali, Amazon/Flipkart events), wedding seasons, or short-term brand spikes.
- **No primary survey calibration:** Propensity multipliers and platform shares are secondary-research priors rather than direct shopper-survey measurements, and estimates cover standalone AI platforms (excluding passive Google AI Overviews and marketplace shopping bots).
