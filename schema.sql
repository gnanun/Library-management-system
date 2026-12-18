CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('admin','librarian')), active BOOLEAN NOT NULL DEFAULT TRUE);
CREATE TABLE IF NOT EXISTS categories (id SERIAL PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS books (
  id SERIAL PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL, isbn TEXT UNIQUE,
  category_id INT NOT NULL REFERENCES categories, archived BOOLEAN NOT NULL DEFAULT FALSE);
CREATE TABLE IF NOT EXISTS copies (
  id SERIAL PRIMARY KEY, book_id INT NOT NULL REFERENCES books, accession_no TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'available'
    CHECK (status IN ('available','issued','lost','damaged','withdrawn')));
CREATE TABLE IF NOT EXISTS members (
  id SERIAL PRIMARY KEY, membership_no TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
  phone TEXT NOT NULL, email TEXT, active BOOLEAN NOT NULL DEFAULT TRUE);
CREATE TABLE IF NOT EXISTS loans (
  id SERIAL PRIMARY KEY, member_id INT NOT NULL REFERENCES members, copy_id INT NOT NULL REFERENCES copies,
  issue_date DATE NOT NULL, due_date DATE NOT NULL, return_date DATE, fine_rate NUMERIC(6,2) NOT NULL,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','returned','lost')),
  issued_by INT NOT NULL REFERENCES users);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_loan ON loans (copy_id) WHERE status = 'active';
CREATE TABLE IF NOT EXISTS charges (
  id SERIAL PRIMARY KEY, loan_id INT NOT NULL REFERENCES loans,
  type TEXT NOT NULL CHECK (type IN ('overdue','damage','replacement')),
  amount NUMERIC(8,2) NOT NULL CHECK (amount > 0),
  status TEXT NOT NULL DEFAULT 'unpaid' CHECK (status IN ('unpaid','paid','waived')),
  reason TEXT, updated_by INT NOT NULL REFERENCES users, updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS settings (
  id INT PRIMARY KEY CHECK (id = 1), loan_days INT NOT NULL CHECK (loan_days > 0),
  fine_rate NUMERIC(6,2) NOT NULL CHECK (fine_rate >= 0));
INSERT INTO settings VALUES (1, 14, 5) ON CONFLICT DO NOTHING;
ALTER TABLE users ADD COLUMN IF NOT EXISTS failures INT NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until TIMESTAMPTZ;
