"""Builds the summary data shown on each role's dashboard."""


class DashboardService:
    """Read-only aggregation for dashboards."""

    def __init__(self, users, logs, ksbs, reviews, target_hours):
        self.users = users
        self.logs = logs
        self.ksbs = ksbs
        self.reviews = reviews
        self.target_hours = target_hours

    def apprentice_summary(self, user_id):
        total = self.logs.total_hours(user_id)
        coverage = self.ksbs.coverage_for_user(user_id)
        percent = min(100, round(total / self.target_hours * 100)) if self.target_hours else 0
        return {
            "total_hours": total,
            "target_hours": self.target_hours,
            "percent": percent,
            "by_type": self.logs.hours_by_type(user_id),
            "coverage": coverage,
            "covered_count": sum(1 for row in coverage if row["entry_count"]),
            "ksb_total": len(coverage),
            "recent": self.logs.recent(user_id, 5),
            "latest_review": self.reviews.latest_for_apprentice(user_id),
        }

    def mentor_summary(self, mentor_id):
        return {"mentees": self.users.mentee_summaries(mentor_id)}

    def admin_summary(self):
        totals = self.logs.totals()
        return {
            "apprentices": self.users.count_by_role("apprentice"),
            "mentors": self.users.count_by_role("mentor"),
            "admins": self.users.count_by_role("admin"),
            "entries": totals["entries"],
            "hours": totals["hours"],
            "unassigned": self.users.list_unassigned_apprentices(),
        }
