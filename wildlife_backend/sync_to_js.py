import sqlite3
import json
import os
import re

def sync_sqlite_to_js(db_path=None, js_path=None):
    if db_path is None:
        db_path = os.path.join(os.path.dirname(__file__), "wildlife_drone.db")
    if js_path is None:
        js_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../js/apiService.js"))

    if not os.path.exists(db_path):
        print(f"[WARN] Database file not found: {db_path}")
        return False

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
    SELECT d.id, d.confidence_percent, d.latitude, d.longitude, d.detected_at, d.image_url, d.notes, s.common_name as animal, s.scientific_name as species, z.name as zone
    FROM detections d
    JOIN species s ON d.species_id = s.id
    LEFT JOIN zones z ON d.zone_id = z.id
    ORDER BY d.detected_at DESC
    """)

    rows = cursor.fetchall()
    items = []
    for idx, r in enumerate(rows):
        pub_id = r["image_url"].split("/")[-1].split(".")[0]
        ts = r["detected_at"]
        time_str = ts.split(" ")[1] if " " in ts else "04:39:56"
        
        try:
            parts = [int(x) for x in time_str.split(":")]
            h, m, s = parts[0], parts[1], parts[2]
            ampm = "AM" if h < 12 else "PM"
            h12 = h % 12 or 12
            formatted_time = f"{h12:02d}:{m:02d}:{s:02d} {ampm}"
        except Exception:
            formatted_time = time_str

        conf_rounded = round(r["confidence_percent"], 1)

        items.append({
            "id": r["id"],
            "animal": f"{r['animal']} ({conf_rounded}% Accuracy)",
            "species": r["species"],
            "accuracy": conf_rounded,
            "confidence": round(conf_rounded),
            "lat": r["latitude"],
            "lng": r["longitude"],
            "zone": r["zone"] or "Forest Zone A",
            "time": formatted_time,
            "timestamp": r["detected_at"].replace(" ", "T") + "Z",
            "droneId": "DRN-001",
            "altitude": 45,
            "image": r["image_url"],
            "status": "ANIMAL DETECTED",
            "notes": r["notes"] or f"Cloudinary CDN Asset ({pub_id}) | Classified as {r['animal']} with {conf_rounded}% accuracy"
        })

    conn.close()

    if os.path.exists(js_path):
        with open(js_path, "r", encoding="utf-8") as f:
            code = f.read()

        json_dumps = json.dumps(items, indent=6)
        new_code = re.sub(
            r"detections:\s*\[[\s\S]*?\n\s*\],\n\s*alerts:",
            f"detections: {json_dumps},\n\n    alerts:",
            code
        )

        with open(js_path, "w", encoding="utf-8") as f:
            f.write(new_code)
        print(f"Generated {len(items)} Cloudinary detection objects from SQLite & updated {js_path}")
        return True
    return False

if __name__ == "__main__":
    sync_sqlite_to_js()

