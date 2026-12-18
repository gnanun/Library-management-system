# Library Management System

Streamlit + PostgreSQL. Roles: Admin and Librarian.

## Run locally
    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    cp .streamlit/secrets.example.toml .streamlit/secrets.toml   # then edit it
    streamlit run app.py

The first Admin is created from the secrets when the database has no users.
Change that password after the first login.

## Deploy
1. Push this folder to GitHub. Never commit `.streamlit/secrets.toml`.
2. Create a Neon project in a US region and copy its connection string.
3. In Streamlit Community Cloud create an app from the repository with main file `app.py`.
4. Paste the three values from the example file into the app's Secrets.

## Backup and restore
    pg_dump -Fc "$DATABASE_URL" -f library.dump
    pg_restore --clean --if-exists --no-owner -d "$DATABASE_URL" library.dump

## Tests
Use a disposable database: the tests erase it.

    pip install -r requirements-dev.txt
    TEST_DATABASE_URL=postgresql://... python -m pytest
