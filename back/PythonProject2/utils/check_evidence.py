from api.database import get_db
from api.models.personal_center import Evidence

db = next(get_db())
evidences = db.query(Evidence).limit(10).all()
print('证据数量:', len(evidences))
for evidence in evidences:
    print('ID:', evidence.id, 'Case ID:', evidence.case_id, 'Device Fingerprint:', evidence.device_fingerprint)