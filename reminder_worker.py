
import json
import os
from datetime import datetime, date, time
from zoneinfo import ZoneInfo

import firebase_admin
from firebase_admin import credentials, firestore, messaging

TZ = ZoneInfo("Asia/Kolkata")

raw = os.environ["FIREBASE_SERVICE_ACCOUNT_JSON"]
info = json.loads(raw)

try:
    app = firebase_admin.get_app("careloop-worker")
except ValueError:
    app = firebase_admin.initialize_app(
        credentials.Certificate(info),
        name="careloop-worker"
    )

db = firestore.client(app=app)
now = datetime.now(TZ)
today = now.date()

sent = 0
skipped = 0
failed = 0

for snap in db.collection("reminders").stream():
    item = snap.to_dict() or {}

    if item.get("status") == "Taken":
        continue

    try:
        start = date.fromisoformat(item.get("reminder_date", ""))
        if today < start:
            continue

        hh, mm = map(
            int,
            (item.get("reminder_time") or "09:00").split(":")
        )

        scheduled = datetime.combine(
            today, time(hh, mm), tzinfo=TZ
        )

    except (ValueError, TypeError):
        skipped += 1
        continue

    rule = item.get("repeat_rule", "Once")

    if rule == "Once":
        if start != today:
            continue

    elif rule == "Every day":
        pass

    elif rule == "Selected weekdays":
        days = {str(x) for x in item.get("repeat_days", [])}
        if str(today.weekday()) not in days:
            continue

    else:
        skipped += 1
        continue

    if now < scheduled:
        continue

    if item.get("last_taken_date") == today.isoformat():
        continue

    due_key = "scheduled:" + today.isoformat()

    snooze = item.get("snooze_until")

    if snooze:
        try:
            snooze_dt = datetime.fromisoformat(snooze)

            if snooze_dt.tzinfo is None:
                snooze_dt = snooze_dt.replace(tzinfo=TZ)

            if now < snooze_dt:
                continue

            due_key = "snooze:" + snooze

        except (ValueError, TypeError):
            pass

    if item.get("last_alert_key") == due_key:
        continue

    owner = (item.get("owner_email") or "").strip().lower()

    if not owner:
        skipped += 1
        continue

    token_docs = db.collection("notification_tokens").where(
        "owner_email", "==", owner
    ).where(
        "enabled", "==", True
    ).stream()

    token_list = [
        (doc.id, (doc.to_dict() or {}).get("token"))
        for doc in token_docs
    ]

    successful = 0

    for token_id, token in token_list:
        if not token:
            continue

        try:
            messaging.send(
                messaging.Message(
                    notification=messaging.Notification(
                        title="Careloop medicine reminder",
                        body="It is time for: " + str(
                            item.get("title", "your reminder")
                        )
                    ),
                    data={
                        "type": "careloop_reminder",
                        "reminder_id": str(
                            item.get("reminder_id", "")
                        )
                    },
                    token=token
                ),
                app=app
            )

            successful += 1
            sent += 1

        except Exception as exc:
            failed += 1
            print("FCM send failed:", str(exc))

            code = getattr(exc, "code", None)

            if code and (
                "registration-token-not-registered" in str(code)
                or "invalid-registration-token" in str(code)
            ):
                db.collection("notification_tokens").document(
                    token_id
                ).set({"enabled": False}, merge=True)

    # Only mark the reminder as sent if at least one device
    # successfully accepted the FCM message.
    if successful > 0:
        snap.reference.set(
            {
                "last_alert_key": due_key,
                "last_push_at": now.isoformat()
            },
            merge=True
        )
    else:
        skipped += 1

print(
    f"FCM pushes sent: {sent}; "
    f"failed: {failed}; skipped: {skipped}"
)
