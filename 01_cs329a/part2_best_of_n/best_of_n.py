import csv
import time
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from google import genai
from google.genai import types

# Ініціалізуємо клієнт Gemini (автоматично читає GEMINI_API_KEY зі змінних середовища)
client = genai.Client()
MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = (
    "Ти розв'язуєш логічні задачі. Міркуй коротко крок за кроком, "
    "а в самому кінці на окремому рядку напиши відповідь строго у форматі:\n"
    "FINAL: <число>"
)

@dataclass
class Problem:
    id: int
    question: str
    expected: str

# 5 логічних та алгоритмічних задач
PROBLEMS = [
    Problem(
        id=1,
        question="У кімнаті 3 вимикачі, але лампочка одна. Скільки всього можливих комбінацій положень (вкл/викл) у цих 3 вимикачів? Дай лише число.",
        expected="8",
    ),
    Problem(
        id=2,
        question="Равлик повзе по стовпу висотою 10 метрів. За день він піднімається на 3 метри, а за ніч сповзає на 2 метри. На який день він досягне вершини? Дай лише число.",
        expected="8",
    ),
    Problem(
        id=3,
        question="Скільки разів цифра 9 зустрічається серед усіх цілих чисел від 1 до 100 включно? Дай лише число.",
        expected="20",
    ),
    Problem(
        id=4,
        question="Якщо 5 машин виробляють 5 деталей за 5 хвилин, за скільки хвилин 100 машин вироблять 100 деталей? Дай лише число.",
        expected="5",
    ),
    Problem(
        id=5,
        question="У турнірі на вибування (один програш — виліт) беруть участь 64 гравці. Скільки всього матчів потрібно зіграти, щоб визначити переможця? Дай лише число.",
        expected="63",
    ),
]

def extract_answer(text: str) -> str:
    """Витягує фінальне число після маркера 'FINAL:' або бере останнє число в тексті."""
    match = re.search(r"FINAL:\s*(-?\d+)", text)
    if match:
        return match.group(1)
    numbers = re.findall(r"-?\d+", text)
    return numbers[-1] if numbers else "NONE"

def call_gemini(question: str, temperature: float = 0.7) -> tuple[str, int]:
    """Делает запрос к Gemini API с паузой под лимит 15 RPM и повтором при 429."""
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=question,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=temperature,
                ),
            )
            text = response.text or ""
            tokens = response.usage_metadata.total_token_count if response.usage_metadata else 0
            time.sleep(4.5)  # Соблюдаем лимит 15 запросов в минуту
            return text, tokens
        except Exception as e:
            if "429" in str(e) and attempt < 2:
                print("  [Лимит 429] Ждём 10 секунд перед повтором...")
                time.sleep(10)
            else:
                raise

def majority_vote(answers: list[str]) -> str:
    """Повертає відповідь, яка зустрічається найчастіше серед N спроб."""
    return Counter(answers).most_common(1)[0][0]

def evaluate_best_of_n(n_samples: int, temperature: float = 0.7) -> dict:
    """Проганяє всі задачі по n_samples разів і повертає метрики."""
    correct = 0
    total_tokens = 0

    print(f"\n=== Запуск Best-of-N (N={n_samples}, temp={temperature}) ===")
    for p in PROBLEMS:
        samples = []
        for _ in range(n_samples):
            raw_text, tokens = call_gemini(p.question, temperature=temperature)
            samples.append(extract_answer(raw_text))
            total_tokens += tokens

        final_ans = majority_vote(samples)
        is_correct = final_ans == p.expected
        if is_correct:
            correct += 1

        status = "OK" if is_correct else "FAIL"
        print(f"Задача {p.id}: спроби={samples} -> голос={final_ans} (очік. {p.expected}) [{status}]")

    accuracy = correct / len(PROBLEMS)
    print(f"Підсумок N={n_samples}: Accuracy = {accuracy:.0%} ({correct}/{len(PROBLEMS)}) | Токени = {total_tokens}")
    return {
        "N": n_samples,
        "correct": correct,
        "total_problems": len(PROBLEMS),
        "accuracy": round(accuracy, 2),
        "total_tokens": total_tokens,
    }

def save_results_to_csv(results: list[dict], filepath: Path) -> None:
    """Зберігає таблицю (N, точність, витрачені токени) у CSV-файл."""
    fieldnames = ["N", "correct", "total_problems", "accuracy", "total_tokens"]
    with filepath.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    print(f"\nРезультати збережено у файл: {filepath}")

if __name__ == "__main__":
    all_results = []
    for n in [1, 3, 5]:
        metrics = evaluate_best_of_n(n_samples=n, temperature=0.7)
        all_results.append(metrics)

    # Зберігаємо results.csv у тій самій папці, де лежить скрипт
    csv_path = Path(__file__).parent / "results.csv"
    save_results_to_csv(all_results, csv_path)