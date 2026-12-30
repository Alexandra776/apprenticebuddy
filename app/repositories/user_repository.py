"""SQL access for the ``users`` table."""


class UserRepository:
    """Create, read, update and delete users."""

    def __init__(self, db):
        self.db = db

    def get_by_id(self, user_id):
        return self.db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    def get_by_email(self, email):
        return self.db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    def create(self, name, email, password_hash, role="apprentice", mentor_id=None):
        cursor = self.db.execute(
            "INSERT INTO users (name, email, password_hash, role, mentor_id) VALUES (?, ?, ?, ?, ?)",
            (name, email, password_hash, role, mentor_id),
        )
        self.db.commit()
        return cursor.lastrowid

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def list_all(self):
        return self.db.execute(
            "SELECT u.*, m.name AS mentor_name FROM users u "
            "LEFT JOIN users m ON m.id = u.mentor_id ORDER BY u.role, u.name"
        ).fetchall()

    def list_by_role(self, role):
        return self.db.execute(
            "SELECT * FROM users WHERE role = ? ORDER BY name", (role,)
        ).fetchall()

    def count_by_role(self, role):
        return self.db.execute("SELECT COUNT(*) FROM users WHERE role = ?", (role,)).fetchone()[0]

    def list_unassigned_apprentices(self):
        return self.db.execute(
            "SELECT * FROM users WHERE role = 'apprentice' AND mentor_id IS NULL ORDER BY name"
        ).fetchall()

    def mentee_summaries(self, mentor_id):
        """Each mentee with total hours, last entry date and last review date."""
        return self.db.execute(
            """
            SELECT u.id, u.name, u.email,
                   COALESCE((SELECT SUM(hours) FROM log_entries WHERE user_id = u.id), 0) AS total_hours,
                   (SELECT MAX(entry_date) FROM log_entries WHERE user_id = u.id) AS last_entry,
                   (SELECT MAX(review_date) FROM reviews WHERE apprentice_id = u.id) AS last_review
            FROM users u
            WHERE u.mentor_id = ?
            ORDER BY u.name
            """,
            (mentor_id,),
        ).fetchall()

    def update(self, user_id, name, role, mentor_id):
        self.db.execute(
            "UPDATE users SET name = ?, role = ?, mentor_id = ? WHERE id = ?",
            (name, role, mentor_id, user_id),
        )
        self.db.commit()

    def delete(self, user_id):
        self.db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        self.db.commit()
