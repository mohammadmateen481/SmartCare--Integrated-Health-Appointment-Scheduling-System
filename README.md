# Smart Appointment Scheduler

A full-stack web application for managing appointments with real-time slot validation and role-based access control.

## Features

### User Features
- Secure registration and login
- Book appointments with available time slots
- View appointment history
- Cancel appointments
- User-friendly dashboard

### Admin Features
- Manage services (add, edit, disable)
- View all appointments
- Update appointment status
- Manage registered users
- Admin dashboard with statistics

### System Features
- Real-time slot availability checking
- Double booking prevention
- Secure authentication with encrypted passwords
- SQLite database for data storage
- Responsive design for all devices

## Technology Stack

- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Backend**: Python Flask
- **Database**: SQLite
- **Authentication**: Flask-Bcrypt for password hashing
- **Security**: Session-based authentication, role-based access control

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd smart-appointment-scheduler