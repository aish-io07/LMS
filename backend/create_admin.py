
from database import get_db_connection
from werkzeug.security import generate_password_hash
import getpass

name = input("Enter admin name: ")
email = input("Enter admin email: ").strip().lower()
password = input("Enter admin password: ")

if len(password) < 8:
    print("Password must contain at least 8 characters.")
else:
    connection = get_db_connection()

    if connection:
        cursor = connection.cursor()

        try:
            hashed_password = generate_password_hash(password)

            query = """
                INSERT INTO User_Master
                (user_name, user_email, user_password, user_role)
                VALUES (%s, %s, %s, 'admin')
            """

            cursor.execute(query, (name, email, hashed_password))
            connection.commit()

            print("Admin account created successfully!")

        except Exception as error:
            connection.rollback()
            print("Error:", error)

        finally:
            cursor.close()
            connection.close()
