"""Rules for training log entries, including who may see or change them."""
from app.errors import NotFound, PermissionDenied, ValidationError
from app.validators import ACTIVITY_TYPES, to_int, validate_log_entry


def _csv_safe(value):
    """Neutralise spreadsheet formulas (CSV injection) in exported text."""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


class LogService:
    """Create, read, update, delete and export log entries."""

    def __init__(self, logs, ksbs, users, page_size=8):
        self.logs = logs
        self.ksbs = ksbs
        self.users = users
        self.page_size = page_size

    def ksb_options(self):
        return self.ksbs.list_all()

    def create(self, user, data):
        cleaned, errors = validate_log_entry(data, self.ksbs.all_ids())
        if errors:
            raise ValidationError(errors, data)
        return self.logs.create(user["id"], cleaned)

    def get_visible(self, actor, entry_id):
        """Return an entry the actor may view: the owner or the owner's mentor."""
        entry = self.logs.get(entry_id)
        if entry is None:
            raise NotFound("Log entry not found.")
        is_owner = entry["user_id"] == actor["id"]
        is_mentor = actor["role"] == "mentor" and entry["owner_mentor_id"] == actor["id"]
        if not (is_owner or is_mentor):
            raise PermissionDenied("You cannot view this entry.")
        return entry

    def get_owned(self, actor, entry_id):
        """Return an entry only if the actor owns it."""
        entry = self.logs.get(entry_id)
        if entry is None:
            raise NotFound("Log entry not found.")
        if entry["user_id"] != actor["id"]:
            raise PermissionDenied("You can only change your own entries.")
        return entry

    def update(self, actor, entry_id, data):
        self.get_owned(actor, entry_id)
        cleaned, errors = validate_log_entry(data, self.ksbs.all_ids())
        if errors:
            raise ValidationError(errors, data)
        self.logs.update(entry_id, cleaned)

    def delete(self, actor, entry_id):
        self.get_owned(actor, entry_id)
        self.logs.delete(entry_id)

    def search(self, user_id, args, page=1):
        """Return one page of a user's entries, filtered by validated criteria."""
        activity_type = args.get("activity_type") if args.get("activity_type") in ACTIVITY_TYPES else None
        ksb_id = to_int(args.get("ksb_id")) if args.get("ksb_id") else None
        query = (args.get("q") or "").strip()[:100] or None
        filters = {"activity_type": activity_type, "ksb_id": ksb_id, "q": query}

        criteria = {"activity_type": activity_type, "ksb_id": ksb_id, "query": query}
        total = self.logs.count(user_id, **criteria)
        pages = max(1, -(-total // self.page_size))
        page = min(max(1, page), pages)
        entries = self.logs.search(
            user_id, limit=self.page_size, offset=(page - 1) * self.page_size, **criteria
        )
        return {"entries": entries, "total": total, "page": page, "pages": pages, "filters": filters}

    def export_rows(self, user_id):
        """Rows for CSV download, header first."""
        rows = [["Date", "Hours", "Activity type", "Description", "KSBs"]]
        for entry in self.logs.all_for_user(user_id):
            rows.append([
                entry["entry_date"],
                entry["hours"],
                _csv_safe(entry["activity_type"]),
                _csv_safe(entry["description"]),
                " ".join(k["code"] for k in entry["ksbs"]),
            ])
        return rows
