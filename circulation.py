from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row

from db import query

LIMIT = 3


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


def connect(url):
    return psycopg.connect(url, row_factory=dict_row)


def issue(url, membership_no, accession_no, user_id):
    with connect(url) as db:  # one transaction; rolls back on any error
        def one(sql, *params):
            return db.execute(sql, params).fetchone()

        member = one("SELECT * FROM members WHERE membership_no=%s FOR UPDATE", membership_no.strip())
        if not member or not member["active"]:
            raise ValueError("No active member with that number.")
        copy = one("""SELECT p.*, b.archived FROM copies p JOIN books b ON b.id=p.book_id
                      WHERE p.accession_no=%s FOR UPDATE""", accession_no.strip())
        if not copy or copy["status"] != "available" or copy["archived"]:
            raise ValueError("That copy is not available.")
        loans = db.execute("""SELECT l.due_date, p.book_id FROM loans l JOIN copies p ON p.id=l.copy_id
                              WHERE l.member_id=%s AND l.status='active'""", (member["id"],)).fetchall()
        if len(loans) >= LIMIT:
            raise ValueError(f"Member already has {LIMIT} books.")
        if any(l["due_date"] < today() for l in loans):
            raise ValueError("Member has an overdue book.")
        if any(l["book_id"] == copy["book_id"] for l in loans):
            raise ValueError("Member already has a copy of this title.")
        if one("""SELECT 1 FROM charges c JOIN loans l ON l.id=c.loan_id
                  WHERE l.member_id=%s AND c.status='unpaid'""", member["id"]):
            raise ValueError("Member has unpaid charges.")
        s = one("SELECT * FROM settings WHERE id=1")
        db.execute("""INSERT INTO loans (member_id,copy_id,issue_date,due_date,fine_rate,issued_by)
                      VALUES (%s,%s,%s,%s::date + %s::int,%s,%s)""",
                   (member["id"], copy["id"], today(), today(), s["loan_days"], s["fine_rate"], user_id))
        db.execute("UPDATE copies SET status='issued' WHERE id=%s", (copy["id"],))


def close_loan(url, loan_id, outcome, user_id, amount=0, reason=""):
    """outcome is 'good', 'damaged' or 'lost'. Returns the overdue fine."""
    if outcome not in ("good", "damaged", "lost"):
        raise ValueError("Unknown outcome.")
    amount, reason = Decimal(str(amount)), reason.strip()
    if outcome == "good" and amount:
        raise ValueError("Choose damaged or lost to add a charge.")
    if outcome != "good" and (not 0 < amount <= 100000 or not reason):
        raise ValueError("Enter the charge amount and reason.")
    with connect(url) as db:
        loan = db.execute("SELECT * FROM loans WHERE id=%s AND status='active' FOR UPDATE",
                          (loan_id,)).fetchone()
        if not loan:
            raise ValueError("This loan is already closed.")

        def charge(kind, value, why):
            db.execute("""INSERT INTO charges (loan_id,type,amount,reason,updated_by)
                          VALUES (%s,%s,%s,%s,%s)""", (loan_id, kind, value, why, user_id))

        late = max((today() - loan["due_date"]).days, 0)
        fine = late * loan["fine_rate"]
        if fine > 0:
            charge("overdue", fine, f"{late} day(s) late")
        if outcome != "good":
            charge("damage" if outcome == "damaged" else "replacement", amount, reason)
        db.execute("UPDATE loans SET status=%s, return_date=%s WHERE id=%s",
                   ("lost" if outcome == "lost" else "returned",
                    None if outcome == "lost" else today(), loan_id))
        db.execute("UPDATE copies SET status=%s WHERE id=%s",
                   ("available" if outcome == "good" else outcome, loan["copy_id"]))
    return fine


def pay(url, charge_id, user_id):
    if not query(url, """UPDATE charges SET status='paid', updated_by=%s, updated_at=now()
                         WHERE id=%s AND status='unpaid' RETURNING id""", (user_id, charge_id)):
        raise ValueError("This charge is already settled.")


def waive(url, charge_id, user_id, reason):
    if not query(url, "SELECT 1 FROM users WHERE id=%s AND role='admin' AND active", (user_id,)):
        raise ValueError("Only an Admin can waive charges.")
    if not reason.strip():
        raise ValueError("Enter a reason.")
    # a paid charge stays paid; refunds are handled outside the system
    if not query(url, """UPDATE charges SET status='waived', reason=concat_ws('; waived: ', reason, %s::text),
                         updated_by=%s, updated_at=now() WHERE id=%s AND status='unpaid' RETURNING id""",
                 (reason.strip(), user_id, charge_id)):
        raise ValueError("This charge is already settled.")


JOINS = """FROM loans l JOIN members m ON m.id=l.member_id JOIN copies p ON p.id=l.copy_id
           JOIN books b ON b.id=p.book_id"""


def active_loans(url):
    return query(url, f"""SELECT l.id, m.membership_no, m.name, b.title, p.accession_no, l.due_date
                          {JOINS} WHERE l.status='active' ORDER BY l.due_date""")


def all_charges(url):
    return query(url, f"""SELECT m.membership_no, m.name, b.title, c.type, c.amount, c.status, c.reason,
                          u.username AS updated_by, c.updated_at {JOINS} JOIN charges c ON c.loan_id=l.id
                          JOIN users u ON u.id=c.updated_by ORDER BY c.id DESC LIMIT 500""")


def unpaid_charges(url):
    return query(url, f"""SELECT c.id, m.membership_no, m.name, b.title, c.type, c.amount, c.reason
                          {JOINS} JOIN charges c ON c.loan_id=l.id WHERE c.status='unpaid' ORDER BY m.name""")
