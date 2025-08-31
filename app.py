import os
import sqlite3
from datetime import timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=15)
DATABASE = os.path.join(basedir, 'lab_equipment.db')

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# --- Utility function to create initial data (run once) ---
def create_initial_data():
    conn = get_db()
    cursor = conn.cursor()
    # Add sample users
    cursor.execute("SELECT * FROM users")
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO users (username, password, lab_tech) VALUES (?, ?, ?)",
            ('tech_mrjoshi', generate_password_hash('techpass'), 1))
        cursor.execute("INSERT INTO users (username, password, lab_tech) VALUES (?, ?, ?)",
            ('student_anna', generate_password_hash('studentpass'), 0))
        cursor.execute("INSERT INTO users (username, password, lab_tech) VALUES (?, ?, ?)",
            ('student_bob', generate_password_hash('studentpass'), 0))
    # Add sample equipment
    cursor.execute("SELECT * FROM equipment")
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO equipment (equipment_id, equipment_name, quantity) VALUES (?, ?, ?)",
            ('EQP01', 'Microscope', 5))
        cursor.execute("INSERT INTO equipment (equipment_id, equipment_name, quantity) VALUES (?, ?, ?)",
            ('EQP02', 'Beaker Set', 20))
        cursor.execute("INSERT INTO equipment (equipment_id, equipment_name, quantity) VALUES (?, ?, ?)",
            ('EQP03', 'Test Tube Rack', 15))
    conn.commit()
    conn.close()

with app.app_context():
    create_initial_data()

# ------------------ Routes --------------------

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['userid'] = user['userid']
            session['username'] = user['username']
            session['lab_tech'] = bool(user['lab_tech'])
            session.permanent = True
            flash(f"Welcome, {user['username']}!", "success")
            if session['lab_tech']:
                return redirect(url_for('technician_home'))
            else:
                return redirect(url_for('student_home'))
        else:
            flash('Invalid username or password', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('login'))

# ---------- STUDENT ROUTES ----------

@app.route('/student')
def student_home():
    if 'userid' not in session or session.get('lab_tech'):
        return redirect(url_for('login'))
    from collections import defaultdict
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM equipment ORDER BY equipment_name ASC")
    equipment_list = cursor.fetchall()
    grouped_equipment = defaultdict(list)
    for eq in equipment_list:
        letter = eq['equipment_name'][0].upper()
        grouped_equipment[letter].append(eq)
    userid = session['userid']
    cursor.execute("SELECT * FROM requests WHERE userid = ? ORDER BY request_id DESC", (userid,))
    reqs = cursor.fetchall()
    conn.close()
    return render_template('student_home.html', grouped_equipment=dict(sorted(grouped_equipment.items())), requests=reqs)

@app.route('/student/request', methods=['POST'])
def make_request():
    import json
    if 'userid' not in session or session.get('lab_tech'):
        return redirect(url_for('login'))
    userid = session['userid']
    title = request.form.get('title', '').strip()
    equipment_data_json = request.form.get('selected_equipment_data')
    if not title or not equipment_data_json or equipment_data_json == '{}':
        flash('Please provide a title and select at least one equipment.', 'error')
        return redirect(url_for('student_home'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM requests WHERE userid = ? AND status = ?", (userid, 'Pending'))
    existing_req = cursor.fetchone()
    if existing_req:
        conn.close()
        flash('You already have a pending request.', 'error')
        return redirect(url_for('student_home'))
    errors = []
    try:
        equipment_data = json.loads(equipment_data_json)
    except Exception:
        conn.close()
        flash('Could not read equipment selection.', 'error')
        return redirect(url_for('student_home'))
    for eqid, entry in equipment_data.items():
        try:
            qty = int(entry['qty'])
        except ValueError:
            errors.append(f"Invalid quantity for {entry.get('name', 'equipment')}.")
            continue
        cursor.execute("SELECT * FROM equipment WHERE equipment_id = ?", (eqid,))
        equipment = cursor.fetchone()
        if not equipment:
            errors.append(f"{entry.get('name', 'Equipment')} not found.")
            continue
        if qty > equipment['quantity']:
            errors.append(f"Only {equipment['quantity']} units of {entry.get('name', 'equipment')} available.")
            continue
        cursor.execute(
            "INSERT INTO requests (title, userid, username, equipment_id, equipment_name, request_quantity, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (title, userid, session['username'], eqid, entry['name'], qty, 'Pending')
        )
    if errors:
        conn.rollback()
        conn.close()
        flash(' '.join(errors), 'error')
    else:
        conn.commit()
        conn.close()
        flash('Your equipment request has been submitted.', 'success')
    return redirect(url_for('student_home'))

@app.route('/student/request/remove/<int:request_id>', methods=['POST'])
def remove_request(request_id):
    if 'userid' not in session or session.get('lab_tech'):
        return redirect(url_for('login'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM requests WHERE request_id = ?", (request_id,))
    req = cursor.fetchone()
    if not req:
        conn.close()
        flash("Request not found.", "error")
        return redirect(url_for('student_home'))
    if req['userid'] != session['userid']:
        conn.close()
        flash("You can only remove your own requests.", "error")
        return redirect(url_for('student_home'))
    if req['status'].lower() not in ['approved', 'denied']:
        conn.close()
        flash("You can only remove requests that have been approved or denied.", "error")
        return redirect(url_for('student_home'))
    try:
        cursor.execute("DELETE FROM requests WHERE request_id = ?", (request_id,))
        conn.commit()
        conn.close()
        flash("Request removed!", "success")
    except Exception as e:
        conn.rollback()
        conn.close()
        flash(f"Error removing request: {str(e)}", "error")
    return redirect(url_for('student_home'))

# ---------- TECHNICIAN ROUTES ----------

@app.route('/technician')
def technician_home():
    if 'userid' not in session or not session.get('lab_tech'):
        return redirect(url_for('login'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM requests WHERE status = ?", ('Pending',))
    pending_requests = cursor.fetchall()
    conn.close()
    return render_template('technician_home.html', requests=pending_requests)

@app.route('/technician/requests')
def technician_requests():
    if 'userid' not in session or not session.get('lab_tech'):
        return redirect(url_for('login'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM requests ORDER BY request_id DESC")
    all_requests = cursor.fetchall()
    conn.close()
    return render_template('technician_requests.html', requests=all_requests)

@app.route('/technician/request/<int:request_id>/action', methods=['POST'])
def technician_action(request_id):
    if 'userid' not in session or not session.get('lab_tech'):
        return redirect(url_for('login'))
    action = request.form.get('action', '').lower()
    comment = request.form.get('comment', '').strip()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM requests WHERE request_id = ?", (request_id,))
    req = cursor.fetchone()
    if not req or req['status'].lower() != 'pending':
        conn.close()
        flash("This request has already been processed or not found.", "error")
        return redirect(url_for('technician_home'))
    if action == 'approve':
        cursor.execute("SELECT * FROM equipment WHERE equipment_id = ?", (req['equipment_id'],))
        equipment = cursor.fetchone()
        if equipment and equipment['quantity'] >= req['request_quantity']:
            new_qty = equipment['quantity'] - req['request_quantity']
            cursor.execute("UPDATE equipment SET quantity = ? WHERE equipment_id = ?", (new_qty, req['equipment_id']))
            cursor.execute("UPDATE requests SET status = ?, comment = ? WHERE request_id = ?", 
                ('Approved', comment, request_id))
            try:
                conn.commit()
                flash("Request approved and inventory updated.", 'success')
            except Exception as e:
                conn.rollback()
                flash(f"Error updating database: {str(e)}", 'error')
        else:
            conn.close()
            flash("Not enough equipment in inventory to approve this request.", 'error')
            return redirect(url_for('technician_home'))
    elif action == 'deny':
        cursor.execute("UPDATE requests SET status = ?, comment = ? WHERE request_id = ?", 
                       ('Denied', comment, request_id))
        try:
            conn.commit()
            flash("Request denied.", 'info')
        except Exception as e:
            conn.rollback()
            flash(f"Error updating database: {str(e)}", 'error')
    else:
        conn.close()
        flash("Invalid action.", 'error')
        return redirect(url_for('technician_home'))
    conn.close()
    return redirect(url_for('technician_home'))

# Inventory routes

@app.route('/technician/inventory')
def view_inventory():
    if 'userid' not in session or not session.get('lab_tech'):
        return redirect(url_for('login'))
    from collections import defaultdict
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM equipment ORDER BY equipment_name ASC")
    equipment_list = cursor.fetchall()
    grouped_equipment = defaultdict(list)
    for eq in equipment_list:
        letter = eq['equipment_name'][0].upper()
        grouped_equipment[letter].append(eq)
    conn.close()
    grouped_equipment = dict(sorted(grouped_equipment.items()))
    return render_template('inventory.html', grouped_equipment=grouped_equipment)

@app.route('/technician/inventory/edit/<equipment_id>', methods=['GET', 'POST'])
def edit_equipment(equipment_id):
    if 'userid' not in session or not session.get('lab_tech'):
        return redirect(url_for('login'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM equipment WHERE equipment_id = ?", (equipment_id,))
    equipment = cursor.fetchone()
    if not equipment:
        conn.close()
        flash('Equipment not found.', 'error')
        return redirect(url_for('view_inventory'))
    if request.method == 'POST':
        equipment_name = request.form['equipment_name']
        try:
            quantity = int(request.form['quantity'])
            if quantity < 0:
                flash('Quantity cannot be negative.', 'error')
                return render_template('edit_equipment.html', equipment=equipment)
        except ValueError:
            flash('Quantity must be an integer.', 'error')
            return render_template('edit_equipment.html', equipment=equipment)
        try:
            cursor.execute("UPDATE equipment SET equipment_name = ?, quantity = ? WHERE equipment_id = ?",
                            (equipment_name, quantity, equipment_id))
            conn.commit()
            flash('Equipment updated successfully.', 'success')
        except Exception as e:
            conn.rollback()
            flash(f"Error updating equipment: {str(e)}", 'error')
        conn.close()
        return redirect(url_for('view_inventory'))
    conn.close()
    return render_template('edit_equipment.html', equipment=equipment)

@app.route('/technician/inventory/add', methods=['GET', 'POST'])
def add_equipment():
    if 'userid' not in session or not session.get('lab_tech'):
        return redirect(url_for('login'))
    if request.method == 'POST':
        equipment_id = request.form['equipment_id'].strip()
        equipment_name = request.form['equipment_name'].strip()
        try:
            quantity = int(request.form['quantity'])
            if quantity < 0:
                flash("Quantity cannot be negative.", "error")
                return render_template('add_equipment.html')
        except ValueError:
            flash("Quantity must be an integer.", "error")
            return render_template('add_equipment.html')

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM equipment WHERE equipment_id = ? OR equipment_name = ?", (equipment_id, equipment_name))
        existing = cursor.fetchone()
        if existing:
            conn.close()
            flash("Equipment ID or name already exists.", "error")
            return render_template('add_equipment.html')

        try:
            cursor.execute("INSERT INTO equipment (equipment_id, equipment_name, quantity) VALUES (?, ?, ?)",
                            (equipment_id, equipment_name, quantity))
            conn.commit()
            conn.close()
            flash("New equipment added!", "success")
            return redirect(url_for('view_inventory'))
        except Exception as e:
            conn.rollback()
            conn.close()
            flash(f"Failed to add equipment: {str(e)}", "error")
            return render_template('add_equipment.html')
    return render_template('add_equipment.html')

@app.route('/technician/add_student', methods=['GET', 'POST'])
def add_student():
    if 'userid' not in session or not session.get('lab_tech'):
        return redirect(url_for('login'))
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        if not username or not password or not confirm_password:
            flash("All fields are required.", "error")
            return render_template('add_student.html')
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template('add_student.html')
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        existing_user = cursor.fetchone()
        if existing_user:
            conn.close()
            flash("Username already exists. Please choose another.", "error")
            return render_template('add_student.html')
        hashed_password = generate_password_hash(password)
        try:
            cursor.execute("INSERT INTO users (username, password, lab_tech) VALUES (?, ?, ?)",
                            (username, hashed_password, 0))
            conn.commit()
            conn.close()
            flash(f"Student '{username}' added successfully!", "success")
            return redirect(url_for('technician_home'))
        except Exception as e:
            conn.rollback()
            conn.close()
            flash(f"Error adding student: {str(e)}", "error")
            return render_template('add_student.html')
    return render_template('add_student.html')

if __name__ == '__main__':
    app.run(debug=True, port=8000)
