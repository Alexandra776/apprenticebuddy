"""Small helpers shared by route modules."""


def form_to_dict(form):
    """Convert a Werkzeug form to a plain dict (``ksb_ids`` stays a list)."""
    data = {key: form.get(key, "") for key in form}
    data["ksb_ids"] = form.getlist("ksb_ids")
    return data


def page_number(args):
    """Read ``?page=`` safely; anything invalid becomes page 1."""
    try:
        return max(1, int(args.get("page", 1)))
    except (TypeError, ValueError):
        return 1
