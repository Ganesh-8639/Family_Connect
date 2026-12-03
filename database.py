
import os
import pymysql


def get_connection():
    try:
        connection = pymysql.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "FamilyConnect_db1"),
            port=int(os.getenv("DB_PORT", "3306"))
        )

        print("MySQL Database Connected Successfully!")
        return connection

    except pymysql.MySQLError as error:
        print("Database Connection Failed:", error)
        return None


if __name__ == "__main__":
    connection = get_connection()

    if connection:
        cursor = connection.cursor()

        cursor.execute("SELECT DATABASE()")
        result = cursor.fetchone()

        print("Connected Database:", result[0])

        cursor.close()
        connection.close()
