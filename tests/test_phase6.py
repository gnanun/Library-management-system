import auth
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from streamlit.testing.v1 import AppTest

import catalog as c
import circulation as x
from db import query
from test_phase1 import URL, fresh  # noqa: F401
from test_phase3 import seed


def start(page):
    app = AppTest.from_file("../app.py", default_timeout=30)
    app.secrets["DATABASE_URL"] = URL
    app.secrets["ADMIN_USERNAME"] = "admin"
    app.secrets["ADMIN_PASSWORD"] = "Str0ng-pass"
    app.session_state["user_id"] = 1
    app.session_state["stamp"] = auth.get_user(URL, app.session_state["user_id"])["stamp"]
    app.run()
    return app.sidebar.radio[0].set_value(page).run()


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception and not app.error, [e.value for e in app.error]


def pick(app, label, index=0, run=True):
    box = next(s for s in app.selectbox if s.label == label)
    box.select_index(index)
    if run:  # widgets inside a form are only sent on submit
        app.run()


def fill(app, label, value):
    next(t for t in app.text_input if t.label == label).input(value)


def one(sql):
    return next(iter(query(URL, sql)[0].values()))


def test_book_and_member_buttons():
    seed()
    app = start("Books")
    pick(app, "Manage a book")
    fill(app, "New accession number", "Z1")
    click(app, "Add copy")
    assert one("SELECT COUNT(*) FROM copies WHERE accession_no='Z1'") == 1
    pick(app, "Manage a book")
    pick(app, "New status", 3, run=False)
    click(app, "Update status")
    assert one("SELECT COUNT(*) FROM copies WHERE status='withdrawn'") == 1
    pick(app, "Manage a book")
    click(app, "Archive")
    assert one("SELECT COUNT(*) FROM books WHERE archived") == 1
    app = start("Members")
    pick(app, "Manage a member")
    click(app, "Deactivate")
    assert one("SELECT active FROM members") is False


def test_charge_and_staff_buttons():
    seed()
    for copy in ("A1", "A2"):
        x.issue(URL, "M1", copy, 1)
    query(URL, "UPDATE loans SET due_date=%s", (x.today() - timedelta(days=1),))
    x.close_loan(URL, 1, "good", 1)
    x.close_loan(URL, 2, "good", 1)
    app = start("Charges")
    click(app, "Mark paid")
    fill(app, "Waiver reason", "goodwill")
    click(app, "Waive")
    assert not x.unpaid_charges(URL)
    app = start("Admin")
    fill(app, "Librarian username", "zed")
    fill(app, "Temporary password", "Str0ng-pass")
    click(app, "Create librarian")
    pick(app, "Manage account", 1)
    fill(app, "New password", "Fresh-pass-1")
    click(app, "Reset password")
    pick(app, "Manage account", 1)
    click(app, "Deactivate")
    assert one("SELECT active FROM users WHERE username='zed'") is False
    click(app, "Save settings")


def test_two_desks_cannot_issue_same_copy():
    seed()
    c.save_member(URL, "M2", "Ben", "8", "")

    def attempt(number):
        try:
            x.issue(URL, number, "A1", 1)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(attempt, ["M1", "M2"])) == [False, True]


def test_search_speed_with_10000_books():
    c.add_category(URL, "CS")
    query(URL, "INSERT INTO books (title,author,category_id) "
               "SELECT 'Book '||n, 'Author '||n, 1 FROM generate_series(1,10000) n")
    start_time = time.perf_counter()
    assert c.books(URL, "Book 9999")
    assert time.perf_counter() - start_time < 2
