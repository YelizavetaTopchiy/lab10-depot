import os
from dotenv import load_dotenv
import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from tabulate import tabulate


load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "depot_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
MAINTENANCE_DB = os.getenv("MAINTENANCE_DB", "postgres")


def connect(db_name):
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=db_name,
        user=DB_USER,
        password=DB_PASSWORD
    )


def create_database_if_not_exists():
    conn = connect(MAINTENANCE_DB)
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)

    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s;",
            (DB_NAME,)
        )

        exists = cursor.fetchone()

        if not exists:
            cursor.execute(
                sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DB_NAME))
            )
            print(f"Базу даних '{DB_NAME}' створено.")
        else:
            print(f"База даних '{DB_NAME}' вже існує.")

    conn.close()


def create_tables(conn):
    with conn.cursor() as cursor:
        cursor.execute("""
            DROP TABLE IF EXISTS repairs CASCADE;
            DROP TABLE IF EXISTS workers CASCADE;
            DROP TABLE IF EXISTS locomotives CASCADE;
            DROP TABLE IF EXISTS brigades CASCADE;

            CREATE TABLE brigades (
                brigade_id SERIAL PRIMARY KEY,
                phone VARCHAR(13) NOT NULL UNIQUE,
                CONSTRAINT phone_format CHECK (phone ~ '^\\+380[0-9]{9}$')
            );

            CREATE TABLE locomotives (
                registration_number VARCHAR(20) PRIMARY KEY,
                depot VARCHAR(30) NOT NULL,
                locomotive_type VARCHAR(20) NOT NULL,
                production_year INT NOT NULL,
                CONSTRAINT depot_check CHECK (depot IN ('Фастів', 'Козятин', 'П’ятихатки')),
                CONSTRAINT locomotive_type_check CHECK (locomotive_type IN ('вантажний', 'пасажирський')),
                CONSTRAINT production_year_check CHECK (production_year BETWEEN 1970 AND 2026)
            );

            CREATE TABLE workers (
                worker_id SERIAL PRIMARY KEY,
                last_name VARCHAR(50) NOT NULL,
                first_name VARCHAR(50) NOT NULL,
                patronymic VARCHAR(50),
                brigade_id INT NOT NULL,
                is_brigadier BOOLEAN DEFAULT FALSE,
                birth_date DATE NOT NULL,
                CONSTRAINT fk_worker_brigade
                    FOREIGN KEY (brigade_id)
                    REFERENCES brigades(brigade_id)
                    ON UPDATE CASCADE
                    ON DELETE RESTRICT
            );

            CREATE TABLE repairs (
                repair_id SERIAL PRIMARY KEY,
                locomotive_id VARCHAR(20) NOT NULL,
                repair_type VARCHAR(40) NOT NULL,
                start_date DATE NOT NULL,
                repair_days INT NOT NULL,
                cost_per_day NUMERIC(10, 2) NOT NULL,
                brigade_id INT NOT NULL,
                CONSTRAINT repair_type_check CHECK (repair_type IN ('поточний', 'технічне обслуговування', 'позаплановий')),
                CONSTRAINT repair_days_check CHECK (repair_days > 0),
                CONSTRAINT cost_check CHECK (cost_per_day > 0),
                CONSTRAINT fk_repair_locomotive
                    FOREIGN KEY (locomotive_id)
                    REFERENCES locomotives(registration_number)
                    ON UPDATE CASCADE
                    ON DELETE RESTRICT,
                CONSTRAINT fk_repair_brigade
                    FOREIGN KEY (brigade_id)
                    REFERENCES brigades(brigade_id)
                    ON UPDATE CASCADE
                    ON DELETE RESTRICT
            );
        """)

        conn.commit()

    print("Таблиці створено.")


def insert_data(conn):
    with conn.cursor() as cursor:
        cursor.executemany("""
            INSERT INTO brigades (phone)
            VALUES (%s);
        """, [
            ("+380671112233",),
            ("+380672223344",),
            ("+380673334455",),
        ])

        cursor.executemany("""
            INSERT INTO locomotives 
            (registration_number, depot, locomotive_type, production_year)
            VALUES (%s, %s, %s, %s);
        """, [
            ("ЛОК-001", "Фастів", "вантажний", 1998),
            ("ЛОК-002", "Козятин", "пасажирський", 2005),
            ("ЛОК-003", "П’ятихатки", "вантажний", 2010),
            ("ЛОК-004", "Фастів", "пасажирський", 2012),
            ("ЛОК-005", "Козятин", "вантажний", 1995),
            ("ЛОК-006", "П’ятихатки", "пасажирський", 2008),
            ("ЛОК-007", "Фастів", "вантажний", 2016),
            ("ЛОК-008", "Козятин", "пасажирський", 2020),
            ("ЛОК-009", "П’ятихатки", "вантажний", 2001),
        ])

        cursor.executemany("""
            INSERT INTO workers 
            (last_name, first_name, patronymic, brigade_id, is_brigadier, birth_date)
            VALUES (%s, %s, %s, %s, %s, %s);
        """, [
            ("Іваненко", "Олег", "Петрович", 1, True, "1985-04-12"),
            ("Петренко", "Андрій", "Іванович", 1, False, "1990-07-21"),
            ("Шевченко", "Микола", "Сергійович", 1, False, "1994-11-03"),

            ("Коваленко", "Віктор", "Олегович", 2, True, "1982-02-15"),
            ("Бондаренко", "Роман", "Михайлович", 2, False, "1991-09-30"),
            ("Мельник", "Юрій", "Васильович", 2, False, "1996-01-18"),

            ("Ткаченко", "Сергій", "Андрійович", 3, True, "1988-06-09"),
            ("Кравченко", "Дмитро", "Олександрович", 3, False, "1993-12-25"),
            ("Савченко", "Павло", "Ігорович", 3, False, "1997-03-14"),
        ])

        cursor.executemany("""
            INSERT INTO repairs
            (locomotive_id, repair_type, start_date, repair_days, cost_per_day, brigade_id)
            VALUES (%s, %s, %s, %s, %s, %s);
        """, [
            ("ЛОК-001", "поточний", "2026-01-10", 5, 2500.00, 1),
            ("ЛОК-002", "технічне обслуговування", "2026-01-15", 3, 1800.00, 2),
            ("ЛОК-003", "позаплановий", "2026-02-01", 7, 3200.00, 3),
            ("ЛОК-004", "поточний", "2026-02-12", 4, 2400.00, 1),
            ("ЛОК-005", "технічне обслуговування", "2026-03-03", 2, 1700.00, 2),
            ("ЛОК-006", "позаплановий", "2026-03-09", 6, 3000.00, 3),
            ("ЛОК-007", "поточний", "2026-03-20", 5, 2600.00, 1),
            ("ЛОК-008", "технічне обслуговування", "2026-04-02", 3, 1900.00, 2),
            ("ЛОК-009", "позаплановий", "2026-04-10", 8, 3500.00, 3),
            ("ЛОК-001", "технічне обслуговування", "2026-04-21", 2, 1800.00, 2),
            ("ЛОК-003", "поточний", "2026-05-01", 4, 2500.00, 1),
        ])

        conn.commit()

    print("Дані додано.")


def print_query_result(cursor, title, query, params=None):
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)

    cursor.execute(query, params or ())
    rows = cursor.fetchall()
    headers = [desc[0] for desc in cursor.description]

    if rows:
        print(tabulate(rows, headers=headers, tablefmt="grid"))
    else:
        print("Дані відсутні.")


def print_table_structure(conn, table_name):
    with conn.cursor() as cursor:
        query = """
            SELECT 
                column_name AS "Поле",
                data_type AS "Тип даних",
                is_nullable AS "Може бути NULL",
                column_default AS "Значення за замовченням"
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = %s
            ORDER BY ordinal_position;
        """

        print_query_result(
            cursor,
            f"СТРУКТУРА ТАБЛИЦІ: {table_name}",
            query,
            (table_name,)
        )


def print_table_data(conn, table_name):
    with conn.cursor() as cursor:
        query = sql.SQL("SELECT * FROM {} ORDER BY 1;").format(
            sql.Identifier(table_name)
        )

        print("\n" + "=" * 100)
        print(f"ДАНІ ТАБЛИЦІ: {table_name}")
        print("=" * 100)

        cursor.execute(query)
        rows = cursor.fetchall()
        headers = [desc[0] for desc in cursor.description]

        if rows:
            print(tabulate(rows, headers=headers, tablefmt="grid"))
        else:
            print("Дані відсутні.")


def show_all_tables(conn):
    tables = ["brigades", "locomotives", "workers", "repairs"]

    for table in tables:
        print_table_structure(conn, table)
        print_table_data(conn, table)


def run_lab_queries(conn):
    with conn.cursor() as cursor:
        print_query_result(cursor, """
1. Відобразити всі локомотиви, які мають тип 'вантажний'. 
   Відсортувати за роком випуску.
        """, """
            SELECT 
                registration_number AS "Реєстраційний номер",
                depot AS "Депо",
                locomotive_type AS "Тип локомотива",
                production_year AS "Рік випуску"
            FROM locomotives
            WHERE locomotive_type = 'вантажний'
            ORDER BY production_year;
        """)

        print_query_result(cursor, """
2. Порахувати кінцеву дату ремонту для кожного локомотива.
        """, """
            SELECT
                r.repair_id AS "Код ремонту",
                r.locomotive_id AS "Локомотив",
                r.repair_type AS "Тип ремонту",
                r.start_date AS "Дата початку",
                r.repair_days AS "Кількість днів",
                r.start_date + r.repair_days AS "Кінцева дата ремонту"
            FROM repairs r
            ORDER BY r.repair_id;
        """)

        print_query_result(cursor, """
3. Порахувати кількість ремонтів, які виконала кожна бригада.
        """, """
            SELECT
                b.brigade_id AS "Номер бригади",
                b.phone AS "Телефон",
                COUNT(r.repair_id) AS "Кількість ремонтів"
            FROM brigades b
            LEFT JOIN repairs r ON b.brigade_id = r.brigade_id
            GROUP BY b.brigade_id, b.phone
            ORDER BY b.brigade_id;
        """)

        print_query_result(cursor, """
4. Порахувати повну вартість ремонту для кожного локомотива.
        """, """
            SELECT
                r.repair_id AS "Код ремонту",
                r.locomotive_id AS "Локомотив",
                r.repair_type AS "Тип ремонту",
                r.repair_days AS "Кількість днів",
                r.cost_per_day AS "Вартість 1 дня",
                r.repair_days * r.cost_per_day AS "Повна вартість ремонту"
            FROM repairs r
            ORDER BY r.repair_id;
        """)

        print_query_result(cursor, """
5. Порахувати кількість типів ремонтів, які виконала кожна бригада.
   Перехресний запит.
        """, """
            SELECT
                b.brigade_id AS "Номер бригади",
                COUNT(r.repair_id) FILTER (WHERE r.repair_type = 'поточний') AS "Поточний",
                COUNT(r.repair_id) FILTER (WHERE r.repair_type = 'технічне обслуговування') AS "Технічне обслуговування",
                COUNT(r.repair_id) FILTER (WHERE r.repair_type = 'позаплановий') AS "Позаплановий"
            FROM brigades b
            LEFT JOIN repairs r ON b.brigade_id = r.brigade_id
            GROUP BY b.brigade_id
            ORDER BY b.brigade_id;
        """)

        selected_depot = "Фастів"

        print_query_result(cursor, f"""
6. Відобразити всі локомотиви, які приписані до обраного депо.
   Обране депо: {selected_depot}
        """, """
            SELECT
                registration_number AS "Реєстраційний номер",
                depot AS "Депо",
                locomotive_type AS "Тип локомотива",
                production_year AS "Рік випуску"
            FROM locomotives
            WHERE depot = %s
            ORDER BY registration_number;
        """, (selected_depot,))


def main():
    create_database_if_not_exists()

    conn = connect(DB_NAME)

    create_tables(conn)
    insert_data(conn)

    show_all_tables(conn)
    run_lab_queries(conn)

    conn.close()


if __name__ == "__main__":
    main()