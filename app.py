from flask import Flask, render_template, request, redirect, session, jsonify, url_for, abort
import sqlite3
from datetime import datetime
from functools import wraps

DB = 'users.db'

app = Flask(__name__, template_folder='terminal')
app.secret_key = "secret123"


# ---------- DATABASE ----------
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            password TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            score INTEGER NOT NULL,
            max_score INTEGER NOT NULL,
            band TEXT NOT NULL,
            taken_at TEXT NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()


init_db()


def count_admins():
    conn = get_db()
    n = conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
    conn.close()
    return n


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if 'admin' not in session:
            return redirect(url_for('admin_login'))
        return view(*args, **kwargs)
    return wrapped


# ---------- STUDENT ROUTES ----------
@app.route('/')
def home():
    if 'user' in session:
        return redirect('/dashboard')
    return redirect('/login')


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''

        if not username or not password:
            error = "Please enter both username and password."
        else:
            conn = get_db()
            user = conn.execute(
                "SELECT * FROM users WHERE username=? AND password=?",
                (username, password)
            ).fetchone()
            conn.close()

            if user:
                session['user'] = username
                return redirect('/dashboard')
            error = "Invalid username or password."

    return render_template('login.html', error=error)


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''

        if not username or not password:
            error = "Please enter a username and password."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        else:
            conn = get_db()
            exists = conn.execute(
                "SELECT 1 FROM users WHERE username=?", (username,)
            ).fetchone()
            if exists:
                error = "That username is already taken. Try another."
                conn.close()
            else:
                conn.execute(
                    "INSERT INTO users (username, password) VALUES (?, ?)",
                    (username, password)
                )
                conn.commit()
                conn.close()
                return redirect('/login')

    return render_template('register.html', error=error)


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')

    conn = get_db()
    rows = conn.execute(
        "SELECT score, max_score, band, taken_at FROM scores "
        "WHERE username=? ORDER BY id DESC LIMIT 5",
        (session['user'],)
    ).fetchall()
    conn.close()
    history = [dict(r) for r in rows]

    return render_template('dashboard.html', user=session['user'], history=history)


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')


@app.context_processor
def inject_user():
    return {'user': session.get('user'), 'admin_email': session.get('admin')}


@app.route('/assessment')
def assessment():
    return render_template('assessment.html')


@app.route('/save_score', methods=['POST'])
def save_score():
    if 'user' not in session:
        return jsonify({'ok': False, 'error': 'not-logged-in'}), 401

    data = request.get_json(silent=True) or {}
    try:
        score = int(data['score'])
        max_score = int(data['max'])
        band = str(data.get('band', ''))[:40]
    except (KeyError, ValueError, TypeError):
        return jsonify({'ok': False, 'error': 'bad-payload'}), 400

    conn = get_db()
    conn.execute(
        "INSERT INTO scores (username, score, max_score, band, taken_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (session['user'], score, max_score, band,
         datetime.now().strftime('%Y-%m-%d %H:%M'))
    )
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


@app.route('/coping')
def coping():
    return render_template('coping.html')


@app.route('/time')
def time_page():
    return render_template('time.html')


@app.route('/help')
def help_page():
    return render_template('help.html')


@app.route('/about')
def about():
    return render_template('about.html')


# ---------- ADMIN ROUTES ----------
@app.route('/admin/setup', methods=['GET', 'POST'])
def admin_setup():
    # Only allow bootstrap when no admin exists.
    if count_admins() > 0:
        return redirect(url_for('admin_login'))

    error = None
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        phone = (request.form.get('phone') or '').strip()
        password = request.form.get('password') or ''
        confirm = request.form.get('confirm') or ''

        if not email or '@' not in email:
            error = "Enter a valid email address."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif password != confirm:
            error = "Passwords do not match."
        else:
            conn = get_db()
            conn.execute(
                "INSERT INTO admins (email, phone, password, created_at) VALUES (?, ?, ?, ?)",
                (email, phone, password, datetime.now().strftime('%Y-%m-%d %H:%M'))
            )
            conn.commit()
            conn.close()
            session['admin'] = email
            return redirect(url_for('admin_dashboard'))

    return render_template('admin_setup.html', error=error)


@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    # If no admin exists, route user to setup first.
    if count_admins() == 0:
        return redirect(url_for('admin_setup'))

    error = None
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        password = request.form.get('password') or ''

        if not email or not password:
            error = "Enter email and password."
        else:
            conn = get_db()
            row = conn.execute(
                "SELECT * FROM admins WHERE email=? AND password=?",
                (email, password)
            ).fetchone()
            conn.close()
            if row:
                session['admin'] = email
                return redirect(url_for('admin_dashboard'))
            error = "Invalid email or password."

    return render_template('admin_login.html', error=error)


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('admin_login'))


@app.route('/admin')
@admin_required
def admin_dashboard():
    conn = get_db()
    users = conn.execute(
        "SELECT id, username FROM users ORDER BY id DESC"
    ).fetchall()
    scores = conn.execute(
        "SELECT id, username, score, max_score, band, taken_at FROM scores ORDER BY id DESC LIMIT 50"
    ).fetchall()
    stats = {
        'users': conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        'scores': conn.execute("SELECT COUNT(*) FROM scores").fetchone()[0],
        'admins': conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0],
    }
    avg_row = conn.execute(
        "SELECT AVG(1.0 * score / max_score) FROM scores"
    ).fetchone()
    conn.close()

    avg_pct = avg_row[0]
    stats['avg_pct'] = round(avg_pct * 100, 1) if avg_pct is not None else None

    return render_template(
        'admin_dashboard.html',
        users=[dict(r) for r in users],
        scores=[dict(r) for r in scores],
        stats=stats,
    )


@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    conn = get_db()
    row = conn.execute("SELECT username FROM users WHERE id=?", (user_id,)).fetchone()
    if row:
        username = row['username']
        conn.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.execute("DELETE FROM scores WHERE username=?", (username,))
        conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/scores/<int:score_id>/delete', methods=['POST'])
@admin_required
def admin_delete_score(score_id):
    conn = get_db()
    conn.execute("DELETE FROM scores WHERE id=?", (score_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/admins', methods=['GET', 'POST'])
@admin_required
def admin_manage():
    error = None
    notice = None

    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        phone = (request.form.get('phone') or '').strip()
        password = request.form.get('password') or ''

        if not email or '@' not in email:
            error = "Enter a valid email address."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        else:
            conn = get_db()
            try:
                conn.execute(
                    "INSERT INTO admins (email, phone, password, created_at) VALUES (?, ?, ?, ?)",
                    (email, phone, password, datetime.now().strftime('%Y-%m-%d %H:%M'))
                )
                conn.commit()
                notice = "Admin added."
            except sqlite3.IntegrityError:
                error = "An admin with that email already exists."
            conn.close()

    conn = get_db()
    rows = conn.execute(
        "SELECT id, email, phone, created_at FROM admins ORDER BY id ASC"
    ).fetchall()
    conn.close()

    return render_template(
        'admin_admins.html',
        admins=[dict(r) for r in rows],
        error=error,
        notice=notice,
    )


@app.route('/admin/admins/<int:admin_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_edit(admin_id):
    conn = get_db()
    row = conn.execute(
        "SELECT id, email, phone FROM admins WHERE id=?", (admin_id,)
    ).fetchone()
    if not row:
        conn.close()
        abort(404)
    admin_row = dict(row)

    error = None
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        phone = (request.form.get('phone') or '').strip()
        password = request.form.get('password') or ''

        if not email or '@' not in email:
            error = "Enter a valid email address."
        else:
            try:
                if password:
                    if len(password) < 6:
                        error = "Password must be at least 6 characters."
                    else:
                        conn.execute(
                            "UPDATE admins SET email=?, phone=?, password=? WHERE id=?",
                            (email, phone, password, admin_id),
                        )
                else:
                    conn.execute(
                        "UPDATE admins SET email=?, phone=? WHERE id=?",
                        (email, phone, admin_id),
                    )
                if not error:
                    conn.commit()
                    # If the logged-in admin updated their own email, keep session in sync.
                    if session.get('admin') == admin_row['email']:
                        session['admin'] = email
                    conn.close()
                    return redirect(url_for('admin_manage'))
            except sqlite3.IntegrityError:
                error = "Another admin already uses that email."

    conn.close()
    return render_template('admin_edit_admin.html', admin=admin_row, error=error)


@app.route('/admin/admins/<int:admin_id>/delete', methods=['POST'])
@admin_required
def admin_delete(admin_id):
    conn = get_db()
    row = conn.execute("SELECT email FROM admins WHERE id=?", (admin_id,)).fetchone()
    if not row:
        conn.close()
        return redirect(url_for('admin_manage'))

    target_email = row['email']
    total = conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]

    # Guardrails: don't leave the system without an admin, and don't let
    # someone delete the account they are currently logged in as.
    if total <= 1:
        conn.close()
        return redirect(url_for('admin_manage'))
    if target_email == session.get('admin'):
        conn.close()
        return redirect(url_for('admin_manage'))

    conn.execute("DELETE FROM admins WHERE id=?", (admin_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_manage'))


if __name__ == '__main__':
    app.run(debug=True)
