# Library Management System

## Overview
A comprehensive web-based Library Management System built with Flask (Python), SQLite, HTML, CSS (Bootstrap 5), and JavaScript. The system features role-based access control with separate interfaces for Librarians (administrators) and Students.

## Project Status
**Current State:** Fully functional MVP completed on November 19, 2025
- All core features implemented and tested
- Database initialized with default admin account
- Responsive UI with Bootstrap 5
- Complete CRUD operations for books, students, and book issues

## Recent Changes (November 19, 2025)
- Created Flask backend with authentication system
- Implemented SQLite database with 4 tables (users, books, students, issued_books)
- Built 13 HTML templates with Bootstrap 5 styling
- Added custom CSS for enhanced UI/UX
- Implemented JavaScript for form validation and interactivity
- Set up Flask workflow running on port 5000
- Default admin account created (username: admin, password: admin123)
- **Added CSRF protection using Flask-WTF** to secure all POST forms against cross-site request forgery attacks
- **Implemented automatic student record creation during signup** - when students self-register, both a user account and student record are created atomically, linked via username/roll_number
- **Enhanced return book inventory handling** - gracefully caps book availability at total quantity while completing returns, preventing inventory corruption with warning notifications
- **Verified production-ready deployment** - all critical security and functionality requirements met

## Features

### 1. User Authentication
- Secure login and signup system
- Password hashing using Werkzeug
- Role-based access control (Librarian vs Student)
- Session management with Flask-Login
- CSRF protection on all forms using Flask-WTF

### 2. Librarian Dashboard
- Statistics overview (total books, available books, issued books, students)
- Quick action buttons for common tasks
- Full access to all management features

### 3. Student Dashboard
- View available books
- Check personal issued books status
- See due dates and current status

### 4. Book Management (Librarian Only)
- Add new books (title, author, category, ISBN, quantity)
- Edit existing books
- Delete books (only if not currently issued)
- Search books by title, author, category, or ISBN
- Automatic availability tracking

### 5. Student Management (Librarian Only)
- Add new students (name, roll number, department, email)
- Edit student information
- Delete students (only if no active book issues)
- Search students by name or roll number

### 6. Issue & Return System (Librarian Only)
- Issue books to students with customizable due dates (default: 14 days)
- Automatic book quantity updates
- Return books with automatic fine calculation
- Fine: Rs. 5 per day for overdue books
- View all issued books with current status and fines

### 7. Search Functionality
- Books: Search by title, author, category, ISBN
- Students: Search by name, roll number
- Real-time search capability

### 8. Database (SQLite)
Tables:
- **users**: User authentication (id, username, password, role)
- **books**: Book inventory (id, title, author, category, isbn, quantity, available)
- **students**: Student records (id, name, roll_number, department, email)
- **issued_books**: Book issues (id, book_id, student_id, issue_date, due_date, return_date, fine, status)

## Project Architecture

### Backend (Flask)
- `main.py`: Main Flask application with all routes and business logic
- SQLite database with ORM-style queries
- Flask-Login for session management
- Role-based access decorators

### Frontend
**Templates (templates/):**
- `base.html`: Base template with navbar and sidebar
- `login.html`, `signup.html`: Authentication pages
- `librarian_dashboard.html`, `student_dashboard.html`: Role-specific dashboards
- `books.html`, `add_book.html`, `edit_book.html`: Book management
- `students.html`, `add_student.html`, `edit_student.html`: Student management
- `issue_book.html`, `issued_books.html`: Issue/return functionality

**Static Files:**
- `static/css/style.css`: Custom styling with animations and responsive design
- `static/js/script.js`: Interactive features, form validation, auto-dismiss alerts

### Technology Stack
- **Backend**: Python 3.11, Flask, Flask-Login, Flask-WTF
- **Database**: SQLite3
- **Frontend**: HTML5, Bootstrap 5, Font Awesome icons
- **JavaScript**: Vanilla JS with Bootstrap components
- **Security**: Werkzeug password hashing, Flask-WTF CSRF protection

## Running the Application

### Default Credentials
- **Admin/Librarian**
  - Username: `admin`
  - Password: `admin123`

### Starting the Server
```bash
python main.py
```
The application runs on `http://0.0.0.0:5000`

### Creating Student Accounts
Students can:
1. Use the signup page to create their own accounts
2. Be added by librarians through the student management system

## File Structure
```
.
├── main.py                 # Flask application
├── library.db              # SQLite database (auto-created)
├── templates/              # HTML templates
│   ├── base.html
│   ├── login.html
│   ├── signup.html
│   ├── librarian_dashboard.html
│   ├── student_dashboard.html
│   ├── books.html
│   ├── add_book.html
│   ├── edit_book.html
│   ├── students.html
│   ├── add_student.html
│   ├── edit_student.html
│   ├── issue_book.html
│   └── issued_books.html
├── static/
│   ├── css/
│   │   └── style.css       # Custom CSS
│   └── js/
│       └── script.js       # JavaScript
└── replit.md              # This file
```

## User Preferences
- Clean, professional UI with Bootstrap 5
- Comprehensive comments in code
- Responsive design for all devices
- Flash messages for user feedback
- Form validation on both client and server side

## Security Features
- Password hashing (not stored in plain text)
- Role-based access control
- **CSRF protection via Flask-WTF on all forms**
- Session management with secure cookies
- SQL injection prevention through parameterized queries
- Environment-based secret key management (SESSION_SECRET)

## Future Enhancements (Not in Current MVP)
- Email notifications for due dates
- Book reservation system
- Advanced reporting and analytics
- Export functionality (PDF/Excel)
- Book cover image uploads
- Multi-library support
- Email verification for signups
- Password reset functionality

## Notes
- The application uses Flask's development server (suitable for Replit)
- Database is automatically initialized on first run
- Fine calculation: Rs. 5 per day after due date
- Default loan period: 14 days (customizable when issuing)
- Books cannot be deleted if currently issued
- Students cannot be deleted if they have active book issues
