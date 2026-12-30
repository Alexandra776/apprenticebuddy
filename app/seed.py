"""Fictional demonstration data. Contains no real people or company information."""
import random
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

from app.repositories.ksb_repository import KsbRepository
from app.repositories.log_repository import LogRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.user_repository import UserRepository
from app.validators import ACTIVITY_TYPES

# Simplified, fictional descriptors. Replace with your own standard's wording if required.
KSBS = [
    ("K1", "Software development lifecycle and methodologies", "Knowledge"),
    ("K2", "Data structures and algorithms", "Knowledge"),
    ("K3", "Databases and data modelling", "Knowledge"),
    ("K4", "Software testing and quality assurance", "Knowledge"),
    ("K5", "Security and secure coding", "Knowledge"),
    ("S1", "Write clean, maintainable code", "Skill"),
    ("S2", "Design and build software solutions", "Skill"),
    ("S3", "Test, debug and fix defects", "Skill"),
    ("S4", "Use version control and CI/CD", "Skill"),
    ("S5", "Communicate technical information", "Skill"),
    ("B1", "Takes responsibility for own learning", "Behaviour"),
    ("B2", "Works collaboratively in a team", "Behaviour"),
]

ADMIN = ("Alex Morgan", "admin@apprenticebuddy.test", "Admin123!")
MENTORS = [
    ("Priya Shah", "priya.mentor@apprenticebuddy.test"),
    ("Daniel Okafor", "daniel.mentor@apprenticebuddy.test"),
]
APPRENTICES = [
    ("Luke Bennett", "luke@apprenticebuddy.test", 0),
    ("Aisha Khan", "aisha@apprenticebuddy.test", 0),
    ("Michael Reyes", "michael@apprenticebuddy.test", 1),
    ("Sam Carter", "sam@apprenticebuddy.test", 1),
    ("Jordan Blake", "jordan@apprenticebuddy.test", None),
]
MENTOR_PASSWORD = "Mentor123!"
APPRENTICE_PASSWORD = "Apprentice123!"

DESCRIPTIONS = [
    "Worked through a tutorial on SQL joins and wrote practice queries.",
    "Attended a workshop on unit testing and wrote tests for a small module.",
    "Paired with my mentor to review a pull request and discuss naming.",
    "Researched REST API design and summarised findings for the team.",
    "Refactored a long function into smaller, testable functions.",
    "Studied the agile manifesto and mapped it to our sprint ceremonies.",
    "Practised debugging with breakpoints on a failing integration test.",
    "Shadowed a senior developer during a release and noted the checklist.",
    "Completed an online module on secure coding and input validation.",
    "Prepared evidence notes for my next progress review.",
]
REVIEW_COMMENTS = [
    "Good steady progress and clear notes. Keep linking activities to specific KSBs.",
    "Strong effort on testing. Aim for more varied activity types next month.",
    "Reflections are improving. Try to record outcomes, not only what you did.",
]


def seed_database(db):
    """Insert demo users, KSBs, log entries and reviews (only into an empty database)."""
    users, ksbs = UserRepository(db), KsbRepository(db)
    logs, reviews = LogRepository(db), ReviewRepository(db)
    rng = random.Random(42)

    for code, title, category in KSBS:
        ksbs.create(code, title, category)
    ksb_ids = sorted(ksbs.all_ids())

    users.create(ADMIN[0], ADMIN[1], generate_password_hash(ADMIN[2]), "admin")
    mentor_ids = [
        users.create(name, email, generate_password_hash(MENTOR_PASSWORD), "mentor")
        for name, email in MENTORS
    ]

    today = date.today()
    for name, email, mentor_index in APPRENTICES:
        mentor_id = mentor_ids[mentor_index] if mentor_index is not None else None
        user_id = users.create(
            name, email, generate_password_hash(APPRENTICE_PASSWORD), "apprentice", mentor_id
        )
        for _ in range(12):
            logs.create(user_id, {
                "entry_date": (today - timedelta(days=rng.randint(1, 90))).isoformat(),
                "hours": rng.choice([1, 1.5, 2, 2.5, 3, 4]),
                "activity_type": rng.choice(ACTIVITY_TYPES),
                "description": rng.choice(DESCRIPTIONS),
                "ksb_ids": rng.sample(ksb_ids, rng.randint(1, 3)),
            })
        if mentor_id:
            for offset, comment in enumerate(REVIEW_COMMENTS[:2]):
                reviews.create(user_id, mentor_id, {
                    "review_date": (today - timedelta(days=60 - 30 * offset)).isoformat(),
                    "rating": rng.randint(3, 5),
                    "comments": comment,
                })
