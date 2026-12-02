# Bidirectional Offline Speech-to-Text Translation System (Polish ↔ Turkish)

![Status](https://img.shields.io/badge/Status-Bachelor's_Engineering_Thesis-blue)
![Python](https://img.shields.io/badge/Python-3.12.x-3776AB?logo=python&logoColor=white)
![Backend](https://img.shields.io/badge/Inference-CTranslate2_%7C_CUDA_%2F_CPU-76B900)
![UI](https://img.shields.io/badge/UI-Tkinter_%2B_Gradio-orange)

A fully **offline** bidirectional speech-to-text translation desktop application for **Polish (`pl`) and Turkish (`tr`)**, developed as part of a Bachelor's Engineering Thesis.

The system uses a **cascaded ASR → NMT architecture** powered by **CTranslate2** (`faster-whisper` + `NLLB-200`), featuring automatic hardware detection, adaptive performance profiles, and a bilingual user interface (**Polski / Türkçe**).

**Expected thesis defense:** February 2027

---

## Key Features

- **100% Offline Operation:** After the initial model download and one-time conversion, all speech recognition and machine translation run locally with zero cloud dependency.
- **Bilingual Interface (Polski / Türkçe):** At startup, the user chooses the interface language (Polish or Turkish) for both the setup checklist and the main conversation window.
- **Cascaded Pipeline (`Whisper` + `NLLB-CT2`):** Combines `faster-whisper` for Automatic Speech Recognition (ASR) and `NLLB-200` converted to **CTranslate2** for Neural Machine Translation (NMT), sharing a single model instance across both translation directions (`PL → TR` and `TR → PL`) to minimize VRAM/RAM usage.
- **Hardware-Aware Adaptive Profiles & Precision Fallback:**
  - Automatically detects NVIDIA GPUs (`CUDA`), available VRAM, and system RAM.
  - Recommends an optimal configuration profile (`gpu_low`, `gpu_balanced`, `gpu_high` or `cpu_fast`, `cpu_default`) while letting the user switch manually.
  - Includes dynamic precision negotiation (`float16 → int8_float16 → int8 → float32`) to ensure compatibility with older GPUs (e.g., NVIDIA Pascal / GTX 10xx).

---

## Adaptive Configuration Profiles

| Mode | Profile | ASR Model | NMT Model (CT2) | Est. Memory |
| :--- | :--- | :--- | :--- | :--- |
| **GPU** | Low-VRAM (`≤ 6 GB`) | `Whisper-medium [int8]` | `NLLB-600M [int8]` | ~2.6 GB VRAM / ~1.6 GB RAM |
| **GPU** | Balanced (`8 GB`) | `Whisper-large-v3 [float16]` | `NLLB-600M [float16]` | ~6.1 GB VRAM / ~1.2 GB RAM |
| **GPU** | High-Accuracy (`≥ 12 GB`) | `Whisper-large-v3 [float16]` | `NLLB-1.3B [float16]` | ~7.7 GB VRAM / ~1.7 GB RAM |
| **CPU** | Fast / Default (`< 8 GB RAM`) | `Whisper-small [int8]` | `NLLB-600M [int8]` | ~3.2 GB RAM |
| **CPU** | High-Quality (`≥ 8 GB RAM`) | `Whisper-medium [int8]` | `NLLB-600M [int8]` | ~4.7 GB RAM |

---

## Requirements

- **OS:** Windows 10/11 or Linux
- **Python:** 3.12.x
- **Memory:** 8 GB RAM minimum (16 GB RAM recommended)
- **GPU (Optional):** NVIDIA GPU with CUDA support (AMD/Intel GPUs automatically fall back to optimized CPU `int8` mode)

---

## Running the Application

### Windows

Double-click or run from terminal:

```bat
run.bat