import pytest
from streamlit.testing.v1 import AppTest

import admin as a
import auth
import circulation as x
from test_phase1 import URL, fresh  # noqa: F401
from test_phase3 import seed


def test_staff_rules():
    a.add_librarian(URL, 1, "lib", "Str0ng-pass")
    for action, args in [(a.add_librarian, (2, "x", "Str0ng-pass")), (a.save_settings, (2, 7, 1)),
                         (a.set_staff_active, (1, 1, False))]:
        with pytest.raises(ValueError):
            action(URL, *args)
    a.reset_password(URL, 1, 2, "Fresh-pass-1")
    assert auth.login(URL, "lib", "Fresh-pass-1") == 2
    a.set_staff_active(URL, 1, 2, False)
    assert auth.login(URL, "lib", "Fresh-pass-1") is None


def test_lockout():
    for _ in range(5):
        auth.login(URL, "admin", "wrong")
    assert auth.login(URL, "admin", "Str0ng-pass") is None


def test_settings_counts_history():
    seed()
    a.save_settings(URL, 1, 7, 2)
    x.issue(URL, "M1", "A1", 1)
    loan = a.history(URL, "ana")[0]
    assert (loan["due_date"] - loan["issue_date"]).days == 7
    assert a.counts(URL, x.today()) == {"books": 5, "members": 1, "issued": 1, "overdue": 0}


def test_pages_by_role():
    a.add_librarian(URL, 1, "lib", "Str0ng-pass")
    for uid, pages in ((1, ["Home", "Reports", "Admin"]), (2, ["Home", "Reports"])):
        app = AppTest.from_file("../app.py", default_timeout=30)
        app.secrets["DATABASE_URL"] = URL
        app.secrets["ADMIN_USERNAME"] = "admin"
        app.secrets["ADMIN_PASSWORD"] = "Str0ng-pass"
        app.session_state["user_id"] = uid
        app.session_state["stamp"] = auth.get_user(URL, app.session_state["user_id"])["stamp"]
        app.run()
        assert ("Admin" in app.sidebar.radio[0].options) == (uid == 1)
        for page in pages:
            app.sidebar.radio[0].set_value(page).run()
            assert not app.exception
