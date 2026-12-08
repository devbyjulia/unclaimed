# 🎓 Unclaimed

Unclaimed helps students find "hidden" scholarship money: local, school-specific
and niche awards that are easy to miss on the big search sites. It matches a
student's profile against real scholarships in Palm Beach County, Florida, and
shows which ones they qualify for, which they might qualify for, and what
information is needed for a determination.


## 🧩 Current State

This is an early prototype. It has:

- **Data models** for scholarships and students ([models.py](models.py))
- **A matcher** that checks eligibility and ranks the most local results first ([matching.py](matching.py))
- **A location hierarchy** for Palm Beach County: area → city → county → region → state ([places.py](places.py))
- **A Streamlit web app** with editable demo profiles and result filters ([app.py](app.py))
- **Demo data**: 6 real local scholarships and 7 fictional student profiles ([data/](data/))
- **A command-line script** that prints matches for each profile ([run_matches.py](run_matches.py))

There is no database or user accounts yet. The models assume clean, complete
data (a best-case scenario) and are deliberately kept simple.


## 🛠️ Setup

Requires Python 3.10 or newer (developed on 3.13). Dependencies are
[Pydantic](https://docs.pydantic.dev/) v2 and, for the web app,
[Streamlit](https://streamlit.io/) (developed on 1.68).

Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\python -m pip install pydantic streamlit
```

macOS / Linux:

```
python3 -m venv .venv
.venv/bin/python -m pip install pydantic streamlit
```


## 🧪 Tests

The tests use Python's built-in `unittest` framework. From the project root,
run the complete suite with:

```
.venv\Scripts\python -m unittest discover -s tests -v
```

The draft-scholarship tests import the Copilot SDK. Install the optional
dependencies before running those tests or the complete suite:

```
.venv\Scripts\python -m pip install -r requirements-drafts.txt
```

To run one test module at a time:

| Test file | What it checks | Command (from the project root) |
|---|---|---|
| `tests/test_matching.py` | Reports no satisfied requirements for an unrestricted scholarship, and reports only the configured state requirement when it is satisfied. | `.venv\Scripts\python tests\test_matching.py` |
| `tests/test_match_validation.py` | Checks the demo profiles against the expected outcomes, accounts for every profile-scholarship pair in one outcome category, tests GPA cutoffs, and verifies stable match ordering and expired-deadline handling. | `.venv\Scripts\python -m unittest discover -s tests -p test_match_validation.py -v` |
| `tests/test_draft_scholarship.py` | Checks draft-response parsing and validation, generated identity and verification fields, saved review metadata, and preservation of an existing review status. | `.venv\Scripts\python tests\test_draft_scholarship.py` |

The match-validation runner can also run individual report checks:

```
.venv\Scripts\python tests\run_match_validation.py V-01
.venv\Scripts\python tests\run_match_validation.py V-02
.venv\Scripts\python tests\run_match_validation.py V-07
```

`V-01` checks the demo answer key and GPA boundaries; `V-02` checks outcome
category accounting; and `V-07` checks deadline, locality, status, and tie
ordering. Test scripts that are run directly also work from the `tests`
directory; use `..\.venv\Scripts\python` there. On macOS / Linux, use
`.venv/bin/python` and forward slashes in script paths (or `../.venv/bin/python`
from the `tests` directory).


## 🌐 Running the Web App

From the project root:

```
.venv\Scripts\python -m streamlit run app.py
```

(On macOS / Linux, use `.venv/bin/python`.) Streamlit opens the app in your
browser.

- **Demo profiles (sidebar).** Pick a profile, change any field, and press
  **Apply changes** to see matches for the edited profile. Edits stay in your
  browser session only: [data/profiles.json](data/profiles.json) is never
  changed. **Reset to saved profile** undoes them, and choosing another profile
  loads its saved values. Name and state are fixed.
- **Profile fields** are dropdowns, so they always use values the matcher
  recognizes. For institution, **Not chosen yet** gives partial matches on
  school-specific awards, while **other** (a school not on the list) excludes
  them. Fields of study work the same way.
- **Results** are split into full matches and partial matches. Each card shows
  why the student qualifies, or what information is missing, plus any
  requirements the student must confirm themselves.
- **Filters** narrow the results without changing eligibility or ranking:

  | Filter | Keeps scholarships that... |
  |---|---|
  | How local | share the student's city, county or region (or anywhere) |
  | Deadline | are due in the next 30, 60 or 90 days (no listed deadline is optional) |
  | Minimum award | pay at least this much per year ("Varies" is optional) |
  | Must have tags | have every selected tag |
  | Renewable only | are renewable |
  | Search | mention the text in their name, provider or description |

  The caption shows how many matches the filters hid. If filters empty a
  section, it says so and offers **Clear filters**.

Scholarships are cached, so the data file is reloaded only when it changes.

## ✍️ Drafting Scholarships with Copilot

The standalone admin script drafts scholarship entries for manual review. It
does not modify the application or add drafts to `scholarships.json`.

The GitHub Copilot Python SDK requires Python 3.11 or newer. Install its
dependencies in a Python 3.11+ environment. If your app environment uses
Python 3.10, create a separate 3.11+ environment for this script.

```
python -m pip install -r requirements-drafts.txt
```

The script uses the Copilot SDK's `empty` mode, which requires an explicit,
writable storage directory and does not fall back to `~/.copilot`. Choose a
stable location outside the repository. Pass it to the runtime connection
when creating the client in `draft_scholarship.py`:

```
from copilot import CopilotClient, RuntimeConnection

base_directory = Path.home() / ".unclaimed" / "copilot"
runtime = RuntimeConnection.for_default(base_directory=str(base_directory))
async with CopilotClient(mode="empty", runtime=runtime) as client:
    ...
```

Use a separate directory for each tenant if running the script for multiple
tenants.

Run the script from the project root:

```
python draft_scholarship.py
```

Enter an optional official source URL, paste the scholarship information, and
type `END` on its own line. The URL is saved as a citation but is never fetched.
Copilot receives the submitted text and URL plus the fixed scholarship schema
and drafting instructions; it has no workspace tools or configuration
discovery, and no scholarship or profile data is sent. On success, the script
validates the scholarship and appends it with source text, review notes, and
`pending_review` status to [data/scholarship_drafts.json](data/scholarship_drafts.json).
Review every field against the official source before manually adding an
approved entry to [data/scholarships.json](data/scholarships.json).

Copilot may need to download its runtime the first time the script runs and
requires an authenticated Copilot CLI setup.


## 🖥️ Running the Matcher

From the project root:

```
.venv\Scripts\python run_matches.py          # all profiles
.venv\Scripts\python run_matches.py jordan   # only profiles whose name contains "jordan"
```

(On macOS / Linux, use `.venv/bin/python`.)

Example output:

```
4 scholarships loaded

Maya Torres: senior (high school), Palm Beach State College, GPA 3.7
  [FULL   ] Presidential Honors College Scholarship  |  $6,000/yr x 2 yrs  |  deadline not listed

Jordan Ellis: senior (high school), school not chosen, GPA 3.6
  [PARTIAL] Presidential Honors College Scholarship  |  $6,000/yr x 2 yrs  |  deadline not listed
            missing: Institution, Credits per term
  fill in to check more: Institution (1), Credits per term (1)

Marcus Reed: senior (high school), Palm Beach State College, GPA 3.4
  (no matches)
```

To try a "what if," edit a profile in [data/profiles.json](data/profiles.json)
and run the script again. Nothing is stored between runs.

Both data files are validated when they load. If an entry has a mistake, the
script stops and names the field that's wrong.


## 🗂️ Scholarship Data

Each entry in [data/scholarships.json](data/scholarships.json) needs:

- **`id`**: a permanent, unique UUID. Generate a new one for each new entry
  (for example, `python -c "import uuid; print(uuid.uuid4())"`) and never
  change it. Loading stops if two entries share an id.
- **`location`**: the most specific place(s) the award is tied to, such as
  `[{"scope": "city", "name": "Boca Raton"}]`. Several tags mean any of them.
  Names must be listed in [places.py](places.py), so a typo stops the load.
- **`verified_by`** and **`last_verified`**: who last checked the entry against
  its source, and when (`null` = not verified yet). These are records only:
  the matcher and the app don't use them.

To require the student to live in, or attend school in, one of the
scholarship's locations, set `requires_lives_in` or
`requires_attends_school_in` to `true` under `eligibility`.


## ❓ How Matching Works

Each scholarship gets one of three results for a student:

| Result | Meaning |
|---|---|
| **Full** | The student meets every requirement the matcher checks. |
| **Partial** | Nothing rules it out, but the profile is missing something a requirement needs (for example, the student hasn't chosen a college). The output lists the missing fields. |
| **Excluded** | The student fails a requirement. It isn't shown. |

Rules:

- **A blank profile field never excludes.** It produces a partial match instead,
  so students still deciding (college, major, credits) still see their options.
- **FAFSA never excludes.** A student who hasn't filed yet gets a partial match,
  since they can still file.
- **Free-text requirements aren't checked.** Anything in a scholarship's
  `other_requirements` (essays, residency, first-generation status, etc.) is for
  the student to confirm.
- **Text comparisons ignore capitalization but not spelling.** School names in
  scholarships must match the names used in profiles exactly. (The web app's
  dropdowns take care of this.)
- **Location excludes only when it's a requirement.** A scholarship can require
  the student to live in, or attend school in, one of its locations. A student
  outside all of them is excluded. A student whose location is blank, or known
  only more broadly than the scholarship's (a city for an area award), gets a
  partial match. Otherwise location only affects ranking.

Results are ranked: full matches before partial, then most local first (the
narrowest level the scholarship and the student's home or school share), then by closest deadline,
then scholarships with no deadline listed. Ties are broken by total award value.
Scholarships whose deadline has passed are dropped.


## 👥 Demo Profiles

Each profile is built to show a different matcher path. All live and attend
school in Palm Beach County cities; Jordan's school location is left blank. In
the web app, edit any profile to explore other paths.

| Profile | Shows |
|---|---|
| Maya Torres | Full match (Presidential Honors, Palm Beach State College) |
| Jordan Ellis | Partial match: no school or credit load chosen yet |
| Marcus Reed | Excluded: GPA just under the cutoff |
| Sam Nguyen | Excluded: part-time and the wrong education level |
| Priya Shah | Full match (Kevin and Michelle Clark, FAU nursing) |
| Elena Brooks | Full match (Student Success Grant, South University), graduate student |
| Andre Baptiste | Full match (Lynn University Grant) |

## 📝 To Do
- [x] Build web app in Streamlit
- [ ] Compile scholarship database (in progress)

## ⚠️ Known Limitations

- **One credit minimum per scholarship.** Scholarships with different minimums
  for undergraduate and graduate students store the lower one; the other goes
  in `other_requirements`.
- **Award ranges use the low end** for ranking, so a variable award may rank
  lower than what a particular student would receive.
- **One invalid entry blocks the whole load.** A bad tag (or any other
  validation error) in `scholarships.json` stops all scholarships from
  loading until it's fixed.
- **No excluded fields of study.** Programs a scholarship excludes are listed
  in `other_requirements` and aren't checked.
- **Palm Beach County only.** [places.py](places.py) lists the county's 39
  incorporated cities. Unincorporated communities and areas within cities
  aren't listed yet.
