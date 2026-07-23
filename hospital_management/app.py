from flask import Flask, render_template, request, redirect, url_for, session
from flask_mysqldb import MySQL
import config

app = Flask(__name__)

app.config['MYSQL_HOST'] = config.MYSQL_HOST
app.config['MYSQL_USER'] = config.MYSQL_USER
app.config['MYSQL_PASSWORD'] = config.MYSQL_PASSWORD
app.config['MYSQL_DB'] = config.MYSQL_DB
app.secret_key = config.SECRET_KEY

mysql = MySQL(app)

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM hospital_info WHERE hospital_id = 1")
    hospital = cur.fetchone()
    cur.close()

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role     = request.form['role']
        cur = mysql.connection.cursor()

        if role == 'admin':
            cur.execute("SELECT * FROM admin WHERE username=%s AND password=%s", (username, password))
            user = cur.fetchone()
            if user:
                session['user'] = username
                session['role'] = 'admin'
                cur.close()
                return redirect(url_for('dashboard'))

        elif role == 'patient':
            cur.execute("SELECT * FROM patient WHERE username=%s AND password=%s", (username, password))
            user = cur.fetchone()
            if user:
                session['user'] = username
                session['role'] = 'patient'
                session['patient_id'] = user[0]
                cur.close()
                return redirect(url_for('dashboard'))

        elif role == 'doctor':
            cur.execute("SELECT * FROM doctor WHERE username=%s AND password=%s", (username, password))
            user = cur.fetchone()
            if user:
                session['user'] = username
                session['role'] = 'doctor'
                session['doctor_id'] = user[0]
                cur.close()
                return redirect(url_for('dashboard'))

        error = 'Invalid username or password'
        cur.close()

    return render_template('login.html', error=error, hospital=hospital)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    error = None
    success = None
    if request.method == 'POST':
        role     = request.form['role']
        username = request.form['username']
        password = request.form['password']
        cur = mysql.connection.cursor()

        if role == 'patient':
            cur.execute("SELECT * FROM patient WHERE username=%s", (username,))
            if cur.fetchone():
                error = 'Username already exists. Please choose another.'
            else:
                cur.execute("""
                    INSERT INTO patient (hospital_id, pname, dob, gender, disease, age, phone_no, username, password)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (1, request.form['name'], request.form['dob'], request.form['gender'],
                      request.form['disease'], request.form['age'], request.form['phone_no'],
                      username, password))
                mysql.connection.commit()
                success = 'Patient account created! Please login.'

        elif role == 'doctor':
            cur.execute("SELECT * FROM doctor WHERE username=%s", (username,))
            if cur.fetchone():
                error = 'Username already exists. Please choose another.'
            else:
                cur.execute("""
                    INSERT INTO doctor (hospital_id, name, specialist, license_id, username, password)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (1, request.form['name'], request.form['specialist'],
                      request.form['license_id'], username, password))
                mysql.connection.commit()
                success = 'Doctor account created! Please login.'

        cur.close()
    return render_template('signup.html', error=error, success=success)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM hospital_info WHERE hospital_id = 1")
    hospital = cur.fetchone()
    cur.close()
    return render_template('dashboard.html',
                           username=session['user'],
                           role=session['role'],
                           hospital=hospital)

@app.route('/logout')
def logout():
    if 'user' in session and session['role'] == 'patient':
        cur = mysql.connection.cursor()
        cur.execute("""
            UPDATE patient
            SET logout_time = NOW(), last_action = 'Discharged'
            WHERE patient_id = %s
        """, (session['patient_id'],))
        mysql.connection.commit()
        cur.close()
    session.clear()
    return redirect(url_for('login'))

# ── Hospital ──────────────────────────────────────
@app.route('/hospital', methods=['GET', 'POST'])
def hospital():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        cur.execute("""
            UPDATE hospital_info
            SET hospital_name=%s, address=%s, phone=%s, email=%s
            WHERE hospital_id = 1
        """, (request.form['hospital_name'], request.form['address'],
              request.form['phone'], request.form['email']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('hospital'))
    cur.execute("SELECT * FROM hospital_info WHERE hospital_id = 1")
    hospital = cur.fetchone()
    cur.close()
    return render_template('hospital.html', hospital=hospital)

# ── Patients ──────────────────────────────────────
@app.route('/patients')
def patients():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    search = request.args.get('search', '')
    cur = mysql.connection.cursor()
    if search:
        cur.execute("""
            SELECT * FROM patient
            WHERE pname LIKE %s OR disease LIKE %s
        """, ('%' + search + '%', '%' + search + '%'))
    else:
        cur.execute("SELECT * FROM patient")
    all_patients = cur.fetchall()
    cur.close()
    return render_template('patients.html', patients=all_patients, search=search)

@app.route('/add_patient', methods=['GET', 'POST'])
def add_patient():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO patient (hospital_id, pname, dob, gender, disease, age, phone_no, username, password)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (1, request.form['pname'], request.form['dob'], request.form['gender'],
              request.form['disease'], request.form['age'], request.form['phone_no'],
              request.form['username'], request.form['password']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('patients'))
    return render_template('add_patient.html')

@app.route('/delete_patient/<int:patient_id>')
def delete_patient(patient_id):
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM consolidated_billing WHERE appointment_id IN (SELECT appointment_id FROM appointment WHERE patient_id=%s)", (patient_id,))
    cur.execute("DELETE FROM appointment WHERE patient_id=%s", (patient_id,))
    cur.execute("DELETE FROM patient WHERE patient_id=%s", (patient_id,))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('patients'))

# ── Patient View using DATABASE VIEW ─────────────
@app.route('/patient_view/<int:patient_id>')
def patient_view(patient_id):
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM patient_info_view WHERE patient_id = %s", (patient_id,))
    patient = cur.fetchone()
    cur.execute("""
        SELECT a.appointment_id, d.name, a.appt_date, a.appt_time, a.status
        FROM appointment a
        JOIN doctor d ON a.doctor_id = d.doctor_id
        WHERE a.patient_id = %s
    """, (patient_id,))
    appts = cur.fetchall()
    cur.execute("""
        SELECT b.billing_id, b.total_amount, b.payment_type, a.appt_date
        FROM consolidated_billing b
        JOIN appointment a ON b.appointment_id = a.appointment_id
        WHERE a.patient_id = %s
    """, (patient_id,))
    bills = cur.fetchall()
    cur.close()
    return render_template('patient_view.html', patient=patient, appts=appts, bills=bills)

# ── Patient Info VIEW page ────────────────────────
@app.route('/patient_info_view')
def patient_info_view():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM patient_info_view")
    view_data = cur.fetchall()
    cur.close()
    return render_template('patient_info_view.html', view_data=view_data)

# ── Doctors ───────────────────────────────────────
@app.route('/doctors')
def doctors():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM doctor")
    all_doctors = cur.fetchall()
    cur.close()
    return render_template('doctors.html', doctors=all_doctors)

@app.route('/add_doctor', methods=['GET', 'POST'])
def add_doctor():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO doctor (hospital_id, name, specialist, license_id, username, password)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (1, request.form['name'], request.form['specialist'],
              request.form['license_id'], request.form['username'], request.form['password']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('doctors'))
    return render_template('add_doctor.html')

@app.route('/delete_doctor/<int:doctor_id>')
def delete_doctor(doctor_id):
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM consolidated_billing WHERE appointment_id IN (SELECT appointment_id FROM appointment WHERE doctor_id=%s)", (doctor_id,))
    cur.execute("DELETE FROM appointment WHERE doctor_id=%s", (doctor_id,))
    cur.execute("DELETE FROM doctor WHERE doctor_id=%s", (doctor_id,))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('doctors'))

# ── Appointments ──────────────────────────────────
@app.route('/appointments')
def appointments():
    if 'user' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    if session['role'] == 'admin':
        cur.execute("""
            SELECT a.appointment_id, p.pname, d.name, a.appt_date, a.appt_time, a.status
            FROM appointment a
            JOIN patient p ON a.patient_id = p.patient_id
            JOIN doctor  d ON a.doctor_id  = d.doctor_id
        """)
    elif session['role'] == 'doctor':
        cur.execute("""
            SELECT a.appointment_id, p.pname, d.name, a.appt_date, a.appt_time, a.status
            FROM appointment a
            JOIN patient p ON a.patient_id = p.patient_id
            JOIN doctor  d ON a.doctor_id  = d.doctor_id
            WHERE a.doctor_id = %s
        """, (session['doctor_id'],))
    elif session['role'] == 'patient':
        cur.execute("""
            SELECT a.appointment_id, p.pname, d.name, a.appt_date, a.appt_time, a.status
            FROM appointment a
            JOIN patient p ON a.patient_id = p.patient_id
            JOIN doctor  d ON a.doctor_id  = d.doctor_id
            WHERE a.patient_id = %s
        """, (session['patient_id'],))
    all_appts = cur.fetchall()
    cur.close()
    return render_template('appointments.html', appointments=all_appts)

@app.route('/book_appointment', methods=['GET', 'POST'])
def book_appointment():
    if 'user' not in session or session['role'] != 'patient':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        cur.execute("""
            INSERT INTO appointment (patient_id, doctor_id, appt_date, appt_time, status)
            VALUES (%s, %s, %s, %s, 'Pending')
        """, (session['patient_id'], request.form['doctor_id'],
              request.form['appt_date'], request.form['appt_time']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('appointments'))
    cur.execute("SELECT doctor_id, name, specialist FROM doctor")
    doctors = cur.fetchall()
    cur.close()
    return render_template('book_appointment.html', doctors=doctors)

@app.route('/update_status/<int:appointment_id>/<string:status>')
def update_status(appointment_id, status):
    if 'user' not in session or session['role'] not in ['admin', 'doctor']:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("UPDATE appointment SET status=%s WHERE appointment_id=%s",
                (status, appointment_id))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('appointments'))

# ── Billing ───────────────────────────────────────
@app.route('/billing')
def billing():
    if 'user' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    if session['role'] == 'admin':
        cur.execute("""
            SELECT b.billing_id, p.pname, d.name, b.total_amount,
                   b.payment_type, b.card_name, a.appt_date
            FROM consolidated_billing b
            JOIN appointment a ON b.appointment_id = a.appointment_id
            JOIN patient p ON a.patient_id = p.patient_id
            JOIN doctor d ON a.doctor_id = d.doctor_id
        """)
    else:
        cur.execute("""
            SELECT b.billing_id, p.pname, d.name, b.total_amount,
                   b.payment_type, b.card_name, a.appt_date
            FROM consolidated_billing b
            JOIN appointment a ON b.appointment_id = a.appointment_id
            JOIN patient p ON a.patient_id = p.patient_id
            JOIN doctor d ON a.doctor_id = d.doctor_id
            WHERE p.patient_id = %s
        """, (session['patient_id'],))
    bills = cur.fetchall()
    cur.close()
    return render_template('billing.html', bills=bills)

@app.route('/add_billing', methods=['GET', 'POST'])
def add_billing():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        cur.execute("""
            INSERT INTO consolidated_billing
            (appointment_id, total_amount, local_amount, payment_type, card_name, card_no, cvv)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (request.form['appointment_id'], request.form['total_amount'],
              request.form['local_amount'], request.form['payment_type'],
              request.form['card_name'], request.form['card_no'], request.form['cvv']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('billing'))
    cur.execute("""
        SELECT a.appointment_id, p.pname, d.name, a.appt_date
        FROM appointment a
        JOIN patient p ON a.patient_id = p.patient_id
        JOIN doctor d ON a.doctor_id = d.doctor_id
    """)
    appointments = cur.fetchall()
    cur.close()
    return render_template('add_billing.html', appointments=appointments)

    # ── Patient Disease View ──────────────────────────
@app.route('/patient_disease_view')
def patient_disease_view():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM patient_disease_view")
    view_data = cur.fetchall()
    cur.close()
    return render_template('patient_disease_view.html', view_data=view_data)

# ── Patient Contact View ──────────────────────────
@app.route('/patient_contact_view')
def patient_contact_view():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM patient_contact_view")
    view_data = cur.fetchall()
    cur.close()
    return render_template('patient_contact_view.html', view_data=view_data)

# ── Patient Discharge View ────────────────────────
@app.route('/patient_discharge_view')
def patient_discharge_view():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM patient_discharge_view")
    view_data = cur.fetchall()
    cur.close()
    return render_template('patient_discharge_view.html', view_data=view_data)
if __name__ == '__main__':
    app.run(debug=True)