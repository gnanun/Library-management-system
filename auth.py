import bcrypt

from db import query

MIN_LENGTH = 8


def hash_password(password):
    if len(password) < MIN_LENGTH or len(password.encode()) > 72:
        raise ValueError(f"Use {MIN_LENGTH} to 72 characters.")
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def _matches(password, hashed):
    data = password.encode()
    return len(data) <= 72 and bcrypt.checkpw(data, hashed.encode())


def login(url, username, password):
    """Five wrong passwords lock the account for 15 minutes."""
    rows = query(url, "SELECT *, locked_until > now() AS locked FROM users "
                      "WHERE username=%s AND active", (username.strip(),))
    if not rows or rows[0]["locked"]:
        return None
    if _matches(password, rows[0]["password_hash"]):
        query(url, "UPDATE users SET failures=0, locked_until=NULL WHERE id=%s", (rows[0]["id"],))
        return rows[0]["id"]
    query(url, """UPDATE users SET failures = CASE WHEN failures>=4 THEN 0 ELSE failures+1 END,
                  locked_until = CASE WHEN failures>=4 THEN now() + interval '15 minutes' END
                  WHERE id=%s""", (rows[0]["id"],))
    return None


def get_user(url, user_id):
    rows = query(url, "SELECT id, username, role, right(password_hash, 16) AS stamp FROM users WHERE id=%s AND active", (user_id,))
    return rows[0] if rows else None


def create_first_admin(url, username, password):
    if not query(url, "SELECT 1 FROM users LIMIT 1"):
        if password == "change-this-password":
            raise ValueError("Set your own ADMIN_PASSWORD in Secrets.")
        query(url, "INSERT INTO users (username, password_hash, role) VALUES (%s,%s,'admin') "
                   "ON CONFLICT DO NOTHING", (username, hash_password(password)))


def change_password(url, user_id, old, new):
    row = query(url, "SELECT password_hash FROM users WHERE id=%s AND active", (user_id,))
    if not row or not _matches(old, row[0]["password_hash"]):
        raise ValueError("Current password is wrong.")
    query(url, "UPDATE users SET password_hash=%s WHERE id=%s", (hash_password(new), user_id))
