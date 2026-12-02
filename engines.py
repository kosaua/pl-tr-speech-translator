import os
from dataclasses import dataclass
from typing import Any
import torch  # musi być pierwszy: ładuje własne DLL-e CUDA/cuDNN, których potem używa ctranslate2

if os.name == "nt":
    _torch_lib = os.path.join(os.path.dirname(torch.__file__), "lib")
    if os.path.isdir(_torch_lib):
        os.add_dll_directory(_torch_lib)
        os.environ["PATH"] = _torch_lib + os.pathsep + os.environ.get("PATH", "")

import ctranslate2
import numpy as np
import librosa
from faster_whisper import WhisperModel
from transformers import AutoModelForSeq2SeqLM, AutoProcessor, NllbTokenizerFast, SeamlessM4TModel

from config import MODELS, MODELS_DIR, POLISH, PROFILES, TURKISH
from logs import log, timed


@dataclass
class Engine:
    kind: str
    model: Any
    processor: Any = None
    name: str = ""       # np. "NLLB-600M", do logów
    precision: str = ""  # kwantyzacja, w jakiej model faktycznie działa


engines = {}


def _ct2_compute_type(precision, device):
    """Negocjuje najwyższą wspieraną precyzję obliczeń w CTranslate2 (Whisper i NLLB-CT2).
    Łańcuch priorytetów na GPU: float16 -> int8_float16 -> int8 -> float32."""
    supported = set(ctranslate2.get_supported_compute_types(device))

    if device == "cpu":
        preferred = {
            "int8":     ["int8", "int8_float32", "float32"],
            "float16":  ["float32"],
            "bfloat16": ["float32"],
            "float32":  ["float32"],
        }.get(precision, ["int8", "float32"])
    else:
        preferred = {
            "float32":  ["float32"],
            "float16":  ["float16", "int8_float16", "int8", "float32"],
            "bfloat16": ["bfloat16", "float16", "int8_float16", "int8", "float32"],
            "int8":     ["int8", "int8_float16", "int8_float32", "float32"],
        }.get(precision, ["float16", "int8_float16", "int8", "float32"])

    for candidate in preferred + ["float32"]:
        if candidate in supported:
            return candidate
    return "default"


def _torch_precision(precision, device):
    if device == "cpu":
        return "float32" if precision == "float16" else precision
    if precision == "int8":  # kwantyzacja dynamiczna int8 PyTorcha jest tylko dla CPU
        precision = "float16"
    # karty z compute capability < 7 (np. GTX 10xx) nie radzą sobie z fp16 w PyTorchu
    if precision == "float16" and torch.cuda.get_device_capability()[0] < 7:
        return "float32"
    return precision


def _load_nllb_tokenizer(path):
    try:
        return NllbTokenizerFast.from_pretrained(path, local_files_only=True, fix_mistral_regex=True)
    except TypeError:
        return NllbTokenizerFast.from_pretrained(path, local_files_only=True)


# --- ładowanie ---------------------------------------------------------------

def _load(name, precision, device):
    info = MODELS[name]
    path = os.path.join(MODELS_DIR, info.folder)

    if info.kind == "whisper":
        compute_type = _ct2_compute_type(precision, device)
        log.info("Ładuję %s: urządzenie=%s, kwantyzacja z configu=%s, faktyczna=%s",
                 name, device, precision, compute_type)
        with timed(f"Wczytano {name}"):
            model = WhisperModel(path, device=device, local_files_only=True,
                                 compute_type=compute_type)
        return Engine("whisper", model, name=name, precision=compute_type)

    if info.kind == "nllb" and info.backend == "ct2":
        compute_type = _ct2_compute_type(precision, device)
        log.info("Ładuję %s (CTranslate2): urządzenie=%s, kwantyzacja z configu=%s, faktyczna=%s",
                 name, device, precision, compute_type)
        with timed(f"Wczytano {name} (CT2)"):
            processor = _load_nllb_tokenizer(path)
            model = ctranslate2.Translator(
                path,
                device=device,
                compute_type=compute_type,
                inter_threads=1,
                intra_threads=0,
            )
        return Engine("nllb_ct2", model, processor, name=name, precision=compute_type)

    used = _torch_precision(precision, device)
    log.info("Ładuję %s: urządzenie=%s, kwantyzacja z configu=%s, faktyczna=%s",
             name, device, precision, used)
    dtype = torch.float16 if used == "float16" else torch.float32

    with timed(f"Wczytano {name}"):
        if info.kind == "nllb":
            processor = _load_nllb_tokenizer(path)
            model_class = AutoModelForSeq2SeqLM
        else:
            processor = AutoProcessor.from_pretrained(path, local_files_only=True)
            model_class = SeamlessM4TModel

        model = model_class.from_pretrained(path, dtype=dtype, local_files_only=True).to(device)
        if used == "int8":
            model = torch.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
    return Engine(info.kind, model, processor, name, used)


def load_all(profile_name, note):
    spec = PROFILES[profile_name]
    device = spec.device
    log.info("Profil %s (%s), urządzenie %s", profile_name.upper(), spec.label, device)
    log.info("PyTorch %s (CUDA %s), CTranslate2 %s",
             torch.__version__, torch.version.cuda, ctranslate2.__version__)
    if device == "cuda":
        props = torch.cuda.get_device_properties(0)
        log.info("GPU w PyTorchu: %s, compute capability %d.%d, VRAM %.1f GB",
                 props.name, props.major, props.minor, props.total_memory / 1024**3)

    loaded = {}  # ten sam model w tej samej precyzji ładujemy tylko raz

    # Whisper ładujemy pierwszy, żeby dostał twardy VRAM
    slots = sorted(spec.slots.items(), key=lambda item: MODELS[item[1][0]].kind != "whisper")

    for slot, (name, precision) in slots:
        if (name, precision) not in loaded:
            note(f"Wczytuję {name} ({precision})")
            loaded[(name, precision)] = _load(name, precision, device)
        else:
            log.info("Slot %s używa już wczytanego modelu %s (%s)", slot, name, precision)
        engines[slot] = loaded[(name, precision)]

    for slot, engine in sorted(engines.items()):
        log.info("Przypisanie: %-10s -> %s (%s)", slot, engine.name, engine.precision)


# --- rozpoznawanie i tłumaczenie ---------------------------------------------

def transcribe(audio_path, engine, lang):
    # audio wczytujemy sami (librosa), dzięki temu faster-whisper nie dekoduje pliku
    # przez bibliotekę av, która potrafi być niezgodna wersją
    audio, _ = librosa.load(audio_path, sr=16000)
    return _recognize(audio, engine, lang)


def _recognize(audio, engine, lang):
    if engine.kind == "whisper":
        segments, _ = engine.model.transcribe(audio, language=lang.whisper, beam_size=5)
        return " ".join(s.text for s in segments).strip()

    inputs = engine.processor(audio=audio, sampling_rate=16000, return_tensors="pt")
    inputs = inputs.to(engine.model.device)
    with torch.inference_mode():
        out = engine.model.generate(**inputs, tgt_lang=lang.seamless, generate_speech=False)
    return engine.processor.batch_decode(out[0], skip_special_tokens=True)[0].strip()


def translate(text, engine, src, tgt):
    if not text.strip():
        return ""

    if engine.kind == "nllb_ct2":
        engine.processor.src_lang = src.nllb
        source = engine.processor.convert_ids_to_tokens(engine.processor.encode(text))
        results = engine.model.translate_batch(
            [source],
            target_prefix=[[tgt.nllb]],
            beam_size=1,
            max_decoding_length=256,
        )
        target = results[0].hypotheses[0][1:]  # pierwszy token to kod języka docelowego
        return engine.processor.decode(
            engine.processor.convert_tokens_to_ids(target), skip_special_tokens=True
        ).strip()

    if engine.kind == "nllb":
        engine.processor.src_lang = src.nllb
        inputs = engine.processor(text, return_tensors="pt").to(engine.model.device)
        tgt_id = engine.processor.convert_tokens_to_ids(tgt.nllb)
        with torch.inference_mode():
            tokens = engine.model.generate(**inputs, forced_bos_token_id=tgt_id, max_length=256)
        return engine.processor.batch_decode(tokens, skip_special_tokens=True)[0].strip()

    inputs = engine.processor(text=text, src_lang=src.seamless, return_tensors="pt")
    inputs = inputs.to(engine.model.device)
    with torch.inference_mode():
        out = engine.model.generate(**inputs, tgt_lang=tgt.seamless, generate_speech=False)
    return engine.processor.batch_decode(out[0], skip_special_tokens=True)[0].strip()


# --- rozgrzewka --------------------------------------------------------------

WARMUP_ASR = [
    ("PL", POLISH, "asr_pl"),
    ("TR", TURKISH, "asr_tr"),
]

WARMUP_NMT = [
    (
        "PL->TR", POLISH, TURKISH, "txt_pl_tr",
        "Dzień dobry, bardzo się cieszę, że możemy dzisiaj porozmawiać i przetestować działanie naszego tłumacza w praktyce podczas normalnej, codziennej rozmowy."
    ),
    (
        "TR->PL", TURKISH, POLISH, "txt_tr_pl",
        "Merhaba, bugün burada buluşup günlük konuşmalar sırasında çevirmenimizin nasıl çalıştığını birlikte test edebildiğimiz ve deneyebildiğimiz için çok mutluyum."
    ),
]


def warmup(profile_name="cpu", benchmark_runs=1, progress_cb=None):
    """Wykonuje rozgrzewkę modeli osobno dla ASR (Whisper) oraz NMT (NLLB).
    Gdy benchmark_runs > 1, mierzy kolejne przebiegi i zapisuje wyniki do CSV."""
    from datetime import datetime
    import logs

    rng = np.random.default_rng(seed=42)
    dummy_audio = rng.normal(0.0, 1e-4, 3 * 16000).astype(np.float32)

    runs = max(1, int(benchmark_runs))
    benchmark_rows = []
    timestamp = datetime.now().isoformat(sep=" ", timespec="seconds")

    for run_idx in range(1, runs + 1):
        # 1. Rozgrzewka ASR (Whisper)
        if progress_cb and runs > 1:
            progress_cb(f"Benchmark [{run_idx}/{runs}]: rozgrzewka ASR...")

        for lang_label, src_lang, asr_slot in WARMUP_ASR:
            asr_engine = engines[asr_slot]
            try:
                prefix = f"Rozgrzewka [{run_idx}/{runs}] ASR ({lang_label})" if runs > 1 else f"Rozgrzewka ASR ({lang_label})"
                with timed(f"{prefix}: {asr_engine.name}") as t_asr:
                    _recognize(dummy_audio, asr_engine, src_lang)

                if runs > 1:
                    benchmark_rows.append([
                        timestamp,
                        profile_name.upper(),
                        run_idx,
                        "ASR",
                        lang_label,
                        asr_engine.name,
                        asr_engine.precision,
                        round(t_asr.seconds, 4),
                    ])
            except Exception:
                log.exception("Rozgrzewka ASR %s (przebieg %d/%d) nie powiodła się", lang_label, run_idx, runs)

        # 2. Rozgrzewka NMT (tłumaczenie tekstu NLLB)
        if progress_cb and runs > 1:
            progress_cb(f"Benchmark [{run_idx}/{runs}]: rozgrzewka NMT...")

        for direction, src_lang, tgt_lang, text_slot, sentence in WARMUP_NMT:
            txt_engine = engines[text_slot]
            try:
                prefix = f"Rozgrzewka [{run_idx}/{runs}] NMT ({direction})" if runs > 1 else f"Rozgrzewka NMT ({direction})"
                with timed(f"{prefix}: {txt_engine.name}") as t_nmt:
                    translate(sentence, txt_engine, src_lang, tgt_lang)

                if runs > 1:
                    benchmark_rows.append([
                        timestamp,
                        profile_name.upper(),
                        run_idx,
                        "NMT",
                        direction,
                        txt_engine.name,
                        txt_engine.precision,
                        round(t_nmt.seconds, 4),
                    ])
            except Exception:
                log.exception("Rozgrzewka NMT %s (przebieg %d/%d) nie powiodła się", direction, run_idx, runs)

    if benchmark_rows:
        logs.save_warmup_benchmark(profile_name, benchmark_rows)

    if torch.cuda.is_available():
        torch.cuda.empty_cache()