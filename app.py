import streamlit as st

from loader import load_profiles, load_scholarships
from matching import find_matches, missing_fields
from models import Scholarship


def styled_container(index: int):
    return st.container(border=True, key=f"card_{index}")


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
scholarships = load_scholarships()
matches = find_matches(current_profile, scholarships)
prompts = missing_fields(matches)

st.title(":color[:material/school:]{foreground='#D0BCA5'} Unclaimed")
st.caption("Find hidden scholarships for high school, undergraduate, and graduate students.  \n\
This demo includes configurable student profiles for testing.")


st.header(":color[:material/all_match:]{foreground='#A3AD96'} Matches")
st.caption("Local awards you match today.")
if not any(m.status.value == "full" for m in matches):
    st.write("No matches found.")
else:
    for idx, m in enumerate(matches):
        if m.status.value == "full":
            with styled_container(idx+1):
                title_col, award_col = st.columns([3, 1])

                with title_col:
                    st.markdown(f"<p class='card-header'>{m.scholarship.name}</p>", unsafe_allow_html=True)
                    deadline = (f"Due {m.scholarship.deadline}") if m.scholarship.deadline is not None else "No deadline"
                    tags = ", ".join(m.scholarship.tags)
                    st.caption(f":material/school: {m.scholarship.provider}  \n:material/calendar_today: {deadline}  \
                               \n:material/label: {tags}")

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
if not prompts:
    st.write("No partial matches.")
else:
    count = -1
    for m in matches:
        if m.status.value == "partial":
            with styled_container(count):
                p_title_col, p_award_col = st.columns([3, 1])

                with p_title_col:
                    st.markdown(f"<p class='card-header'>{m.scholarship.name}</p>", unsafe_allow_html=True)
                    deadline = (f"Due {m.scholarship.deadline}") if m.scholarship.deadline is not None else "No deadline"
                    tags = ", ".join(m.scholarship.tags)
                    st.caption(f":material/school: {m.scholarship.provider}  \n:material/calendar_today: {deadline}  \
                               \n:material/label: {tags}")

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
        
        count += -1

