"""Решение задачи: заполните run(data_dir). Запуск `python src/solution.py` записывает results.json."""
import json
from pathlib import Path


def run(data_dir, seed=0) -> dict:
    """Считает поля задачи по данным из data_dir.

    Возвращает {"values": {поле: {"value": число, "method": имя метода}}, "decisions": {...}};
    у полей Монте-Карло дополнительно "reps" и "seed" (см. task.json).
    """
    raise NotImplementedError("Реализуйте run(data_dir): поля и методы — в task.json")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    task = json.loads((root / "task.json").read_text(encoding="utf-8"))
    out = run("data")
    doc = {"task_id": task["task_id"], "contract_version": task["contract_version"],
           "variant_id": task["variant_id"], **out}
    (root / "results.json").write_text(
        json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
