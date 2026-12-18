from datetime import timedelta

import pytest
from streamlit.testing.v1 import AppTest

import auth
import catalog as c
import circulation as x
from db import query
from test_phase1 import URL, fresh  # noqa: F401


def seed():
    c.add_category(URL, "CS")
    for i in range(1, 6):
        c.save_book(URL, f"Book {i}", "A", "", 1)
        c.add_copy(URL, i, f"A{i}")
    c.add_copy(URL, 1, "A1b")
    c.save_member(URL, "M1", "Ana", "9", "")


def refused(*args):
    with pytest.raises(ValueError):
        x.issue(URL, *args, 1)


def test_issue_rules():
    seed()
    x.issue(URL, "M1", "A1", 1)
    refused("M1", "A1")    # already issued
    refused("M1", "A1b")   # same title
    refused("M9", "A2")    # unknown member
    x.issue(URL, "M1", "A2", 1)
    x.issue(URL, "M1", "A3", 1)
    refused("M1", "A4")    # limit


def test_late_return_payment_and_waiver():
    seed()
    x.issue(URL, "M1", "A1", 1)
    query(URL, "UPDATE loans SET due_date=%s", (x.today() - timedelta(days=4),))
    query(URL, "UPDATE settings SET fine_rate=50")  # must not affect old loans
    refused("M1", "A2")    # overdue
    assert x.close_loan(URL, 1, "good", 1) == 20
    with pytest.raises(ValueError):
        x.close_loan(URL, 1, "good", 1)
    refused("M1", "A2")    # unpaid
    x.pay(URL, 1, 1)
    with pytest.raises(ValueError):
        x.waive(URL, 1, 1, "late")
    x.issue(URL, "M1", "A2", 1)


def test_damaged_lost_and_admin_only_waiver():
    seed()
    x.issue(URL, "M1", "A1", 1)
    x.issue(URL, "M1", "A2", 1)
    with pytest.raises(ValueError):
        x.close_loan(URL, 1, "lost", 1)  # needs amount and reason
    x.close_loan(URL, 1, "damaged", 1, 100, "torn")
    x.close_loan(URL, 2, "lost", 1, 300, "lost")
    assert [r["status"] for r in query(URL, "SELECT status FROM copies WHERE id<3 ORDER BY id")] \
        == ["damaged", "lost"]
    query(URL, "INSERT INTO users (username,password_hash,role) VALUES ('lib','x','librarian')")
    with pytest.raises(ValueError):
        x.waive(URL, 1, 2, "no")
    x.waive(URL, 1, 1, "goodwill")
    assert len(x.unpaid_charges(URL)) == 1


def test_screen_issue_and_return():
    seed()
    app = AppTest.from_file("../app.py", default_timeout=30)
    app.secrets["DATABASE_URL"] = URL
    app.secrets["ADMIN_USERNAME"] = "admin"
    app.secrets["ADMIN_PASSWORD"] = "Str0ng-pass"
    app.session_state["user_id"] = auth.login(URL, "admin", "Str0ng-pass")
    app.session_state["stamp"] = auth.get_user(URL, app.session_state["user_id"])["stamp"]
    app.run()
    app.sidebar.radio[0].set_value("Issue and Return").run()
    app.text_input[0].input("M1")
    app.text_input[1].input("A1")
    next(b for b in app.button if b.label == "Issue book").click().run()
    assert not app.exception and len(x.active_loans(URL)) == 1
    next(b for b in app.button if b.label == "Close loan").click().run()
    assert not app.exception and not x.active_loans(URL)
    app.sidebar.radio[0].set_value("Charges").run()
    assert not app.exception
