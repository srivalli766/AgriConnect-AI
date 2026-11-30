from database import get_db_connection


# TEST DATABASE CONNECTION
def test_market_db_connection():
    connection = get_db_connection()

    if connection is None:
        return False

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE() AS database_name")
            result = cursor.fetchone()

        print("Connected database:", result["database_name"])
        return True

    finally:
        connection.close()


# GET MARKET PRICES FOR A CROP
def get_market_prices(crop_name, location=None):
    connection = get_db_connection()

    if connection is None:
        return []

    try:
        with connection.cursor() as cursor:

            if location:
                cursor.execute("""
                    SELECT
                        price_id,
                        crop_name,
                        market_name,
                        location,
                        min_price,
                        max_price,
                        modal_price,
                        price_date
                    FROM market_prices
                    WHERE crop_name = %s
                      AND location LIKE %s
                    ORDER BY price_date DESC
                """, (crop_name, f"%{location}%"))

            else:
                cursor.execute("""
                    SELECT
                        price_id,
                        crop_name,
                        market_name,
                        location,
                        min_price,
                        max_price,
                        modal_price,
                        price_date
                    FROM market_prices
                    WHERE crop_name = %s
                    ORDER BY price_date DESC
                """, (crop_name,))

            return cursor.fetchall()

    except Exception as error:
        print("Market price retrieval error:", error)
        return []

    finally:
        connection.close()