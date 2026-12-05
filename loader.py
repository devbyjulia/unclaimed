from pathlib import Path

from pydantic import TypeAdapter

from models import Scholarship, StudentProfile

DATA = Path(__file__).parent / "data"
SCHOLARSHIPS_FILE = DATA / "scholarships.json"

def load_scholarships() -> list[Scholarship]:
    text = SCHOLARSHIPS_FILE.read_text(encoding="utf-8")
    scholarships = TypeAdapter(list[Scholarship]).validate_json(text)
    seen: set = set()
    dupes = {s.id for s in scholarships if s.id in seen or seen.add(s.id)}
    if dupes:
        raise ValueError(f"Duplicate scholarship id(s) in {SCHOLARSHIPS_FILE.name}: "
                         + ", ".join(str(i) for i in dupes))
    return scholarships

def load_profiles() -> list[StudentProfile]:
    text = (DATA / "profiles.json").read_text(encoding="utf-8")
    return TypeAdapter(list[StudentProfile]).validate_json(text)