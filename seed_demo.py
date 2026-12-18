"""Adds sample books, members and two loans. Run once after the first login:
    python seed_demo.py
Safe to run twice: it does nothing if books already exist."""
import re
from pathlib import Path

import catalog as c
import circulation as x
import db

text = (Path(__file__).parent / ".streamlit" / "secrets.toml").read_text()
URL = re.search(r'DATABASE_URL\s*=\s*"(.+?)"', text).group(1)

admin = db.query(URL, "SELECT id FROM users WHERE role='admin' AND active ORDER BY id LIMIT 1")
if not admin:
    raise SystemExit("Start the app once first (streamlit run app.py) so the Admin exists.")
if db.query(URL, "SELECT 1 FROM books LIMIT 1"):
    raise SystemExit("Books already exist, nothing added.")

for name in ("Computer Science", "Fiction", "Science", "History"):
    c.add_category(URL, name)
cats = {r["name"]: r["id"] for r in c.categories(URL)}
books = [
    ("Python Programming", "Mark Lutz", "Computer Science"), ("Database System Concepts", "Silberschatz", "Computer Science"),
    ("Software Engineering", "Ian Sommerville", "Computer Science"), ("Operating System Concepts", "Galvin", "Computer Science"),
    ("Computer Networks", "Tanenbaum", "Computer Science"), ("Wings of Fire", "A. P. J. Abdul Kalam", "Science"),
    ("A Brief History of Time", "Stephen Hawking", "Science"), ("The Discovery of India", "Jawaharlal Nehru", "History"),
    ("India After Gandhi", "Ramachandra Guha", "History"), ("Malgudi Days", "R. K. Narayan", "Fiction"),
    ("The Guide", "R. K. Narayan", "Fiction"), ("Train to Pakistan", "Khushwant Singh", "Fiction"),
]
for n, (title, author, cat) in enumerate(books, 1):
    c.save_book(URL, title, author, "", cats[cat])
    for copy in (1, 2):
        c.add_copy(URL, n, f"BK{n:03d}-{copy}")
for number, name, phone in [("M001", "Ananya Rao", "9876543210"), ("M002", "Rahul Kumar", "9123456780"),
                            ("M003", "Priya Nair", "9988776655"), ("M004", "Arjun Shetty", "9090909090")]:
    c.save_member(URL, number, name, phone, f"{name.split()[0].lower()}@example.com")

x.issue(URL, "M001", "BK001-1", admin[0]["id"])
x.issue(URL, "M002", "BK002-1", admin[0]["id"])
db.query(URL, "UPDATE loans SET issue_date=issue_date-20, due_date=due_date-20 WHERE id=2")  # make one overdue
print("Added 12 books (2 copies each), 4 members and 2 loans (one overdue).")
