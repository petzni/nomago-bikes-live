"""Izvoz postaj sistema v CSV (ime, številka, lokacija, stojala, občina).

  DATABASE_URL=... python tools/export_stations.py cc postaje.csv
"""
import csv
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402

doms = sys.argv[1].split(",")
con = C.connect()
ph = ",".join("?" * len(doms))
rows = con.execute(f"""SELECT s.name, s.number, s.lat, s.lng, s.racks, c.name, s.last_seen
                       FROM stations s LEFT JOIN cities c ON c.uid = s.city_uid
                       WHERE s.spot = 1 AND s.domain IN ({ph}) ORDER BY c.name, s.name""", doms).fetchall()
latest = max((r[6] or 0) for r in rows) if rows else 0
buf = io.StringIO()
w = csv.writer(buf, delimiter=";")
w.writerow(["ime", "stevilka", "lat", "lng", "stojala", "obcina", "aktivna"])
for name, num, lat, lng, racks, city, seen in rows:
    w.writerow([name, num, f"{lat:.6f}", f"{lng:.6f}", racks, city, "da" if seen and latest - seen < 86400 else "ne"])
text = buf.getvalue()
if len(sys.argv) > 2:
    open(sys.argv[2], "w", encoding="utf-8-sig").write(text)
else:
    sys.stdout.write(text)
if os.environ.get("GITHUB_ACTIONS"):
    lines = text.splitlines()
    for i in range(0, len(lines), 50):
        chunk = "%0A".join(l.replace("%", "%25") for l in lines[i:i + 50])
        print(f"::notice title=csv {i // 50:03d}::{chunk}")
