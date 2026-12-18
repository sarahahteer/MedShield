from datetime import datetime, timedelta
from app import app, db, AuditLog

demo_events = [
    ("demo_test_user", "192.0.2.10"),
    ("demo_test_user", "198.51.100.22"),
    ("demo_test_user", "203.0.113.35"),
    ("demo_reception", "192.0.2.45"),
    ("demo_doctor", "198.51.100.57"),
]

with app.app_context():
    added = 0

    for index, (username, ip) in enumerate(demo_events):
        detail = f"{username} | IP: {ip} | DEMO ONLY"

        exists = AuditLog.query.filter_by(
            action="Login failed",
            detail=detail
        ).first()

        if exists:
            continue

        event = AuditLog(
            username="Demo Security Test",
            role="Demo",
            action="Login failed",
            detail=detail,
            timestamp=datetime.utcnow() - timedelta(minutes=index * 3)
        )

        db.session.add(event)
        added += 1

    db.session.commit()
    print(f"SUCCESS: Added {added} demo IP events.")
    print("These are fictional test records only.")
