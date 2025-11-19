"""
Library Management System - Flask Backend
A complete library management system with role-based access control
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
import os

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'dev-secret-key-change-in-production')

# Initialize CSRF Protection
csrf = CSRFProtect(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Database configuration
DATABASE = 'library.db'

# User class for Flask-Login
class User(UserMixin):
    def __init__(self, id, username, role):
        self.id = id
        self.username = username
        self.role = role

# Database helper functions
def get_db():
    """Create database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with tables and default admin user"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create books table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT NOT NULL,
            isbn TEXT UNIQUE NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            available INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create students table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_number TEXT UNIQUE NOT NULL,
            department TEXT NOT NULL,
            email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create issued_books table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS issued_books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            issue_date DATE NOT NULL,
            due_date DATE NOT NULL,
            return_date DATE,
            fine REAL DEFAULT 0,
            status TEXT DEFAULT 'issued',
            FOREIGN KEY (book_id) REFERENCES books (id),
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    ''')
    
    # Create default librarian account (username: admin, password: admin123)
    try:
        hashed_password = generate_password_hash('admin123')
        cursor.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                      ('admin', hashed_password, 'librarian'))
    except sqlite3.IntegrityError:
        pass  # Admin already exists
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

@login_manager.user_loader
def load_user(user_id):
    """Load user for Flask-Login"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, role FROM users WHERE id = ?', (user_id,))
    user_data = cursor.fetchone()
    conn.close()
    
    if user_data:
        return User(user_data['id'], user_data['username'], user_data['role'])
    return None

# Role-based access decorator
def role_required(role):
    """Decorator to restrict access based on user role"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role != role:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Routes - Authentication
@app.route('/')
def index():
    """Home page - redirect to login or dashboard"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page and authentication"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data and check_password_hash(user_data['password'], password):
            user = User(user_data['id'], user_data['username'], user_data['role'])
            login_user(user)
            flash(f'Welcome back, {username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Signup page for new student accounts"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('signup.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('signup.html')
        
        hashed_password = generate_password_hash(password)
        
        try:
            conn = get_db()
            cursor = conn.cursor()
            # Create user account
            cursor.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                          (username, hashed_password, 'student'))
            
            # Automatically create a basic student record linked by username
            # Librarian can update these details later
            cursor.execute('''
                INSERT INTO students (name, roll_number, department, email)
                VALUES (?, ?, ?, ?)
            ''', (username, username, 'To be updated', f'{username}@library.local'))
            
            conn.commit()
            conn.close()
            
            flash('Account created successfully! Please login. Note: Ask librarian to update your student details.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists.', 'danger')
    
    return render_template('signup.html')

@app.route('/logout')
@login_required
def logout():
    """Logout current user"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

# Routes - Dashboard
@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard - different views for librarian and student"""
    conn = get_db()
    cursor = conn.cursor()
    
    if current_user.role == 'librarian':
        # Get statistics for librarian dashboard
        cursor.execute('SELECT COUNT(*) as count FROM books')
        total_books = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM students')
        total_students = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM issued_books WHERE status = 'issued'")
        total_issued = cursor.fetchone()['count']
        
        cursor.execute('SELECT SUM(available) as count FROM books')
        available_books = cursor.fetchone()['count'] or 0
        
        conn.close()
        return render_template('librarian_dashboard.html', 
                             total_books=total_books,
                             total_students=total_students,
                             total_issued=total_issued,
                             available_books=available_books)
    else:
        # Student dashboard - show available books and issue status
        cursor.execute('SELECT * FROM books WHERE available > 0')
        books = cursor.fetchall()
        
        # Get issued books for students (need to match student record to user)
        # First find student by username (assuming student email or roll number matches username)
        cursor.execute('SELECT id FROM students WHERE email LIKE ? OR roll_number = ?', 
                      (f'%{current_user.username}%', current_user.username))
        student = cursor.fetchone()
        
        issued_books_with_status = []
        if student:
            cursor.execute('''
                SELECT ib.*, b.title, b.author 
                FROM issued_books ib
                JOIN books b ON ib.book_id = b.id
                WHERE ib.student_id = ? AND ib.status = 'issued'
            ''', (student['id'],))
            issued = cursor.fetchall()
            
            # Calculate status and fine for each issued book
            current_date = datetime.now().date()
            for record in issued:
                record_dict = dict(record)
                due_date = datetime.strptime(record['due_date'], '%Y-%m-%d').date()
                
                if current_date > due_date:
                    days_late = (current_date - due_date).days
                    record_dict['is_overdue'] = True
                    record_dict['current_fine'] = days_late * 5
                else:
                    record_dict['is_overdue'] = False
                    record_dict['current_fine'] = 0
                
                issued_books_with_status.append(record_dict)
        
        conn.close()
        return render_template('student_dashboard.html', 
                             books=books,
                             issued_books=issued_books_with_status,
                             today=datetime.now().date())

# Routes - Book Management (Librarian only)
@app.route('/books')
@login_required
@role_required('librarian')
def books():
    """View all books"""
    search_query = request.args.get('search', '')
    
    conn = get_db()
    cursor = conn.cursor()
    
    if search_query:
        cursor.execute('''
            SELECT * FROM books 
            WHERE title LIKE ? OR author LIKE ? OR category LIKE ? OR isbn LIKE ?
        ''', (f'%{search_query}%', f'%{search_query}%', f'%{search_query}%', f'%{search_query}%'))
    else:
        cursor.execute('SELECT * FROM books ORDER BY title')
    
    books = cursor.fetchall()
    conn.close()
    
    return render_template('books.html', books=books, search_query=search_query)

@app.route('/books/add', methods=['GET', 'POST'])
@login_required
@role_required('librarian')
def add_book():
    """Add new book"""
    if request.method == 'POST':
        title = request.form.get('title')
        author = request.form.get('author')
        category = request.form.get('category')
        isbn = request.form.get('isbn')
        quantity = int(request.form.get('quantity', 0))
        
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO books (title, author, category, isbn, quantity, available)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (title, author, category, isbn, quantity, quantity))
            conn.commit()
            conn.close()
            
            flash(f'Book "{title}" added successfully!', 'success')
            return redirect(url_for('books'))
        except sqlite3.IntegrityError:
            flash('A book with this ISBN already exists.', 'danger')
    
    return render_template('add_book.html')

@app.route('/books/edit/<int:book_id>', methods=['GET', 'POST'])
@login_required
@role_required('librarian')
def edit_book(book_id):
    """Edit existing book"""
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        title = request.form.get('title')
        author = request.form.get('author')
        category = request.form.get('category')
        isbn = request.form.get('isbn')
        quantity = int(request.form.get('quantity', 0))
        
        # Calculate new available quantity
        cursor.execute('SELECT quantity, available FROM books WHERE id = ?', (book_id,))
        old_data = cursor.fetchone()
        old_quantity = old_data['quantity']
        old_available = old_data['available']
        
        # Adjust available based on quantity change
        quantity_diff = quantity - old_quantity
        new_available = old_available + quantity_diff
        
        if new_available < 0:
            flash('Cannot reduce quantity below currently issued books.', 'danger')
            conn.close()
            return redirect(url_for('edit_book', book_id=book_id))
        
        cursor.execute('''
            UPDATE books 
            SET title = ?, author = ?, category = ?, isbn = ?, quantity = ?, available = ?
            WHERE id = ?
        ''', (title, author, category, isbn, quantity, new_available, book_id))
        conn.commit()
        conn.close()
        
        flash(f'Book "{title}" updated successfully!', 'success')
        return redirect(url_for('books'))
    
    cursor.execute('SELECT * FROM books WHERE id = ?', (book_id,))
    book = cursor.fetchone()
    conn.close()
    
    if not book:
        flash('Book not found.', 'danger')
        return redirect(url_for('books'))
    
    return render_template('edit_book.html', book=book)

@app.route('/books/delete/<int:book_id>', methods=['POST'])
@login_required
@role_required('librarian')
def delete_book(book_id):
    """Delete book"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if book is currently issued
    cursor.execute("SELECT COUNT(*) as count FROM issued_books WHERE book_id = ? AND status = 'issued'", (book_id,))
    if cursor.fetchone()['count'] > 0:
        flash('Cannot delete book that is currently issued.', 'danger')
        conn.close()
        return redirect(url_for('books'))
    
    cursor.execute('DELETE FROM books WHERE id = ?', (book_id,))
    conn.commit()
    conn.close()
    
    flash('Book deleted successfully!', 'success')
    return redirect(url_for('books'))

# Routes - Student Management (Librarian only)
@app.route('/students')
@login_required
@role_required('librarian')
def students():
    """View all students"""
    search_query = request.args.get('search', '')
    
    conn = get_db()
    cursor = conn.cursor()
    
    if search_query:
        cursor.execute('''
            SELECT * FROM students 
            WHERE name LIKE ? OR roll_number LIKE ?
        ''', (f'%{search_query}%', f'%{search_query}%'))
    else:
        cursor.execute('SELECT * FROM students ORDER BY name')
    
    students = cursor.fetchall()
    conn.close()
    
    return render_template('students.html', students=students, search_query=search_query)

@app.route('/students/add', methods=['GET', 'POST'])
@login_required
@role_required('librarian')
def add_student():
    """Add new student"""
    if request.method == 'POST':
        name = request.form.get('name')
        roll_number = request.form.get('roll_number')
        department = request.form.get('department')
        email = request.form.get('email')
        
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO students (name, roll_number, department, email)
                VALUES (?, ?, ?, ?)
            ''', (name, roll_number, department, email))
            conn.commit()
            conn.close()
            
            flash(f'Student "{name}" added successfully!', 'success')
            return redirect(url_for('students'))
        except sqlite3.IntegrityError:
            flash('A student with this roll number already exists.', 'danger')
    
    return render_template('add_student.html')

@app.route('/students/edit/<int:student_id>', methods=['GET', 'POST'])
@login_required
@role_required('librarian')
def edit_student(student_id):
    """Edit existing student"""
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        name = request.form.get('name')
        roll_number = request.form.get('roll_number')
        department = request.form.get('department')
        email = request.form.get('email')
        
        cursor.execute('''
            UPDATE students 
            SET name = ?, roll_number = ?, department = ?, email = ?
            WHERE id = ?
        ''', (name, roll_number, department, email, student_id))
        conn.commit()
        conn.close()
        
        flash(f'Student "{name}" updated successfully!', 'success')
        return redirect(url_for('students'))
    
    cursor.execute('SELECT * FROM students WHERE id = ?', (student_id,))
    student = cursor.fetchone()
    conn.close()
    
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('students'))
    
    return render_template('edit_student.html', student=student)

@app.route('/students/delete/<int:student_id>', methods=['POST'])
@login_required
@role_required('librarian')
def delete_student(student_id):
    """Delete student"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if student has issued books
    cursor.execute("SELECT COUNT(*) as count FROM issued_books WHERE student_id = ? AND status = 'issued'", (student_id,))
    if cursor.fetchone()['count'] > 0:
        flash('Cannot delete student with currently issued books.', 'danger')
        conn.close()
        return redirect(url_for('students'))
    
    cursor.execute('DELETE FROM students WHERE id = ?', (student_id,))
    conn.commit()
    conn.close()
    
    flash('Student deleted successfully!', 'success')
    return redirect(url_for('students'))

# Routes - Issue & Return Books (Librarian only)
@app.route('/issue', methods=['GET', 'POST'])
@login_required
@role_required('librarian')
def issue_book():
    """Issue book to student"""
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        book_id = int(request.form.get('book_id'))
        student_id = int(request.form.get('student_id'))
        days = int(request.form.get('days', 14))
        
        # Check if book is available
        cursor.execute('SELECT available FROM books WHERE id = ?', (book_id,))
        book = cursor.fetchone()
        
        if not book or book['available'] <= 0:
            flash('Book is not available for issue.', 'danger')
            conn.close()
            return redirect(url_for('issue_book'))
        
        # Issue the book
        issue_date = datetime.now().date()
        due_date = issue_date + timedelta(days=days)
        
        cursor.execute('''
            INSERT INTO issued_books (book_id, student_id, issue_date, due_date, status)
            VALUES (?, ?, ?, ?, 'issued')
        ''', (book_id, student_id, issue_date, due_date))
        
        # Update book availability
        cursor.execute('UPDATE books SET available = available - 1 WHERE id = ?', (book_id,))
        
        conn.commit()
        conn.close()
        
        flash('Book issued successfully!', 'success')
        return redirect(url_for('issued_books'))
    
    # Get available books and students for the form
    cursor.execute('SELECT * FROM books WHERE available > 0 ORDER BY title')
    books = cursor.fetchall()
    
    cursor.execute('SELECT * FROM students ORDER BY name')
    students = cursor.fetchall()
    
    conn.close()
    
    return render_template('issue_book.html', books=books, students=students)

@app.route('/return/<int:issue_id>', methods=['POST'])
@login_required
@role_required('librarian')
def return_book(issue_id):
    """Return issued book and calculate fine"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM issued_books WHERE id = ?', (issue_id,))
    issue = cursor.fetchone()
    
    if not issue or issue['status'] == 'returned':
        flash('Invalid return request.', 'danger')
        conn.close()
        return redirect(url_for('issued_books'))
    
    return_date = datetime.now().date()
    due_date = datetime.strptime(issue['due_date'], '%Y-%m-%d').date()
    
    # Calculate fine (Rs. 5 per day after due date)
    fine = 0
    if return_date > due_date:
        days_late = (return_date - due_date).days
        fine = days_late * 5
    
    # Get book details to ensure availability doesn't exceed quantity
    cursor.execute('SELECT quantity, available FROM books WHERE id = ?', (issue['book_id'],))
    book_data = cursor.fetchone()
    
    if not book_data:
        flash('Book not found in inventory.', 'danger')
        conn.close()
        return redirect(url_for('issued_books'))
    
    # Calculate new availability
    new_available = book_data['available'] + 1
    
    # Update issued_books record (always mark as returned)
    cursor.execute('''
        UPDATE issued_books 
        SET return_date = ?, fine = ?, status = 'returned'
        WHERE id = ?
    ''', (return_date, fine, issue_id))
    
    # Update book availability (cap at quantity to prevent inventory corruption)
    if new_available > book_data['quantity']:
        # Log warning but still complete the return
        new_available = book_data['quantity']
        flash(f'Book returned successfully! Warning: Inventory discrepancy detected (availability was already at maximum). Please verify book count.', 'warning')
    
    cursor.execute('UPDATE books SET available = ? WHERE id = ?', (new_available, issue['book_id']))
    
    conn.commit()
    conn.close()
    
    if fine > 0:
        flash(f'Book returned successfully! Fine: Rs. {fine}', 'warning')
    else:
        flash('Book returned successfully!', 'success')
    
    return redirect(url_for('issued_books'))

@app.route('/issued-books')
@login_required
@role_required('librarian')
def issued_books():
    """View all issued books"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT ib.*, b.title, b.author, b.isbn, s.name, s.roll_number
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.id
        JOIN students s ON ib.student_id = s.id
        ORDER BY ib.issue_date DESC
    ''')
    
    issued = cursor.fetchall()
    conn.close()
    
    # Calculate current fine for overdue books
    current_date = datetime.now().date()
    issued_with_fines = []
    
    for record in issued:
        record_dict = dict(record)
        if record['status'] == 'issued':
            due_date = datetime.strptime(record['due_date'], '%Y-%m-%d').date()
            if current_date > due_date:
                days_late = (current_date - due_date).days
                record_dict['current_fine'] = days_late * 5
            else:
                record_dict['current_fine'] = 0
        else:
            record_dict['current_fine'] = record['fine']
        
        issued_with_fines.append(record_dict)
    
    return render_template('issued_books.html', issued_books=issued_with_fines)

# Initialize database on first run
if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
