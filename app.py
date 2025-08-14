import os
import logging
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from image_generator import generate_book_cover_image, get_default_book_image

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")

DATABASE = 'library.db'

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def student_required(f):
    """Decorator to require student role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'student':
            flash('Student access required.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """Homepage"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html')
        
        conn = get_db_connection()
        user = conn.execute(
            'SELECT * FROM users WHERE username = ?', (username,)
        ).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            
            flash(f'Welcome back, {username}!', 'success')
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Student registration"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        
        # Validation
        if not username or not password or not confirm_password:
            flash('All fields are required.', 'error')
            return render_template('register.html')
        
        if len(username) < 3:
            flash('Username must be at least 3 characters long.', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')
        
        conn = get_db_connection()
        
        # Check if username already exists
        existing_user = conn.execute(
            'SELECT id FROM users WHERE username = ?', (username,)
        ).fetchone()
        
        if existing_user:
            flash('Username already exists. Please choose a different one.', 'error')
            conn.close()
            return render_template('register.html')
        
        # Create new student user
        password_hash = generate_password_hash(password)
        conn.execute(
            'INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
            (username, password_hash, 'student')
        )
        conn.commit()
        conn.close()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Admin dashboard"""
    conn = get_db_connection()
    
    # Get statistics
    total_books = conn.execute('SELECT COUNT(*) as count FROM books').fetchone()['count']
    total_students = conn.execute('SELECT COUNT(*) as count FROM users WHERE role = "student"').fetchone()['count']
    books_issued = conn.execute('SELECT COUNT(*) as count FROM transactions WHERE return_date IS NULL').fetchone()['count']
    
    conn.close()
    
    return render_template('admin_dashboard.html', 
                         total_books=total_books,
                         total_students=total_students,
                         books_issued=books_issued)

@app.route('/student/dashboard')
@student_required
def student_dashboard():
    """Student dashboard"""
    conn = get_db_connection()
    
    # Get user's borrowed books count
    borrowed_count = conn.execute(
        'SELECT COUNT(*) as count FROM transactions WHERE student_id = ? AND return_date IS NULL',
        (session['user_id'],)
    ).fetchone()['count']
    
    # Get available books count
    available_books = conn.execute('SELECT COUNT(*) as count FROM books WHERE quantity > 0').fetchone()['count']
    
    # Check for overdue books
    overdue_books = conn.execute(
        '''SELECT COUNT(*) as count FROM transactions 
           WHERE student_id = ? AND return_date IS NULL AND due_date < date('now')''',
        (session['user_id'],)
    ).fetchone()['count']
    
    conn.close()
    
    return render_template('student_dashboard.html',
                         borrowed_count=borrowed_count,
                         available_books=available_books,
                         overdue_books=overdue_books)

@app.route('/admin/add_book', methods=['GET', 'POST'])
@admin_required
def add_book():
    """Add new book with AI-generated cover image"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        author = request.form.get('author', '').strip()
        isbn = request.form.get('isbn', '').strip()
        quantity = request.form.get('quantity', '').strip()
        genre = request.form.get('genre', 'general').strip()
        
        # Validation
        if not all([title, author, isbn, quantity]):
            flash('All fields are required.', 'error')
            return render_template('add_book.html')
        
        try:
            quantity = int(quantity)
            if quantity < 1:
                flash('Quantity must be at least 1.', 'error')
                return render_template('add_book.html')
        except ValueError:
            flash('Quantity must be a valid number.', 'error')
            return render_template('add_book.html')
        
        conn = get_db_connection()
        
        # Check if ISBN already exists
        existing_book = conn.execute('SELECT id FROM books WHERE isbn = ?', (isbn,)).fetchone()
        if existing_book:
            flash('A book with this ISBN already exists.', 'error')
            conn.close()
            return render_template('add_book.html')
        
        # Generate AI book cover image
        flash('Generating beautiful book cover image...', 'info')
        image_url = generate_book_cover_image(title, author, genre)
        if not image_url:
            image_url = get_default_book_image()
        
        # Add book with image
        conn.execute(
            'INSERT INTO books (title, author, isbn, quantity, genre, image_url) VALUES (?, ?, ?, ?, ?, ?)',
            (title, author, isbn, quantity, genre, image_url)
        )
        conn.commit()
        conn.close()
        
        flash('Book added successfully with AI-generated cover!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('add_book.html')

@app.route('/admin/books')
@admin_required
def view_books():
    """View all books with search"""
    search = request.args.get('search', '').strip()
    
    conn = get_db_connection()
    
    if search:
        books = conn.execute(
            'SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY title',
            (f'%{search}%', f'%{search}%')
        ).fetchall()
    else:
        books = conn.execute('SELECT * FROM books ORDER BY title').fetchall()
    
    conn.close()
    
    return render_template('view_books.html', books=books, search=search)

@app.route('/admin/delete_book/<int:book_id>')
@admin_required
def delete_book(book_id):
    """Delete a book"""
    conn = get_db_connection()
    
    # Check if book is currently issued
    issued = conn.execute(
        'SELECT COUNT(*) as count FROM transactions WHERE book_id = ? AND return_date IS NULL',
        (book_id,)
    ).fetchone()['count']
    
    if issued > 0:
        flash('Cannot delete book that is currently issued to students.', 'error')
        conn.close()
        return redirect(url_for('view_books'))
    
    # Delete the book
    conn.execute('DELETE FROM books WHERE id = ?', (book_id,))
    conn.commit()
    conn.close()
    
    flash('Book deleted successfully!', 'success')
    return redirect(url_for('view_books'))

@app.route('/admin/issued_books')
@admin_required
def issued_books():
    """View all issued books"""
    conn = get_db_connection()
    
    issued = conn.execute(
        '''SELECT t.id, b.title, b.author, u.username, t.borrow_date, t.due_date,
                  CASE WHEN t.due_date < date('now') THEN 1 ELSE 0 END as is_overdue
           FROM transactions t
           JOIN books b ON t.book_id = b.id
           JOIN users u ON t.student_id = u.id
           WHERE t.return_date IS NULL
           ORDER BY t.due_date'''
    ).fetchall()
    
    conn.close()
    
    return render_template('issued_books.html', issued_books=issued)

@app.route('/student/books')
@student_required
def student_books():
    """View available books for students"""
    search = request.args.get('search', '').strip()
    
    conn = get_db_connection()
    
    if search:
        books = conn.execute(
            'SELECT * FROM books WHERE (title LIKE ? OR author LIKE ?) AND quantity > 0 ORDER BY title',
            (f'%{search}%', f'%{search}%')
        ).fetchall()
    else:
        books = conn.execute('SELECT * FROM books WHERE quantity > 0 ORDER BY title').fetchall()
    
    conn.close()
    
    return render_template('view_books.html', books=books, search=search, is_student=True)

@app.route('/student/borrow/<int:book_id>')
@student_required
def borrow_book(book_id):
    """Borrow a book"""
    conn = get_db_connection()
    
    # Check if book exists and is available
    book = conn.execute('SELECT * FROM books WHERE id = ? AND quantity > 0', (book_id,)).fetchone()
    if not book:
        flash('Book is not available for borrowing.', 'error')
        conn.close()
        return redirect(url_for('student_books'))
    
    # Check if student already has this book
    existing = conn.execute(
        'SELECT id FROM transactions WHERE book_id = ? AND student_id = ? AND return_date IS NULL',
        (book_id, session['user_id'])
    ).fetchone()
    
    if existing:
        flash('You have already borrowed this book.', 'error')
        conn.close()
        return redirect(url_for('student_books'))
    
    # Check student borrowing limit (max 3 books)
    current_borrowed = conn.execute(
        'SELECT COUNT(*) as count FROM transactions WHERE student_id = ? AND return_date IS NULL',
        (session['user_id'],)
    ).fetchone()['count']
    
    if current_borrowed >= 3:
        flash('You have reached the maximum borrowing limit of 3 books.', 'error')
        conn.close()
        return redirect(url_for('student_books'))
    
    # Borrow the book
    borrow_date = datetime.now().date()
    due_date = borrow_date + timedelta(days=14)
    
    conn.execute(
        'INSERT INTO transactions (book_id, student_id, borrow_date, due_date) VALUES (?, ?, ?, ?)',
        (book_id, session['user_id'], borrow_date, due_date)
    )
    
    # Update book quantity
    conn.execute('UPDATE books SET quantity = quantity - 1 WHERE id = ?', (book_id,))
    
    conn.commit()
    conn.close()
    
    flash(f'Book "{book["title"]}" borrowed successfully! Due date: {due_date}', 'success')
    return redirect(url_for('student_books'))

@app.route('/student/my_books')
@student_required
def my_books():
    """View student's borrowed books"""
    conn = get_db_connection()
    
    books = conn.execute(
        '''SELECT t.id, b.title, b.author, b.image_url, t.borrow_date, t.due_date,
                  CASE WHEN t.due_date < date('now') THEN 1 ELSE 0 END as is_overdue
           FROM transactions t
           JOIN books b ON t.book_id = b.id
           WHERE t.student_id = ? AND t.return_date IS NULL
           ORDER BY t.due_date''',
        (session['user_id'],)
    ).fetchall()
    
    conn.close()
    
    return render_template('my_books.html', books=books)

@app.route('/student/return/<int:transaction_id>')
@student_required
def return_book(transaction_id):
    """Return a borrowed book"""
    conn = get_db_connection()
    
    # Verify the transaction belongs to the current student
    transaction = conn.execute(
        'SELECT t.*, b.title FROM transactions t JOIN books b ON t.book_id = b.id WHERE t.id = ? AND t.student_id = ? AND t.return_date IS NULL',
        (transaction_id, session['user_id'])
    ).fetchone()
    
    if not transaction:
        flash('Invalid transaction or book already returned.', 'error')
        conn.close()
        return redirect(url_for('my_books'))
    
    # Return the book
    return_date = datetime.now().date()
    
    conn.execute('UPDATE transactions SET return_date = ? WHERE id = ?', (return_date, transaction_id))
    
    # Update book quantity
    conn.execute('UPDATE books SET quantity = quantity + 1 WHERE id = ?', (transaction['book_id'],))
    
    conn.commit()
    conn.close()
    
    flash(f'Book "{transaction["title"]}" returned successfully!', 'success')
    return redirect(url_for('my_books'))

if __name__ == '__main__':
    # Initialize database
    from init_db import init_database
    init_database()
    
    app.run(host='0.0.0.0', port=5000, debug=False)
