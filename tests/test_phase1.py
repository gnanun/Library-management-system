import os

import psycopg
import pytest
from streamlit.testing.v1 import AppTest

import auth
import db

URL = os.environ["TEST_DATABASE_URL"]  # disposable database only: tables are dropped


@pytest.fixture(autouse=True)
def fresh():
    db.query(URL, "DROP SCHEMA public CASCADE")
    db.query(URL, "CREATE SCHEMA public")
    db.init(URL)
    auth.create_first_admin(URL, "admin", "Str0ng-pass")


def test_login_and_hashing():
    assert auth.login(URL, "admin", "Str0ng-pass")
    assert auth.login(URL, "admin", "wrong-pass") is None
    assert auth.login(URL, "' OR 1=1 --", "x") is None
    assert db.query(URL, "SELECT password_hash FROM users")[0]["password_hash"] != "Str0ng-pass"


def test_first_admin_only_once():
    auth.create_first_admin(URL, "other", "Str0ng-pass")
    assert len(db.query(URL, "SELECT * FROM users")) == 1


def test_deactivated_user_blocked():
    uid = auth.login(URL, "admin", "Str0ng-pass")
    db.query(URL, "UPDATE users SET active=FALSE")
    assert auth.login(URL, "admin", "Str0ng-pass") is None
    assert auth.get_user(URL, uid) is None


def test_change_password():
    with pytest.raises(ValueError):
        auth.change_password(URL, 1, "bad", "New-pass-123")
    with pytest.raises(ValueError):
        auth.change_password(URL, 1, "Str0ng-pass", "short")
    auth.change_password(URL, 1, "Str0ng-pass", "New-pass-123")
    assert auth.login(URL, "admin", "New-pass-123")


def test_one_active_loan_per_copy():
    for sql in ("INSERT INTO categories (name) VALUES ('C')",
                "INSERT INTO books (title,author,category_id) VALUES ('T','A',1)",
                "INSERT INTO copies (book_id,accession_no) VALUES (1,'A1')",
                "INSERT INTO members (membership_no,name,phone) VALUES ('M1','N','1')"):
        db.query(URL, sql)
    loan = ("INSERT INTO loans (member_id,copy_id,issue_date,due_date,fine_rate,issued_by) "
            "VALUES (1,1,current_date,current_date+14,5,1)")
    db.query(URL, loan)
    with pytest.raises(psycopg.errors.UniqueViolation):
        db.query(URL, loan)


def test_screen_login_logout():
    app = AppTest.from_file("../app.py", default_timeout=30)
    app.secrets["DATABASE_URL"] = URL
    app.secrets["ADMIN_USERNAME"] = "admin"
    app.secrets["ADMIN_PASSWORD"] = "Str0ng-pass"
    app.run()
    app.text_input[0].input("admin")
    app.text_input[1].input("wrong-pass")
    app.button[0].click().run()
    assert app.error
    app.text_input[1].input("Str0ng-pass")
    app.button[0].click().run()
    assert app.title[0].value == "Welcome, admin"
    next(b for b in app.button if b.label == "Logout").click().run()
    assert app.title[0].value == "Library Login"
