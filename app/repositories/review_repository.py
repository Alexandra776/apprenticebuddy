"""SQL access for the ``reviews`` table."""


class ReviewRepository:
    """Store and retrieve mentor reviews."""

    def __init__(self, db):
        self.db = db

    def create(self, apprentice_id, mentor_id, cleaned):
        cursor = self.db.execute(
            "INSERT INTO reviews (apprentice_id, mentor_id, review_date, comments, rating) "
            "VALUES (?, ?, ?, ?, ?)",
            (apprentice_id, mentor_id, cleaned["review_date"], cleaned["comments"], cleaned["rating"]),
        )
        self.db.commit()
        return cursor.lastrowid

    def list_for_apprentice(self, apprentice_id):
        return self.db.execute(
            "SELECT r.*, m.name AS mentor_name FROM reviews r "
            "LEFT JOIN users m ON m.id = r.mentor_id "
            "WHERE r.apprentice_id = ? ORDER BY r.review_date DESC, r.id DESC",
            (apprentice_id,),
        ).fetchall()

    def latest_for_apprentice(self, apprentice_id):
        return self.db.execute(
            "SELECT r.*, m.name AS mentor_name FROM reviews r "
            "LEFT JOIN users m ON m.id = r.mentor_id "
            "WHERE r.apprentice_id = ? ORDER BY r.review_date DESC, r.id DESC LIMIT 1",
            (apprentice_id,),
        ).fetchone()
