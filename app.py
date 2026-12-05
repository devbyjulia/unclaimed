import streamlit as st

from loader import SCHOLARSHIPS_FILE, load_profiles, load_scholarships
from matching import find_matches
from filters import Filters, apply_filters
from models import LocationScope, Scholarship, Tag


def styled_container(scholarship_id):
    return st.container(border=True, key=f"card_{scholarship_id}")


# cache_resource, not cache_data: cache_data returns a copy on every rerun,
# which is slower than reloading the file. Nothing modifies this list.
@st.cache_resource(max_entries=1, show_spinner="Loading scholarships...")
def get_scholarships(file_version: int) -> list[Scholarship]:
    # file_version is only the cache key: a new value means the file changed.
    return load_scholarships()


st.markdown(
    '<link href="https://googleapis.com" rel="stylesheet">',
    unsafe_allow_html=True,
)


with open(".streamlit/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# ===== Sidebar =====
# Load profiles in the sidebar
sidebar_header = st.sidebar.header(":color[:material/person:]{foreground='#BB896D'} Demo Profiles")

profiles = load_profiles()
profile_names = [p.name for p in profiles]

current_name = st.sidebar.selectbox("Select Profile", profile_names)
current_profile = next((d for d in profiles if d.name == current_name), None)

with st.sidebar.container(border=True):
    education_level = st.text_input("Education Level", value=current_profile.education_level.value,
                                    help="high school, undergraduate, graduate")
    class_standing = st.text_input("Class Standing", value=(current_profile.class_standing.value) 
                                   if current_profile.class_standing is not None else "",
                                   help="freshman, sophomore, junior, senior")
    gpa = st.number_input("GPA", min_value=0.0, max_value=4.0, value=current_profile.gpa, help="0.0-4.0")
    institution = st.text_input("Institution", value=current_profile.institution)
    lives_in = st.text_input("Lives In", value=current_profile.lives_in.name
                             if current_profile.lives_in is not None else "",
                             help="City (or area within a city)")
    attends_school_in = st.text_input("Attends School In", value=current_profile.attends_school_in.name
                                      if current_profile.attends_school_in is not None else "",
                                      help="City (or area within a city) of current school")
    credits = st.text_input("Credits Per Term", value=current_profile.credits_per_term)
    fields_of_study = st.text_input("Fields of Study", value=", ".join(current_profile.fields_of_study),
                                    help="e.g., business, mechanical engineering")
    
    financial_need = st.checkbox("Has financial need?", current_profile.has_financial_need)
    fafsa = st.checkbox("Completed FAFSA?", current_profile.completed_fafsa)


# ===== Main Page =====
scholarships = get_scholarships(SCHOLARSHIPS_FILE.stat().st_mtime_ns)
matches = find_matches(current_profile, scholarships)

st.title(":color[:material/school:]{foreground='#D0BCA5'} Unclaimed")
st.caption("Find hidden scholarships for high school, undergraduate, and graduate students.  \n\
This demo includes configurable student profiles for testing.")

LOCALITY_OPTIONS = {
    "Anywhere": None,
    "My region": LocationScope.REGION,
    "My county": LocationScope.COUNTY,
    "My city": LocationScope.CITY,
}
DEADLINE_OPTIONS = {"Any time": None, "Next 30 days": 30, "Next 60 days": 60, "Next 90 days": 90}

# Filter widget keys and their default values. Defaults live in session
# state (not value=) so "Clear filters" can reset them.
FILTER_DEFAULTS = {
    "f_locality": "Anywhere", "f_search": "", "f_due": "Any time",
    "f_no_deadline": True, "f_min_amount": 0, "f_varies": True,
    "f_tags": [], "f_renewable": False,
}
for k, v in FILTER_DEFAULTS.items():
    st.session_state.setdefault(k, v)


def clear_filters():
    st.session_state.update(FILTER_DEFAULTS)


with st.expander(":material/filter_list: Filters"):
    loc_col, due_col, amt_col = st.columns(3)
    with loc_col:
        locality = st.selectbox("How local", list(LOCALITY_OPTIONS), key="f_locality")
        search = st.text_input("Search", placeholder="Name, provider, keyword", key="f_search")
    with due_col:
        due = st.selectbox("Deadline", list(DEADLINE_OPTIONS), key="f_due")
        include_no_deadline = st.checkbox("Include no listed deadline", key="f_no_deadline")
    with amt_col:
        min_amount = st.number_input("Minimum award ($/yr)", min_value=0, step=500, key="f_min_amount")
        include_varies = st.checkbox("Include varying amounts", key="f_varies")
    tags = st.multiselect("Must have tags", list(Tag), format_func=lambda t: t.value, key="f_tags")
    renewable_only = st.checkbox("Renewable only", key="f_renewable")

    filters_active = any(st.session_state[k] != v for k, v in FILTER_DEFAULTS.items())
    st.button("Clear filters", on_click=clear_filters, disabled=not filters_active, key="clear_filters")

filters = Filters(
    max_locality=LOCALITY_OPTIONS[locality],
    due_within_days=DEADLINE_OPTIONS[due],
    include_no_deadline=include_no_deadline,
    min_amount=min_amount,
    include_amount_varies=include_varies,
    tags=tags,
    renewable_only=renewable_only,
    search=search,
)
shown = apply_filters(matches, filters)

all_full = [m for m in matches if m.status.value == "full"]
all_partial = [m for m in matches if m.status.value == "partial"]
full_matches = [m for m in shown if m.status.value == "full"]
partial_matches = [m for m in shown if m.status.value == "partial"]


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}es"  # match -> matches


def show_empty(total: int, label: str, section: str):
    """Explain an empty section: nothing matched, or the filters hid it all."""
    if total == 0:
        st.write(f"No {label} found.")
    else:
        st.write(f"No {label} with these filters ({total} hidden).")
        st.button("Clear filters", on_click=clear_filters, key=f"clear_{section}")


if filters.max_locality and current_profile.lives_in is None and current_profile.attends_school_in is None:
    st.info("Add where you live or go to school to filter by location.")
hidden = len(matches) - len(shown)
if filters_active and hidden:
    st.caption(f"Showing {len(shown)} of {plural(len(matches), 'match')} · {hidden} hidden by filters")
else:
    st.caption(plural(len(matches), "match"))


st.header(":color[:material/all_match:]{foreground='#A3AD96'} Matches")
st.caption("Local awards you match today.")
if not full_matches:
    show_empty(len(all_full), "matches", "full")
else:
    for m in full_matches:
            with styled_container(m.scholarship.id):
                title_col, award_col = st.columns([3, 1])

                with title_col:
                    st.markdown(f"<p class='card-header'>{m.scholarship.name}</p>", unsafe_allow_html=True)
                    deadline = (f"Due {m.scholarship.deadline}") if m.scholarship.deadline is not None else "No deadline"
                    tags_text = ", ".join(m.scholarship.tags)
                    st.caption(f":material/school: {m.scholarship.provider}  \n:material/calendar_today: {deadline}  \
                               \n:material/label: {tags_text}")

                with award_col:
                    amount = (f"${m.scholarship.amount}") if m.scholarship.amount is not None else "Varies"
                    st.metric("Award", amount)

                st.write(f"{m.scholarship.description}")

                st.link_button(label="See details", url=f"{m.scholarship.url}", type="primary")

                with st.expander("Why you qualify"):
                    st.write("You match because of your:")
                    bullet_list = "\n".join(f"- {requirement}" for requirement in m.satisfied)
                    st.markdown(bullet_list)

                if m.scholarship.eligibility.other_requirements:
                    with st.expander("Other requirements"):
                        st.write("Additional requirements specified by the provider:")
                        bullet_list = "\n".join(f"- {requirement}" for requirement in m.scholarship.eligibility.other_requirements)
                        st.markdown(bullet_list)


st.header(":color[:material/incomplete_circle:]{foreground='#BB896D'} Partial Matches")
st.caption("You miss some requirements for these awards.")
if not partial_matches:
    show_empty(len(all_partial), "partial matches", "partial")
else:
    for m in partial_matches:
            with styled_container(m.scholarship.id):
                p_title_col, p_award_col = st.columns([3, 1])

                with p_title_col:
                    st.markdown(f"<p class='card-header'>{m.scholarship.name}</p>", unsafe_allow_html=True)
                    deadline = (f"Due {m.scholarship.deadline}") if m.scholarship.deadline is not None else "No deadline"
                    tags_text = ", ".join(m.scholarship.tags)
                    st.caption(f":material/school: {m.scholarship.provider}  \n:material/calendar_today: {deadline}  \
                               \n:material/label: {tags_text}")

                with p_award_col:
                    amount = (f"${m.scholarship.amount}") if m.scholarship.amount is not None else "Varies"
                    st.metric("Award", amount)

                st.write(f"{m.scholarship.description}")

                st.link_button(label="See details", url=f"{m.scholarship.url}", type="primary")

                with st.expander("Missing information"):
                    st.write("Information needed to determine a match:")
                    bullet_list = "\n".join(f"- {requirement}" for requirement in m.missing)
                    st.markdown(bullet_list)

                if m.scholarship.eligibility.other_requirements:
                    with st.expander("Other requirements"):
                        st.write("Additional requirements specified by the provider:")
                        bullet_list = "\n".join(f"- {requirement}" for requirement in m.scholarship.eligibility.other_requirements)
                        st.markdown(bullet_list)

