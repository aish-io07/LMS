
import mysql.connector

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="aishi@1347",
            database="digital_library"
        )

        return connection

    except mysql.connector.Error as error:
        print("Database connection failed:", error)
        return None


def get_all_users():
    connection = get_db_connection()

    if connection:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT * FROM User_Master")

        users = cursor.fetchall()

        cursor.close()
        connection.close()

        return users

    return []
