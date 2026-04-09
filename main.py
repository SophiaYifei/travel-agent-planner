import streamlit as st
from ui import (
    inject_custom_css,
    render_input_form,
    render_results,
    render_agent_steps,
    render_disambiguation,
)
from agent import run_agent
from prompts import SYSTEM_PROMPT
from tools.places import resolve_location

st.set_page_config(page_title="AI Travel Planner", page_icon="✈️", layout="wide")
inject_custom_css()

st.markdown('<h1 class="main-title">✈️ AI Travel Planner</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="subtitle">Your autonomous AI agent that plans the perfect trip</p>',
    unsafe_allow_html=True,
)

# Session state
for key, default in [
    ("pending_trip", None),
    ("candidates", []),
    ("confirmed_trip", None),
    ("result", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default


def _build_user_message(trip: dict) -> str:
    return f"""Plan a trip with the following details:
- Destination: {trip['destination']}
- Dates: {trip['start_date']} to {trip['end_date']}
- Number of travelers: {trip['num_people']}
- Group type: {trip['group_type']}
- Travel style: {', '.join(trip['travel_style'])}
- Transportation preference: {trip['transport']}
- Budget: {trip['budget'] if trip['budget'] else 'Flexible - suggest what it would cost'}
- Origin city (for flights): {trip.get('origin', 'N/A')}
- Additional requests: {trip.get('notes', 'None')}
"""


# Step 1: Form
trip_details = render_input_form()

if trip_details:
    st.session_state.pending_trip = None
    st.session_state.candidates = []
    st.session_state.confirmed_trip = None
    st.session_state.result = None

    with st.spinner(f"Looking up '{trip_details['destination']}'..."):
        try:
            resolved = resolve_location(trip_details["destination"])
            candidates = resolved.get("candidates", [])
        except Exception as e:
            st.error(f"Could not look up destination: {e}")
            candidates = []

    if not candidates:
        st.error(
            f"Couldn't find a place matching **'{trip_details['destination']}'**. "
            "Please double-check the spelling and include the country (and state for US cities), "
            "e.g., `Durham, NC, USA` or `Paris, France`."
        )
    elif len(candidates) == 1:
        trip_details["destination"] = candidates[0]["formatted_address"]
        st.session_state.confirmed_trip = trip_details
    else:
        st.session_state.pending_trip = trip_details
        st.session_state.candidates = candidates


# Step 2: Disambiguation 
if st.session_state.candidates and not st.session_state.confirmed_trip:
    chosen = render_disambiguation(
        st.session_state.pending_trip["destination"],
        st.session_state.candidates,
    )
    if chosen:
        trip = dict(st.session_state.pending_trip)
        trip["destination"] = chosen
        st.session_state.confirmed_trip = trip
        st.session_state.candidates = []
        st.session_state.pending_trip = None
        st.rerun()


#  Step 3: Run agent (with granular streaming status) 
if st.session_state.confirmed_trip and not st.session_state.result:
    trip = st.session_state.confirmed_trip
    st.success(f"Planning your trip to **{trip['destination']}**")

    user_message = _build_user_message(trip)
    status_container = st.empty()
    steps: list = []

    def status_callback(tool_name: str, tool_input: dict):
        # Mark any previously running step as done
        for s in steps:
            if s.get("status") == "running":
                s["status"] = "done"
        steps.append({"tool": tool_name, "input": tool_input, "status": "running"})
        with status_container.container():
            render_agent_steps(steps)

    with st.spinner("Thinking..."):
        st.session_state.result = run_agent(user_message, SYSTEM_PROMPT, status_callback)

    # Mark final running step as done; also reflect any errors from tool_calls log
    log = st.session_state.result.get("tool_calls", [])
    for i, s in enumerate(steps):
        if i < len(log):
            s["status"] = "done" if log[i].get("success") else "error"
        elif s.get("status") == "running":
            s["status"] = "done"

    with status_container.container():
        render_agent_steps(steps)


#  Step 4: Results 
if st.session_state.result:
    render_results(
        st.session_state.result,
        destination=st.session_state.confirmed_trip["destination"]
        if st.session_state.confirmed_trip
        else "trip",
    )
