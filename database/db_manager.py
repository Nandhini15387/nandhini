import sqlite3
from contextlib import closing


DATABASE_NAME = "sentinel_x.db"


def get_connection():
    return sqlite3.connect(DATABASE_NAME)


def initialize_database():

    with closing(get_connection()) as connection:

        cursor = connection.cursor()

        # ==========================================
        # 1. CREATE INCIDENT TABLE IF NOT EXISTS
        # ==========================================

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                timestamp TEXT,

                severity TEXT,

                root_cause TEXT,

                cpu REAL,

                memory REAL,

                disk REAL,

                recovery_status TEXT,

                verification_status TEXT,

                incident_source TEXT DEFAULT 'LOCAL',

                cloud_status TEXT,

                cloud_http_status INTEGER,

                cloud_response_time REAL,

                cloud_recovery_status TEXT

            )
            """
        )

        # ==========================================
        # 2. SAFE DATABASE MIGRATION
        # ==========================================

        cursor.execute("PRAGMA table_info(incidents)")

        existing_columns = {
            column[1]
            for column in cursor.fetchall()
        }

        new_columns = {
            "incident_source": "TEXT DEFAULT 'LOCAL'",
            "cloud_status": "TEXT",
            "cloud_http_status": "INTEGER",
            "cloud_response_time": "REAL",
            "cloud_recovery_status": "TEXT"
        }

        for column_name, column_type in new_columns.items():

            if column_name not in existing_columns:

                cursor.execute(
                    f"""
                    ALTER TABLE incidents
                    ADD COLUMN {column_name} {column_type}
                    """
                )

        connection.commit()


def save_incident(incident):

    with closing(get_connection()) as connection:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO incidents (

                timestamp,
                severity,
                root_cause,
                cpu,
                memory,
                disk,
                recovery_status,
                verification_status,
                incident_source,
                cloud_status,
                cloud_http_status,
                cloud_response_time,
                cloud_recovery_status

            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,

            (
                incident["timestamp"],
                incident["severity"],
                incident["root_cause"],
                incident["cpu"],
                incident["memory"],
                incident["disk"],
                incident["recovery_status"],
                incident["verification_status"],
                incident.get("incident_source", "LOCAL"),
                incident.get("cloud_status"),
                incident.get("cloud_http_status"),
                incident.get("cloud_response_time"),
                incident.get("cloud_recovery_status")
            )
        )

        connection.commit()


def get_incidents():

    with closing(get_connection()) as connection:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT

                id,
                timestamp,
                severity,
                root_cause,
                cpu,
                memory,
                disk,
                recovery_status,
                verification_status,
                incident_source,
                cloud_status,
                cloud_http_status,
                cloud_response_time,
                cloud_recovery_status

            FROM incidents

            ORDER BY id DESC
            """
        )

        rows = cursor.fetchall()

    columns = [

        "ID",
        "Timestamp",
        "Severity",
        "Root Cause",
        "CPU",
        "Memory",
        "Disk",
        "Recovery",
        "Verification",
        "Source",
        "Cloud Status",
        "Cloud HTTP Status",
        "Cloud Response Time",
        "Cloud Recovery"

    ]

    return [
        dict(zip(columns, row))
        for row in rows
    ]