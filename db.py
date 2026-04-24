# db.py
# Simple SQLite-based storage using SQLAlchemy to store cases and embeddings.
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, sessionmaker
import io
import numpy as np
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

Base = declarative_base()

# --- UPDATED: User Model with More Details ---
class User(UserMixin, Base):
    __tablename__ = 'users'
    id = sa.Column(sa.Integer, primary_key=True)
    username = sa.Column(sa.String(64), index=True, unique=True)
    email = sa.Column(sa.String(120), index=True, unique=True)
    first_name = sa.Column(sa.String(64))
    last_name = sa.Column(sa.String(64))
    password_hash = sa.Column(sa.String(256))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'
# -------------------------------------------


class Case(Base):
    __tablename__ = 'cases'
    id = sa.Column(sa.Integer, primary_key=True)
    title = sa.Column(sa.Text)
    date = sa.Column(sa.Text)
    court = sa.Column(sa.Text)
    jurisdiction = sa.Column(sa.Text)
    language = sa.Column(sa.String(10))
    text = sa.Column(sa.Text)
    translated_text = sa.Column(sa.Text)
    decision = sa.Column(sa.Text)
    embedding = sa.Column(sa.LargeBinary)

    def get_embedding(self):
        if self.embedding:
            bio = io.BytesIO(self.embedding)
            bio.seek(0)
            return np.load(bio)
        return None

    def set_embedding(self, arr: np.ndarray):
        bio = io.BytesIO()
        np.save(bio, arr)
        self.embedding = bio.getvalue()

def init_db(db_path='data/cases.db'):
    engine = sa.create_engine(f'sqlite:///{db_path}', echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return engine, Session

def add_case(session, case_dict):
    c = Case(
        title=case_dict.get('title'),
        date=case_dict.get('date'),
        court=case_dict.get('court'),
        jurisdiction=case_dict.get('jurisdiction'),
        language=case_dict.get('language'),
        text=case_dict.get('text'),
        translated_text=case_dict.get('translated_text'),
        decision=case_dict.get('decision')
    )
    if case_dict.get('embedding') is not None:
        c.set_embedding(case_dict['embedding'])
    session.add(c)
    session.commit()
    return c.id

def get_all_cases(session):
    return session.query(Case).all()

def get_case_by_id(session, case_id):
    return session.query(Case).filter(Case.id == case_id).first()
