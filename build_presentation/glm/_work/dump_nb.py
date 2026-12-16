"""Компактный дамп ноутбука лекции 02: source + текстовые выводы (без base64)."""
import json
import re
import sys
from pathlib import Path

nb = Path(
    "../../1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
)
out = Path("_work/nb_dump.txt")
data = json.loads(nb.read_text(encoding="utf-8"))
lines = []
for i, cell in enumerate(data["cells"]):
    src = "".join(cell.get("source", []))
    ct = cell["cell_type"]
    src = re.sub(r"data:image/(png|jpeg);base64,[A-Za-z0-9+/=]+", "<base64-img>", src)
    lines.append(f"\n===== CELL {i:03d} [{ct}] =====")
    lines.append(src)
    if ct == "code":
        outs = cell.get("outputs", [])
        for oi, o in enumerate(outs):
            if "data" in o:
                d = o["data"]
                if "image/png" in d:
                    lines.append(f"--- out{oi}: <image/png>")
                elif "text/plain" in d:
                    t = "".join(d["text/plain"]) if isinstance(d["text/plain"], list) else d["text/plain"]
                    lines.append(f"--- out{oi}: {t[:4000]}")
                else:
                    keys = list(d.keys())
                    lines.append(f"--- out{oi}: <{keys}>")
            if "text" in o:
                t = "".join(o["text"]) if isinstance(o["text"], list) else o["text"]
                lines.append(f"--- stream{oi}: {t[:6000]}")
out.write_text("\n".join(lines), encoding="utf-8")
print("cells:", len(data["cells"]), "lines:", len(lines), "chars:", sum(len(x) for x in lines))
