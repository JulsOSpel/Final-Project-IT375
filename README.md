## **Track:** B (secure the insecure baseline)

SecureNotes is a Python (Flask) application that features two role types: a user and an administrator. This repository starts off from the course baseline intentionally vulnerable to attacks and fixes the identified security weaknesses. Findings and their remedies are described in my report.

> Run this only on your own computer. Do not deploy it, expose it to the internet, or put real data in it.

## Run it

1. Install Python 3.10 or newer.
2. In this folder, run:
   ```
   pip install -r requirements.txt
   python app.py
   ```
3. Open http://127.0.0.1:5000

The database (`securenotes.db`) is created automatically on first run.

## Test accounts (made up)

| Username | Password   | Role  |
|----------|------------|-------|
| admin    | admin123   | admin |
| alice    | password1  | user  |

## What the app does
Users created via Register form require username of 3 to 32 alphanumeric symbols (dots, dashes or underscores are allowed) and password with length of 12 to 128 characters.

- Register and log in
- Add and view your own notes
- Search note titles
- Admin page listing all users

## Security scan

Semgrep (Python and Flask rules) detected 30 findings in the baseline code and 0 in this project version.
