import random
from datetime import datetime, timedelta

from db import get_mysql_connection, get_mongo_db
from routes.analysis import COLLECTION, get_form_options, build_document

SAMPLE_USERS = [
    ("Ayse", "My skin gets oilier in summer."),
    ("Mehmet", ""),
    ("Zeynep", "I break out before exams."),
    ("Can", "Looking for something simple for mornings."),
    ("Elif", "My skin feels tight after washing."),
    ("Deniz", ""),
    ("Selin", "I want to try retinol for the first time."),
    ("Emre", "Redness around my nose."),
    ("Ece", "Student budget, please keep it cheap."),
    ("Kerem", ""),
]

BUDGETS = [200, 350, 500, 750, 1000, 1500]


def main():
    random.seed(306)

    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        skin_types, concerns = get_form_options(cursor)
        if not skin_types or not concerns:
            print("MySQL has no skin types or concerns. Run schema.sql and seed_mysql.sql first.")
            return

        collection = get_mongo_db()[COLLECTION]
        collection.delete_many({})

        docs = []
        for i, (name, note) in enumerate(SAMPLE_USERS):
            skin_type = skin_types[i % len(skin_types)]
            picked = random.sample(concerns, k=min(len(concerns), random.randint(1, 3)))

            data = {
                "user_name": name,
                "skin_type": {"id": skin_type["skin_type_id"], "name": skin_type["type_name"]},
                "concerns": [{"id": c["concern_id"], "name": c["concern_name"]} for c in picked],
                "sensitive": i % 3 == 0,
                "budget": float(random.choice(BUDGETS)),
                "note": note,
            }
            doc = build_document(cursor, data)
            doc["created_at"] = datetime.now() - timedelta(days=len(SAMPLE_USERS) - i)
            docs.append(doc)

        collection.insert_many(docs)

        with_recs = sum(1 for d in docs if d["recommendations"])
        with_warnings = sum(1 for d in docs if d["conflict_warnings"])
        print(f"Inserted {len(docs)} analyses into '{COLLECTION}'.")
        print(f"{with_recs} have recommendations, {with_warnings} have conflict warnings.")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
