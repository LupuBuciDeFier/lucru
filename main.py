import os
import functools
from flask import Flask, request, redirect, url_for, jsonify, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import uuid

app = Flask(__name__)

# --- CONFIGURARE ---
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'baze_date.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static/uploads')
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload
app.secret_key = os.environ.get('SECRET_KEY', 'schimba-asta-in-productie-' + str(uuid.uuid4()))

# Parola admin — schimb-o în producție!
ADMIN_PASSWORD_HASH = generate_password_hash(os.environ.get('ADMIN_PASSWORD', 'admin1234'))

db = SQLAlchemy(app)


# --- MODELE BAZĂ DE DATE ---
class Lucrare(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    imagine = db.Column(db.String(200), nullable=False)
    imagine_inainte = db.Column(db.String(200), nullable=True)  # opțional: poza "înainte"
    descriere = db.Column(db.String(500), nullable=True)
    locatie = db.Column(db.String(100), nullable=True)
    data_lucrare = db.Column(db.String(50), nullable=True)
    likes = db.Column(db.Integer, default=0)
    dislikes = db.Column(db.Integer, default=0)
    creat_la = db.Column(db.DateTime, default=datetime.utcnow)


if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

with app.app_context():
    db.create_all()
    # Auto-migrate: add new columns to existing DB without losing data
    import sqlite3

    conn = sqlite3.connect(os.path.join(BASE_DIR, 'baze_date.db'))
    cur = conn.cursor()
    existing_cols = [row[1] for row in cur.execute("PRAGMA table_info(lucrare)")]
    migrations = [
        ("imagine_inainte", "VARCHAR(200)"),
        ("locatie", "VARCHAR(100)"),
        ("data_lucrare", "VARCHAR(50)"),
        ("creat_la", "DATETIME"),
    ]
    for col, col_type in migrations:
        if col not in existing_cols:
            cur.execute(f"ALTER TABLE lucrare ADD COLUMN {col} {col_type}")
    conn.commit()
    conn.close()


# --- HELPERS ---
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def login_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('Trebuie să te autentifici.', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)

    return decorated


def save_file(file_obj):
    """Salvează fișierul cu un nume unic pentru a evita suprascrierile."""
    ext = file_obj.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    file_obj.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    return filename


# --- CSS GLOBAL ---
STIL_CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@300;400;500;600&display=swap');

  :root {
    --bg: #181818;
    --surface: #222222;
    --surface2: #2c2c2c;
    --border: #383838;
    --text: #F0EBE3;
    --muted: #888;
    --accent: #E8621A;
    --accent-dark: #c44e0f;
    --green: #2ecc71;
    --red: #e74c3c;
    --radius: 12px;
    --shadow: 0 4px 24px rgba(0,0,0,0.4);
  }

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Inter', sans-serif;
    font-size: 15px;
    line-height: 1.6;
    min-height: 100vh;
  }

  /* ---- HEADER ---- */
  header {
    position: sticky;
    top: 0;
    z-index: 100;
    background: rgba(24,24,24,0.92);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
    padding: 0 24px;
  }
  .header-inner {
    max-width: 1200px;
    margin: 0 auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 64px;
    gap: 16px;
  }
  .brand {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 26px;
    letter-spacing: 1px;
    color: var(--text);
    text-decoration: none;
    flex-shrink: 0;
  }
  .brand span { color: var(--accent); }
  .header-cta {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .btn {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 9px 18px;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 500;
    text-decoration: none;
    cursor: pointer;
    border: none;
    transition: all 0.15s ease;
  }
  .btn-primary { background: var(--accent); color: #fff; }
  .btn-primary:hover { background: var(--accent-dark); }
  .btn-ghost { background: var(--surface2); color: var(--text); border: 1px solid var(--border); }
  .btn-ghost:hover { background: var(--border); }
  .btn-danger { background: var(--red); color: #fff; }
  .btn-danger:hover { opacity: 0.85; }

  /* ---- HERO ---- */
  .hero {
    background: linear-gradient(135deg, #1a1a1a 0%, #2a2010 50%, #1a1a1a 100%);
    border-bottom: 3px solid var(--accent);
    padding: 56px 24px;
    position: relative;
    overflow: hidden;
  }
  .hero::before {
    content: '';
    position: absolute;
    inset: 0;
    background: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23E8621A' fill-opacity='0.04'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
    opacity: 0.5;
  }
  .hero-inner { max-width: 1200px; margin: 0 auto; position: relative; }
  .hero h1 {
    font-family: 'Bebas Neue', sans-serif;
    font-size: clamp(40px, 6vw, 72px);
    letter-spacing: 2px;
    line-height: 1;
    margin-bottom: 12px;
  }
  .hero h1 span { color: var(--accent); }
  .hero p { color: #aaa; font-size: 16px; margin-bottom: 8px; }
  .hero-contact {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 28px;
  }
  .contact-chip {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 100px;
    padding: 8px 16px;
    font-size: 14px;
    font-weight: 500;
    color: var(--text);
    text-decoration: none;
    transition: border-color 0.15s;
  }
  .contact-chip:hover { border-color: var(--accent); }
  .contact-chip i { color: var(--accent); }
  .stats-row {
    display: flex;
    gap: 32px;
    margin-top: 36px;
    flex-wrap: wrap;
  }
  .stat { text-align: center; }
  .stat-num {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 36px;
    color: var(--accent);
    line-height: 1;
  }
  .stat-label { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.5px; }

  /* ---- GALERIE ---- */
  main { max-width: 1200px; margin: 0 auto; padding: 40px 24px; }
  .section-title {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 28px;
    letter-spacing: 1px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .section-title::after {
    content: '';
    flex: 1;
    height: 1px;
    background: var(--border);
  }
  .galerie {
    columns: 3 280px;
    gap: 16px;
  }
  .card {
    break-inside: avoid;
    background: var(--surface);
    border-radius: var(--radius);
    border: 1px solid var(--border);
    overflow: hidden;
    margin-bottom: 16px;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
  }
  .card:hover { transform: translateY(-3px); box-shadow: var(--shadow); }

  /* Before/After hover reveal */
  .card-img-wrap {
    position: relative;
    overflow: hidden;
    background: var(--surface2);
  }
  .card-img-wrap img {
    width: 100%;
    display: block;
    object-fit: cover;
    transition: opacity 0.3s ease;
  }
  .img-after { position: absolute; inset: 0; opacity: 0; }
  .card-img-wrap:hover .img-before { opacity: 0; }
  .card-img-wrap:hover .img-after { opacity: 1; }
  .img-badge {
    position: absolute;
    top: 10px;
    left: 10px;
    background: rgba(0,0,0,0.7);
    color: #fff;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 4px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    pointer-events: none;
  }
  .card-body { padding: 14px 16px; }
  .card-desc { font-size: 14px; color: var(--text); margin-bottom: 6px; }
  .card-meta {
    display: flex;
    gap: 12px;
    font-size: 12px;
    color: var(--muted);
  }
  .card-meta i { color: var(--accent); }
  .card-actions {
    display: flex;
    border-top: 1px solid var(--border);
  }
  .btn-vote {
    flex: 1;
    background: none;
    border: none;
    color: var(--muted);
    padding: 12px;
    cursor: pointer;
    font-size: 14px;
    font-family: 'Inter', sans-serif;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: all 0.15s;
  }
  .btn-vote:hover { background: var(--surface2); }
  .btn-vote.voted-like { color: var(--green); }
  .btn-vote.voted-dislike { color: var(--red); }
  .btn-vote + .btn-vote { border-left: 1px solid var(--border); }

  .empty-state {
    text-align: center;
    padding: 80px 24px;
    color: var(--muted);
  }
  .empty-state i { font-size: 48px; margin-bottom: 16px; color: var(--border); }

  /* ---- TOAST ---- */
  #toast-container {
    position: fixed;
    bottom: 24px;
    right: 24px;
    z-index: 9999;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .toast {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 18px;
    font-size: 14px;
    box-shadow: var(--shadow);
    animation: slideIn 0.3s ease;
    display: flex;
    align-items: center;
    gap: 10px;
    max-width: 320px;
  }
  .toast.success { border-left: 3px solid var(--green); }
  .toast.error { border-left: 3px solid var(--red); }
  @keyframes slideIn {
    from { transform: translateX(100%); opacity: 0; }
    to { transform: translateX(0); opacity: 1; }
  }

  /* ---- ADMIN ---- */
  .admin-wrap { max-width: 800px; margin: 0 auto; padding: 40px 24px; }
  .admin-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 28px;
    margin-bottom: 24px;
  }
  .admin-card h2 { font-family: 'Bebas Neue', sans-serif; font-size: 24px; margin-bottom: 20px; }
  label { display: block; font-size: 13px; color: var(--muted); margin-bottom: 6px; font-weight: 500; }
  .form-group { margin-bottom: 16px; }
  input[type=text], input[type=password], textarea, input[type=file] {
    width: 100%;
    padding: 10px 14px;
    background: var(--surface2);
    border: 1px solid var(--border);
    color: var(--text);
    border-radius: 8px;
    font-size: 14px;
    font-family: 'Inter', sans-serif;
    transition: border-color 0.15s;
    outline: none;
  }
  input:focus, textarea:focus { border-color: var(--accent); }
  textarea { resize: vertical; min-height: 80px; }
  .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }

  .admin-lista { display: flex; flex-direction: column; gap: 10px; }
  .admin-item {
    display: flex;
    align-items: center;
    gap: 14px;
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px;
  }
  .admin-item img { width: 56px; height: 56px; object-fit: cover; border-radius: 8px; flex-shrink: 0; }
  .admin-item-info { flex: 1; min-width: 0; }
  .admin-item-info strong { display: block; font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .admin-item-info span { font-size: 12px; color: var(--muted); }
  .vote-badge { font-size: 12px; color: var(--muted); }

  .flash-msg {
    padding: 12px 16px;
    border-radius: 8px;
    margin-bottom: 20px;
    font-size: 14px;
    font-weight: 500;
  }
  .flash-success { background: rgba(46,204,113,0.1); border: 1px solid rgba(46,204,113,0.3); color: var(--green); }
  .flash-error { background: rgba(231,76,60,0.1); border: 1px solid rgba(231,76,60,0.3); color: var(--red); }

  /* ---- FOOTER ---- */
  footer {
    border-top: 1px solid var(--border);
    padding: 24px;
    text-align: center;
    color: var(--muted);
    font-size: 13px;
  }
  footer a { color: var(--accent); text-decoration: none; }

  @media (max-width: 600px) {
    .form-row { grid-template-columns: 1fr; }
    .hero { padding: 36px 16px; }
    .header-inner { padding: 0; }
    .stats-row { gap: 20px; }
    main { padding: 24px 16px; }
  }
</style>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
"""

SCRIPT_VOTE = """
<script>
const votes = JSON.parse(localStorage.getItem('mmvp_votes') || '{}');

document.querySelectorAll('.btn-vote').forEach(btn => {
  const id = btn.dataset.id;
  const type = btn.dataset.type;
  if (votes[id] === type) {
    btn.classList.add('voted-' + type);
  }
});

function trimiteVot(id, tip) {
  if (votes[id]) {
    showToast('Ai votat deja la această lucrare!', 'error');
    return;
  }
  fetch('/vot/' + id + '/' + tip, { method: 'POST' })
    .then(r => r.json())
    .then(data => {
      document.getElementById('like-' + id).textContent = data.likes;
      document.getElementById('dislike-' + id).textContent = data.dislikes;
      votes[id] = tip;
      localStorage.setItem('mmvp_votes', JSON.stringify(votes));
      document.querySelector(`.btn-vote[data-id="${id}"][data-type="${tip}"]`).classList.add('voted-' + tip);
      showToast(tip === 'like' ? '👍 Mulțumim pentru apreciere!' : '👎 Feedback notat!', 'success');
    })
    .catch(() => showToast('Eroare de rețea. Încearcă din nou.', 'error'));
}

function showToast(msg, type='success') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    document.body.appendChild(container);
  }
  const t = document.createElement('div');
  t.className = 'toast ' + type;
  t.innerHTML = `<i class="fa-solid ${type === 'success' ? 'fa-circle-check' : 'fa-circle-xmark'}"></i> ${msg}`;
  container.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}
</script>
"""


# --- HELPERS HTML ---
def base_html(title, content, extra_script=""):
    return f"""<!DOCTYPE html>
<html lang="ro">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Masinski Malter Velika Plana — Tencuieli mecanizate profesionale. Lucrări de calitate în toată Europa.">
  <title>{title}</title>
  {STIL_CSS}
</head>
<body>
  <header>
    <div class="header-inner">
      <a href="/" class="brand">Masinski<span>Malter</span></a>
      <div class="header-cta">
        <a href="tel:+31693936366" class="btn btn-ghost" style="display:none" id="header-phone">
          <i class="fa-solid fa-phone" style="color:var(--accent)"></i>
          <span>+31 69 393 6366</span>
        </a>
        <a href="https://wa.me/31693936366" target="_blank" class="btn btn-primary">
          <i class="fa-brands fa-whatsapp"></i> WhatsApp
        </a>
      </div>
    </div>
  </header>
  {content}
  <footer>
    <p>© 2025 Masinski Malter Velika Plana · <a href="tel:+31693936366">+31 69 393 6366</a> · 
    <a href="/admin/login" style="color:var(--muted)">Admin</a></p>
  </footer>
  <div id="toast-container"></div>
  {SCRIPT_VOTE}
  {extra_script}
  <script>
    // Arată numărul de telefon pe desktop
    if (window.innerWidth > 640) document.getElementById('header-phone').style.display = 'inline-flex';
  </script>
</body>
</html>"""


# --- RUTE ---

@app.route('/')
def index():
    lucrari = Lucrare.query.order_by(Lucrare.creat_la.desc()).all()
    total_likes = sum(l.likes for l in lucrari)

    # Carduri galerie
    cards = ""
    for l in lucrari:
        img_url = url_for('static', filename='uploads/' + l.imagine)
        before_url = url_for('static', filename='uploads/' + l.imagine_inainte) if l.imagine_inainte else None

        if before_url:
            img_block = f"""
            <div class="card-img-wrap">
              <img class="img-before" src="{before_url}" loading="lazy" alt="Înainte">
              <img class="img-after" src="{img_url}" loading="lazy" alt="După">
              <span class="img-badge">Hover: Înainte → După</span>
            </div>"""
        else:
            img_block = f"""
            <div class="card-img-wrap">
              <img src="{img_url}" loading="lazy" alt="{l.descriere or 'Lucrare'}">
            </div>"""

        meta_parts = []
        if l.locatie:
            meta_parts.append(f'<span><i class="fa-solid fa-location-dot"></i> {l.locatie}</span>')
        if l.data_lucrare:
            meta_parts.append(f'<span><i class="fa-regular fa-calendar"></i> {l.data_lucrare}</span>')
        meta_html = f'<div class="card-meta">{"".join(meta_parts)}</div>' if meta_parts else ''

        cards += f"""
        <div class="card">
          {img_block}
          <div class="card-body">
            {f'<p class="card-desc">{l.descriere}</p>' if l.descriere else ''}
            {meta_html}
          </div>
          <div class="card-actions">
            <button class="btn-vote" data-id="{l.id}" data-type="like" onclick="trimiteVot({l.id}, 'like')">
              <i class="fa-regular fa-thumbs-up"></i>
              <span id="like-{l.id}">{l.likes}</span>
            </button>
            <button class="btn-vote" data-id="{l.id}" data-type="dislike" onclick="trimiteVot({l.id}, 'dislike')">
              <i class="fa-regular fa-thumbs-down"></i>
              <span id="dislike-{l.id}">{l.dislikes}</span>
            </button>
          </div>
        </div>"""

    if not cards:
        cards = """
        <div class="empty-state" style="grid-column:1/-1">
          <i class="fa-regular fa-image"></i>
          <p>Lucrările vor apărea curând. Revino!</p>
        </div>"""

    content = f"""
    <div class="hero">
      <div class="hero-inner">
        <p style="color:var(--accent);font-size:13px;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;font-weight:600">
          <i class="fa-solid fa-trowel"></i> Tencuieli Mecanizate Profesionale
        </p>
        <h1>Masinski Malter<br><span>Velika Plana</span></h1>
        <p style="margin-top:10px">Masinsko malterisanje · Calitate garantată · Europa</p>
        <div class="hero-contact">
          <a href="https://wa.me/31693936366" class="contact-chip" target="_blank">
            <i class="fa-brands fa-whatsapp"></i> WhatsApp — Răspuns rapid
          </a>
          <a href="tel:+31693936366" class="contact-chip">
            <i class="fa-solid fa-phone"></i> +31 69 393 6366
          </a>
        </div>
        <div class="stats-row">
          <div class="stat">
            <div class="stat-num">{len(lucrari)}</div>
            <div class="stat-label">Lucrări</div>
          </div>
          <div class="stat">
            <div class="stat-num">{total_likes}</div>
            <div class="stat-label">Aprecieri</div>
          </div>
          <div class="stat">
            <div class="stat-num">10+</div>
            <div class="stat-label">Ani experiență</div>
          </div>
        </div>
      </div>
    </div>

    <main>
      <div class="section-title">Lucrările Noastre</div>
      <div class="galerie">
        {cards}
      </div>
    </main>"""

    return base_html("Masinski Malter Velika Plana", content)


# --- LOGIN ADMIN ---
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    error = ""
    if request.method == 'POST':
        parola = request.form.get('parola', '')
        if check_password_hash(ADMIN_PASSWORD_HASH, parola):
            session['admin_logged_in'] = True
            return redirect(url_for('admin'))
        error = "Parolă incorectă."

    form = f"""
    <div style="min-height:80vh;display:flex;align-items:center;justify-content:center;padding:24px">
      <div style="width:100%;max-width:380px">
        <div style="text-align:center;margin-bottom:32px">
          <div style="font-family:'Bebas Neue',sans-serif;font-size:32px;margin-bottom:4px">
            Masinski<span style="color:var(--accent)">Malter</span>
          </div>
          <p style="color:var(--muted);font-size:14px">Panou Administrator</p>
        </div>
        <div class="admin-card">
          {'<div class="flash-msg flash-error"><i class="fa-solid fa-circle-xmark"></i> ' + error + '</div>' if error else ''}
          <form method="POST">
            <div class="form-group">
              <label>Parolă</label>
              <input type="password" name="parola" placeholder="••••••••" autofocus required>
            </div>
            <button type="submit" class="btn btn-primary" style="width:100%;justify-content:center;padding:12px">
              <i class="fa-solid fa-right-to-bracket"></i> Intră în panou
            </button>
          </form>
        </div>
      </div>
    </div>"""

    return base_html("Login Admin", form)


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))


# --- PANOU ADMIN ---
@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin():
    mesaje = []

    if request.method == 'POST':
        file = request.files.get('file')
        file_inainte = request.files.get('file_inainte')
        descriere = request.form.get('descriere', '').strip()
        locatie = request.form.get('locatie', '').strip()
        data_lucrare = request.form.get('data_lucrare', '').strip()

        if not file or not allowed_file(file.filename):
            mesaje.append(('error', 'Fișier invalid. Acceptăm: PNG, JPG, JPEG, GIF, WEBP.'))
        else:
            filename = save_file(file)
            filename_inainte = save_file(file_inainte) if file_inainte and allowed_file(file_inainte.filename) else None

            noua = Lucrare(
                imagine=filename,
                imagine_inainte=filename_inainte,
                descriere=descriere or None,
                locatie=locatie or None,
                data_lucrare=data_lucrare or None,
            )
            db.session.add(noua)
            db.session.commit()
            mesaje.append(('success', 'Lucrarea a fost adăugată cu succes!'))

    lucrari = Lucrare.query.order_by(Lucrare.creat_la.desc()).all()

    flash_html = ""
    for tip, msg in mesaje:
        icon = "fa-circle-check" if tip == "success" else "fa-circle-xmark"
        flash_html += f'<div class="flash-msg flash-{tip}"><i class="fa-solid {icon}"></i> {msg}</div>'

    # Lista lucrări
    lista_html = ""
    for l in lucrari:
        img_url = url_for('static', filename='uploads/' + l.imagine)
        meta = " · ".join(filter(None, [l.locatie, l.data_lucrare]))
        lista_html += f"""
        <div class="admin-item">
          <img src="{img_url}" alt="">
          <div class="admin-item-info">
            <strong>{l.descriere or 'Fără descriere'}</strong>
            <span>{meta or 'Fără detalii suplimentare'}</span>
            <div class="vote-badge" style="margin-top:4px">
              👍 {l.likes} &nbsp; 👎 {l.dislikes}
              {'&nbsp;·&nbsp;<i class="fa-solid fa-layer-group" style="color:var(--accent)"></i> Are poză înainte' if l.imagine_inainte else ''}
            </div>
          </div>
          <form method="POST" action="/admin/sterge/{l.id}" onsubmit="return confirm('Ștergi această lucrare definitiv?')">
            <button type="submit" class="btn btn-danger" style="font-size:13px;padding:7px 12px">
              <i class="fa-solid fa-trash"></i>
            </button>
          </form>
        </div>"""

    content = f"""
    <div class="admin-wrap">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:24px;flex-wrap:wrap;gap:12px">
        <div>
          <div style="font-family:'Bebas Neue',sans-serif;font-size:28px">Panou Administrator</div>
          <p style="color:var(--muted);font-size:13px">{len(lucrari)} lucrări în baza de date</p>
        </div>
        <div style="display:flex;gap:8px">
          <a href="/" class="btn btn-ghost"><i class="fa-solid fa-arrow-left"></i> Site</a>
          <a href="/admin/logout" class="btn btn-ghost"><i class="fa-solid fa-right-from-bracket"></i> Ieși</a>
        </div>
      </div>

      {flash_html}

      <div class="admin-card">
        <h2><i class="fa-solid fa-plus" style="color:var(--accent);margin-right:8px"></i>Adaugă Lucrare Nouă</h2>
        <form method="POST" enctype="multipart/form-data">
          <div class="form-group">
            <label>Poza principală (după lucrare) *</label>
            <input type="file" name="file" accept="image/*" required>
          </div>
          <div class="form-group">
            <label>Poza înainte de lucrare (opțional — activează efectul hover)</label>
            <input type="file" name="file_inainte" accept="image/*">
          </div>
          <div class="form-group">
            <label>Descriere lucrare</label>
            <textarea name="descriere" placeholder="Ex: Tencuială mecanizată sufragerie + hol, 3 camere"></textarea>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>Locație</label>
              <input type="text" name="locatie" placeholder="Ex: Rotterdam, NL">
            </div>
            <div class="form-group">
              <label>Data lucrării</label>
              <input type="text" name="data_lucrare" placeholder="Ex: Iulie 2025">
            </div>
          </div>
          <button type="submit" class="btn btn-primary" style="width:100%;justify-content:center;padding:12px">
            <i class="fa-solid fa-cloud-arrow-up"></i> Publică pe site
          </button>
        </form>
      </div>

      <div class="admin-card">
        <h2><i class="fa-solid fa-images" style="color:var(--accent);margin-right:8px"></i>Gestionare Lucrări</h2>
        {f'<div class="admin-lista">{lista_html}</div>' if lista_html else '<p style="color:var(--muted);font-size:14px">Nu ai lucrări încărcate încă.</p>'}
      </div>
    </div>"""

    return base_html("Admin — Masinski Malter", content)


@app.route('/admin/sterge/<int:id>', methods=['POST'])
@login_required
def sterge_lucrare(id):
    lucrare = Lucrare.query.get_or_404(id)
    for img in [lucrare.imagine, lucrare.imagine_inainte]:
        if img:
            try:
                os.remove(os.path.join(app.config['UPLOAD_FOLDER'], img))
            except OSError:
                pass
    db.session.delete(lucrare)
    db.session.commit()
    return redirect(url_for('admin'))


@app.route('/vot/<int:id>/<string:tip_vot>', methods=['POST'])
def vot(id, tip_vot):
    lucrare = Lucrare.query.get_or_404(id)
    if tip_vot == 'like':
        lucrare.likes += 1
    elif tip_vot == 'dislike':
        lucrare.dislikes += 1
    else:
        return jsonify({'error': 'Tip vot invalid'}), 400
    db.session.commit()
    return jsonify({'likes': lucrare.likes, 'dislikes': lucrare.dislikes})


if __name__ == '__main__':
    app.run(debug=True)