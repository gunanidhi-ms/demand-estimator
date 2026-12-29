# AI Question Demand Estimator (India)

Estimates the relative monthly demand—and order-of-magnitude prompt split across **ChatGPT**, **Gemini**, and **Perplexity**—for any set of questions in India using public search signals, stated assumptions, and Monte Carlo simulation.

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
3. **Adaptive Feature Propensity:** Multiplies search signal by an assumed AI propensity score built from question features (`base + advice + personal + comparison + constraint`) to reflect how likely a query is to be asked to conversational AI rather than traditional web search.
4. **Uncertainty Simulation:** Perturbs rubric and signal weights by `±50%` and adds coverage-dependent lognormal noise (`σ = 0.2` High confidence, `σ = 0.6` Low confidence) across 1,000 runs to report **Demand index** (top = 100), **Low–High (P10–P90)** range, **Ranks first (%)**, and **Confidence**.

---

## Assumptions & Judgement

Rubric values, signal weights, and platform shares are **judgement-based assumptions, not measured data**. No public source reports prompt-to-search ratios by question type or exact India prompt shares across chatbots, which is why the model varies every rubric and signal weight by `±50%` across 1,000 runs.

*(Directional context: CII–BCG reports that 32% of urban online Indian shoppers use AI for at least half their purchases and 43% trust AI tools generally as an objective source of information, indicating meaningful Indian consumer adoption—but those figures do not measure category-specific propensity or produce the numbers below.)*

| Parameter | Assumed Value | Judgement Rationale |
| :--- | :---: | :--- |
| `base` | `0.04` | Assumed baseline (4 AI prompts per 100 Google searches) for an unmodified query, reflecting that generic head terms remain mostly navigational or transactional on traditional search and marketplaces. |
| `advice` | `+0.06` | Open-ended recommendation phrasing (*which / should / best*) invites a synthesized shortlist rather than scanning multiple web links. |
| `personal` | `+0.12` | Largest assumed uplift: personal needs or symptoms (e.g., *back pain*, first-person context) are poorly served by generic product listings and fit conversational Q&A better than standard search. |
| `comparison` | `+0.09` | Head-to-head brand questions (*Wakefit vs Sleepwell*) ask for a single pros-and-cons synthesis rather than visiting competing brand sites; set above `+0.05` because *"Is A better than B?"* does not trigger `advice`. |
| `constraint` | `+0.08` | Budget/price caps (*under ₹20,000*) add multi-criteria filtering suited to chat prompts, moderated slightly because e-commerce price sliders still handle simple budget filtering. |
| Signal weights | `0.85 / 0.15` | Higher trust in Keyword Planner volume (`0.85`) than Autocomplete (`0.15`), since live India autocomplete saturates at `1.0` across terms spanning `720` to `27,100` monthly searches. |
| Platform split | `58 / 30 / 12%` | Assumed India prompt split (**ChatGPT `0.58`**, **Gemini `0.30`**, **Perplexity `0.12`**): assumes ChatGPT holds a reduced majority of direct chatbot prompts, Gemini captures roughly a third via Android/Google reach, and Perplexity holds a smaller share aided in India by telecom bundling. Public referral trackers (e.g., StatCounter) only count outbound link clicks, not prompts. |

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

- **Template & Hinglish limits:** Generated phrases come from simple templates and should be reviewed and edited for new topics. Numeric Hinglish budget queries score near zero on Google Search even though Indian users may ask Hinglish voice/chat prompts directly inside ChatGPT and Gemini.
- **No Google Trends seasonality:** Static monthly keyword volumes do not capture festive sales (Diwali, Amazon/Flipkart events), wedding seasons, or short-term brand spikes.
- **No survey calibration:** Rubric values, signal weights, and platform shares are assumptions based on judgement rather than primary shopper-survey data, and estimates cover standalone AI platforms (excluding passive Google AI Overviews and marketplace shopping bots).
