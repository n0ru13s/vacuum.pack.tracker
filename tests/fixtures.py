"""Made-up sample data, with dates set relative to today so the tests do not go stale."""
import csv, datetime, json, os, tempfile

def _d(offset):
    return (datetime.date.today() + datetime.timedelta(days=offset)).isoformat()

def entries():
    def e(n, name, desc, loc, cont, packed, expiry, modified, status):
        return {"id": "00000000-0000-4000-8000-00000000000%d" % n, "name": name, "description": desc,
                "storage_location": loc, "storage_type": "Fresh & Save", "fill_level": "FULL", "sealed": "yes",
                "container": cont, "food_group": "", "entry_date": _d(packed), "expiration_date": _d(expiry),
                "last_modified": _d(modified) + " 10:00", "status": status, "photo_url": ""}
    return [
        e(1, "Sample - Dark Roast", "Cocoa, caramel", "Freezer", "12 / S / AAA1", -60, 20, -60, "Active"),
        e(2, "Sample - Light Roast", "Citrus", "Cupboard", "11 / S / BBB2", -200, -110, -200, "Active"),
        e(3, "Sample - Old Beans", "", "Freezer", "12 / S / AAA1", -300, -210, -225, "Archived"),
    ]

def write_json():
    path = os.path.join(tempfile.mkdtemp(), "sample-export.json")
    with open(path, "w") as f:
        json.dump({"generatedAt": _d(0) + "T00:00:00.000Z", "entries": entries(), "storages": [], "foodGroups": []}, f)
    return path

def write_csv():
    rows = entries()
    path = os.path.join(tempfile.mkdtemp(), "sample-export.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return path
