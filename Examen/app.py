from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import requests
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'  # Change this to a secure secret key
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///books.db'
db = SQLAlchemy(app)

GOOGLE_BOOKS_API_KEY = 'AIzaSyBSaAj3cblmcSgebimUHaukRcxA6aUr2bM'

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    reviews = db.relationship('Review', backref='user', lazy=True)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.String(120), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('books'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('Login successful!', 'success')
            return redirect(url_for('books'))
        flash('Invalid username or password', 'error')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return redirect(url_for('register'))
        
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful!', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/books')
def books():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    query = request.args.get('q', 'popular books')
    category = request.args.get('category', '')
    sort = request.args.get('sort', 'relevance')
    
    # Add category to query if selected
    if category:
        query = f'{query}+subject:{category}'
    
    # Build the API URL with parameters
    url = f'https://www.googleapis.com/books/v1/volumes?q={query}&orderBy={sort}&maxResults=40&key={GOOGLE_BOOKS_API_KEY}'
    
    response = requests.get(url)
    books = response.json().get('items', [])
    return render_template('books.html', books=books)

@app.route('/book/<book_id>')
def book_detail(book_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    url = f'https://www.googleapis.com/books/v1/volumes/{book_id}?key={GOOGLE_BOOKS_API_KEY}'
    response = requests.get(url)
    book = response.json()
    reviews = Review.query.filter_by(book_id=book_id).all()
    return render_template('book_detail.html', book=book, reviews=reviews)

@app.route('/review/<book_id>', methods=['POST'])
def add_review(book_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    rating = int(request.form['rating'])
    comment = request.form['comment']
    
    review = Review(
        book_id=book_id,
        rating=rating,
        comment=comment,
        user_id=session['user_id']
    )
    db.session.add(review)
    db.session.commit()
    
    flash('Review added successfully!', 'success')
    return redirect(url_for('book_detail', book_id=book_id))

if __name__ == '__main__':
    app.run(debug=True)