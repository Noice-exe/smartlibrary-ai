# Overview

This is a Flask-based Library Management System designed for college projects. The application provides role-based access for administrators and students to manage library operations including book inventory, borrowing, and returns. The system uses SQLite for data persistence and implements session-based authentication with separate dashboards for different user roles.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Backend Framework
- **Flask**: Chosen as the primary web framework for its simplicity and rapid development capabilities
- **SQLite**: Lightweight database solution ideal for small to medium-scale applications
- **Session-based Authentication**: Simple authentication mechanism using Flask sessions without complex JWT implementation

## Database Design
The system uses three core tables:
- **Users**: Stores user credentials and roles (admin/student)
- **Books**: Manages book inventory with title, author, ISBN, and quantity
- **Transactions**: Tracks borrowing/returning activities with due dates

## Role-Based Access Control
- **Admin Role**: Can add books, view all books, manage inventory, and monitor issued books
- **Student Role**: Can browse available books, borrow books, view personal borrowed books, and return books
- **Decorators**: `@login_required`, `@admin_required`, and `@student_required` enforce access control

## Business Logic
- **14-day borrowing period**: Automatic due date calculation
- **Quantity management**: Automatic inventory updates on borrow/return
- **Overdue tracking**: Visual indicators and alerts for overdue books
- **Search functionality**: Title and author-based book search

## Frontend Architecture
- **Bootstrap 5**: Dark theme UI framework for responsive design
- **Jinja2 Templates**: Server-side templating with template inheritance
- **Font Awesome**: Icon library for enhanced UI
- **Template Structure**: Base template with extending child templates for different views

## Error Handling and Validation
- **Flash messaging**: User feedback for success/error states
- **Input validation**: Form validation for required fields and data types
- **Database constraints**: Unique constraints on usernames and ISBNs
- **Business rule enforcement**: Prevents borrowing unavailable books

# External Dependencies

## Frontend Libraries
- **Bootstrap 5**: CSS framework via CDN for responsive UI components
- **Font Awesome 6**: Icon library via CDN for visual enhancement
- **Bootstrap Agent Dark Theme**: Custom dark theme CSS

## Python Libraries
- **Flask**: Web application framework
- **Werkzeug**: Password hashing and security utilities
- **SQLite3**: Database connectivity (built-in Python library)
- **Datetime**: Date/time operations for due date calculations
- **Functools**: Decorator utilities for access control
- **OS**: Environment variable handling

## Development Dependencies
- **Logging**: Built-in Python logging for debugging and monitoring

The application is configured to run on host `0.0.0.0` and port `5000` with debug mode disabled for production-like behavior, making it suitable for deployment on Replit's infrastructure.