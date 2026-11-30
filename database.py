
import pymysql
from config import Config


def get_db_connection():
    try:
        connection = pymysql.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            port=Config.MYSQL_PORT,
            cursorclass=pymysql.cursors.DictCursor
        )

        return connection

    except pymysql.MySQLError as error:
        print("Database connection failed:", error)
        return None
