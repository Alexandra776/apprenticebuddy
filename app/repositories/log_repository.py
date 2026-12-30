"""SQL access for ``log_entries`` and the ``log_entry_ksbs`` join table."""


class LogRepository:
    """Store and retrieve training log entries."""

    def __init__(self, db):
        self.db = db

    # ---- helpers -------------------------------------------------------
    @staticmethod
    def _escape_like(text):
        return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    def _attach_ksbs(self, rows):
        """Return rows as dicts, each with a ``ksbs`` list (one extra query)."""
        entries = [dict(row) for row in rows]
        if not entries:
            return entries
        ids = [entry["id"] for entry in entries]
        # Only "?" placeholders are interpolated; values are still bound parameters.
        placeholders = ",".join("?" * len(ids))
        links = self.db.execute(
            "SELECT lk.log_entry_id, k.id, k.code, k.title "
            "FROM log_entry_ksbs lk JOIN ksbs k ON k.id = lk.ksb_id "
            f"WHERE lk.log_entry_id IN ({placeholders}) ORDER BY k.code",
            ids,
        ).fetchall()
        by_entry = {}
        for link in links:
            by_entry.setdefault(link["log_entry_id"], []).append(
                {"id": link["id"], "code": link["code"], "title": link["title"]}
            )
        for entry in entries:
            entry["ksbs"] = by_entry.get(entry["id"], [])
        return entries

    def _where(self, user_id, activity_type, ksb_id, query):
        clauses, params = ["e.user_id = ?"], [user_id]
        if activity_type:
            clauses.append("e.activity_type = ?")
            params.append(activity_type)
        if ksb_id:
            clauses.append(
                "EXISTS (SELECT 1 FROM log_entry_ksbs lk "
                "WHERE lk.log_entry_id = e.id AND lk.ksb_id = ?)"
            )
            params.append(ksb_id)
        if query:
            clauses.append("e.description LIKE ? ESCAPE '\\'")
            params.append(f"%{self._escape_like(query)}%")
        return " AND ".join(clauses), params

    def _set_ksbs(self, entry_id, ksb_ids):
        self.db.execute("DELETE FROM log_entry_ksbs WHERE log_entry_id = ?", (entry_id,))
        self.db.executemany(
            "INSERT INTO log_entry_ksbs (log_entry_id, ksb_id) VALUES (?, ?)",
            [(entry_id, ksb_id) for ksb_id in ksb_ids],
        )

    # ---- create / update / delete -------------------------------------
    def create(self, user_id, cleaned):
        try:
            cursor = self.db.execute(
                "INSERT INTO log_entries (user_id, entry_date, hours, activity_type, description) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, cleaned["entry_date"], cleaned["hours"],
                 cleaned["activity_type"], cleaned["description"]),
            )
            self._set_ksbs(cursor.lastrowid, cleaned["ksb_ids"])
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return cursor.lastrowid

    def update(self, entry_id, cleaned):
        try:
            self.db.execute(
                "UPDATE log_entries SET entry_date = ?, hours = ?, activity_type = ?, "
                "description = ? WHERE id = ?",
                (cleaned["entry_date"], cleaned["hours"], cleaned["activity_type"],
                 cleaned["description"], entry_id),
            )
            self._set_ksbs(entry_id, cleaned["ksb_ids"])
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def delete(self, entry_id):
        self.db.execute("DELETE FROM log_entries WHERE id = ?", (entry_id,))
        self.db.commit()

    # ---- reads ---------------------------------------------------------
    def get(self, entry_id):
        row = self.db.execute(
            "SELECT e.*, u.name AS owner_name, u.mentor_id AS owner_mentor_id "
            "FROM log_entries e JOIN users u ON u.id = e.user_id WHERE e.id = ?",
            (entry_id,),
        ).fetchone()
        if row is None:
            return None
        return self._attach_ksbs([row])[0]

    def search(self, user_id, activity_type=None, ksb_id=None, query=None, limit=8, offset=0):
        where, params = self._where(user_id, activity_type, ksb_id, query)
        rows = self.db.execute(
            f"SELECT e.* FROM log_entries e WHERE {where} "
            "ORDER BY e.entry_date DESC, e.id DESC LIMIT ? OFFSET ?",
            params + [limit, offset],
        ).fetchall()
        return self._attach_ksbs(rows)

    def count(self, user_id, activity_type=None, ksb_id=None, query=None):
        where, params = self._where(user_id, activity_type, ksb_id, query)
        return self.db.execute(
            f"SELECT COUNT(*) FROM log_entries e WHERE {where}", params
        ).fetchone()[0]

    def recent(self, user_id, limit=5):
        return self.search(user_id, limit=limit)

    def all_for_user(self, user_id):
        rows = self.db.execute(
            "SELECT * FROM log_entries WHERE user_id = ? ORDER BY entry_date, id", (user_id,)
        ).fetchall()
        return self._attach_ksbs(rows)

    def total_hours(self, user_id):
        return self.db.execute(
            "SELECT COALESCE(SUM(hours), 0) FROM log_entries WHERE user_id = ?", (user_id,)
        ).fetchone()[0]

    def hours_by_type(self, user_id):
        return self.db.execute(
            "SELECT activity_type, SUM(hours) AS hours, COUNT(*) AS entries "
            "FROM log_entries WHERE user_id = ? GROUP BY activity_type ORDER BY hours DESC",
            (user_id,),
        ).fetchall()

    def totals(self):
        row = self.db.execute(
            "SELECT COUNT(*) AS entries, COALESCE(SUM(hours), 0) AS hours FROM log_entries"
        ).fetchone()
        return {"entries": row["entries"], "hours": row["hours"]}
