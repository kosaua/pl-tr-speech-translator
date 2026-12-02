from collections import namedtuple
import os

Model = namedtuple("Model", "kind backend folder source")

MODELS = {
    "WSP-BASE":     Model("whisper", "ct2", "whisper-base", "base"),
    "WSP-SMALL":    Model("whisper", "ct2", "whisper-small", "small"),
    "WSP-MEDIUM":   Model("whisper", "ct2", "whisper-medium", "medium"),
    "WSP-LARGE-V3": Model("whisper", "ct2", "whisper-large-v3", "large-v3"),

    "NLLB-600M":     Model("nllb", "hf",  "nllb-200-distilled-600M", "facebook/nllb-200-distilled-600M"),
    "NLLB-600M-CT2": Model("nllb", "ct2", "nllb-200-distilled-600M-ct2", "facebook/nllb-200-distilled-600M"),
    "NLLB-1.3B":     Model("nllb", "hf",  "nllb-200-distilled-1.3B", "facebook/nllb-200-distilled-1.3B"),
    "NLLB-1.3B-CT2": Model("nllb", "ct2", "nllb-200-distilled-1.3B-ct2", "facebook/nllb-200-distilled-1.3B"),

    "SML-MEDIUM": Model("seamless", "hf", "hf-seamless-m4t-medium", "facebook/hf-seamless-m4t-medium"),
}

ProfileSpec = namedtuple("ProfileSpec", "device label description slots")

PROFILES = {
    # --- PROFILE GPU ---
    "gpu_low": ProfileSpec(
        device="cuda",
        label="Oszczędny (Low-VRAM — karty ≤ 6 GB VRAM)",
        description="WSP-MEDIUM [int8] + NLLB-600M (CT2) [int8] | ~2,6 GB VRAM, ~1,6 GB RAM | czas ~0,65 s",
        slots={
            "asr_pl":    ("WSP-MEDIUM",    "int8"),
            "asr_tr":    ("WSP-MEDIUM",    "int8"),
            "txt_pl_tr": ("NLLB-600M-CT2", "int8"),
            "txt_tr_pl": ("NLLB-600M-CT2", "int8"),
        },
    ),
    "gpu_balanced": ProfileSpec(
        device="cuda",
        label="Zbalansowany (Default — karty 8 GB VRAM)",
        description="WSP-LARGE-V3 [float16] + NLLB-600M (CT2) [float16] | ~6,1 GB VRAM, ~1,2 GB RAM | czas ~0,62 s",
        slots={
            "asr_pl":    ("WSP-LARGE-V3",  "float16"),
            "asr_tr":    ("WSP-LARGE-V3",  "float16"),
            "txt_pl_tr": ("NLLB-600M-CT2", "float16"),
            "txt_tr_pl": ("NLLB-600M-CT2", "float16"),
        },
    ),
    "gpu_high": ProfileSpec(
        device="cuda",
        label="Wysokiej dokładności (High-Accuracy — karty ≥ 12 GB VRAM)",
        description="WSP-LARGE-V3 [float16] + NLLB-1.3B (CT2) [float16] | ~7,7 GB VRAM, ~1,7 GB RAM | czas ~0,70 s",
        slots={
            "asr_pl":    ("WSP-LARGE-V3",  "float16"),
            "asr_tr":    ("WSP-LARGE-V3",  "float16"),
            "txt_pl_tr": ("NLLB-1.3B-CT2", "float16"),
            "txt_tr_pl": ("NLLB-1.3B-CT2", "float16"),
        },
    ),

    # --- PROFILE CPU ---
    "cpu_fast": ProfileSpec(
        device="cpu",
        label="Lekki / szybki (Fast / Low-RAM — < 8 GB wolnego RAM)",
        description="WSP-SMALL [int8] + NLLB-600M (CT2) [int8] | ~3,2 GB RAM | czas ~1,7 s",
        slots={
            "asr_pl":    ("WSP-SMALL",     "int8"),
            "asr_tr":    ("WSP-SMALL",     "int8"),
            "txt_pl_tr": ("NLLB-600M-CT2", "int8"),
            "txt_tr_pl": ("NLLB-600M-CT2", "int8"),
        },
    ),
    "cpu_default": ProfileSpec(
        device="cpu",
        label="Domyślny (Default / High-Quality — ≥ 8 GB wolnego RAM)",
        description="WSP-MEDIUM [int8] + NLLB-600M (CT2) [int8] | ~4,7 GB RAM | czas ~3,1 s",
        slots={
            "asr_pl":    ("WSP-MEDIUM",    "int8"),
            "asr_tr":    ("WSP-MEDIUM",    "int8"),
            "txt_pl_tr": ("NLLB-600M-CT2", "int8"),
            "txt_tr_pl": ("NLLB-600M-CT2", "int8"),
        },
    ),
}

Language = namedtuple("Language", "whisper seamless nllb")
POLISH = Language("pl", "pol", "pol_Latn")
TURKISH = Language("tr", "tur", "tur_Latn")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BIN_DIR = os.path.join(BASE_DIR, "bin")
MODELS_DIR = os.path.join(BASE_DIR, "modele_offline")
LOGS_DIR = os.path.join(BASE_DIR, "logs")

VERBOSE = os.environ.get("TLUMACZ_VERBOSE", "1") != "0"

# Benchmark warmupu
WARMUP_BENCHMARK = False
WARMUP_BENCHMARK_RUNS = 5