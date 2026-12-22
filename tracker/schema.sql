CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY,
  name          TEXT NOT NULL,
  email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('manager', 'member')),
  created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY,
  user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
  id          INTEGER PRIMARY KEY,
  key         TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  owner_id    INTEGER NOT NULL REFERENCES users(id),
  archived_at TEXT,
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS project_members (
  project_id INTEGER NOT NULL REFERENCES projects(id),
  user_id    INTEGER NOT NULL REFERENCES users(id),
  PRIMARY KEY (project_id, user_id)
);

CREATE TABLE IF NOT EXISTS tasks (
  id           INTEGER PRIMARY KEY,
  project_id   INTEGER NOT NULL REFERENCES projects(id),
  number       INTEGER NOT NULL,
  title        TEXT NOT NULL,
  description  TEXT NOT NULL DEFAULT '',
  priority     TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
  status       TEXT NOT NULL DEFAULT 'backlog'
               CHECK (status IN ('backlog', 'in_progress', 'in_review', 'blocked', 'done')),
  blocked_from TEXT CHECK (blocked_from IN ('in_progress', 'in_review')),
  due_date     TEXT CHECK (due_date IS NULL OR due_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
  completed_at TEXT,
  created_at   TEXT NOT NULL,
  updated_at   TEXT NOT NULL,
  deleted_at   TEXT,
  UNIQUE (project_id, number),
  UNIQUE (project_id, id),
  CHECK ((status = 'blocked') = (blocked_from IS NOT NULL)),
  CHECK ((status = 'done') = (completed_at IS NOT NULL))
);

-- Composite keys make the database itself refuse a cross-project blocker or a non-member assignee.
CREATE TABLE IF NOT EXISTS task_blockers (
  project_id INTEGER NOT NULL,
  task_id    INTEGER NOT NULL,
  blocker_id INTEGER NOT NULL,
  PRIMARY KEY (task_id, blocker_id),
  FOREIGN KEY (project_id, task_id) REFERENCES tasks(project_id, id),
  FOREIGN KEY (project_id, blocker_id) REFERENCES tasks(project_id, id),
  CHECK (task_id <> blocker_id)
);

CREATE TABLE IF NOT EXISTS task_assignees (
  project_id INTEGER NOT NULL,
  task_id    INTEGER NOT NULL,
  user_id    INTEGER NOT NULL,
  PRIMARY KEY (task_id, user_id),
  FOREIGN KEY (project_id, task_id) REFERENCES tasks(project_id, id),
  FOREIGN KEY (project_id, user_id) REFERENCES project_members(project_id, user_id)
);

CREATE TABLE IF NOT EXISTS task_events (
  id         INTEGER PRIMARY KEY,
  task_id    INTEGER NOT NULL REFERENCES tasks(id),
  actor_id   INTEGER NOT NULL REFERENCES users(id),
  type       TEXT NOT NULL CHECK (type IN
             ('created', 'field_changed', 'assigned', 'unassigned',
              'blocker_added', 'blocker_removed', 'comment', 'deleted')),
  field      TEXT,
  old_value  TEXT,
  new_value  TEXT,
  created_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS task_events_no_update BEFORE UPDATE ON task_events
BEGIN SELECT RAISE(ABORT, 'Task history cannot be changed'); END;

CREATE TRIGGER IF NOT EXISTS task_events_no_delete BEFORE DELETE ON task_events
BEGIN SELECT RAISE(ABORT, 'Task history cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS alert_dismissals (
  task_id  INTEGER NOT NULL REFERENCES tasks(id),
  user_id  INTEGER NOT NULL REFERENCES users(id),
  PRIMARY KEY (task_id, user_id)
);

CREATE TRIGGER IF NOT EXISTS due_date_change_revives_alerts
AFTER UPDATE OF due_date ON tasks WHEN OLD.due_date IS NOT NEW.due_date
BEGIN DELETE FROM alert_dismissals WHERE task_id = NEW.id; END;

CREATE INDEX IF NOT EXISTS idx_tasks_project_status ON tasks(project_id, status);
CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_members_user ON project_members(user_id);
CREATE INDEX IF NOT EXISTS idx_assignees_user ON task_assignees(user_id);
CREATE INDEX IF NOT EXISTS idx_blockers_blocker ON task_blockers(blocker_id);
CREATE INDEX IF NOT EXISTS idx_events_task ON task_events(task_id, id);
