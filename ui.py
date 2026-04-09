import re
from urllib.parse import quote
import requests
import streamlit as st
from datetime import date, datetime, timedelta


@st.cache_data(show_spinner=False, ttl=86400)
def get_destination_image_url(query: str) -> str | None:
    """Fetch a real photo of a destination using Wikipedia's REST API.

    Wikipedia's `/page/summary` endpoint returns the lead image of an article,
    which is usually a high-quality photo of the city/landmark. Free, no API
    key required, just needs a User-Agent header.

    Falls back to LoremFlickr if Wikipedia has no image. Returns None if
    everything fails.
    """
    headers = {"User-Agent": "AI-Travel-Planner/1.0 (educational project)"}

    # Try a few title variations: full name, city only, city + first qualifier
    parts = [p.strip() for p in query.split(",") if p.strip()]
    candidates = []
    if parts:
        if len(parts) >= 2:
            candidates.append(f"{parts[0]}, {parts[1]}")  # "Asheville, North Carolina"
        candidates.append(parts[0])                         # "Asheville"
    candidates.append(query.replace(",", "").strip())       # "Asheville NC USA"

    for title in candidates:
        try:
            url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title)}"
            r = requests.get(url, headers=headers, timeout=5)
            if r.status_code != 200:
                continue
            data = r.json()
            if data.get("type") == "disambiguation":
                continue
            # Prefer the original (full-size) image
            if "originalimage" in data:
                return data["originalimage"]["source"]
            if "thumbnail" in data:
                src = data["thumbnail"]["source"]
                # Upgrade thumbnail size: /240px-Foo.jpg → /1200px-Foo.jpg
                return re.sub(r"/\d+px-", "/1200px-", src)
        except Exception:
            continue

    # Fallback: LoremFlickr (returns Flickr photos by tag)
    slug = quote(query.replace(",", "").strip())
    return f"https://loremflickr.com/1200/500/{slug}"


# ---------------- Custom CSS ----------------

def inject_custom_css():
    """Inject custom CSS for a polished look."""
    st.markdown(
        """
        <style>
        .main-title {
            font-size: 2.5rem;
            font-weight: 700;
            color: #1a1a2e;
            margin-bottom: 0;
        }
        .subtitle {
            font-size: 1.05rem;
            color: #6c757d;
            margin-bottom: 1.5rem;
        }
        div[data-testid="stForm"] {
            background: #f8f9fa;
            padding: 1.5rem;
            border-radius: 12px;
            border: 1px solid #e9ecef;
        }

        /* Cover hero card */
        .destination-card {
            position: relative;
            border-radius: 16px;
            overflow: hidden;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 24px rgba(0,0,0,0.18);
        }
        .destination-card img {
            width: 100%;
            height: 280px;
            object-fit: cover;
            display: block;
        }
        .destination-overlay {
            position: absolute;
            bottom: 0; left: 0; right: 0;
            padding: 1.5rem 2rem;
            background: linear-gradient(transparent, rgba(0,0,0,0.78));
            color: white;
        }
        .destination-overlay h2 {
            margin: 0; color: white;
            font-size: 1.9rem; font-weight: 700;
        }
        .destination-overlay p {
            margin: 0.25rem 0 0 0; color: #f0f0f0;
            font-size: 1rem; opacity: 0.95;
        }

        /* Granular agent step list */
        .steps-card {
            background: #f0f4ff;
            border-left: 4px solid #4361ee;
            border-radius: 0 10px 10px 0;
            padding: 1rem 1.25rem;
            margin: 1rem 0;
        }
        .steps-card .steps-title {
            font-weight: 600;
            color: #1a1a2e;
            margin-bottom: 0.5rem;
            font-size: 0.95rem;
        }
        .steps-card ul {
            list-style: none;
            padding: 0; margin: 0;
        }
        .steps-card li {
            padding: 0.25rem 0;
            font-size: 0.92rem;
            color: #1a1a2e;
        }
        .step-done { color: #2d6a4f; }
        .step-current { color: #1a1a2e; font-weight: 600; }
        .step-error { color: #d00000; }

        /* Weather provenance callout */
        .weather-banner {
            background: #fff8e1;
            border-left: 4px solid #f59f00;
            border-radius: 0 10px 10px 0;
            padding: 0.9rem 1.2rem;
            margin: 1rem 0;
            font-size: 0.92rem;
            color: #5d4500;
        }
        .weather-banner.live {
            background: #e8f5e9;
            border-left-color: #2d6a4f;
            color: #1b3a2a;
        }
        .weather-banner b { color: inherit; }

        .tool-log-success { color: #2d6a4f; font-family: ui-monospace, monospace; }
        .tool-log-error { color: #d00000; font-family: ui-monospace, monospace; }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------- Input form ----------------

def render_input_form() -> dict | None:
    """Render the trip input form. Returns trip details dict when submitted."""
    with st.form("trip_form"):
        col1, col2 = st.columns(2)

        with col1:
            destination = st.text_input(
                "Destination",
                placeholder="e.g., Paris, France or Durham, NC, USA",
                help="Include the country (and state for US cities) to avoid ambiguity. Many city names exist in multiple countries (e.g., Durham NC vs Durham UK).",
            )
            start_date = st.date_input("Start Date", value=date.today() + timedelta(days=14))
            num_people = st.number_input("Number of Travelers", min_value=1, max_value=20, value=2)
            group_type = st.selectbox("Group Type", ["couple", "friends", "family", "solo"])

        with col2:
            origin = st.text_input("Departing From", placeholder="e.g., New York, Los Angeles")
            end_date = st.date_input("End Date", value=date.today() + timedelta(days=18))
            transport = st.selectbox("Transportation", ["flight", "road trip / driving"])
            budget = st.text_input("Total Budget (USD, optional)", placeholder="e.g., 3000 or leave empty")

        travel_style = st.multiselect(
            "Travel Style",
            ["foodie", "adventure", "culture", "relaxation", "nightlife", "shopping", "nature"],
            default=["culture", "foodie"],
        )

        notes = st.text_area(
            "Anything else?",
            placeholder="e.g., We love sushi, one of us is vegetarian, prefer boutique hotels...",
        )

        submitted = st.form_submit_button("Start Planning!", use_container_width=True)

    if submitted and destination:
        return {
            "destination": destination,
            "origin": origin,
            "start_date": str(start_date),
            "end_date": str(end_date),
            "num_people": num_people,
            "group_type": group_type,
            "transport": transport,
            "budget": budget if budget else None,
            "travel_style": travel_style,
            "notes": notes,
        }
    return None


# ---------------- Disambiguation ----------------

def render_disambiguation(query: str, candidates: list) -> str | None:
    """Show disambiguation UI when multiple cities match."""
    st.warning(
        f"**'{query}'** matches multiple places. Please pick the one you mean — "
        "tip: include state/country in the form to skip this step next time."
    )
    options = [c["formatted_address"] for c in candidates]
    choice = st.radio("Did you mean:", options, key=f"disambig_{query}")
    if st.button("Confirm and start planning", type="primary"):
        return choice
    return None


# ---------------- Granular agent status ----------------

def _describe_tool_call(tool: str, inp: dict) -> str:
    """Convert a (tool_name, input) pair into a human-readable description."""
    try:
        if tool == "get_weather":
            return f"Checking weather forecast for {inp.get('start_date')} → {inp.get('end_date')} at ({inp.get('latitude'):.2f}, {inp.get('longitude'):.2f})"
        if tool == "search_flights":
            r = f" → {inp.get('return_date')}" if inp.get("return_date") else ""
            return f"Searching flights {inp.get('origin')} → {inp.get('destination')} on {inp.get('departure_date')}{r} for {inp.get('num_passengers')} pax"
        if tool == "search_places":
            t = f" [{inp.get('type')}]" if inp.get("type") else ""
            return f"Searching places: \"{inp.get('query')}\" in {inp.get('location')}{t}"
        if tool == "find_vacation_rentals":
            filters = []
            if inp.get("max_price"):
                filters.append(f"≤${inp['max_price']}/night")
            if inp.get("property_type"):
                filters.append(inp["property_type"].replace("_", " "))
            f_str = f" ({', '.join(filters)})" if filters else ""
            return f"Building vacation-rental search for {inp.get('location')} · {inp.get('checkin')} → {inp.get('checkout')} · {inp.get('adults')} adult(s){f_str}"
    except Exception:
        pass
    return f"Calling {tool}"


def render_agent_steps(steps: list):
    """Render an accumulating list of agent steps. `steps` is a list of dicts:
    {tool, input, status: 'running' | 'done' | 'error'}.
    """
    if not steps:
        return
    html = ['<div class="steps-card"><div class="steps-title">Agent Progress</div><ul>']
    for s in steps:
        desc = _describe_tool_call(s["tool"], s["input"])
        if s.get("status") == "done":
            html.append(f'<li class="step-done">✓ {desc}</li>')
        elif s.get("status") == "error":
            html.append(f'<li class="step-error">✗ {desc}</li>')
        else:
            html.append(f'<li class="step-current">▸ {desc}…</li>')
    html.append("</ul></div>")
    st.markdown("".join(html), unsafe_allow_html=True)


# ---------------- Weather provenance banner ----------------

def render_weather_provenance(tool_calls: list):
    """Scan tool_calls for get_weather invocations and display where the
    weather data came from (live forecast vs. historical proxy)."""
    weather_calls = [c for c in tool_calls if c.get("tool") == "get_weather" and c.get("success")]
    if not weather_calls:
        return

    for call in weather_calls:
        result = call.get("result", {}) or {}
        source = result.get("data_source")
        if source == "live_forecast":
            st.markdown(
                '<div class="weather-banner live">'
                '<b>🌤 Weather data:</b> Live forecast from <a href="https://open-meteo.com/" target="_blank">Open-Meteo</a> '
                '(your trip is within the 16-day forecast horizon).'
                "</div>",
                unsafe_allow_html=True,
            )
        elif source == "historical_proxy_last_year":
            note = result.get("note", "")
            st.markdown(
                f'<div class="weather-banner">'
                f'<b>🕰 Weather data (seasonal estimate):</b> Your trip is more than 16 days away, '
                f'so live forecasts are not yet available. The figures below are the actual weather '
                f'recorded by <a href="https://open-meteo.com/" target="_blank">Open-Meteo\'s historical archive</a> '
                f'on the <em>same calendar dates one year ago</em> — use them as a seasonal proxy and '
                f'recheck closer to your departure date.'
                f'<br><br><span style="font-size: 0.85rem; opacity: 0.85;">{note}</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
        elif source == "historical_fallback_after_forecast_error":
            note = result.get("note", "")
            st.markdown(
                f'<div class="weather-banner">'
                f'<b>⚠️ Weather data (forecast service unavailable):</b> Open-Meteo\'s live '
                f'forecast endpoint was temporarily down when we ran this plan, so we '
                f'fell back to the actual weather recorded on the <em>same calendar dates '
                f'one year ago</em> as a stand-in. Re-run the planner in a few minutes '
                f'to get the real live forecast.'
                f'<br><br><span style="font-size: 0.85rem; opacity: 0.85;">{note}</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="weather-banner">'
                '<b>Weather data source:</b> Open-Meteo (source unspecified).'
                "</div>",
                unsafe_allow_html=True,
            )


# ---------------- Results renderer ----------------

def render_results(result: dict, destination: str = "trip"):
    """Render the final travel plan with cover image, weather provenance,
    formatted content, and export buttons."""
    st.markdown("---")

    # Cover hero card with a real photo from Wikipedia (cached)
    if destination and destination != "trip":
        img_url = get_destination_image_url(destination)
        if img_url:
            slug = quote(destination.replace(",", "").strip())
            fallback = f"https://loremflickr.com/1200/500/{slug}"
            st.markdown(
                f"""
                <div class="destination-card">
                    <img src="{img_url}" alt="{_escape_html(destination)}"
                         onerror="this.onerror=null; this.src='{fallback}';">
                    <div class="destination-overlay">
                        <h2>{_escape_html(destination)}</h2>
                        <p>Your personalized travel plan</p>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Weather provenance banner BEFORE the itinerary
    render_weather_provenance(result.get("tool_calls", []))

    # Main itinerary - markdown with clickable links. Preprocess to (1) escape
    # `$` so Streamlit's KaTeX engine does not turn paired dollar signs into
    # garbled LaTeX math, and (2) rewrite any stray airbnb.com / booking.com /
    # vrbo.com links to raw HTML with `rel="noreferrer noopener"` (defensive
    # net — vacation-rental links go through Google now).
    rendered = _preprocess_response(result["response"])
    st.markdown(rendered, unsafe_allow_html=True)

    # Export buttons
    md_bytes = _build_markdown_export(result, destination).encode("utf-8")
    html_bytes = _build_html_export(result, destination).encode("utf-8")
    safe_name = "".join(c if c.isalnum() else "_" for c in destination)[:40] or "trip"

    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "Download as Markdown (.md)",
            data=md_bytes,
            file_name=f"itinerary_{safe_name}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with col2:
        st.download_button(
            "Download as HTML (.html)",
            data=html_bytes,
            file_name=f"itinerary_{safe_name}.html",
            mime="text/html",
            use_container_width=True,
        )

    # Agent details expander
    with st.expander("Agent Details"):
        st.write(f"**Iterations:** {result['iterations']}")
        st.write(f"**Tool calls:** {len(result['tool_calls'])}")
        for call in result["tool_calls"]:
            desc = _describe_tool_call(call["tool"], call["input"])
            cls = "tool-log-success" if call["success"] else "tool-log-error"
            mark = "✓" if call["success"] else "✗"
            st.markdown(
                f'<div class="{cls}">{mark} {desc}</div>',
                unsafe_allow_html=True,
            )


# ---------------- Export helpers ----------------

def _build_markdown_export(result: dict, destination: str) -> str:
    header = f"# Travel Itinerary — {destination}\n\n"
    header += f"_Generated by AI Travel Planner on {datetime.now().strftime('%Y-%m-%d %H:%M')}_\n\n"

    # Include weather provenance in the export too
    for call in result.get("tool_calls", []):
        if call.get("tool") == "get_weather" and call.get("success"):
            r = call.get("result", {}) or {}
            if r.get("data_source") == "historical_proxy_last_year":
                header += (
                    "> ⚠️ **Weather note:** Trip is beyond Open-Meteo's 16-day live forecast horizon. "
                    "Weather figures below are a seasonal proxy from the same calendar dates one year ago.\n\n"
                )
                break

    header += "---\n\n"
    return header + (result.get("response") or "")


def _build_html_export(result: dict, destination: str) -> str:
    body_md = result.get("response") or ""
    body_html = _markdown_to_html(body_md)

    weather_banner = ""
    for call in result.get("tool_calls", []):
        if call.get("tool") == "get_weather" and call.get("success"):
            r = call.get("result", {}) or {}
            if r.get("data_source") == "historical_proxy_last_year":
                weather_banner = (
                    '<div class="banner">⚠️ <b>Weather note:</b> Trip is beyond Open-Meteo\'s '
                    '16-day live forecast horizon. Weather figures below are a seasonal proxy '
                    'from the same calendar dates one year ago.</div>'
                )
                break
            elif r.get("data_source") == "live_forecast":
                weather_banner = (
                    '<div class="banner live">🌤 <b>Weather data:</b> Live forecast from Open-Meteo.</div>'
                )
                break

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Travel Itinerary — {_escape_html(destination)}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         max-width: 820px; margin: 2rem auto; padding: 0 1rem; line-height: 1.6; color: #222; }}
  h1, h2, h3 {{ color: #2c3e50; }}
  h1 {{ border-bottom: 2px solid #667eea; padding-bottom: 0.3rem; }}
  a {{ color: #667eea; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .meta {{ color: #888; font-size: 0.9rem; margin-bottom: 1.5rem; }}
  .banner {{ background: #fff8e1; border-left: 4px solid #f59f00;
            padding: 0.8rem 1rem; border-radius: 0 8px 8px 0; margin: 1rem 0; }}
  .banner.live {{ background: #e8f5e9; border-left-color: #2d6a4f; }}
  hr {{ border: none; border-top: 1px solid #eee; margin: 1.5rem 0; }}
  table {{ border-collapse: collapse; margin: 1rem 0; }}
  th, td {{ border: 1px solid #ddd; padding: 0.4rem 0.8rem; }}
  th {{ background: #f5f5f5; }}
</style>
</head>
<body>
<h1>Travel Itinerary — {_escape_html(destination)}</h1>
<div class="meta">Generated by AI Travel Planner on {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
{weather_banner}
<hr>
{body_html}
</body>
</html>"""


def _escape_html(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


# Domains where we need to strip the Referer header (anti-bot gating).
_REFERER_SENSITIVE = re.compile(
    r"\[([^\]]+)\]\((https?://[^)]*?(?:airbnb\.com|booking\.com|vrbo\.com)[^)]*)\)",
    re.IGNORECASE,
)


def _escape_dollar_signs(md: str) -> str:
    """Escape `$` so Streamlit's KaTeX renderer does not interpret paired
    dollar signs as math delimiters. The agent writes lots of prices like
    `$100`, `$8-12`, `$50/night` which Streamlit otherwise turns into garbled
    italic LaTeX. We replace `$` with `\\$` everywhere except inside URLs
    (which never contain raw dollar signs anyway — URL-encoded as `%24`)."""
    if not md or "$" not in md:
        return md
    return md.replace("$", r"\$")


def _rewrite_external_links(md: str) -> str:
    """Rewrite markdown links to referer-sensitive domains as raw HTML <a> tags
    with `rel="noreferrer noopener"` so the browser does not send the localhost
    Referer that triggers their anti-bot pages."""
    if not md:
        return md
    return _REFERER_SENSITIVE.sub(
        lambda m: f'<a href="{m.group(2)}" target="_blank" rel="noreferrer noopener">{m.group(1)}</a>',
        md,
    )


def _preprocess_response(md: str) -> str:
    """Apply all response preprocessing before rendering: escape dollar signs
    so KaTeX doesn't eat them, then rewrite referer-sensitive links."""
    return _rewrite_external_links(_escape_dollar_signs(md))


def _markdown_to_html(md: str) -> str:
    """Lightweight Markdown → HTML converter (headings, bold, italics, links,
    lists, simple tables, paragraphs). Avoids adding `markdown` as a dependency.
    """
    lines = md.split("\n")
    out = []
    in_ul = False
    in_table = False
    table_rows = []

    def close_ul():
        nonlocal in_ul
        if in_ul:
            out.append("</ul>")
            in_ul = False

    def flush_table():
        nonlocal in_table, table_rows
        if not in_table:
            return
        if len(table_rows) >= 2:
            header = table_rows[0]
            body = table_rows[2:] if len(table_rows) > 2 else []
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in header) + "</tr></thead><tbody>")
            for row in body:
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>")
            out.append("</tbody></table>")
        in_table = False
        table_rows = []

    def inline(text: str) -> str:
        text = _escape_html(text)
        text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)",
                      r'<a href="\2" target="_blank" rel="noopener">\1</a>', text)
        text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)
        return text

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            close_ul()
            flush_table()
            continue

        # Tables
        if line.lstrip().startswith("|") and line.rstrip().endswith("|"):
            close_ul()
            in_table = True
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            table_rows.append(cells)
            continue
        else:
            flush_table()

        # Headings
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            close_ul()
            level = len(m.group(1))
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            continue
        # List items
        m = re.match(r"^[\-\*]\s+(.*)$", line)
        if m:
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline(m.group(1))}</li>")
            continue
        # Horizontal rule
        if re.match(r"^-{3,}$", line):
            close_ul()
            out.append("<hr>")
            continue
        # Paragraph
        close_ul()
        out.append(f"<p>{inline(line)}</p>")

    close_ul()
    flush_table()
    return "\n".join(out)
