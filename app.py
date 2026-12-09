import os
import sqlite3
from functools import wraps
from datetime import datetime, timedelta

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_bcrypt import Bcrypt
from flask_mail import Mail, Message
from dotenv import load_dotenv

from utils.sms import send_sms


# =====================================================
#                   APP CONFIGURATION
# =====================================================

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY')


# ---------------- EMAIL CONFIGURATION ----------------

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_USERNAME')

mail = Mail(app)
bcrypt = Bcrypt(app)


# =====================================================
#                       EMAIL
# =====================================================

def send_email(to, subject, body):
    try:
        msg = Message(
            subject=subject,
            recipients=[to],
            body=body
        )

        mail.send(msg)

        print(f"Email sent successfully to {to}")
        return True

    except Exception as e:
        print(f"Email error: {e}")
        return False


# =====================================================
#                     DATABASE
# =====================================================

def get_db_connection():
    conn = sqlite3.connect('instance/appointments.db')
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # ---------------- USERS TABLE ----------------

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            phone TEXT,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ---------------- SERVICES TABLE ----------------

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS services (
            service_id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_name TEXT NOT NULL,
            description TEXT,
            duration_minutes INTEGER DEFAULT 60,
            is_active BOOLEAN DEFAULT 1
        )
    ''')

    # ---------------- APPOINTMENTS TABLE ----------------

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            service_id INTEGER NOT NULL,
            date DATE NOT NULL,
            time TIME NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (service_id) REFERENCES services(service_id)
        )
    ''')

    conn.commit()
    conn.close()


# =====================================================
#                     DECORATORS
# =====================================================

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):

        if 'user_id' not in session:
            flash("Login required", "warning")
            return redirect(url_for('login'))

        return f(*args, **kwargs)

    return decorated


# ---------------- DOCTOR REQUIRED ----------------

def doctor_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):

        if 'user_id' not in session:
            flash("Login required", "warning")
            return redirect(url_for('login'))

        if session.get('role') != 'doctor':
            flash("Doctor access required", "danger")
            return redirect(url_for('dashboard'))

        return f(*args, **kwargs)

    return decorated


# =====================================================
#                        HOME
# =====================================================

@app.route('/')
def index():
    return redirect(url_for('login'))


# =====================================================
#                      REGISTER
# =====================================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form.get('confirm_password')
        phone = request.form['phone']

        # Password validation
        if len(password) < 8:
            flash("Password must be at least 8 characters long", "danger")
            return redirect(url_for('register'))

        # Confirm password validation
        if confirm_password and password != confirm_password:
            flash("Passwords do not match", "danger")
            return redirect(url_for('register'))

        # Phone validation
        if not phone.startswith('+'):
            flash("Phone must include country code like +91", "danger")
            return redirect(url_for('register'))

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check existing email
        cursor.execute(
            'SELECT * FROM users WHERE email=?',
            (email,)
        )

        if cursor.fetchone():
            flash("Email already exists", "danger")
            conn.close()
            return redirect(url_for('register'))

        # Hash password
        hashed_password = bcrypt.generate_password_hash(
            password
        ).decode('utf-8')

        # Register normal user
        cursor.execute('''
            INSERT INTO users
            (name, email, password, phone, role)
            VALUES (?, ?, ?, ?, 'user')
        ''', (
            name,
            email,
            hashed_password,
            phone
        ))

        conn.commit()
        conn.close()

        flash("Registered successfully! Please login.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


# =====================================================
#                        LOGIN
# =====================================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            'SELECT * FROM users WHERE email=?',
            (email,)
        )

        user = cursor.fetchone()
        conn.close()

        # Check login
        if user and bcrypt.check_password_hash(
            user['password'],
            password
        ):

            # Store user information in session
            session['user_id'] = user['user_id']
            session['name'] = user['name']
            session['role'] = user['role']

            # Doctor login
            if user['role'] == 'doctor':
                flash(
                    f"Welcome Dr. {user['name']}!",
                    "success"
                )
                return redirect(url_for('doctor_dashboard'))

            # Normal user login
            flash(
                f"Welcome back, {user['name']}!",
                "success"
            )
            return redirect(url_for('dashboard'))

        flash("Invalid email or password", "danger")

    return render_template('login.html')


# =====================================================
#                       LOGOUT
# =====================================================

@app.route('/logout')
def logout():

    session.clear()

    flash("Logged out successfully", "success")

    return redirect(url_for('login'))


# =====================================================
#                  USER DASHBOARD
# =====================================================

@app.route('/dashboard')
@login_required
def dashboard():

    # Redirect doctor
    if session.get('role') == 'doctor':
        return redirect(url_for('doctor_dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get services
    cursor.execute('''
        SELECT *
        FROM services
        WHERE is_active = 1
    ''')

    services = cursor.fetchall()

    # Get user's appointments with service name
    cursor.execute('''
        SELECT
            appointments.appointment_id,
            appointments.user_id,
            appointments.service_id,
            appointments.date,
            appointments.time,
            appointments.status,
            appointments.created_at,
            appointments.notes,

            services.service_name,
            services.description,
            services.duration_minutes

        FROM appointments

        JOIN services
            ON appointments.service_id = services.service_id

        WHERE appointments.user_id=?

        ORDER BY
            appointments.date ASC,
            appointments.time ASC
    ''', (session['user_id'],))

    appointments = cursor.fetchall()

    conn.close()

    return render_template(
        'dashboard.html',
        services=services,
        appointments=appointments
    )


# =====================================================
#                  BOOK APPOINTMENT
# =====================================================

@app.route('/book', methods=['GET', 'POST'])
@login_required
def book_appointment():

    # Doctors cannot book patient appointments
    if session.get('role') == 'doctor':
        flash(
            "Doctors cannot book appointments from this page",
            "warning"
        )
        return redirect(url_for('doctor_dashboard'))

    if request.method == 'POST':

        service_id = request.form.get('service_id')
        appointment_date = request.form.get('date')
        appointment_time = request.form.get('time')
        notes = request.form.get('notes', '')

        # Validation
        if not service_id or not appointment_date or not appointment_time:
            flash(
                "Please select service, date and time",
                "danger"
            )
            return redirect(url_for('book_appointment'))

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check slot availability
        cursor.execute('''
            SELECT *
            FROM appointments

            WHERE date=?
            AND time=?
            AND status NOT IN ('cancelled', 'completed')
        ''', (
            appointment_date,
            appointment_time
        ))

        if cursor.fetchone():

            flash("Slot already booked!", "danger")

            conn.close()

            return redirect(url_for('book_appointment'))

        # Insert appointment
        cursor.execute('''
            INSERT INTO appointments
            (user_id, service_id, date, time, notes, status)

            VALUES (?, ?, ?, ?, ?, 'pending')
        ''', (
            session['user_id'],
            service_id,
            appointment_date,
            appointment_time,
            notes
        ))

        conn.commit()

        # Get user details
        cursor.execute('''
            SELECT name, email, phone
            FROM users
            WHERE user_id=?
        ''', (session['user_id'],))

        user = cursor.fetchone()

        # Get service details
        cursor.execute('''
            SELECT service_name
            FROM services
            WHERE service_id=?
        ''', (service_id,))

        service = cursor.fetchone()

        user_name = user['name']
        user_email = user['email']
        user_phone = user['phone']

        service_name = service['service_name']

        # ---------------- SMS ----------------

        sms_message = (
            f"Appointment Confirmed: {service_name} "
            f"on {appointment_date} at {appointment_time}"
        )

        send_sms(
            user_phone,
            sms_message
        )

        # ---------------- EMAIL ----------------

        email_message = f"""
Hello {user_name},

Your appointment has been successfully confirmed.

Service: {service_name}
Date: {appointment_date}
Time: {appointment_time}

Thank you for using Smart Appointment Scheduler.
"""

        send_email(
            user_email,
            "Appointment Confirmation",
            email_message
        )

        conn.close()

        flash(
            "Appointment booked successfully!",
            "success"
        )

        return redirect(url_for('dashboard'))

    # GET REQUEST

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT *
        FROM services
        WHERE is_active=1
    ''')

    services = cursor.fetchall()

    conn.close()

    return render_template(
        'book_appointment.html',
        services=services
    )


# =====================================================
#                  AVAILABLE SLOTS API
# =====================================================

@app.route('/api/available_slots')
@login_required
def available_slots():

    # Doctors cannot use booking API
    if session.get('role') == 'doctor':
        return jsonify({
            'error': 'Doctor access not allowed'
        }), 403

    appointment_date = request.args.get('date')
    service_id = request.args.get('service_id')

    if not appointment_date or not service_id:

        return jsonify({
            'error': 'Missing parameters'
        }), 400

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get service duration
    cursor.execute('''
        SELECT duration_minutes
        FROM services
        WHERE service_id=?
    ''', (service_id,))

    service = cursor.fetchone()

    if not service:

        conn.close()

        return jsonify({
            'error': 'Service not found'
        }), 404

    duration = service['duration_minutes']

    # Working hours
    start_time = datetime.strptime(
        '09:00',
        '%H:%M'
    )

    end_time = datetime.strptime(
        '17:00',
        '%H:%M'
    )

    slot_duration = 30
    slots = []

    current_time = start_time

    while current_time + timedelta(
        minutes=duration
    ) <= end_time:

        slot = current_time.strftime('%H:%M')

        cursor.execute('''
            SELECT *
            FROM appointments

            WHERE date=?
            AND time=?
            AND status NOT IN ('cancelled', 'completed')
        ''', (
            appointment_date,
            slot
        ))

        if not cursor.fetchone():
            slots.append(slot)

        current_time += timedelta(
            minutes=slot_duration
        )

    conn.close()

    return jsonify({
        'slots': slots
    })


# =====================================================
#                 CANCEL APPOINTMENT
# =====================================================

@app.route('/cancel_appointment/<int:appointment_id>')
@login_required
def cancel_appointment(appointment_id):

    # Doctors cannot cancel appointments
    if session.get('role') == 'doctor':

        flash(
            "Doctors cannot cancel patient appointments",
            "danger"
        )

        return redirect(
            url_for('doctor_dashboard')
        )

    conn = get_db_connection()
    cursor = conn.cursor()

    # Verify ownership
    cursor.execute('''
        SELECT *
        FROM appointments

        WHERE appointment_id=?
        AND user_id=?
    ''', (
        appointment_id,
        session['user_id']
    ))

    appt = cursor.fetchone()

    if not appt:

        flash(
            "Appointment not found or access denied",
            "danger"
        )

        conn.close()

        return redirect(
            url_for('dashboard')
        )

    # Validation
    if appt['status'] == 'cancelled':

        flash(
            "This appointment is already cancelled",
            "warning"
        )

        conn.close()

        return redirect(
            url_for('dashboard')
        )

    if appt['status'] == 'completed':

        flash(
            "Completed appointments cannot be cancelled",
            "warning"
        )

        conn.close()

        return redirect(
            url_for('dashboard')
        )

    # Cancel appointment
    cursor.execute('''
        UPDATE appointments

        SET status='cancelled'

        WHERE appointment_id=?
    ''', (appointment_id,))

    conn.commit()

    # Get user details
    cursor.execute('''
        SELECT name, email, phone
        FROM users
        WHERE user_id=?
    ''', (session['user_id'],))

    user = cursor.fetchone()

    # SMS
    sms_message = (
        f"Your appointment on {appt['date']} at "
        f"{appt['time']} has been cancelled."
    )

    send_sms(
        user['phone'],
        sms_message
    )

    # Email
    email_message = f"""
Hello {user['name']},

Your appointment has been cancelled.

Date: {appt['date']}
Time: {appt['time']}

You can book another appointment anytime.

Thank you for using Smart Appointment Scheduler.
"""

    send_email(
        user['email'],
        "Appointment Cancelled",
        email_message
    )

    conn.close()

    flash(
        "Appointment cancelled successfully",
        "success"
    )

    return redirect(
        url_for('dashboard')
    )


# =====================================================
#                    DOCTOR SECTION
# =====================================================

# ---------------- DOCTOR DASHBOARD ----------------

@app.route('/doctor/dashboard')
@doctor_required
def doctor_dashboard():

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get all appointments with patient and service details
    cursor.execute('''
        SELECT
            appointments.appointment_id,
            appointments.date,
            appointments.time,
            appointments.status,
            appointments.notes,

            users.name AS patient_name,
            users.email AS patient_email,
            users.phone AS patient_phone,

            services.service_name

        FROM appointments

        JOIN users
            ON appointments.user_id = users.user_id

        JOIN services
            ON appointments.service_id = services.service_id

        ORDER BY
            appointments.date ASC,
            appointments.time ASC
    ''')

    appointments = cursor.fetchall()

    conn.close()

    return render_template(
        'doctor_dashboard.html',
        appointments=appointments
    )


# =====================================================
#             MARK APPOINTMENT AS COMPLETED
# =====================================================

@app.route(
    '/doctor/complete/<int:appointment_id>',
    methods=['POST']
)
@doctor_required
def complete_appointment(appointment_id):

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get appointment
    cursor.execute('''
        SELECT *
        FROM appointments
        WHERE appointment_id=?
    ''', (appointment_id,))

    appt = cursor.fetchone()

    if not appt:

        flash(
            "Appointment not found",
            "danger"
        )

        conn.close()

        return redirect(
            url_for('doctor_dashboard')
        )

    # Cannot complete cancelled appointment
    if appt['status'] == 'cancelled':

        flash(
            "Cancelled appointments cannot be marked as completed",
            "warning"
        )

        conn.close()

        return redirect(
            url_for('doctor_dashboard')
        )

    # Already completed
    if appt['status'] == 'completed':

        flash(
            "Appointment is already completed",
            "warning"
        )

        conn.close()

        return redirect(
            url_for('doctor_dashboard')
        )

    # Mark as completed
    cursor.execute('''
        UPDATE appointments

        SET status='completed'

        WHERE appointment_id=?
    ''', (appointment_id,))

    conn.commit()

    # Get patient information for notification
    cursor.execute('''
        SELECT
            users.name,
            users.email,
            users.phone,
            services.service_name

        FROM appointments

        JOIN users
            ON appointments.user_id = users.user_id

        JOIN services
            ON appointments.service_id = services.service_id

        WHERE appointments.appointment_id=?
    ''', (appointment_id,))

    patient = cursor.fetchone()

    # Send completion notification
    if patient:

        sms_message = (
            f"Your {patient['service_name']} appointment "
            f"has been marked as completed."
        )

        send_sms(
            patient['phone'],
            sms_message
        )

        email_message = f"""
Hello {patient['name']},

Your appointment has been successfully completed.

Service: {patient['service_name']}
Date: {appt['date']}
Time: {appt['time']}

Thank you for using Smart Appointment Scheduler.
"""

        send_email(
            patient['email'],
            "Appointment Completed",
            email_message
        )

    conn.close()

    flash(
        "Appointment marked as completed successfully!",
        "success"
    )

    return redirect(
        url_for('doctor_dashboard')
    )


# =====================================================
#                        RUN
# =====================================================

if __name__ == '__main__':

    with app.app_context():
        init_db()

    app.run(debug=True)