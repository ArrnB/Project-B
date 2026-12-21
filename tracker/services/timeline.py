from .. import dates


def record_event(db, task_id, actor_id, event_type, field=None, old=None, new=None):
    now = dates.timestamp()
    db.execute("""
        INSERT INTO task_events (task_id, actor_id, type, field, old_value, new_value, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)""", (task_id, actor_id, event_type, field, old, new, now))
    db.execute("UPDATE tasks SET updated_at = ? WHERE id = ?", (now, task_id))


def list_events(db, task_id):
    return db.execute("""
        SELECT e.id, e.type, e.field, e.old_value, e.new_value, e.created_at, u.name AS actor
        FROM task_events e JOIN users u ON u.id = e.actor_id
        WHERE e.task_id = ? ORDER BY e.id""", (task_id,)).fetchall()
