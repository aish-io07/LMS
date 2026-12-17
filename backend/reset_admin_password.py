
from database import get_db_connection
from werkzeug.security import generate_password_hash
import getpass

email = input("Enter admin email: ").strip().lower()
new_password = getpass.getpass("Enter NEW admin password: ")

if len(new_password) < 8:
    print("Password must contain at least 8 characters.")
else:
    connection = get_db_connection()

    if connection:
        cursor = connection.cursor()

        try:
            hashed_password = generate_password_hash(new_password)

            cursor.execute(
                """
                UPDATE User_Master
                SET user_password = %s
                WHERE user_email = %s AND user_role = 'admin'
                """,
                (hashed_password, email)
            )

            connection.commit()

            if cursor.rowcount == 1:
                print("Admin password updated successfully!")
            else:
                print("No matching admin account found.")

        except Exception as error:
            connection.rollback()
            print("Error:", error)

        finally:
            cursor.close()
            connection.close()
