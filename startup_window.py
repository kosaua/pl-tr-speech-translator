import queue
import threading
from config import WARMUP_BENCHMARK_RUNS
from logs import log
import i18n


class SetupError(Exception):
    def __init__(self, title, details=""):
        super().__init__(title)
        self.title = title
        self.details = details


ICONS = {
    "wait": ("·",  "#888888"),
    "run":  ("▸",  "#1d4ed8"),
    "done": ("✓",  "#15803d"),
    "fail": ("✗",  "#b91c1c"),
}


class Checklist:
    def __init__(self, steps):
        self.steps = steps
        self.q = queue.Queue()
        self.ready = threading.Event()
        self.root = None
        self.rows = {}
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        self.ready.wait(timeout=5)
        if not self.root:
            log.warning("Okno startowe niedostępne - postęp będzie tylko w konsoli")

    def _run(self):
        try:
            import tkinter as tk
        except Exception as exc:
            log.warning("Brak tkinter (%s)", exc)
            self.ready.set()
            return

        root = tk.Tk()
        root.title(i18n.t("win_title"))
        root.resizable(False, False)
        root.configure(padx=22, pady=18)

        self.header_lbl = tk.Label(root, text=i18n.t("header"), font=("Segoe UI", 13, "bold"))
        self.header_lbl.pack(anchor="w")
        tk.Frame(root, height=1, bg="#dddddd").pack(fill="x", pady=(8, 12))

        for key, name, desc in self.steps:
            row = tk.Frame(root)
            row.pack(fill="x", pady=3)
            icon = tk.Label(row, text="·", width=2, font=("Segoe UI", 11, "bold"), fg="#888888")
            icon.pack(side="left")
            name_lbl = tk.Label(row, text=name, width=22, anchor="w", font=("Segoe UI", 10))
            name_lbl.pack(side="left")
            note = tk.Label(row, text=desc, width=44, anchor="w", font=("Segoe UI", 9), fg="#555555")
            note.pack(side="left")
            self.rows[key] = (icon, name_lbl, note)

        self.err_frame = tk.Frame(root, pady=8)
        self.err_title = tk.Label(self.err_frame, font=("Segoe UI", 10, "bold"), fg="#b91c1c", anchor="w")
        self.err_title.pack(fill="x")
        self.err_body = tk.Label(self.err_frame, font=("Segoe UI", 9), fg="#333333",
                                 justify="left", wraplength=540, anchor="w")
        self.err_body.pack(fill="x", pady=(4, 10))
        self.close_btn = tk.Button(self.err_frame, text=i18n.t("btn_close"), width=12, command=root.destroy)
        self.close_btn.pack()

        self.root = root
        self.ready.set()
        root.after(40, self._poll)
        root.mainloop()
        self.root = None

    def _apply_language(self):
        if not self.root:
            return
        self.root.title(i18n.t("win_title"))
        self.header_lbl.config(text=i18n.t("header"))
        self.close_btn.config(text=i18n.t("btn_close"))
        for key, _, _ in self.steps:
            if key in self.rows:
                _, name_lbl, note_lbl = self.rows[key]
                name_lbl.config(text=i18n.t(f"step_{key}_name"))
                note_lbl.config(text=i18n.t(f"step_{key}_desc", runs=WARMUP_BENCHMARK_RUNS))

    def _poll(self):
        try:
            while True:
                kind, *args = self.q.get_nowait()
                if kind == "state":
                    key, state, note = args
                    if key in self.rows:
                        icon, _, note_lbl = self.rows[key]
                        glyph, color = ICONS[state]
                        icon.config(text=glyph, fg=color)
                        if note is not None:
                            note_lbl.config(text=note)

                elif kind == "ask_lang":
                    import tkinter as tk
                    reply_q = args[0]

                    dlg = tk.Toplevel(self.root)
                    dlg.title("Language / Wybór języka / Dil seçimi")
                    dlg.configure(padx=24, pady=18)
                    dlg.transient(self.root)
                    dlg.grab_set()

                    tk.Label(
                        dlg,
                        text="Wybierz język / Dil seçin / Select language:",
                        font=("Segoe UI", 10, "bold"),
                    ).pack(pady=(0, 12))

                    def choose_lang(code):
                        i18n.set_lang(code)
                        self._apply_language()
                        dlg.destroy()
                        reply_q.put(code)

                    dlg.protocol("WM_DELETE_WINDOW", lambda: choose_lang("pl"))

                    for label, code, bg in [
                        ("Polski (PL)",  "pl", "#1d4ed8"),
                        ("Türkçe (TR)",  "tr", "#dc2626"),
                        ("English (EN)", "en", "#0f766e"),
                    ]:
                        tk.Button(
                            dlg,
                            text=label,
                            width=26,
                            font=("Segoe UI", 10, "bold"),
                            bg=bg,
                            fg="white",
                            pady=5,
                            command=lambda c=code: choose_lang(c),
                        ).pack(pady=3)

                elif kind == "ask_gpu":
                    import tkinter as tk
                    cuda, reply_q = args
                    cuda_str = f"CUDA {cuda[0]}.{cuda[1]}" if cuda else "CUDA"

                    dlg = tk.Toplevel(self.root)
                    dlg.title(i18n.t("gpu_dlg_title"))
                    dlg.configure(padx=20, pady=16)
                    dlg.transient(self.root)
                    dlg.grab_set()

                    tk.Label(
                        dlg,
                        text=i18n.t("gpu_detected", cuda=cuda_str),
                        font=("Segoe UI", 10),
                        justify="left",
                    ).pack(pady=(0, 14))

                    btns = tk.Frame(dlg)
                    btns.pack()

                    def choose(val):
                        dlg.destroy()
                        reply_q.put(val)

                    dlg.protocol("WM_DELETE_WINDOW", lambda: choose(True))
                    tk.Button(
                        btns,
                        text=i18n.t("btn_gpu"),
                        width=38,
                        font=("Segoe UI", 10, "bold"),
                        bg="#15803d",
                        fg="white",
                        pady=5,
                        command=lambda: choose(True),
                    ).pack(pady=(0, 6))
                    tk.Button(
                        btns,
                        text=i18n.t("btn_cpu"),
                        width=38,
                        font=("Segoe UI", 10),
                        pady=5,
                        command=lambda: choose(False),
                    ).pack()

                elif kind == "ask_variant":
                    import tkinter as tk
                    use_gpu, candidates, recommended_key, hw_info, reply_q = args
                    mode_str = "GPU" if use_gpu else "CPU"

                    dlg = tk.Toplevel(self.root)
                    dlg.title(i18n.t("var_dlg_title", mode=mode_str))
                    dlg.configure(padx=16, pady=14)
                    dlg.transient(self.root)
                    dlg.grab_set()

                    tk.Label(
                        dlg,
                        text=i18n.t("var_hw_info", hw=hw_info),
                        font=("Segoe UI", 9, "bold"),
                        fg="#1e3a8a",
                    ).pack(anchor="w", pady=(0, 8))

                    tk.Label(
                        dlg,
                        text=i18n.t("var_prompt"),
                        font=("Segoe UI", 9),
                    ).pack(anchor="w", pady=(0, 8))

                    selected = tk.StringVar(value=recommended_key)

                    for key, spec in candidates:
                        is_rec = (key == recommended_key)
                        frame = tk.Frame(
                            dlg,
                            bd=1,
                            relief="solid",
                            padx=10,
                            pady=6,
                            bg="#eff6ff" if is_rec else "#f9fafb",
                        )
                        frame.pack(fill="x", pady=4)

                        title_text = spec.label + (i18n.t("var_rec_badge") if is_rec else "")
                        rb = tk.Radiobutton(
                            frame,
                            text=title_text,
                            variable=selected,
                            value=key,
                            font=("Segoe UI", 10, "bold" if is_rec else "normal"),
                            fg="#15803d" if is_rec else "#111827",
                            bg="#eff6ff" if is_rec else "#f9fafb",
                            activebackground="#eff6ff" if is_rec else "#f9fafb",
                            anchor="w",
                        )
                        rb.pack(anchor="w")

                        tk.Label(
                            frame,
                            text="    " + spec.description,
                            font=("Segoe UI", 8),
                            fg="#4b5563",
                            bg="#eff6ff" if is_rec else "#f9fafb",
                        ).pack(anchor="w")

                    def confirm():
                        val = selected.get()
                        dlg.destroy()
                        reply_q.put(val)

                    dlg.protocol("WM_DELETE_WINDOW", confirm)
                    tk.Button(
                        dlg,
                        text=i18n.t("btn_confirm"),
                        command=confirm,
                        font=("Segoe UI", 10, "bold"),
                        bg="#16a34a",
                        fg="white",
                        padx=14,
                        pady=5,
                    ).pack(pady=(12, 0))

                elif kind == "fail":
                    title, details = args
                    self.err_title.config(text=title)
                    self.err_body.config(text=f"{details}\n\n{i18n.t('err_hint')}")
                    self.err_frame.pack(fill="x", pady=(12, 0))
                elif kind == "close":
                    self.root.destroy()
                    return
        except queue.Empty:
            pass
        if self.root:
            self.root.after(40, self._poll)

    def _send(self, *args):
        if self.root:
            self.q.put(args)

    def ask_language(self):
        if not self.root:
            raw = input("Wybierz język / Dil seçin / Language [1 = PL, 2 = TR, 3 = EN, Enter = PL]: ").strip()
            code = {"2": "tr", "3": "en"}.get(raw, "pl")
            i18n.set_lang(code)
            return code
        reply_q = queue.Queue(maxsize=1)
        self._send("ask_lang", reply_q)
        return reply_q.get()

    def ask_gpu_or_cpu(self, cuda):
        if not self.root:
            return True
        reply_q = queue.Queue(maxsize=1)
        self._send("ask_gpu", cuda, reply_q)
        return reply_q.get()

    def ask_variant(self, use_gpu, recommended_key, hw_info):
        from config import PROFILES
        target_device = "cuda" if use_gpu else "cpu"
        candidates = [(k, spec) for k, spec in PROFILES.items() if spec.device == target_device]

        if not self.root:
            raw = input("Wybierz numer wariantu [Enter = zalecany]: ").strip()
            if raw.isdigit() and 1 <= int(raw) <= len(candidates):
                return candidates[int(raw) - 1][0]
            return recommended_key

        reply_q = queue.Queue(maxsize=1)
        self._send("ask_variant", use_gpu, candidates, recommended_key, hw_info, reply_q)
        return reply_q.get()

    def run(self, fn):
        """Uruchamia funkcję startową w tle i czeka na jej zakończenie, przechwytując SetupError."""
        def worker():
            try:
                fn()
            except SetupError as exc:
                log.error("%s: %s", exc.title, exc.details)
                self.fail("hw", exc.title, exc.details)
            except Exception as exc:
                log.exception("Nieoczekiwany błąd podczas uruchamiania")
                self.fail("hw", "Błąd uruchamiania", str(exc))

        t_worker = threading.Thread(target=worker, daemon=True)
        t_worker.start()
        t_worker.join()

    def note(self, key, note):
        self._send("state", key, "run", note)

    def done(self, key, note=""):
        self._send("state", key, "done", note)

    def fail(self, key, title, details):
        self._send("state", key, "fail", "")
        self._send("fail", title, details)

    def close(self):
        self._send("close")

    def wait_closed(self):
        if self.thread.is_alive():
            self.thread.join()