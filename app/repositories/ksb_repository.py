"""SQL access for the ``ksbs`` table."""


class KsbRepository:
    """Read Knowledge, Skill and Behaviour (KSB) records."""

    def __init__(self, db):
        self.db = db

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM ksbs").fetchone()[0]

    def create(self, code, title, category):
        self.db.execute(
            "INSERT INTO ksbs (code, title, category) VALUES (?, ?, ?)", (code, title, category)
        )
        self.db.commit()

    def list_all(self):
        return self.db.execute("SELECT * FROM ksbs ORDER BY code").fetchall()

    def all_ids(self):
        return {row["id"] for row in self.db.execute("SELECT id FROM ksbs").fetchall()}

    def coverage_for_user(self, user_id):
        """Every KSB with the number of this user's log entries that evidence it."""
        return self.db.execute(
            """
            SELECT k.id, k.code, k.title, k.category, COUNT(e.id) AS entry_count
            FROM ksbs k
            LEFT JOIN log_entry_ksbs lk ON lk.ksb_id = k.id
            LEFT JOIN log_entries e ON e.id = lk.log_entry_id AND e.user_id = ?
            GROUP BY k.id
            ORDER BY k.code
            """,
            (user_id,),
        ).fetchall()
