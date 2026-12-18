import psycopg

from db import query

SHELF_STATUSES = ("available", "lost", "damaged", "withdrawn")


def save(url, sql, params):
    """Run a write and turn database errors into readable messages."""
    try:
        return query(url, sql, params)
    except psycopg.errors.UniqueViolation:
        raise ValueError("That name, number or ISBN already exists.")


def required(*values):
    cleaned = [str(v or "").strip() for v in values]
    if not all(cleaned):
        raise ValueError("Fill in all required fields.")
    return cleaned


def categories(url):
    return query(url, "SELECT * FROM categories ORDER BY name")


def add_category(url, name):
    save(url, "INSERT INTO categories (name) VALUES (%s)", required(name))


def books(url, text="", archived=False):
    like = f"%{text.strip()}%"
    return query(url, """
        SELECT b.*, c.name AS category,
          COUNT(p.id) FILTER (WHERE p.status='available') AS available, COUNT(p.id) AS copies
        FROM books b JOIN categories c ON c.id=b.category_id LEFT JOIN copies p ON p.book_id=b.id
        WHERE b.archived=%s AND (b.title ILIKE %s OR b.author ILIKE %s OR b.isbn ILIKE %s)
        GROUP BY b.id, c.name ORDER BY b.title LIMIT 200""", (archived, like, like, like))


def save_book(url, title, author, isbn, category_id, book_id=None):
    title, author = required(title, author)
    values = [title, author, (isbn or "").strip() or None, category_id]
    if book_id:
        save(url, "UPDATE books SET title=%s, author=%s, isbn=%s, category_id=%s WHERE id=%s",
             values + [book_id])
    else:
        save(url, "INSERT INTO books (title,author,isbn,category_id) VALUES (%s,%s,%s,%s)", values)


def set_archived(url, book_id, archived):
    with psycopg.connect(url) as db:
        db.execute("SELECT 1 FROM books WHERE id=%s FOR UPDATE", (book_id,))
        done = db.execute("""UPDATE books SET archived=%s WHERE id=%s AND (NOT %s OR NOT EXISTS
        (SELECT 1 FROM copies WHERE book_id=books.id AND status='issued')) RETURNING id""",
                 (archived, book_id, archived)).fetchone()
    if not done:
        raise ValueError("A copy is still on loan.")


def copies(url, book_id):
    return query(url, "SELECT * FROM copies WHERE book_id=%s ORDER BY accession_no", (book_id,))


def add_copy(url, book_id, accession_no):
    save(url, "INSERT INTO copies (book_id, accession_no) VALUES (%s,%s)",
         [book_id, *required(accession_no)])


def set_copy_status(url, copy_id, status):
    if status not in SHELF_STATUSES:
        raise ValueError("Issue books from the circulation screen.")
    if not query(url, "UPDATE copies SET status=%s WHERE id=%s AND status<>'issued' RETURNING id",
                 (status, copy_id)):
        raise ValueError("This copy is on loan.")


def members(url, text="", active=True):
    like = f"%{text.strip()}%"
    return query(url, """SELECT * FROM members WHERE active=%s AND
        (name ILIKE %s OR membership_no ILIKE %s OR phone ILIKE %s) ORDER BY name LIMIT 200""",
                 (active, like, like, like))


def save_member(url, number, name, phone, email, member_id=None):
    values = [*required(number, name, phone), (email or "").strip() or None]
    if member_id:
        save(url, "UPDATE members SET membership_no=%s, name=%s, phone=%s, email=%s WHERE id=%s",
             values + [member_id])
    else:
        save(url, "INSERT INTO members (membership_no,name,phone,email) VALUES (%s,%s,%s,%s)", values)


def set_member_active(url, member_id, active):
    with psycopg.connect(url) as db:
        db.execute("SELECT 1 FROM members WHERE id=%s FOR UPDATE", (member_id,))
        done = db.execute("""UPDATE members SET active=%s WHERE id=%s AND (%s OR NOT EXISTS
        (SELECT 1 FROM loans l LEFT JOIN charges c ON c.loan_id=l.id AND c.status='unpaid'
         WHERE l.member_id=members.id AND (l.status='active' OR c.id IS NOT NULL))) RETURNING id""",
                 (active, member_id, active)).fetchone()
    if not done:
        raise ValueError("Clear this member's loans and charges first.")
