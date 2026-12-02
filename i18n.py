LANG = "pl"

STRINGS = {
    "pl": {
        "lang_dialog_title": "Wybór języka / Dil seçimi / Language",
        "lang_dialog_prompt": "Wybierz język interfejsu / Arayüz dilini seçin / Select interface language:",
        "win_title": "Tłumacz PL ↔ TR — przygotowanie",
        "header": "Przygotowanie programu",
        "btn_close": "Zamknij",
        "err_hint": "Szczegóły techniczne znajdziesz w pliku logu w folderze logs.",

        # Kroki w main.py
        "step_hw_name":     "Sprzęt",
        "step_hw_desc":     "Sprawdzam, czy jest karta NVIDIA",
        "step_libs_name":   "Biblioteki",
        "step_libs_desc":   "PyTorch, transformers, gradio, faster-whisper...",
        "step_ffmpeg_name": "FFmpeg",
        "step_ffmpeg_desc": "Obsługa nagrań audio",
        "step_models_name": "Modele",
        "step_models_desc": "Sprawdzam, czy modele są na dysku",
        "step_load_name":   "Wczytywanie",
        "step_load_desc":   "Ładowanie modeli do pamięci",
        "step_warmup_name": "Rozgrzewka",
        "step_warmup_desc": "Benchmark rozgrzewki ({runs} przebiegów)",
        "step_ui_name":     "Interfejs",
        "step_ui_desc":     "Uruchamianie aplikacji w przeglądarce",

        # Okna dialogowe GPU / CPU i wyboru wariantu
        "gpu_dlg_title": "Wybór urządzenia obliczeniowego",
        "gpu_detected": "Wykryto kartę graficzną NVIDIA ({cuda}).\nWybierz urządzenie, na którym mają działać modele:",
        "btn_gpu": "GPU (Karta NVIDIA — znacznie szybciej)",
        "btn_cpu": "CPU (Procesor — tryb oszczędny)",
        "var_dlg_title": "Wybór wariantu modeli — {mode}",
        "var_hw_info": "Wykryte zasoby: {hw}",
        "var_prompt": "Wybierz profil konfiguracji modeli (domyślnie zaznaczono wariant zalecany):",
        "var_rec_badge": "  ★ ZALECANY",
        "btn_confirm": "Zatwierdź i uruchom",

        # Interfejs Gradio (ui.py)
        "ui_title": "Tłumacz rozmowy PL ↔ TR",
        "ui_header": "## Tłumacz rozmowy: Polski ↔ Turecki",
        "ui_subtitle": "*Wypowiedz zdanie po polsku lub po turecku. Tłumaczenie pojawi się automatycznie po zakończeniu nagrania.*",
        "ui_pl_speaker": "### Polski rozmówca",
        "ui_tr_speaker": "### Türkçe konuşmacı",
        "ui_rec_pl": "Nagraj po polsku",
        "ui_rec_tr": "Nagraj po turecku",
        "ui_recognized": "Rozpoznany tekst",
        "ui_clear": "Wyczyść rozmowę",
        "ui_ready": "Gotowy do rozmowy.",
        "ui_cleared": "Wyczyszczono historię rozmowy.",
        "ui_empty_audio": "Nie wykryto dźwięku — spróbuj nagrać ponownie.",
        "ui_no_speech": "Nie rozpoznano mowy w nagraniu.",
        "ui_done": "Przetłumaczono w {sec:.2f} s ({dir}).",
    },
    "tr": {
        "lang_dialog_title": "Dil seçimi / Wybór języka / Language",
        "lang_dialog_prompt": "Arayüz dilini seçin / Wybierz język interfejsu / Select interface language:",
        "win_title": "Çevirmen PL ↔ TR — hazırlık",
        "header": "Uygulama hazırlanıyor",
        "btn_close": "Kapat",
        "err_hint": "Teknik ayrıntılar logs klasöründeki günlük dosyasında bulunabilir.",

        # Kroki w main.py
        "step_hw_name":     "Donanım",
        "step_hw_desc":     "NVIDIA ekran kartı kontrol ediliyor",
        "step_libs_name":   "Kütüphaneler",
        "step_libs_desc":   "PyTorch, transformers, gradio, faster-whisper...",
        "step_ffmpeg_name": "FFmpeg",
        "step_ffmpeg_desc": "Ses kayıtları desteği",
        "step_models_name": "Modeller",
        "step_models_desc": "Modellerin diskte olup olmadığı kontrol ediliyor",
        "step_load_name":   "Yükleme",
        "step_load_desc":   "Modeller belleğe yükleniyor",
        "step_warmup_name": "Isınma",
        "step_warmup_desc": "Isınma testi ({runs} çalıştırma)",
        "step_ui_name":     "Arayüz",
        "step_ui_desc":     "Uygulama tarayıcıda başlatılıyor",

        # Okna dialogowe GPU / CPU i wyboru wariantu
        "gpu_dlg_title": "Hesaplama birimi seçimi",
        "gpu_detected": "NVIDIA ekran kartı algılandı ({cuda}).\nModellerin çalışacağı birimi seçin:",
        "btn_gpu": "GPU (NVIDIA Ekran Kartı — çok daha hızlı)",
        "btn_cpu": "CPU (İşlemci — düşük kaynak modu)",
        "var_dlg_title": "Model profili seçimi — {mode}",
        "var_hw_info": "Algılanan kaynaklar: {hw}",
        "var_prompt": "Model yapılandırma profilini seçin (önerilen seçenek varsayılan olarak işaretlidir):",
        "var_rec_badge": "  ★ ÖNERİLEN",
        "btn_confirm": "Onayla ve başlat",

        # Interfejs Gradio (ui.py)
        "ui_title": "Konuşma Çevirmeni PL ↔ TR",
        "ui_header": "## Konuşma Çevirmeni: Lehçe ↔ Türkçe",
        "ui_subtitle": "*Lehçe veya Türkçe bir cümle söyleyin. Kayıt bittiğinde çeviri otomatik olarak görünecektir.*",
        "ui_pl_speaker": "### Lehçe konuşmacı (Polski)",
        "ui_tr_speaker": "### Türkçe konuşmacı",
        "ui_rec_pl": "Lehçe kaydet (PL)",
        "ui_rec_tr": "Türkçe kaydet (TR)",
        "ui_recognized": "Algılanan metin",
        "ui_clear": "Konuşmayı temizle",
        "ui_ready": "Konuşmaya hazır.",
        "ui_cleared": "Konuşma geçmişi temizlendi.",
        "ui_empty_audio": "Ses algılanmadı — lütfen tekrar kaydedin.",
        "ui_no_speech": "Kayıtta konuşma algılanmadı.",
        "ui_done": "{sec:.2f} sn içinde çevrildi ({dir}).",
    },
    "en": {
        "lang_dialog_title": "Language / Wybór języka / Dil seçimi",
        "lang_dialog_prompt": "Select interface language / Wybierz język interfejsu / Arayüz dilini seçin:",
        "win_title": "PL ↔ TR Translator — Setup",
        "header": "Preparing Application",
        "btn_close": "Close",
        "err_hint": "Technical details can be found in the log file inside the logs folder.",

        # Kroki w main.py
        "step_hw_name":     "Hardware",
        "step_hw_desc":     "Checking for an NVIDIA GPU",
        "step_libs_name":   "Libraries",
        "step_libs_desc":   "PyTorch, transformers, gradio, faster-whisper...",
        "step_ffmpeg_name": "FFmpeg",
        "step_ffmpeg_desc": "Audio recording support",
        "step_models_name": "Models",
        "step_models_desc": "Checking whether offline models are on disk",
        "step_load_name":   "Loading",
        "step_load_desc":   "Loading models into memory",
        "step_warmup_name": "Warmup",
        "step_warmup_desc": "Warmup benchmark ({runs} runs)",
        "step_ui_name":     "Interface",
        "step_ui_desc":     "Launching application in browser",

        # Okna dialogowe GPU / CPU i wyboru wariantu
        "gpu_dlg_title": "Compute Device Selection",
        "gpu_detected": "NVIDIA GPU detected ({cuda}).\nSelect the device on which the models should run:",
        "btn_gpu": "GPU (NVIDIA Graphics Card — much faster)",
        "btn_cpu": "CPU (Processor — low-resource mode)",
        "var_dlg_title": "Model Profile Selection — {mode}",
        "var_hw_info": "Detected resources: {hw}",
        "var_prompt": "Select a model configuration profile (recommended option is pre-selected):",
        "var_rec_badge": "  ★ RECOMMENDED",
        "btn_confirm": "Confirm and Launch",

        # Interfejs Gradio (ui.py)
        "ui_title": "Speech Translator PL ↔ TR",
        "ui_header": "## Speech Translator: Polish ↔ Turkish",
        "ui_subtitle": "*Speak a sentence in Polish or Turkish. The translation will appear automatically after recording stops.*",
        "ui_pl_speaker": "### Polish Speaker (Polski)",
        "ui_tr_speaker": "### Turkish Speaker (Türkçe)",
        "ui_rec_pl": "Record in Polish (PL)",
        "ui_rec_tr": "Record in Turkish (TR)",
        "ui_recognized": "Recognized text",
        "ui_clear": "Clear conversation",
        "ui_ready": "Ready to talk.",
        "ui_cleared": "Conversation history cleared.",
        "ui_empty_audio": "No audio detected — please try recording again.",
        "ui_no_speech": "No speech detected in the recording.",
        "ui_done": "Translated in {sec:.2f} s ({dir}).",
    },
}


def set_lang(lang_code: str):
    global LANG
    LANG = lang_code if lang_code in STRINGS else "pl"


def t(key: str, **kwargs) -> str:
    text = STRINGS.get(LANG, STRINGS["pl"]).get(key, STRINGS["pl"].get(key, key))
    return text.format(**kwargs) if kwargs else text