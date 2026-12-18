import pytest
from streamlit.testing.v1 import AppTest

import auth
import catalog as c
from db import query
from test_phase1 import URL, fresh  # noqa: F401  (reuses the clean database)


def seed():
    c.add_category(URL, "CS")
    c.save_book(URL, "Python", "Lutz", "", 1)
    c.add_copy(URL, 1, "A1")
    c.save_member(URL, "M1", "Ana", "99999", "")


def test_validation_and_duplicates():
    seed()
    for action, args in [(c.add_category, ("CS",)), (c.save_book, ("", "x", "", 1)),
                         (c.add_copy, (1, "A1")), (c.save_member, ("M1", "B", "1", ""))]:
        with pytest.raises(ValueError):
            action(URL, *args)
    c.save_book(URL, "Second", "B", "", 1)  # blank ISBN may repeat
    c.save_member(URL, "M2", "Ben", "8", "")  # blank email may repeat


def test_search_edit_counts():
    seed()
    c.save_book(URL, "Python 3", "Lutz", "123", 1, 1)
    row = c.books(URL, "lutz")[0]
    assert (row["title"], row["copies"], row["available"]) == ("Python 3", 1, 1)
    assert c.members(URL, "an")[0]["membership_no"] == "M1"


def test_blocks_while_on_loan_or_owing():
    seed()
    query(URL, "UPDATE copies SET status='issued'")
    query(URL, "INSERT INTO loans (member_id,copy_id,issue_date,due_date,fine_rate,issued_by) "
               "VALUES (1,1,current_date,current_date,5,1)")
    for action, args in [(c.set_archived, (1, True)), (c.set_copy_status, (1, "lost")),
                         (c.set_member_active, (1, False))]:
        with pytest.raises(ValueError):
            action(URL, *args)
    query(URL, "UPDATE loans SET status='returned'")
    query(URL, "UPDATE copies SET status='available'")
    query(URL, "INSERT INTO charges (loan_id,type,amount,updated_by) VALUES (1,'overdue',5,1)")
    with pytest.raises(ValueError):
        c.set_member_active(URL, 1, False)
    query(URL, "UPDATE charges SET status='paid'")
    c.set_member_active(URL, 1, False)
    c.set_archived(URL, 1, True)
    assert c.books(URL, archived=True) and c.members(URL, active=False)


def test_screens_load_and_save():
    app = AppTest.from_file("../app.py", default_timeout=30)
    app.secrets["DATABASE_URL"] = URL
    app.secrets["ADMIN_USERNAME"] = "admin"
    app.secrets["ADMIN_PASSWORD"] = "Str0ng-pass"
    app.session_state["user_id"] = auth.login(URL, "admin", "Str0ng-pass")
    app.session_state["stamp"] = auth.get_user(URL, app.session_state["user_id"])["stamp"]
    app.run()
    app.sidebar.radio[0].set_value("Books").run()
    next(t for t in app.text_input if t.label == "Category name").input("Maths")
    next(b for b in app.button if b.label == "Add category").click().run()
    assert not app.exception and c.categories(URL)[0]["name"] == "Maths"
    app.sidebar.radio[0].set_value("Members").run()
    for field, value in zip(app.text_input[:3], ["M9", "Zed", "123"]):
        field.input(value)
    next(b for b in app.button if b.label == "Save member").click().run()
    assert not app.exception and c.members(URL)[0]["name"] == "Zed"
