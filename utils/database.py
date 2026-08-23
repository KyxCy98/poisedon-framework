import os
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")

_connections = {}

def _db_path(workspace):
    os.makedirs(DB_DIR, exist_ok=True)
    return os.path.join(DB_DIR, f"{workspace}.db")

def get_db(workspace="default"):
    if workspace not in _connections:
        path = _db_path(workspace)
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        _init_schema(conn)
        _connections[workspace] = conn
    return _connections[workspace]

def close_all():
    for conn in _connections.values():
        conn.close()
    _connections.clear()

def _init_schema(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS settings (
            key   TEXT PRIMARY KEY,
            value TEXT
        );

        CREATE TABLE IF NOT EXISTS targets (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            target   TEXT NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS aliases (
            name       TEXT PRIMARY KEY,
            command    TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS logs (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            level     TEXT DEFAULT 'INFO',
            type      TEXT,
            message   TEXT
        );

        CREATE TABLE IF NOT EXISTS module_history (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            module    TEXT,
            subcmd    TEXT,
            target    TEXT,
            status    TEXT DEFAULT 'success',
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS output_files (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            path       TEXT,
            module     TEXT,
            target     TEXT,
            size       INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS workspaces (
            name       TEXT PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_used  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()

# ── Settings ──
def setting_set(workspace, key, value):
    db = get_db(workspace)
    db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    db.commit()

def setting_get(workspace, key, default=None):
    db = get_db(workspace)
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default

# ── Targets ──
def targets_list(workspace):
    db = get_db(workspace)
    return [row["target"] for row in db.execute("SELECT target FROM targets ORDER BY id").fetchall()]

def target_add(workspace, target):
    db = get_db(workspace)
    db.execute("INSERT INTO targets (target) VALUES (?)", (target,))
    db.commit()
    log(workspace, "INFO", "target", f"Target added: {target}")

def targets_import(workspace, values):
    db = get_db(workspace)
    rows = [(v,) for v in values if v]
    db.executemany("INSERT INTO targets (target) VALUES (?)", rows)
    db.commit()
    log(workspace, "INFO", "target", f"Imported {len(rows)} targets")

def target_clear(workspace):
    db = get_db(workspace)
    db.execute("DELETE FROM targets")
    db.commit()
    log(workspace, "INFO", "target", "All targets cleared")

# ── Aliases ──
def aliases_all(workspace):
    db = get_db(workspace)
    return {row["name"]: row["command"] for row in db.execute("SELECT name, command FROM aliases").fetchall()}

def alias_set_db(workspace, name, command):
    db = get_db(workspace)
    db.execute("INSERT OR REPLACE INTO aliases (name, command) VALUES (?, ?)", (name, command))
    db.commit()
    log(workspace, "INFO", "alias", f"Alias set: {name} = {command}")

def alias_remove(workspace, name):
    db = get_db(workspace)
    db.execute("DELETE FROM aliases WHERE name = ?", (name,))
    db.commit()
    log(workspace, "INFO", "alias", f"Alias removed: {name}")

# ── Module History ──
def module_log(workspace, module, subcmd, target, status="success"):
    db = get_db(workspace)
    db.execute(
        "INSERT INTO module_history (module, subcmd, target, status) VALUES (?, ?, ?, ?)",
        (module, subcmd or "", target or "", status)
    )
    db.commit()

# ── Output Files ──
def output_log(workspace, path, module, target, size=0):
    db = get_db(workspace)
    db.execute(
        "INSERT INTO output_files (path, module, target, size) VALUES (?, ?, ?, ?)",
        (path, module, target, size)
    )
    db.commit()

# ── Logs ──
def log(workspace, level, typ, message):
    db = get_db(workspace)
    db.execute(
        "INSERT INTO logs (level, type, message) VALUES (?, ?, ?)",
        (level, typ, message)
    )
    db.commit()

def log_error(workspace, message):
    log(workspace, "ERROR", "error", message)

def log_command(workspace, cmd):
    log(workspace, "INFO", "command", cmd)

def log_workspace(workspace, action):
    log(workspace, "INFO", "workspace", action)

# ── Workspace tracking ──
def workspace_register(name):
    db = get_db("default")
    db.execute(
        "INSERT OR IGNORE INTO workspaces (name) VALUES (?)",
        (name,)
    )
    db.execute(
        "UPDATE workspaces SET last_used = CURRENT_TIMESTAMP WHERE name = ?",
        (name,)
    )
    db.commit()

def workspace_list_db():
    db = get_db("default")
    return [
        {"name": row["name"], "created": row["created_at"], "last_used": row["last_used"]}
        for row in db.execute("SELECT name, created_at, last_used FROM workspaces ORDER BY name").fetchall()
    ]

def workspace_delete_db(name):
    db = get_db("default")
    db.execute("DELETE FROM workspaces WHERE name = ?", (name,))
    db.commit()
    # Drop the workspace-specific database
    path = _db_path(name)
    if os.path.isfile(path):
        os.remove(path)

# ── Stats ──
def workspace_stats(workspace):
    db = get_db(workspace)
    stats = {}
    stats["targets"] = db.execute("SELECT COUNT(*) as c FROM targets").fetchone()["c"]
    stats["logs"] = db.execute("SELECT COUNT(*) as c FROM logs").fetchone()["c"]
    stats["errors"] = db.execute("SELECT COUNT(*) as c FROM logs WHERE level = 'ERROR'").fetchone()["c"]
    stats["commands"] = db.execute("SELECT COUNT(*) as c FROM logs WHERE type = 'command'").fetchone()["c"]
    stats["modules"] = db.execute("SELECT COUNT(*) as c FROM module_history").fetchone()["c"]
    stats["output_files"] = db.execute("SELECT COUNT(*) as c FROM output_files").fetchone()["c"]
    stats["aliases"] = db.execute("SELECT COUNT(*) as c FROM aliases").fetchone()["c"]
    return stats
