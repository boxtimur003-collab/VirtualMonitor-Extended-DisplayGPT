import io
import queue
import socket
import struct
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import subprocess
import sys
import ctypes
import os

import mss
from PIL import Image

TITLE = "Virtual Monitor — расширенный дисплей"

class App:
    def __init__(self, root):
        self.root = root
        self.root.title(TITLE)
        self.root.geometry("590x575")
        self.root.minsize(540, 535)
        self.root.configure(bg="#091326")
        self.q = queue.Queue()
        self.stop_event = threading.Event()
        self.sock = None
        self.sender = None
        self.items = []
        self._style()
        self._ui()
        self.refresh_displays()
        self.root.after(120, self._poll)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _style(self):
        s = ttk.Style()
        try: s.theme_use("clam")
        except tk.TclError: pass
        s.configure("TLabel", background="#091326", foreground="#edf4ff", font=("Segoe UI", 10))
        s.configure("Muted.TLabel", background="#091326", foreground="#aebed8", font=("Segoe UI", 9))
        s.configure("TEntry", padding=8)
        s.configure("TCombobox", padding=7)
        s.configure("TButton", padding=9, font=("Segoe UI", 9, "bold"))
        s.configure("Accent.TButton", background="#1685f8", foreground="white")
        s.map("Accent.TButton", background=[("active", "#3297ff")])

    def _ui(self):
        outer = tk.Frame(self.root, bg="#091326", padx=23, pady=20)
        outer.pack(fill="both", expand=True)
        tk.Label(outer, text="ВИРТУАЛЬНЫЙ МОНИТОР", bg="#091326", fg="white",
                 font=("Segoe UI", 19, "bold")).pack(anchor="w")
        tk.Label(outer, text="WINDOWS EXTENDED DISPLAY → SAMSUNG GALAXY S9", bg="#091326",
                 fg="#aebed8", font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(3, 15))

        self.status = tk.StringVar(value="Проверка дисплеев…")
        tk.Label(outer, textvariable=self.status, bg="#14233d", fg="#5de0b5",
                 padx=12, pady=10, anchor="w", font=("Segoe UI", 9, "bold")).pack(fill="x", pady=(0, 12))

        row = tk.Frame(outer, bg="#091326")
        row.pack(fill="x")
        ttk.Button(row, text="Установить виртуальный дисплей", style="Accent.TButton",
                   command=self.install_driver).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(row, text="Обновить список", command=self.refresh_displays).pack(side="left", padx=(4, 0))

        ttk.Button(outer, text="Открыть настройки экранов Windows",
                   command=lambda: os.startfile("ms-settings:display")).pack(fill="x", pady=(8, 12))

        tk.Label(outer, text="IP-АДРЕС ТЕЛЕФОНА", bg="#091326", fg="#edf4ff",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(2, 4))
        self.host = tk.StringVar()
        ttk.Entry(outer, textvariable=self.host).pack(fill="x")

        tk.Label(outer, text="КОД С ТЕЛЕФОНА", bg="#091326", fg="#edf4ff",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 4))
        self.pin = tk.StringVar()
        ttk.Entry(outer, textvariable=self.pin).pack(fill="x")

        tk.Label(outer, text="ДИСПЛЕЙ ДЛЯ ПЕРЕДАЧИ (ВЫБЕРИТЕ ВИРТУАЛЬНЫЙ)",
                 bg="#091326", fg="#edf4ff", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(12, 4))
        self.monitor_var = tk.StringVar()
        self.monitor_combo = ttk.Combobox(outer, textvariable=self.monitor_var, state="readonly")
        self.monitor_combo.pack(fill="x")

        settings = tk.Frame(outer, bg="#091326")
        settings.pack(fill="x", pady=(12, 0))
        tk.Label(settings, text="FPS", bg="#091326", fg="#edf4ff").pack(side="left")
        self.fps = tk.StringVar(value="15")
        ttk.Combobox(settings, textvariable=self.fps, values=["8", "10", "12", "15", "20", "24"],
                     width=5, state="readonly").pack(side="left", padx=(6, 18))
        tk.Label(settings, text="JPEG", bg="#091326", fg="#edf4ff").pack(side="left")
        self.quality = tk.StringVar(value="72")
        ttk.Combobox(settings, textvariable=self.quality, values=["55", "65", "72", "80", "88"],
                     width=5, state="readonly").pack(side="left", padx=6)

        controls = tk.Frame(outer, bg="#091326")
        controls.pack(fill="x", pady=(17, 8))
        self.start_button = ttk.Button(controls, text="Передавать на телефон",
                                       style="Accent.TButton", command=self.start_stream)
        self.start_button.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.stop_button = ttk.Button(controls, text="Остановить", command=self.stop_stream, state="disabled")
        self.stop_button.pack(side="left", fill="x", expand=True, padx=(4, 0))

        tk.Label(outer,
                 text="Порядок: установите виртуальный дисплей → Windows переключится в режим «Расширить» → выберите виртуальный дисплей здесь → подключитесь к телефону.",
                 bg="#091326", fg="#aebed8", wraplength=530, justify="left",
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(9, 0))

    def _set_status(self, value):
        self.q.put(("status", value))

    def install_driver(self):
        script = Path(sys.executable).resolve().parent / "Drivers" / "Install-VirtualDisplayDriver.ps1"
        if not script.exists():
            messagebox.showerror(TITLE, f"Не найден установщик драйвера:\n{script}\n\nРаспакуйте весь итоговый ZIP в одну папку.")
            return
        args = f'-NoProfile -ExecutionPolicy Bypass -File "{script}"'
        try:
            result = ctypes.windll.shell32.ShellExecuteW(None, "runas", "powershell.exe", args,
                                                          str(script.parent), 1)
            if result <= 32:
                raise RuntimeError(f"ShellExecute code: {result}")
            self._set_status("Установщик драйвера запущен. Подтвердите запрос UAC.")
            messagebox.showinfo(TITLE,
                "Откроется окно администратора Windows.\nДождитесь сообщения об успешной установке.\nЗатем нажмите «Обновить список».")
        except Exception as exc:
            messagebox.showerror(TITLE, f"Не удалось запустить установщик драйвера:\n{exc}")

    def refresh_displays(self):
        try:
            with mss.MSS() as sct:
                monitors = sct.monitors[1:]
                new_items = []
                for index, m in enumerate(monitors, start=1):
                    name = (f"Дисплей {index} — {m['width']}×{m['height']} "
                            f"(позиция {m['left']}, {m['top']})")
                    new_items.append((name, index))
                self.items = new_items
                labels = [x[0] for x in new_items]
                self.monitor_combo["values"] = labels
                if labels:
                    # In extended mode the virtual monitor is commonly the last enumerated display.
                    self.monitor_var.set(labels[-1])
                    self._set_status(f"Найдено дисплеев: {len(labels)}. Обычно последний — виртуальный.")
                else:
                    self.monitor_var.set("")
                    self._set_status("Дисплеи не обнаружены.")
        except Exception as exc:
            self._set_status(f"Ошибка перечисления дисплеев: {exc}")

    def start_stream(self):
        host = self.host.get().strip()
        pin = self.pin.get().strip()
        if not host:
            messagebox.showwarning(TITLE, "Введите IP-адрес, показанный в Android-приложении.")
            return
        if not (pin.isdigit() and len(pin) == 6):
            messagebox.showwarning(TITLE, "Введите шестизначный код с телефона.")
            return
        selected = next((idx for label, idx in self.items if label == self.monitor_var.get()), None)
        if selected is None:
            messagebox.showwarning(TITLE, "Сначала установите виртуальный дисплей и обновите список экранов.")
            return
        try:
            fps = float(self.fps.get())
            quality = int(self.quality.get())
            if not (1 <= fps <= 30 and 1 <= quality <= 95):
                raise ValueError()
        except ValueError:
            messagebox.showwarning(TITLE, "Проверьте FPS и качество изображения.")
            return
        self.stop_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.sender = threading.Thread(target=self._send_loop,
            args=(host, pin, selected, fps, quality), daemon=True)
        self.sender.start()

    def _send_loop(self, host, pin, display_number, fps, quality):
        interval = 1.0 / fps
        try:
            with mss.MSS() as sct:
                if display_number >= len(sct.monitors):
                    raise RuntimeError("Выбранный дисплей больше не найден. Нажмите «Обновить список».")
                area = sct.monitors[display_number]
                self._set_status(f"Подключение к телефону {host}:5000…")
                connection = socket.create_connection((host, 5000), timeout=12)
                self.sock = connection
                connection.settimeout(None)
                connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                connection.sendall((pin + "\n").encode("ascii"))
                self._set_status(f"Передача запущена: виртуальный дисплей {display_number}")
                while not self.stop_event.is_set():
                    started = time.monotonic()
                    shot = sct.grab(area)
                    frame = Image.frombytes("RGB", shot.size, shot.rgb)
                    if frame.width > 1920:
                        ratio = 1920 / frame.width
                        frame = frame.resize((1920, max(1, int(frame.height * ratio))), Image.Resampling.BILINEAR)
                    buffer = io.BytesIO()
                    frame.save(buffer, "JPEG", quality=quality, optimize=False)
                    encoded = buffer.getvalue()
                    connection.sendall(struct.pack(">I", len(encoded)) + encoded)
                    self.stop_event.wait(max(0, interval - (time.monotonic() - started)))
        except Exception as exc:
            if not self.stop_event.is_set():
                self._set_status(f"Ошибка передачи: {exc}")
        finally:
            try:
                if self.sock:
                    self.sock.close()
            except Exception:
                pass
            self.sock = None
            self.q.put(("finished", None))

    def stop_stream(self):
        self.stop_event.set()
        try:
            if self.sock:
                self.sock.shutdown(socket.SHUT_RDWR)
                self.sock.close()
        except Exception:
            pass
        self._set_status("Остановка передачи…")

    def _poll(self):
        try:
            while True:
                kind, value = self.q.get_nowait()
                if kind == "status":
                    self.status.set(value)
                elif kind == "finished":
                    self.start_button.configure(state="normal")
                    self.stop_button.configure(state="disabled")
                    if self.stop_event.is_set():
                        self.status.set("Передача остановлена")
        except queue.Empty:
            pass
        self.root.after(120, self._poll)

    def close(self):
        self.stop_event.set()
        try:
            if self.sock: self.sock.close()
        except Exception: pass
        self.root.destroy()

def main():
    root = tk.Tk()
    App(root)
    root.mainloop()

if __name__ == "__main__":
    main()
