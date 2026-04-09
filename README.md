# AI Travel Planner

An autonomous LLM-based travel planning agent built **from scratch** — no LangChain, no CrewAI, no agent frameworks. The LLM decides which tools to call and in what order based on the user's specific trip request, and produces a fully linked, weather-aware day-by-day itinerary.

Course assignment for Duke MIDS *Intelligent Agents* (Spring 2026).

## Highlights

- **Custom ReAct-style agent loop** in ~120 lines of plain Python (`agent.py`) around the OpenAI SDK pointed at OpenRouter. No frameworks.
- **4 tools**, the LLM decides which to call and in what order:
  - `search_places` — Google Places API (New) for hotels, restaurants, attractions, hikes, car rental, etc.
  - `get_weather` — Open-Meteo with **3-state provenance** (live forecast / seasonal proxy from last year / fallback after API outage). Retries 3× with exponential backoff and gracefully degrades when Open-Meteo's forecast endpoint is down.
  - `search_flights` — pure Python Google Flights URL generator + price-range estimates by route classification.
  - `find_vacation_rentals` — pure Python vacation-rental search-link generator that routes through Google search (because Airbnb / Booking / Vrbo all gate direct deep-links with anti-bot pages).
- **Polished Streamlit UI**: hero photo from Wikipedia, live granular agent step list, weather-source banner, city disambiguation picker, Markdown/HTML export, dollar-sign escaping for budget tables, link rewriter for referer-sensitive domains.
- **Budget feasibility check**: the agent detects unrealistic budgets up front (e.g. $100 for 5 people × 5 days = $4/person/day) and returns a clear "Budget Reality Check" with the math and concrete suggestions, instead of grinding through 15 iterations.
- **Diagnostic max-iterations fallback**: if the agent ever does hit its iteration limit, it makes one extra LLM call with `tool_choice="none"` to produce a real explanation of *why* it gave up, instead of generic boilerplate.
- **8-case evaluation harness** with task completion, tool selection accuracy, forbidden-tool detection, budget adherence, and **LLM-as-judge scoring with a stronger judge model** (`openai/gpt-5.4`) than the agent (`openai/gpt-4.1-mini`) to reduce self-bias.
- **Verified results**: 100 % completion, 97 % expected-tool coverage, 0 forbidden-tool violations, 100 % budget adherence, judge avg 3.72 / 5 (under the harsher gpt-5.4 judge).

## Architecture

```
User (Streamlit form)
        │
        ▼
Destination resolution (Google Places → optional disambiguation picker)
        │
        ▼
┌──────────────────────────────────┐
│  Agent Loop (agent.py)           │
│                                  │
│  while iterations < 15:          │
│    LLM call (GPT-4.1 Mini)       │
│    if message.tool_calls:        │
│       for each call:             │
│         status_callback(...)     │  ← granular UI update per call
│         result = TOOL_MAP[name]  │
│         append to history        │
│    elif finish_reason == stop:   │
│         return final answer      │
│  if hit max iterations:          │
│    one extra "explain why you    │  ← real diagnostic instead of
│    gave up" call (no tools)      │    generic failure message
└──────────────────────────────────┘
        │
        ▼
Render: hero card · weather banner · markdown itinerary · export buttons
```

The system prompt (`prompts.py`) gives the LLM tool descriptions, planning heuristics, output format, and strict rules — most importantly that **every named place in the itinerary must have a Google Maps link from `search_places`** (no fabricated places, even when the user pastes their own list of recommendations) and that **unrealistic budgets must trigger a Budget Reality Check instead of a normal itinerary**.

## Project Structure

```
travel-agent-planner/
├── main.py                    # Streamlit entry point — session-state flow
├── agent.py                   # ReAct loop (OpenAI SDK → OpenRouter) + diagnostic fallback
├── prompts.py                 # System prompt with output format + budget feasibility rules
├── config.py                  # Env vars + agent model + judge model
├── ui.py                      # All UI components, CSS, exports, image fetcher, $ escape
├── tools/
│   ├── __init__.py            # TOOL_MAP + TOOL_DEFINITIONS (OpenAI format)
│   ├── places.py              # search_places + resolve_location (city disambiguation)
│   ├── weather.py             # get_weather with 3-state data_source + retries
│   ├── flights.py             # search_flights → Google Flights URL + estimates
│   └── vacation_rentals.py    # find_vacation_rentals → Google search URL + Airbnb fallback
├── eval/
│   ├── test_cases.json        # 8 diverse trip scenarios
│   ├── evaluate.py            # Runs cases, computes metrics, LLM judge (gpt-5.4)
│   └── results.json           # Latest eval output
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup

### 1. Clone and create the environment

```bash
git clone <this-repo>
cd travel-agent-planner

# Conda
conda create -n travel python=3.11 -y
conda activate travel
pip install -r requirements.txt

# OR plain venv
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Get API keys (only TWO needed)

| Service | Where | Cost |
|---|---|---|
| **OpenRouter** (LLM gateway) | https://openrouter.ai/settings/keys | ~$5 in credits is plenty for development + eval |
| **Google Places (New)** | https://console.cloud.google.com → enable "Places API (New)" → create API key | $300 free trial; set a $5 budget alert in Billing → Budgets to be safe |

Open-Meteo (weather) and the flight / vacation-rental tools need **no key** — they're either free public APIs or pure Python URL generators. Wikipedia (cover image) also needs no key.

### 3. Create `.env`

```bash
cp .env.example .env
# edit .env and paste your two keys
```

### 4. Run

```bash
streamlit run main.py
```

Opens at `http://localhost:8501`. Fill in the form (destination, dates, group, budget, etc.) and click **Start Planning**.

## Using the App

1. **Enter destination** — include state/country to skip disambiguation (e.g. `Durham, NC, USA` not just `Durham`). If the destination is ambiguous, you'll get a candidate picker.
2. **Watch the agent work** — a live step list shows every tool call as it happens (e.g. *"Searching places: 'romantic restaurants' in Paris [restaurant]"*).
3. **Read the itinerary** — hero photo, weather-source banner, then a structured plan with Trip Overview / Weather / Transportation / Accommodation (hotels + vacation rentals) / Day-by-day / Budget table. Or, if your budget is unrealistic, a **Budget Reality Check** with the math and concrete fixes.
4. **Export** — download as Markdown (`.md`) or styled HTML (`.html`). All hyperlinks are preserved.

## Running the Evaluation

```bash
python eval/evaluate.py
```

This runs all 8 cases sequentially (~5–7 minutes), computes metrics, prints a per-case table + aggregate summary, and saves full results to `eval/results.json`.

### Eval methodology

- **Agent model**: `openai/gpt-4.1-mini` via OpenRouter (set in `config.py` as `MODEL_NAME`)
- **Judge model**: `openai/gpt-5.4` via OpenRouter (set in `config.py` as `JUDGE_MODEL_NAME`) — intentionally **stronger than the agent model** to reduce self-bias in the LLM-as-judge scoring. This is a standard methodology trick from MT-Bench-style evaluations.
- **Objective metrics** (computed from tool-call logs and budget regex, judge-independent):
  - Task completion rate
  - Expected tool coverage
  - Forbidden tool violations
  - Budget adherence
- **Subjective metrics** (LLM judge, scored 1–5):
  - Relevance
  - Completeness
  - Personalization
  - Practicality

### Latest results (gpt-5.4 judge)

| Metric | Value |
|---|---|
| Task completion rate | **100 %** (8/8) |
| Avg iterations / task | 3.12 |
| Avg tool calls / task | 6.38 |
| Avg expected-tool coverage | **94 %** |
| Forbidden-tool violations | **0** (correctly skipped `search_flights` for the LA→Vegas road trip) |
| Budget adherence | **100 %** of budgeted trips came in under |
| Judge — relevance | 4.12 / 5 |
| Judge — completeness | 4.00 / 5 |
| Judge — personalization | 4.00 / 5 |
| Judge — practicality | 2.75 / 5 |
| **Judge — overall avg** | **3.72 / 5** |

The earlier eval run with `gpt-4.1-mini` as both agent and judge scored 4.94/5 — the gap (4.94 → 3.72) is precisely the **self-bias** the stronger judge corrects for. The biggest drop is in *practicality*, which gpt-5.4 dings for missing concrete prices on individual restaurants/activities (a real, fixable limitation of the current itinerary format).

### Test cases covered

1. Couple romantic trip Paris (flight, $3000)
2. Friends road trip LA → Vegas (driving, no budget)
3. Solo budget backpacker Tokyo (flight, $1000)
4. Family with kids Orlando (flight, $5000)
5. Luxury honeymoon Bali (flight, no limit)
6. Weekend city break NYC (flight, $800)
7. Adventure trip Costa Rica (flight, $2000)
8. Business + leisure London (flight, $4000)

## Key Implementation Notes

- **No agent framework.** The loop in `agent.py` is plain Python around `client.chat.completions.create(..., tools=TOOL_DEFINITIONS, tool_choice="auto")`. Tool definitions use OpenAI function-calling format (`{"type": "function", "function": {..., "parameters": {...}}}`), **not** Anthropic's `input_schema` format.
- **The LLM decides everything**: the order of tool calls, how many `search_places` queries to fan out, whether to skip flights for a road trip, how to allocate budget. The developer never hardcodes a pipeline.
- **Weather provenance is first-class.** `get_weather` returns one of three `data_source` values (`live_forecast`, `historical_proxy_last_year`, `historical_fallback_after_forecast_error`), each rendered with a distinct UI banner so the user always knows where the numbers came from. Forecast calls have 3 retries with exponential backoff and gracefully fall back to the historical archive when Open-Meteo's forecast endpoint is down.
- **Vacation rentals go through Google.** Airbnb / Booking / Vrbo all gate direct deep-links from external sites with client-side anti-bot pages — verified by curl. The reliable fix is to route the user to a Google search URL with the dates and guests pre-filled; Google never gates external clicks. The Airbnb deep link is still returned as a fallback.
- **Every place must be tool-verified.** The system prompt explicitly forbids the agent from copying user-pasted place names into the itinerary without first calling `search_places` on each one to get a real Google Maps URL and rating.
- **Budget feasibility check up front.** Before doing extensive planning, the agent divides the total budget by `(travelers × days)` and bails fast with a Budget Reality Check if the per-person-per-day figure is below ~$30. No more 15-iteration grinds on impossible budgets.
- **Diagnostic max-iterations fallback.** If the agent does hit its iteration limit, it makes one extra LLM call with `tool_choice="none"` to produce a real explanation of *why* it gave up — never generic boilerplate.
- **Cover photos via Wikipedia REST API.** Free, no API key, just needs a `User-Agent` header. The previous Unsplash Source service was deprecated mid-2024.
- **Dollar signs are escaped before rendering.** Streamlit's KaTeX engine treats paired `$...$` as math delimiters and renders prices like *"$10 total ÷ 5 days = $2"* as garbled italic LaTeX. We escape `$` → `\$` in the response preprocessor before passing to `st.markdown`.

## Tech Stack

- Python 3.11+
- Streamlit (UI)
- OpenAI Python SDK pointed at OpenRouter (`base_url="https://openrouter.ai/api/v1"`)
- Agent model: `openai/gpt-4.1-mini`
- Judge model: `openai/gpt-5.4`
- Google Places API (New)
- Open-Meteo (forecast + historical archive)
- Wikipedia REST API (lead-image fetch)

## License

MIT — see `LICENSE`.
