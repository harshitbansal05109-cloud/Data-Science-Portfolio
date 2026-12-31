# Smart Campus Management System
A beginner-friendly KRMU BCA major-project prototype using Python Flask, SQLite, HTML and CSS.

## Features
- Student registration and login
- Student dashboard
- Submit campus complaints and receive a ticket number
- Track complaint status
- Admin dashboard with complaint statistics
- Admin can update complaint status
- Admin can publish notices and campus events

## Run on your laptop
1. Install Python 3.10 or newer.
2. Extract this ZIP and open the extracted folder in VS Code.
3. Open Terminal in this folder.
4. Create and activate a virtual environment (optional but recommended):
   - Windows: `py -m venv venv`
   - Windows PowerShell: `venv\\Scripts\\Activate.ps1`
5. Install dependencies: `pip install -r requirements.txt`
6. Start: `python app.py`
7. Open `http://127.0.0.1:5000` in your browser.

## Demo accounts
- Admin: `admin@campus.demo` / `admin123`
- Student: `student@campus.demo` / `student123`

Change demo passwords and SECRET_KEY before any real deployment. The sample data is for demonstration only.

## Suggested demonstration
1. Log in as the demo student.
2. Submit a complaint under Facilities / IT / Transport / Other.
3. Log out and sign in as admin.
4. Update the complaint status to In Progress or Resolved.
5. Publish a notice and add an event.
6. Log back in as student and show the updated status and notice.

## Project scope and limitations
This is an academic prototype, not an official K.R. Mangalam University service. It does not connect to university systems or real student records. Before any real deployment, add CSRF protection, stronger validation, secure secret management, HTTPS, backups, role administration and university approval.
