import json, os
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
import firebase_admin
from firebase_admin import credentials, firestore, messaging

TZ=ZoneInfo('Asia/Kolkata')
raw=os.environ['FIREBASE_SERVICE_ACCOUNT_JSON']
info=json.loads(raw)
try: app=firebase_admin.get_app('careloop-worker')
except ValueError: app=firebase_admin.initialize_app(credentials.Certificate(info), name='careloop-worker')
db=firestore.client(app=app)
now=datetime.now(TZ)
today=now.date()
sent=0
for snap in db.collection('reminders').stream():
    item=snap.to_dict() or {}
    if item.get('status')=='Taken': continue
    try:
        start=date.fromisoformat(item.get('reminder_date',''))
        hh,mm=map(int,(item.get('reminder_time') or '09:00').split(':'))
        scheduled=datetime.combine(today,datetime.min.time(),tzinfo=TZ).replace(hour=hh,minute=mm)
    except Exception:
        continue
    rule=item.get('repeat_rule','Once')
    if rule=='Once' and start!=today: continue
    if rule=='Once' and start>today: continue
    if rule not in ('Once','Every day','Selected weekdays'): continue
    if rule=='Selected weekdays':
        days=set(str(x) for x in item.get('repeat_days',[]))
        if str(today.weekday()) not in days: continue
    if rule=='Once' and start<today: continue
    if now<scheduled: continue
    if item.get('last_taken_date')==today.isoformat(): continue
    due_key='scheduled:'+today.isoformat()
    snooze=item.get('snooze_until')
    if snooze:
        try:
            snooze_dt=datetime.fromisoformat(snooze)
            if snooze_dt.tzinfo is None:snooze_dt=snooze_dt.replace(tzinfo=TZ)
            if now<snooze_dt: continue
            due_key='snooze:'+snooze
        except Exception: pass
    if item.get('last_alert_key')==due_key: continue
    owner=(item.get('owner_email') or '').strip().lower()
    if not owner: continue
    tokens=db.collection('notification_tokens').where('owner_email','==',owner).where('enabled','==',True).stream()
    token_list=[(d.id,(d.to_dict() or {}).get('token')) for d in tokens]
    for token_id,token in token_list:
        if not token: continue
        try:
            messaging.send(messaging.Message(
                notification=messaging.Notification(title='Careloop medicine reminder',body='It is time for: '+str(item.get('title','your reminder'))),
                data={'type':'careloop_reminder','reminder_id':str(item.get('reminder_id',''))},
                token=token),app=app)
            sent+=1
        except Exception as exc:
            # Disable invalid/unregistered tokens so they are not retried forever.
            code=getattr(exc,'code',None)
            if code and ('registration-token-not-registered' in str(code) or 'invalid-registration-token' in str(code)):
                db.collection('notification_tokens').document(token_id).set({'enabled':False},merge=True)
    snap.reference.set({'last_alert_key':due_key,'last_push_at':now.isoformat()},merge=True)
print(f'FCM reminder pushes sent: {sent}')
