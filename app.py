# app.py
# Flask application serving a tiny UI for semantic legal search.

import os
from flask import Flask, render_template, request, jsonify, flash, redirect, url_for
from flask_login import LoginManager, current_user, login_user, logout_user, login_required
from urllib.parse import urlsplit

from db import init_db, Case, User  # Import User model
from model import LegalSearchModel
from sqlalchemy import text

# --- Configuration & Initialization ---
RELEVANCE_THRESHOLD = 0.25
app = Flask(__name__)
app.config['SECRET_KEY'] = 'a-very-secret-key-that-you-should-change' 
os.makedirs('data', exist_ok=True)
engine, Session = init_db('data/cases.db')
model = LegalSearchModel()

# --- Flask-Login Setup ---
login_manager = LoginManager(app)
login_manager.login_view = 'login' 

@login_manager.user_loader
def load_user(user_id):
    with Session() as session:
        return session.get(User, int(user_id))

# --- Authentication Routes ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        with Session() as session:
            user = session.query(User).filter_by(username=username).first()
        
        if user is None or not user.check_password(password):
            flash('Invalid username or password')
            return redirect(url_for('login'))
        
        login_user(user, remember=True)
        next_page = request.args.get('next')
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('index')
        return redirect(next_page)
        
    return render_template('login.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')

        # --- NEW: Server-side validation for all fields ---
        if not all([username, password, email, first_name, last_name]):
            flash('All fields are required.')
            return redirect(url_for('register'))
        # -------------------------------------------------
        
        with Session() as session:
            if session.query(User).filter_by(username=username).first():
                flash('Username already taken. Please choose another.')
                return redirect(url_for('register'))
            if session.query(User).filter_by(email=email).first():
                flash('Email address already registered.')
                return redirect(url_for('register'))
            
            user = User(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name
            )
            user.set_password(password)
            session.add(user)
            session.commit()
        
        flash('Congratulations, you are now a registered user!')
        return redirect(url_for('login'))
        
    return render_template('register.html')

# --- Protected Application Routes ---
@app.route('/', methods=['GET'])
@login_required
def index():
    with Session() as session:
        rows = session.execute(
            text('SELECT DISTINCT jurisdiction FROM cases ORDER BY jurisdiction')
        ).fetchall()
        jurisdictions = [r[0] for r in rows if r[0]]

    languages = [('en', 'English'), ('hi', 'Hindi'), ('mr', 'Marathi')]
    return render_template(
        'index.html', jurisdictions=jurisdictions, languages=languages
    )

@app.route('/search', methods=['POST'])
@login_required
def search():
    q = request.form.get('query', '')
    jurisdiction = request.form.get('jurisdiction') or None
    lang = request.form.get('language') or None

    if not q:
        return render_template('results.html', query=q, results=[], jurisdiction=jurisdiction)

    with Session() as session:
        query_builder = session.query(Case)
        if jurisdiction:
            query_builder = query_builder.filter(Case.jurisdiction == jurisdiction)
        cases_to_search = query_builder.all()

    raw_results = model.search(q, cases_to_search, top_k=50)
    
    deduplicated_results = []
    seen_content_keys = set()
    for case, score in raw_results:
        unique_key = (case.translated_text or "").strip()
        if unique_key and unique_key not in seen_content_keys:
            deduplicated_results.append((case, score))
            seen_content_keys.add(unique_key)
    
    final_results = [(case, score) for case, score in deduplicated_results if score >= RELEVANCE_THRESHOLD]

    out = []
    for case, score in final_results[:20]:
        item = {
            'id': case.id, 'title': case.title, 'court': case.court,
            'jurisdiction': case.jurisdiction, 'language': case.language,
            'snippet': (case.text or '')[:500], 'score': round(float(score), 4)
        }
        if lang and case.language != lang:
            english_title = model.translate_to_en(case.title, src=case.language)
            english_text = case.translated_text or ''
            if lang == 'en':
                item['title'] = english_title
                item['snippet'] = english_text[:500]
                item['language'] = f"{case.language} (viewed in English)"
            elif lang == 'hi':
                item['title'] = model.translate_from_en(english_title, dest='hi')
                item['snippet'] = model.translate_from_en(english_text, dest='hi')[:500]
                item['language'] = f"{case.language} (viewed in Hindi)"
            elif lang == 'mr':
                item['title'] = model.translate_from_en(english_title, dest='mr')
                item['snippet'] = model.translate_from_en(english_text, dest='mr')[:500]
                item['language'] = f"{case.language} (viewed in Marathi)"
        out.append(item)

    return render_template(
        'results.html', query=q, results=out,
        jurisdiction=jurisdiction, search_lang=lang
    )

@app.route('/case/<int:case_id>')
@login_required
def case_view(case_id):
    with Session() as session:
        case = session.get(Case, case_id)
    if not case:
        return 'Case not found', 404

    view_lang = request.args.get('lang', case.language)
    display_content = {'title': case.title, 'text': case.text, 'lang_name': 'Original'}

    if view_lang != case.language:
        if view_lang == 'en':
            display_content['title'] = model.translate_to_en(case.title, src=case.language)
            display_content['text'] = case.translated_text
            display_content['lang_name'] = 'English'
        elif view_lang == 'hi':
            english_title = model.translate_to_en(case.title, src=case.language)
            display_content['title'] = model.translate_from_en(english_title, dest='hi')
            display_content['text'] = model.translate_from_en(case.translated_text, dest='hi')
            display_content['lang_name'] = 'Hindi'
        elif view_lang == 'mr':
            english_title = model.translate_to_en(case.title, src=case.language)
            display_content['title'] = model.translate_from_en(english_title, dest='mr')
            display_content['text'] = model.translate_from_en(case.translated_text, dest='mr')
            display_content['lang_name'] = 'Marathi'

    available_languages = [
        {'code': case.language, 'name': 'Original'}, {'code': 'en', 'name': 'English'},
        {'code': 'hi', 'name': 'Hindi'}, {'code': 'mr', 'name': 'Marathi'}
    ]

    return render_template(
        'case.html', case=case, display=display_content,
        available_languages=available_languages, current_lang=view_lang
    )

if __name__ == '__main__':
    app.run(debug=True)
