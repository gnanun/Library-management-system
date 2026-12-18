import pytest

import admin as a
import auth
import circulation as x
from db import query
from test_phase1 import URL, fresh  # noqa: F401
from test_phase3 import seed
from test_phase6 import click, fill, one, pick, start


def test_bad_values_refused():
    seed()
    x.issue(URL, "M1", "A1", 1)
    for action, args in [(a.save_settings, (1, 10**6, 5)), (a.save_settings, (1, 14, 10**6)),
                         (x.close_loan, (1, "lost", 1, 10**9, "r")), (x.close_loan, (1, "good", 1, 50, ""))]:
        with pytest.raises(ValueError):
            action(URL, *args)


def test_reset_signs_out_open_session():
    app = start("Home")
    a.reset_password(URL, 1, 1, "Fresh-pass-1")
    app.run()
    assert app.title[0].value == "Library Login"


def test_change_password_screen():
    app = start("Home")
    fill(app, "Current password", "Str0ng-pass")
    fill(app, "New password", "Fresh-pass-1")
    click(app, "Save")
    app.run()
    assert app.title[0].value == "Welcome, admin" and auth.login(URL, "admin", "Fresh-pass-1")


def test_add_edit_restore_reactivate_buttons():
    seed()
    app = start("Books")
    fill(app, "Title", "New one")
    fill(app, "Author", "Me")
    click(app, "Save book")
    assert one("SELECT COUNT(*) FROM books") == 6
    pick(app, "Manage a book")
    click(app, "Archive")
    app.toggle[0].set_value(True).run()
    pick(app, "Manage a book")
    click(app, "Restore")
    assert one("SELECT COUNT(*) FROM books WHERE archived") == 0
    app = start("Members")
    pick(app, "Manage a member")
    next(t for t in app.text_input if t.label == "Name" and t.value == "Ana").input("Anna")
    [b for b in app.button if b.label == "Save member"][-1].click().run()
    assert one("SELECT name FROM members") == "Anna"
    pick(app, "Manage a member")
    click(app, "Deactivate")
    app.toggle[0].set_value(True).run()
    pick(app, "Manage a member")
    click(app, "Reactivate")
    assert query(URL, "SELECT active FROM members")[0]["active"]


@pytest.mark.parametrize("round_", range(10))
def test_issue_never_races_deactivate_or_archive(round_):
    import catalog as c
    from concurrent.futures import ThreadPoolExecutor
    seed()

    def run(action):
        try:
            action()
        except ValueError:
            pass

    for other in (lambda: c.set_member_active(URL, 1, False), lambda: c.set_archived(URL, 1, True)):
        query(URL, "DELETE FROM loans")
        query(URL, "UPDATE copies SET status='available'")
        query(URL, "UPDATE members SET active=TRUE")
        query(URL, "UPDATE books SET archived=FALSE")
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(run, [lambda: x.issue(URL, "M1", "A1", 1), other]))
        assert not query(URL, """SELECT 1 FROM loans l JOIN members m ON m.id=l.member_id
            JOIN copies p ON p.id=l.copy_id JOIN books b ON b.id=p.book_id
            WHERE l.status='active' AND (NOT m.active OR b.archived)""")
