import sqlite3

def mock_llm_generator(task: str, feedback: str = "", attempt: int = 1) -> str:
    """Simulates an LLM fixing SQL syntax based on SQLite error feedback."""
    if attempt == 1:
        return "SELEC name, age FROM users WHERE age > 20;"  # Помилка синтаксису
    if attempt == 2:
        return "SELECT name, age FROM user WHERE age > 20;"  # Неправильна таблиця
    return "SELECT name, age FROM users WHERE age > 20;"     # Коректний SQL

def verify_sql(conn: sqlite3.Connection, sql: str) -> tuple[bool, str]:
    try:
        rows = conn.execute(sql).fetchall()
        return True, f"Success! Returned {len(rows)} row(s): {rows}"
    except sqlite3.Error as e:
        return False, str(e)

def run_loop(task: str, max_attempts: int = 3) -> None:
    conn = sqlite3.connect(":memory:")  # Безпечна пісочниця в пам'яті
    conn.execute("CREATE TABLE users (id INTEGER, name TEXT, age INTEGER);")
    conn.execute("INSERT INTO users VALUES (1, 'Alice', 25), (2, 'Bob', 18);")

    feedback = ""
    for attempt in range(1, max_attempts + 1):
        sql = mock_llm_generator(task, feedback, attempt)
        ok, result = verify_sql(conn, sql)
        print(f"Attempt {attempt}: {sql}\n -> {'PASS' if ok else 'FAIL'}: {result}\n")
        if ok:
            break
        feedback = result
    conn.close()

if __name__ == "__main__":
    run_loop("Get names and ages of users older than 20")