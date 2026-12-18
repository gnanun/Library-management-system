import streamlit as st

import admin
import catalog
import circulation


def attempt(action, *args):
    try:
        action(*args)
    except ValueError as error:
        st.error(str(error))
    else:
        st.session_state.notice = "Saved."
        st.session_state.burst = st.session_state.get("burst", 0) + 1
        st.rerun()


def book_form(url, cats, book=None):
    key = f"book{book['id'] if book else 'new'}"
    names = {c["id"]: c["name"] for c in cats}
    ids = list(names)
    with st.form(key, clear_on_submit=not book):
        title = st.text_input("Title", book["title"] if book else "")
        author = st.text_input("Author", book["author"] if book else "")
        isbn = st.text_input("ISBN (optional)", (book["isbn"] or "") if book else "")
        category = st.selectbox("Category", ids, format_func=names.get,
                                index=ids.index(book["category_id"]) if book else 0)
        if st.form_submit_button("Save book"):
            attempt(catalog.save_book, url, title, author, isbn, category,
                    book["id"] if book else None)


def books_page(url):
    st.title("Books")
    with st.expander("Add category"), st.form("category", clear_on_submit=True):
        name = st.text_input("Category name")
        if st.form_submit_button("Add category"):
            attempt(catalog.add_category, url, name)
    cats = catalog.categories(url)
    if not cats:
        st.info("Add a category first.")
        return
    with st.expander("Add book"):
        book_form(url, cats)
    text = st.text_input("Search title, author or ISBN")
    archived = st.toggle("Show archived")
    rows = catalog.books(url, text, archived)
    st.dataframe([{k: r[k] for k in ("title", "author", "isbn", "category", "available", "copies")}
                  for r in rows])
    book = st.selectbox("Manage a book", rows, index=None,
                        format_func=lambda r: f"{r['title']} ({r['author']})")
    if not book:
        return
    book_form(url, cats, book)
    if st.button("Restore" if archived else "Archive"):
        attempt(catalog.set_archived, url, book["id"], not archived)
    st.subheader("Copies")
    copies = catalog.copies(url, book["id"])
    st.dataframe([{"accession": c["accession_no"], "status": c["status"]} for c in copies])
    with st.form("copy", clear_on_submit=True):
        number = st.text_input("New accession number")
        if st.form_submit_button("Add copy"):
            attempt(catalog.add_copy, url, book["id"], number)
    if copies:
        with st.form("status"):
            copy = st.selectbox("Copy", copies, format_func=lambda c: c["accession_no"])
            status = st.selectbox("New status", catalog.SHELF_STATUSES)
            if st.form_submit_button("Update status"):
                attempt(catalog.set_copy_status, url, copy["id"], status)


def member_form(url, member=None):
    m = member or {}
    with st.form(f"member{m.get('id', 'new')}", clear_on_submit=not member):
        values = [st.text_input(label, m.get(field) or "") for label, field in (
            ("Membership number", "membership_no"), ("Name", "name"),
            ("Phone", "phone"), ("Email (optional)", "email"))]
        if st.form_submit_button("Save member"):
            attempt(catalog.save_member, url, *values, m.get("id"))


def members_page(url):
    st.title("Members")
    with st.expander("Add member"):
        member_form(url)
    text = st.text_input("Search name, number or phone")
    inactive = st.toggle("Show deactivated")
    rows = catalog.members(url, text, not inactive)
    st.dataframe([{k: r[k] for k in ("membership_no", "name", "phone", "email")} for r in rows])
    member = st.selectbox("Manage a member", rows, index=None,
                          format_func=lambda r: f"{r['membership_no']} - {r['name']}")
    if member:
        member_form(url, member)
        if st.button("Reactivate" if inactive else "Deactivate"):
            attempt(catalog.set_member_active, url, member["id"], inactive)


def circulation_page(url, user):
    st.title("Issue and Return")
    with st.form("issue", clear_on_submit=True):
        member = st.text_input("Membership number")
        copy = st.text_input("Accession number")
        if st.form_submit_button("Issue book"):
            attempt(circulation.issue, url, member, copy, user["id"])
    st.subheader("Active loans")
    loans = circulation.active_loans(url)
    st.dataframe(loans)
    if loans:
        with st.form("close", clear_on_submit=True):
            loan = st.selectbox("Loan", loans, format_func=lambda r:
                                f"{r['accession_no']} - {r['title']} ({r['name']})")
            outcome = st.radio("Outcome", ["good", "damaged", "lost"], horizontal=True)
            amount = st.number_input("Damage or replacement charge (₹)", min_value=0.0)
            reason = st.text_input("Reason for charge")
            if st.form_submit_button("Close loan"):
                attempt(circulation.close_loan, url, loan["id"], outcome, user["id"], amount, reason)


def charges_page(url, user):
    st.title("Charges")
    charges = circulation.unpaid_charges(url)
    st.dataframe(charges)
    if not charges:
        return
    charge = st.selectbox("Charge", charges, format_func=lambda r:
                          f"{r['name']} - {r['title']} - ₹{r['amount']} ({r['type']})")
    if st.button("Mark paid"):
        attempt(circulation.pay, url, charge["id"], user["id"])
    if user["role"] == "admin":
        reason = st.text_input("Waiver reason")
        if st.button("Waive"):
            attempt(circulation.waive, url, charge["id"], user["id"], reason)


def reports_page(url):
    st.title("Reports")
    overdue, history, charges = st.tabs(["Overdue", "History", "Charges"])
    with charges:
        st.dataframe(circulation.all_charges(url))
    with overdue:
        st.dataframe([r for r in circulation.active_loans(url) if r["due_date"] < circulation.today()])
    with history:
        text = st.text_input("Search member or title")
        st.dataframe(admin.history(url, text))


def admin_page(url, user):
    if user["role"] != "admin":
        st.error("Admin access only.")
        return
    st.title("Admin")
    current = admin.get_settings(url)
    with st.form("settings"):
        days = st.number_input("Loan period (days)", min_value=1, value=current["loan_days"])
        rate = st.number_input("Fine per day (₹)", min_value=0.0, value=float(current["fine_rate"]))
        if st.form_submit_button("Save settings"):
            attempt(admin.save_settings, url, user["id"], days, rate)
    with st.form("staff", clear_on_submit=True):
        name = st.text_input("Librarian username")
        password = st.text_input("Temporary password", type="password")
        if st.form_submit_button("Create librarian"):
            attempt(admin.add_librarian, url, user["id"], name, password)
    staff = admin.staff(url)
    st.dataframe(staff)
    person = st.selectbox("Manage account", staff, format_func=lambda r: r["username"])
    new = st.text_input("New password", type="password")
    if st.button("Reset password"):
        attempt(admin.reset_password, url, user["id"], person["id"], new)
    if st.button("Deactivate" if person["active"] else "Reactivate"):
        attempt(admin.set_staff_active, url, user["id"], person["id"], not person["active"])
