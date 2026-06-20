import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash
import os

app = Flask(__name__)
app.secret_key = "smart_volunteer_secret_key" # Needed for flash messages
DATABASE = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        conn = get_db_connection()
        # Create volunteers table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS volunteers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                skills TEXT NOT NULL,
                location TEXT NOT NULL,
                status TEXT DEFAULT 'Available'
            )
        ''')
        # Create tasks table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                assigned_to INTEGER,
                status TEXT DEFAULT 'Pending',
                FOREIGN KEY(assigned_to) REFERENCES volunteers(id)
            )
        ''')
        conn.commit()
        conn.close()

# Initialize DB on startup
init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        skills = request.form['skills']
        location = request.form['location']

        conn = get_db_connection()
        conn.execute('INSERT INTO volunteers (name, phone, skills, location) VALUES (?, ?, ?, ?)',
                     (name, phone, skills, location))
        conn.commit()
        conn.close()

        flash('Registration successful! Thank you for volunteering.')
        return redirect(url_for('register'))
    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    volunteers = conn.execute('SELECT * FROM volunteers').fetchall()
    tasks = conn.execute('''
        SELECT t.*, v.name as assignee_name 
        FROM tasks t 
        LEFT JOIN volunteers v ON t.assigned_to = v.id
    ''').fetchall()
    conn.close()
    return render_template('dashboard.html', volunteers=volunteers, tasks=tasks)

@app.route('/create_task', methods=['POST'])
def create_task():
    title = request.form['title']
    description = request.form['description']
    location = request.form['location']

    conn = get_db_connection()
    conn.execute('INSERT INTO tasks (title, description, location) VALUES (?, ?, ?)',
                 (title, description, location))
    conn.commit()
    conn.close()
    flash('Task created successfully!')
    return redirect(url_for('dashboard'))

@app.route('/assign_task/<int:task_id>', methods=['POST'])
def assign_task(task_id):
    volunteer_id = request.form.get('volunteer_id')
    if volunteer_id:
        conn = get_db_connection()
        conn.execute('UPDATE tasks SET assigned_to = ?, status = ? WHERE id = ?',
                     (volunteer_id, 'Assigned', task_id))
        conn.execute('UPDATE volunteers SET status = ? WHERE id = ?',
                     ('Assigned', volunteer_id))
        conn.commit()
        conn.close()
        flash('Task assigned successfully!')
    return redirect(url_for('dashboard'))

@app.route('/complete_task/<int:task_id>', methods=['POST'])
def complete_task(task_id):
    conn = get_db_connection()
    task = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if task and task['assigned_to']:
        conn.execute('DELETE FROM volunteers WHERE id = ?', (task['assigned_to'],))
        conn.execute('UPDATE tasks SET status = ?, assigned_to = NULL WHERE id = ?',
                     ('Completed', task_id))
        conn.commit()
        flash('Task marked as completed and assigned volunteer removed!')
    conn.close()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
