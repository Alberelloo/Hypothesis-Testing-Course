"""AI-38: транскрипция защиты P4 — провайдеры `offline` (faster-whisper, опционально) и `manual` (DL-03, DL-30).

Интерфейс interfaces.TranscriptSource не меняется. `offline` регистрируется здесь, в точке выбора
get_transcription_provider; базовый реестр interfaces.py остаётся {manual, replay} (DL-30).
faster_whisper импортируется только внутри FasterWhisperBackend.segments и в CI не ставится (DL-31).

Запуск: python ai-track/p4/transcribe.py --provider offline --channel interviewer=I.wav --channel student=S.wav \
  --submission-id ID --sha HEX40 --out FILE [--providers FILE] [--glossary FILE] [--use-fallback]
        python ai-track/p4/transcribe.py --provider manual --submission-id ID --sha HEX40 --notes FILE --out FILE
Аудио и результат — вне репозитория (INV-9); в stdout — только число реплик по каналам.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import warnings
from pathlib import Path
from typing import Protocol

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from p4 import interfaces, providers  # type: ignore
else:
    from . import interfaces, providers

ROOT = Path(__file__).resolve().parents[2]
_PRE_PILOT = ROOT / "ai-track" / "config" / "pre_pilot.py"
CHANNELS = ("interviewer", "student")  # порядок = приоритет при равном начале реплики
INSTALL_HINT = "установите ai-track/requirements-p4.txt (чек-лист AI-38)"


class OptionalDependencyMissing(RuntimeError):
    """Не установлен необязательный пакет распознавания."""


class AsrBackend(Protocol):
    def segments(self, audio_path: str, *, model: str, language: str, initial_prompt: str | None,
                 hotwords: str | None) -> list[tuple[float, float, str]]: ...


class FasterWhisperBackend:
    """Бэкенд faster-whisper. [Гипотеза: сигнатура hotwords проверяется при первой установке — чек-лист AI-38.]"""

    def segments(self, audio_path, *, model, language, initial_prompt, hotwords):
        try:
            from faster_whisper import WhisperModel
        except ImportError as e:
            raise OptionalDependencyMissing(INSTALL_HINT) from e
        segs, _info = WhisperModel(model).transcribe(
            audio_path, language=language, initial_prompt=initial_prompt, hotwords=hotwords)
        return [(float(s.start), float(s.end), s.text) for s in segs]

    def versions(self) -> dict:
        try:
            from importlib import metadata
            return {"faster_whisper": metadata.version("faster-whisper")}
        except Exception:  # пакет не установлен
            return {"faster_whisper": None}


def load_glossary(path) -> list[str]:
    terms = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            terms.append(s)
    return terms


def _mmss(start: float) -> str:
    s = max(0, int(start // 1))
    return f"{s // 60:02d}:{s % 60:02d}"


class OfflineTranscript:
    """Транскрипт из двух моно-каналов; склейка по (start, канал). Удовлетворяет interfaces.TranscriptSource."""

    def __init__(self, audio: dict[str, str], *, backend: AsrBackend, model: str,
                 glossary: list[str] | None = None, language: str = "ru", interviewer: str = "teacher",
                 n_channels: int | None = None):
        if set(audio) != set(CHANNELS) or (n_channels is not None and len(audio) != n_channels):
            raise ValueError(f"нужны ровно каналы {list(CHANNELS)}, получено {sorted(audio)}")
        self._audio, self._backend, self._model = dict(audio), backend, model
        self._glossary, self._language, self._interviewer = list(glossary or []), language, interviewer
        self.run_metadata: dict = {}

    def transcript(self, submission_id: str, sha: str) -> dict:
        prompt = ", ".join(self._glossary) or None
        items = []
        for rank, ch in enumerate(CHANNELS):
            for start, _end, text in self._backend.segments(
                    self._audio[ch], model=self._model, language=self._language,
                    initial_prompt=prompt, hotwords=prompt):
                if text.strip():
                    items.append((start, rank, ch, text.strip()))
        items.sort(key=lambda x: (x[0], x[1]))
        versions = self._backend.versions() if hasattr(self._backend, "versions") else {}
        self.run_metadata = {"model": self._model, "language": self._language, "package_versions": versions,
                             "glossary_terms": len(self._glossary)}
        return {"transcript_version": 1, "submission_id": submission_id, "sha": sha, "source": "offline",
                "interviewer": self._interviewer, "channels": list(CHANNELS),
                "turns": [{"t": _mmss(s), "speaker": ch, "text": t} for s, _r, ch, t in items]}


def get_transcription_provider(name: str, **kw):
    """offline — здесь; manual/replay/cloud*/неизвестное — делегируется в interfaces (DL-30)."""
    if name == "offline":
        return OfflineTranscript(**kw)
    return interfaces.get_transcript(name, **kw)


def _pre_pilot():
    spec = importlib.util.spec_from_file_location("_ai_pre_pilot", _PRE_PILOT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def resolve_glossary_path(explicit, prov_cfg: dict, pre_cfg: dict, pp) -> str | None:
    """Явный аргумент > providers.toml > ppa_16.glossary_path (PPA-16); иначе предупреждение (DL-07)."""
    path = explicit or prov_cfg.get("transcription", {}).get("glossary") or pp.glossary_path(pre_cfg)
    if not path:
        warnings.warn("глоссарий не задан (PPA-16)", UserWarning, stacklevel=2)
        return None
    p = Path(path)
    return str(p if p.is_absolute() else ROOT / p)


def _inside_repo(p) -> bool:
    return Path(p).resolve().is_relative_to(ROOT)


def _counts(obj: dict) -> str:
    return ", ".join(f"{ch}={sum(t['speaker'] == ch for t in obj['turns'])}" for ch in CHANNELS)


def main(argv=None, backend: AsrBackend | None = None) -> int:
    ap = argparse.ArgumentParser(description="Транскрипция защиты P4: offline (faster-whisper) или manual.")
    ap.add_argument("--provider", required=True, choices=["offline", "manual"])
    ap.add_argument("--channel", action="append", default=[], metavar="interviewer|student=PATH")
    ap.add_argument("--submission-id", required=True)
    ap.add_argument("--sha", required=True)
    ap.add_argument("--out", required=True, help="выходной файл вне репозитория (INV-9)")
    ap.add_argument("--providers", help="providers.toml (по умолчанию рядом с модулем)")
    ap.add_argument("--glossary", help="файл глоссария (приоритет над providers.toml)")
    ap.add_argument("--use-fallback", action="store_true", help="ppa_16.fallback вместо ppa_16.model")
    ap.add_argument("--notes", help="заметки в формате транскрипта (manual)")
    args = ap.parse_args(argv)
    try:
        audio = {}
        for c in args.channel:
            k, sep, v = c.partition("=")
            if not sep or k not in CHANNELS:
                raise ValueError(f"--channel: ожидалось interviewer=PATH или student=PATH, получено {c!r}")
            audio[k] = v
        for p in [args.out, *audio.values(), *([args.notes] if args.notes else [])]:
            if _inside_repo(p):
                raise ValueError("аудио, заметки и результат — только вне репозитория (INV-9)")
        pp = _pre_pilot()
        pre = pp.load()
        meta = {}
        if args.provider == "manual":
            if not args.notes:
                raise ValueError("--notes обязателен для manual")
            src = get_transcription_provider("manual", notes_path=args.notes)
        else:
            prov = providers.load(args.providers)
            gpath = resolve_glossary_path(args.glossary, prov, pre, pp)
            ppa = pre["ppa_16"]
            src = get_transcription_provider(
                "offline", audio=audio, backend=backend or FasterWhisperBackend(),
                model=ppa["fallback"] if args.use_fallback else ppa["model"],
                glossary=load_glossary(gpath) if gpath else None,
                language=prov.get("transcription", {}).get("language", "ru"), n_channels=ppa["channels"])
        obj = src.transcript(args.submission_id, args.sha)
        errs = interfaces.transcript_errors(obj)
        if errs:
            raise ValueError("транскрипт не проходит схему: " + "; ".join(errs))
        out = Path(args.out)
        out.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        meta = getattr(src, "run_metadata", {})
        if meta:  # DL-31: версии пакета и модели — в метаданные каждого прогона
            out.with_name(out.name + ".meta.json").write_text(
                json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(_counts(obj))
        return 0
    except (ValueError, OptionalDependencyMissing, interfaces.ExternalDependencyError, OSError) as e:
        print(f"ОШИБКА: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
