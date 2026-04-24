# build_index.py
# Script to read sample_data files, parse them, translate, embed and store into SQLite DB.
# This version is now idempotent, meaning it's safe to run multiple times.

import os
from parser import parse_case_text
from model import LegalSearchModel
from db import init_db, add_case, Case

DATA_DIR = 'sample_data'
DB_PATH = 'data/cases.db'

def read_sample_files():
    files = [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR) if f.endswith('.txt')]
    return files

def main():
    os.makedirs('data', exist_ok=True)
    engine, Session = init_db(DB_PATH)
    session = Session()

    model = LegalSearchModel()

    files = read_sample_files()
    for fp in sorted(files):
        with open(fp, 'r', encoding='utf-8') as f:
            raw = f.read()
        
        parsed = parse_case_text(raw)
        lang = os.path.basename(fp).split('_')[-1].split('.')[0]
        parsed['language'] = lang
        parsed['text'] = parsed.get('full_text')

        # --- IDEMPOTENCY CHECK ---
        # Check if a case with this exact original text and language already exists
        # to prevent creating duplicates if this script is run more than once.
        existing_case = session.query(Case).filter_by(text=parsed['text'], language=lang).first()
        if existing_case:
            print(f'Skipping already indexed: {parsed.get("title")[:60]} ({lang})')
            continue
        # -------------------------

        # translate into English for indexing
        parsed['translated_text'] = model.translate_to_en(parsed['text'], src=lang)
        
        # embed translated text
        emb = model.embed([parsed['translated_text']])[0]
        parsed['embedding'] = emb
        
        # jurisdiction default heuristic
        if not parsed.get('jurisdiction'):
            parsed['jurisdiction'] = parsed.get('court') or 'India'
            
        add_case(session, parsed)
        print(f'Indexed {parsed.get("title")[:60]} ({lang})')

    print('Indexing complete.')

if __name__ == '__main__':
    main()
