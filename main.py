import csv
import psycopg2

DB_CONFIG = {
    "host":     "localhost",
    "port":     5432,
    "dbname":   "edtech_db",
    "user":     "edtech_user",
    "password": "edtech_pass",
}

CSV_PATH = "scores.csv"


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def load_scores(csv_path, conn):
    imported = 0
    skipped  = 0

    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        cursor = conn.cursor()

        for row in reader:
            # Skip rows whose required fields are missing or non-numeric
            # (e.g. abandoned quizzes leave a blank or "N/A" score).
            try:
                student_id   = int(row["student_id"])
                quiz_id      = int(row["quiz_id"])
                score        = float(row["score"])
                submitted_at = row["submitted_at"]
            except (KeyError, TypeError, ValueError):
                skipped += 1
                continue

            # Idempotent upsert: the natural key is (student_id, quiz_id).
            # quiz_results has no unique constraint on that pair, so we look
            # up the existing record first and UPDATE it; otherwise INSERT.
            cursor.execute(
                "SELECT result_id FROM quiz_results "
                "WHERE student_id = %s AND quiz_id = %s",
                (student_id, quiz_id),
            )
            existing = cursor.fetchone()

            if existing is not None:
                cursor.execute(
                    "UPDATE quiz_results "
                    "SET score = %s, submitted_at = %s "
                    "WHERE result_id = %s",
                    (score, submitted_at, existing[0]),
                )
            else:
                cursor.execute(
                    "INSERT INTO quiz_results (student_id, quiz_id, score, submitted_at) "
                    "VALUES (%s, %s, %s, %s)",
                    (student_id, quiz_id, score, submitted_at),
                )
            imported += 1

        conn.commit()
        cursor.close()

    print(f"Imported: {imported}, Skipped: {skipped}")


def main():
    conn = get_connection()
    load_scores(CSV_PATH, conn)
    conn.close()


if __name__ == "__main__":
    main()
