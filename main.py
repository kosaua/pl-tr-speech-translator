import glob
import logging
import os
import sys
import time
import warnings
from config import VERBOSE

# Ograniczenie aplikacji wyłącznie do systemu Windows
if os.name != "nt":
    sys.exit("Ta wersja aplikacji jest ograniczona wyłącznie do systemu Windows.")

# wyciszamy konsolę, zanim cokolwiek się zaimportuje
if not VERBOSE:
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
    warnings.filterwarnings("ignore")
    for noisy in ("httpx", "faster_whisper", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.ERROR)


def drop_foreign_cudnn():
    """Inna wersja cuDNN w PATH (Windows) potrafi się wmieszać i daje błąd
    "Could not load symbol cudnnGetLibConfig". Wyrzucamy takie foldery tylko dla tego procesu
    - torch ma własne biblioteki."""
    kept = [p for p in os.environ.get("PATH", "").split(os.pathsep)
            if not (p and glob.glob(os.path.join(p, "cudnn*.dll")))]
    os.environ["PATH"] = os.pathsep.join(kept)


drop_foreign_cudnn()

import logs
logs.init()
from logs import log, timed

import i18n
import setup_env
from config import PROFILES, WARMUP_BENCHMARK, WARMUP_BENCHMARK_RUNS
from startup_window import Checklist

STEPS = [
    ("hw",     "Sprzęt",       "Sprawdzam, czy jest karta NVIDIA"),
    ("libs",   "Biblioteki",   "PyTorch, transformers, gradio, faster-whisper..."),
    ("ffmpeg", "FFmpeg",       "Obsługa nagrań audio"),
    ("models", "Modele",       "Sprawdzam, czy modele są na dysku"),
    ("load",   "Wczytywanie",  "Ładowanie modeli do pamięci"),
    *([("warmup", "Rozgrzewka", f"Benchmark rozgrzewki ({WARMUP_BENCHMARK_RUNS} przebiegów)")]
      if WARMUP_BENCHMARK else []),
    ("ui",     "Interfejs",    "Uruchamianie aplikacji w przeglądarce"),
]

checklist = Checklist(STEPS)
app = {}  # wypełniane po udanym starcie


def start():
    note = checklist.note
    start_time = time.perf_counter()

    with timed("Etap 1/7 sprzęt i wybór profilu"):
        has_gpu, cuda = setup_env.detect_gpu()

        if has_gpu:
            note("hw", "GPU -> CPU / GPU...")
            use_gpu = checklist.ask_gpu_or_cpu(cuda)
        else:
            use_gpu = False

        rec_profile, hw_info = setup_env.recommend_profile(use_gpu)
        note("hw", hw_info)
        profile = checklist.ask_variant(use_gpu, rec_profile, hw_info)
        spec = PROFILES[profile]

        if has_gpu:
            hw_status = (f"NVIDIA (CUDA {cuda[0]}.{cuda[1]})" if cuda else "NVIDIA GPU")
            hw_status += f" -> {'GPU' if use_gpu else 'CPU'}: {spec.label}"
        else:
            hw_status = f"CPU: {spec.label}"

    log.info("Wykryto GPU: %s | Zalecany: %s | Wybrany: %s (%s)",
             has_gpu, rec_profile, profile, spec.label)
    checklist.done("hw", hw_status)

    with timed("Etap 2/7 biblioteki"):
        setup_env.ensure_packages(use_gpu, cuda, lambda text: note("libs", text))
    logs.log_hardware(has_gpu, cuda)
    checklist.done("libs", "OK")

    with timed("Etap 3/7 FFmpeg"):
        setup_env.ensure_ffmpeg(lambda text: note("ffmpeg", text))
    checklist.done("ffmpeg", "OK")

    model_names = sorted({name for name, _ in spec.slots.values()})
    with timed("Etap 4/7 sprawdzenie plików modeli"):
        setup_env.ensure_models(model_names, lambda text: note("models", text))
    checklist.done("models", ", ".join(model_names))

    import engines  # dopiero teraz, bo ciągnie torcha
    with timed("Etap 5/7 wczytanie modeli"):
        engines.load_all(profile, lambda text: note("load", text))
    checklist.done("load", f"{profile.upper()}")

    if WARMUP_BENCHMARK:
        note("warmup", f"{WARMUP_BENCHMARK_RUNS}...")
        with timed("Etap 6/7 benchmark rozgrzewki"):
            engines.warmup(
                profile_name=profile,
                benchmark_runs=WARMUP_BENCHMARK_RUNS,
                progress_cb=lambda text: note("warmup", text),
            )
        checklist.done("warmup", f"CSV ({profile.upper()})")

    import ui
    with timed("Etap 7/7 interfejs"):
        demo = ui.build_ui()
        demo.launch(
            server_name="127.0.0.1",
            server_port=7860,
            inbrowser=True,
            quiet=True,
            prevent_thread_lock=True,  # serwer działa w tle, a główny wątek obsłuży okno zasobów
            css=ui.CSS,
            theme=ui.gr.themes.Soft(),
        )
    app["demo"] = demo
    app["has_gpu"] = has_gpu

    log.info("Cały start programu - %.2f s", time.perf_counter() - start_time)
    checklist.done("ui", "OK")
    checklist.close()
    log.info("Aplikacja działa: http://127.0.0.1:7860")
    print("Aplikacja działa: http://127.0.0.1:7860  (zamknij okno zasobów albo Ctrl+C, żeby zakończyć)")


if __name__ == "__main__":
    selected_lang = checklist.ask_language()
    log.info("Wybrany język interfejsu: %s", selected_lang.upper())

    checklist.run(start)
    checklist.wait_closed()

    if "demo" in app:  # start się udał
        from monitor import ResourceMonitor
        monitor = ResourceMonitor(app["has_gpu"])
        if monitor.run():
            log.info("Okno zasobów zamknięte - koniec programu")
            for handler in log.handlers:
                handler.flush()
            os._exit(0)  # okno zasobów zamknięte = koniec programu
        try:
            app["demo"].block_thread()  # bez tkintera: po prostu czekamy w konsoli
        except KeyboardInterrupt:
            monitor.log_summary()
            log.info("Przerwano z klawiatury (Ctrl+C) - koniec programu")