import importlib.util
from pathlib import Path


def load_duolingo_user_data():
    module_path = (
        Path(__file__).resolve().parents[1]
        / "custom_components"
        / "duolingo"
        / "duolingo.py"
    )
    spec = importlib.util.spec_from_file_location("duolingo_module", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.DuolingoUserData


DuolingoUserData = load_duolingo_user_data()


def course(course_id="DUOLINGO_EN_EN", xp=100, score=10, title="English", learning="en", from_lang="en"):
    data = {
        "id": course_id,
        "title": title,
        "learningLanguage": learning,
        "fromLanguage": from_lang,
        "xp": xp,
    }
    if score is not None:
        data["cefrScore"] = score
    return data


class FakeUserData(DuolingoUserData):
    def __init__(self, *, next_courses, cefr_side_effect=None, cefr_result=None):
        self.username = "tester"
        self._data = {}
        self._next_courses = next_courses
        self._cefr_side_effect = cefr_side_effect
        self._cefr_result = cefr_result
        self.cefr_calls = []

    def _get_data(self, username=None):
        return {"id": "user-id", "streak_extended_today": True}

    def _get_data_by_id(self, user_id=None):
        current = self._next_courses[0]
        return {
            "id": "user-id",
            "currentCourseId": current["id"],
            "learningLanguage": current["fromLanguage"],
            "courses": list(self._next_courses),
            "totalXp": sum(item.get("xp", 0) for item in self._next_courses),
        }

    def _get_xp_summaries_by_id(self, user_id=None):
        return {"summaries": []}

    def _get_cefr_score(self, user_id=None, course_id=None):
        self.cefr_calls.append((user_id, course_id))
        if self._cefr_side_effect is not None:
            raise self._cefr_side_effect
        if self._cefr_result is not None:
            return self._cefr_result
        return {"scoreMetadata": {"reachedScore": 7}}

    def _update_data_from_different_courses(self, user_id, initial_data):
        # Keep the current-course enrichment path under test without extra CEFR calls.
        return True, initial_data.copy()


def test_update_applies_cefr_score_when_lookup_succeeds():
    user = FakeUserData(
        next_courses=[course(xp=125, score=None)],
        cefr_result={"scoreMetadata": {"reachedScore": 12}},
    )

    user.update()

    [updated] = user._data["by_id"]["courses"]
    assert updated["xp"] == 125
    assert updated["cefrScore"] == 12
    assert user.cefr_calls == [("user-id", "DUOLINGO_EN_EN")]


def test_cefr_lookup_failure_does_not_raise_unboundlocalerror():
    """Regression for #35: failed CEFR retries left cefr_data unbound."""
    user = FakeUserData(
        next_courses=[course(xp=150, score=None)],
        cefr_side_effect=RuntimeError("403 forbidden"),
    )

    user.update()

    [updated] = user._data["by_id"]["courses"]
    assert updated["xp"] == 150
    assert "cefrScore" not in updated
    assert user.cefr_calls  # retries happened
