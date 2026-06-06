from flask import Flask, request, redirect, render_template, jsonify
try:
    from flask_sqlalchemy import SQLAlchemy
except ImportError:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import scoped_session, sessionmaker, declarative_base

    class SQLAlchemy:
        def __init__(self, app=None):
            self.app = None
            self.engine = None
            self.session_factory = None
            self.Model = declarative_base()
            if app is not None:
                self.init_app(app)

        def init_app(self, app):
            self.app = app
            self.engine = create_engine(app.config['SQLALCHEMY_DATABASE_URI'], connect_args={"check_same_thread": False})
            self.session_factory = scoped_session(sessionmaker(bind=self.engine))

        @property
        def session(self):
            return self.session_factory

        def create_all(self):
            self.Model.metadata.create_all(self.engine)

import random
import string

app = Flask(__name__)

# SQLite database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///urls.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Database model for URLs
class URL(db.Model):
    __tablename__ = 'url'
    id = db.Column(db.Integer, primary_key=True)
    long_url = db.Column(db.String(500), nullable=False)
    short_code = db.Column(db.String(10), unique=True, nullable=False)
    clicks = db.Column(db.Integer, default=0)

# Create database tables
with app.app_context():
    db.create_all()

# Function to generate random short code
def generate_short_code():
    characters = string.ascii_letters + string.digits
    code = ''.join(random.choices(characters, k=6))
    return code

# Home page - show form
@app.route('/')
def home():
    return render_template('index.html')

# API endpoint to shorten URL
@app.route('/shorten', methods=['POST'])
def shorten_url():
    data = request.get_json()
    long_url = data.get('long_url')
    
    if not long_url:
        return jsonify({'error': 'URL is required'}), 400
    
    # Check if URL already exists
    existing_url = URL.query.filter_by(long_url=long_url).first()
    if existing_url:
        return jsonify({
            'short_url': f"http://127.0.0.1:5000/{existing_url.short_code}",
            'short_code': existing_url.short_code
        })
    
    # Create new short URL
    short_code = generate_short_code()
    new_url = URL(long_url=long_url, short_code=short_code)
    db.session.add(new_url)
    db.session.commit()
    
    return jsonify({
        'short_url': f"http://127.0.0.1:5000/{short_code}",
        'short_code': short_code
    })

# Redirect endpoint - when someone visits the short URL
@app.route('/<short_code>')
def redirect_to_url(short_code):
    url_entry = URL.query.filter_by(short_code=short_code).first_or_404()
    url_entry.clicks += 1
    db.session.commit()
    return redirect(url_entry.long_url)

# API endpoint to get stats (bonus)
@app.route('/stats/<short_code>')
def get_stats(short_code):
    url_entry = URL.query.filter_by(short_code=short_code).first_or_404()
    return jsonify({
        'long_url': url_entry.long_url,
        'short_code': url_entry.short_code,
        'clicks': url_entry.clicks
    })

if __name__ == '__main__':
    app.run(debug=True)