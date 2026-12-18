from auth import hash_password
from catalog import required, save
from db import query


def require_admin(url, actor_id):
    if not query(url, "SELECT 1 FROM users WHERE id=%s AND role='admin' AND active", (actor_id,)):
        raise ValueError("Admin access only.")


def staff(url):
    return query(url, "SELECT id, username, role, active FROM users ORDER BY username")


def add_librarian(url, actor_id, username, password):
    require_admin(url, actor_id)
    save(url, "INSERT INTO users (username,password_hash,role) VALUES (%s,%s,'librarian')",
         [*required(username), hash_password(password)])


def reset_password(url, actor_id, user_id, password):
    require_admin(url, actor_id)
    query(url, "UPDATE users SET password_hash=%s, failures=0, locked_until=NULL WHERE id=%s",
          (hash_password(password), user_id))


def set_staff_active(url, actor_id, user_id, active):
    require_admin(url, actor_id)
    if actor_id == user_id and not active:
        raise ValueError("You can't deactivate your own account.")
    query(url, "UPDATE users SET active=%s WHERE id=%s", (active, user_id))


def get_settings(url):
    return query(url, "SELECT * FROM settings WHERE id=1")[0]


def save_settings(url, actor_id, loan_days, fine_rate):
    require_admin(url, actor_id)
    if not (1 <= loan_days <= 365 and 0 <= fine_rate <= 1000):
        raise ValueError("Invalid loan period or fine rate.")
    query(url, "UPDATE settings SET loan_days=%s, fine_rate=%s WHERE id=1", (loan_days, fine_rate))


def counts(url, on_date):
    return query(url, """SELECT
        (SELECT COUNT(*) FROM books WHERE NOT archived) AS books,
        (SELECT COUNT(*) FROM members WHERE active) AS members,
        (SELECT COUNT(*) FROM loans WHERE status='active') AS issued,
        (SELECT COUNT(*) FROM loans WHERE status='active' AND due_date<%s) AS overdue""", (on_date,))[0]


def history(url, text=""):
    like = f"%{text.strip()}%"
    return query(url, """SELECT m.membership_no, m.name, b.title, p.accession_no, l.issue_date,
          l.due_date, l.return_date, l.status, u.username AS issued_by
        FROM loans l JOIN members m ON m.id=l.member_id JOIN copies p ON p.id=l.copy_id
        JOIN books b ON b.id=p.book_id JOIN users u ON u.id=l.issued_by
        WHERE m.membership_no ILIKE %s OR m.name ILIKE %s OR b.title ILIKE %s
        ORDER BY l.id DESC LIMIT 500""", (like, like, like))
