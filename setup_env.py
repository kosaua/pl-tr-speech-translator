"""Przygotowanie środowiska: sprzęt, biblioteki, FFmpeg, pliki modeli.
Wszystko działa po cichu - pip i pobieranie nic nie wypisują do konsoli."""

import importlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
# import tarfile
import urllib.request
import zipfile

from config import BIN_DIR, MODELS, MODELS_DIR, VERBOSE
from logs import log, timed
from startup_window import SetupError

os.makedirs(BIN_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)


# --- sprzęt ------------------------------------------------------------------

def detect_gpu():
    """Zwraca (jest_karta_nvidia, wersja_cuda_sterownika jako krotka albo None)."""
    if not shutil.which("nvidia-smi"):
        log.info("Nie znaleziono nvidia-smi - zakładam brak karty NVIDIA")
        return False, None
    try:
        out = subprocess.run(["nvidia-smi"], capture_output=True, text=True, timeout=10)
    except Exception as exc:
        log.warning("nvidia-smi nie uruchomiło się: %s", exc)
        return False, None
    if out.returncode != 0:
        log.warning("nvidia-smi zwróciło kod %s", out.returncode)
        return False, None
    found = re.search(r"CUDA Version:\s*(\d+)\.(\d+)", out.stdout)
    return True, (int(found[1]), int(found[2])) if found else None


# --- biblioteki --------------------------------------------------------------

PACKAGES = {  # nazwa w pip -> nazwa przy imporcie
    "transformers": "transformers",
    "faster-whisper": "faster_whisper",
    "huggingface_hub": "huggingface_hub",
    "librosa": "librosa",
    "gradio": "gradio",
    "sentencepiece": "sentencepiece",
    "accelerate": "accelerate",
    "psutil": "psutil",  # używa go monitor.py i logi
}
CUDA_BUILDS = [((12, 4), "cu124"), ((12, 1), "cu121"), ((11, 8), "cu118")]


def _installed(module):
    # find_spec nie importuje modułu, więc nie ładujemy torcha, którego zaraz możemy wymieniać
    return importlib.util.find_spec(module) is not None


def _pip(*args):
    if VERBOSE:
        args = [a for a in args if a != "-q"]  # pokazujemy pełny postęp pip
    cmd = [sys.executable, "-m", "pip", *args]
    log.info("Polecenie: %s", " ".join(cmd))
    with timed("   pip zakończony"):
        result = subprocess.run(cmd, capture_output=not VERBOSE, text=True)
    if result.returncode != 0:
        details = (result.stderr or "")[-1500:] or "Szczegóły w konsoli."
        log.error("pip zwrócił kod %s:\n%s", result.returncode, details)
        raise SetupError("Błąd instalacji", details)


def _torch_sees_gpu():
    # osobny proces, żeby nie ładować torcha do tego
    out = subprocess.run([sys.executable, "-c", "import torch; print(torch.cuda.is_available())"],
                         capture_output=True, text=True)
    sees = out.stdout.strip() == "True"
    log.info("Czy zainstalowany PyTorch widzi GPU: %s", sees)
    return sees


def _torch_index_url(has_gpu, cuda):
    build = "cpu"
    if has_gpu:
        build = "cu121"  # wartość domyślna, gdy nie znamy wersji sterownika
        for version, name in CUDA_BUILDS:
            if cuda and cuda >= version:
                build = name
                break
    return f"https://download.pytorch.org/whl/{build}"


def ensure_packages(has_gpu, cuda, note):
    torch_ok = _installed("torch") and _installed("torchaudio")
    log.info("PyTorch zainstalowany: %s", torch_ok)

    if torch_ok and has_gpu and not _torch_sees_gpu():
        note("Zainstalowany PyTorch nie widzi karty - wymieniam na wersję CUDA")
        _pip("uninstall", "-y", "torch", "torchaudio")
        torch_ok = False

    if not torch_ok:
        note("Pobieram PyTorch - pierwsze uruchomienie może potrwać kilkanaście minut")
        _pip("install", "-q", "torch", "torchaudio", "--index-url", _torch_index_url(has_gpu, cuda))
        if has_gpu and not _torch_sees_gpu():
            raise SetupError(
                "PyTorch nie widzi GPU",
                "Po instalacji torch.cuda.is_available() nadal zwraca False.\n"
                "Zwykle to za stary sterownik NVIDIA albo kilka środowisk Pythona.\n"
                "Zaktualizuj sterownik i uruchom program ponownie.",
            )

    missing = [pip_name for pip_name, module in PACKAGES.items() if not _installed(module)]
    if missing:
        note("Pobieram: " + ", ".join(missing))
        _pip("install", "-q", *missing)
    else:
        log.info("Wszystkie pozostałe pakiety już są")

    importlib.invalidate_caches()


# --- FFmpeg ------------------------------------------------------------------

FFMPEG_WINDOWS = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
# FFMPEG_LINUX = "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"


def ensure_ffmpeg(note):
    if shutil.which("ffmpeg"):
        log.info("FFmpeg znaleziony w systemie: %s", shutil.which("ffmpeg"))
        return

    exe = os.path.join(BIN_DIR, "ffmpeg.exe")  # na razie tylko Windows (było: "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if not os.path.exists(exe):
        note("Pobieram FFmpeg")
        log.info("Pobieram FFmpeg do %s", exe)
        archive = os.path.join(BIN_DIR, "_ffmpeg_tmp")
        try:
            with timed("   FFmpeg pobrany"):
                if os.name == "nt":
                    urllib.request.urlretrieve(FFMPEG_WINDOWS, archive)
                    with zipfile.ZipFile(archive) as zf:
                        name = next(n for n in zf.namelist() if n.endswith("bin/ffmpeg.exe"))
                        with zf.open(name) as src, open(exe, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                # elif sys.platform.startswith("linux"):
                #     urllib.request.urlretrieve(FFMPEG_LINUX, archive)
                #     with tarfile.open(archive, "r:xz") as tf:
                #         member = next(m for m in tf.getmembers() if m.name.endswith("/ffmpeg"))
                #         with tf.extractfile(member) as src, open(exe, "wb") as dst:
                #             shutil.copyfileobj(src, dst)
                #     os.chmod(exe, 0o755)
                else:
                    raise SetupError("Nieobsługiwany system", "Aplikacja jest obecnie ograniczona do systemu Windows.")
        except SetupError:
            raise
        except Exception as exc:
            log.exception("Błąd pobierania FFmpeg")
            raise SetupError("Błąd pobierania FFmpeg", str(exc))
        finally:
            if os.path.exists(archive):
                os.remove(archive)
    else:
        log.info("FFmpeg już jest w folderze bin: %s", exe)

    os.environ["PATH"] = BIN_DIR + os.pathsep + os.environ.get("PATH", "")


# --- modele ------------------------------------------------------------------

def get_vram_gb():
    """Zwraca (free_vram_gb, total_vram_gb) z nvidia-smi lub (None, None)."""
    if not shutil.which("nvidia-smi"):
        return None, None
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.free,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if out.returncode != 0 or not out.stdout.strip():
            return None, None
        free_mb, total_mb = (float(x.strip()) for x in out.stdout.strip().splitlines()[0].split(","))
        return free_mb / 1024.0, total_mb / 1024.0
    except Exception as exc:
        log.warning("Nie udało się odczytać ilości VRAM z nvidia-smi: %s", exc)
        return None, None


def get_ram_gb():
    """Zwraca (free_ram_gb, total_ram_gb) z psutil lub WinAPI."""
    try:
        import psutil
        vm = psutil.virtual_memory()
        return vm.available / 1024**3, vm.total / 1024**3
    except ImportError:
        import ctypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = MEMORYSTATUSEX(dwLength=ctypes.sizeof(MEMORYSTATUSEX))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return stat.ullAvailPhys / 1024**3, stat.ullTotalPhys / 1024**3


def recommend_profile(use_gpu):
    """Zwraca (recommended_profile_key, hw_summary_text) na podstawie progów z pracy."""
    free_ram, total_ram = get_ram_gb()
    if use_gpu:
        free_vram, total_vram = get_vram_gb()
        if free_vram is not None:
            if free_vram > 8.2:
                rec = "gpu_high"
            elif free_vram >= 6.3:
                rec = "gpu_balanced"
            else:
                rec = "gpu_low"
            info = (
                f"Dostępny VRAM: {free_vram:.1f} GB z {total_vram:.1f} GB "
                f"(wolny RAM: {free_ram:.1f} GB z {total_ram:.1f} GB)"
            )
            return rec, info
        return "gpu_balanced", f"Nie udało się odczytać VRAM (wolny RAM: {free_ram:.1f} GB)"

    rec = "cpu_default" if free_ram >= 8.0 else "cpu_fast"
    info = f"Dostępny RAM: {free_ram:.1f} GB z {total_ram:.1f} GB"
    return rec, info


# --- modele ------------------------------------------------------------------

WEIGHT_FILES = {
    "model.bin",                                            # faster-whisper i CTranslate2
    "model.safetensors", "model.safetensors.index.json",    # transformers
    "pytorch_model.bin", "pytorch_model.bin.index.json",
}

_CT2_CONVERT_SCRIPT = r"""
import sys
from transformers import AutoTokenizer
from ctranslate2.converters import TransformersConverter

src_model, out_dir = sys.argv[1], sys.argv[2]
TransformersConverter(src_model).convert(out_dir, force=True)
tokenizer = AutoTokenizer.from_pretrained(src_model)
tokenizer.save_pretrained(out_dir)
"""


def _on_disk(folder):
    path = os.path.join(MODELS_DIR, folder)
    return os.path.isdir(path) and bool(WEIGHT_FILES & set(os.listdir(path)))


def ensure_models(names, note):
    for name in names:
        model = MODELS[name]
        if _on_disk(model.folder):
            log.info("Model %s jest na dysku (%s)", name, model.folder)
            continue

        path = os.path.join(MODELS_DIR, model.folder)
        shutil.rmtree(path, ignore_errors=True)

        if model.kind == "whisper":
            note(f"Pobieram {name}")
            log.info("Model %s: brak na dysku, pobieram ze źródła %s", name, model.source)
            with timed(f"   Pobrano {name}"):
                from faster_whisper import download_model
                download_model(model.source, output_dir=path)

        elif model.kind == "nllb" and model.backend == "ct2":
            # Jeśli bazowy model HF jest już pobrany lokalnie (np. nllb-200-distilled-600M),
            # konwertujemy z dysku bez ponownego pobierania z internetu!
            hf_base_folder = model.folder.removesuffix("-ct2")
            hf_local_path = os.path.join(MODELS_DIR, hf_base_folder)
            src_for_ct2 = hf_local_path if _on_disk(hf_base_folder) else model.source

            note(f"Konwertuję {name} do formatu CTranslate2 (jednorazowo)...")
            log.info("Konwersja CTranslate2: %s -> %s", src_for_ct2, path)
            with timed(f"   Skonwertowano {name} do CT2"):
                result = subprocess.run(
                    [sys.executable, "-c", _CT2_CONVERT_SCRIPT, src_for_ct2, path],
                    capture_output=True, text=True,
                )
            if result.returncode != 0:
                shutil.rmtree(path, ignore_errors=True)
                details = (result.stderr or "")[-1500:]
                log.error("Błąd konwersji CT2 dla %s:\n%s", name, details)
                raise SetupError(f"Konwersja {name} do CTranslate2 nie powiodła się", details)

        else:
            note(f"Pobieram {name}")
            log.info("Model %s: brak na dysku, pobieram ze źródła %s", name, model.source)
            with timed(f"   Pobrano {name}"):
                from huggingface_hub import list_repo_files, snapshot_download
                skip = ["*.h5", "*.msgpack"]
                if any(f.endswith(".safetensors") for f in list_repo_files(model.source)):
                    skip.append("*.bin")
                snapshot_download(model.source, local_dir=path, ignore_patterns=skip)

        if not _on_disk(model.folder):
            log.error("Po przygotowaniu %s w folderze %s nadal nie ma wag", name, model.folder)
            raise SetupError("Przygotowanie modelu nie powiodło się",
                             f"W folderze '{model.folder}' nie ma pliku z wagami.\n"
                             "Sprawdź internet i miejsce na dysku, potem uruchom program ponownie.")