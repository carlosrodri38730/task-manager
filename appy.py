from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'dev-secret-key-change-in-production'

DATABASE = 'tasks.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                priority TEXT DEFAULT 'media',
                status TEXT DEFAULT 'pendiente',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()

@app.route('/')
def index():
    status_filter = request.args.get('status', 'todas')
    priority_filter = request.args.get('priority', 'todas')

    with get_db() as conn:
        query = 'SELECT * FROM tasks WHERE 1=1'
        params = []

        if status_filter != 'todas':
            query += ' AND status = ?'
            params.append(status_filter)

        if priority_filter != 'todas':
            query += ' AND priority = ?'
            params.append(priority_filter)

        query += ' ORDER BY created_at DESC'
        tasks = conn.execute(query, params).fetchall()

        stats = conn.execute('''
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN status = 'completada' THEN 1 ELSE 0 END) as done,
                SUM(CASE WHEN status = 'pendiente' THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN priority = 'alta' THEN 1 ELSE 0 END) as urgent
            FROM tasks
        ''').fetchone()

    return render_template('index.html',
                           tasks=tasks,
                           stats=stats,
                           status_filter=status_filter,
                           priority_filter=priority_filter)

@app.route('/task/new', methods=['GET', 'POST'])
def new_task():
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'media')

        if not title:
            flash('El título es obligatorio.', 'error')
            return redirect(url_for('new_task'))

        with get_db() as conn:
            conn.execute(
                'INSERT INTO tasks (title, description, priority) VALUES (?, ?, ?)',
                (title, description, priority)
            )
            conn.commit()

        flash('Tarea creada correctamente.', 'success')
        return redirect(url_for('index'))

    return render_template('new_task.html')

@app.route('/task/<int:task_id>/edit', methods=['GET', 'POST'])
def edit_task(task_id):
    with get_db() as conn:
        task = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()

    if not task:
        flash('Tarea no encontrada.', 'error')
        return redirect(url_for('index'))

    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'media')
        status = request.form.get('status', 'pendiente')

        if not title:
            flash('El título es obligatorio.', 'error')
            return redirect(url_for('edit_task', task_id=task_id))

        with get_db() as conn:
            conn.execute(
                'UPDATE tasks SET title=?, description=?, priority=?, status=? WHERE id=?',
                (title, description, priority, status, task_id)
            )
            conn.commit()

        flash('Tarea actualizada.', 'success')
        return redirect(url_for('index'))

    return render_template('edit_task.html', task=task)

@app.route('/task/<int:task_id>/toggle', methods=['POST'])
def toggle_task(task_id):
    with get_db() as conn:
        task = conn.execute('SELECT status FROM tasks WHERE id = ?', (task_id,)).fetchone()
        if task:
            new_status = 'pendiente' if task['status'] == 'completada' else 'completada'
            conn.execute('UPDATE tasks SET status = ? WHERE id = ?', (new_status, task_id))
            conn.commit()
    return redirect(url_for('index'))

@app.route('/task/<int:task_id>/delete', methods=['POST'])
def delete_task(task_id):
    with get_db() as conn:
        conn.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
        conn.commit()
    flash('Tarea eliminada.', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)