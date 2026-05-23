import ctypes
import ctypes.wintypes as wt
import datetime as dt
import os
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox


user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)

try:
    ULONG_PTR = wt.ULONG_PTR
except AttributeError:
    ULONG_PTR = ctypes.c_size_t


EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

SW_RESTORE = 9
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_CHAR = 0x0102
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
SMTO_ABORTIFHUNG = 0x0002
MAPVK_VK_TO_VSC = 0


def _quote_win_arg(arg: str) -> str:
    if not arg:
        return '""'
    if any(ch in arg for ch in ' \t\n\v"'):
        return '"' + arg.replace('"', '\\"') + '"'
    return arg


def _is_admin() -> bool:
    try:
        return bool(shell32.IsUserAnAdmin())
    except Exception:
        return False


def _msgbox(text: str, title: str, flags: int):
    try:
        user32.MessageBoxW(None, text, title, flags)
    except Exception:
        pass


def ensure_admin():
    if _is_admin():
        return

    _msgbox("O AutoReset precisa rodar como Administrador. Confirme o UAC para abrir o painel.", "AutoReset", 0x00000040)

    if getattr(sys, "frozen", False):
        exe = sys.executable
        params = " ".join(_quote_win_arg(a) for a in sys.argv[1:])
    else:
        exe = sys.executable
        script = os.path.abspath(sys.argv[0])
        params = " ".join([_quote_win_arg(script)] + [_quote_win_arg(a) for a in sys.argv[1:]])

    rc = shell32.ShellExecuteW(None, "runas", exe, params, os.getcwd(), 1)
    if rc <= 32:
        err = ctypes.get_last_error()
        if not err:
            err = 5
        _msgbox(f"Não foi possível iniciar como Administrador (erro {err}).", "AutoReset", 0x00000010)
        raise SystemExit(1)
    raise SystemExit(0)


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wt.WORD),
        ("wScan", wt.WORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wt.LONG),
        ("dy", wt.LONG),
        ("mouseData", wt.DWORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wt.DWORD), ("wParamL", wt.WORD), ("wParamH", wt.WORD)]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _INPUT_UNION)]


def _check_zero(result, _, args):
    if not result:
        raise ctypes.WinError(ctypes.get_last_error())
    return args


user32.EnumWindows.errcheck = _check_zero
user32.EnumWindows.argtypes = [EnumWindowsProc, wt.LPARAM]

user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsWindowVisible.restype = wt.BOOL

user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int

user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int

user32.GetForegroundWindow.argtypes = []
user32.GetForegroundWindow.restype = wt.HWND

user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD

user32.AttachThreadInput.argtypes = [wt.DWORD, wt.DWORD, wt.BOOL]
user32.AttachThreadInput.restype = wt.BOOL

user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.SetForegroundWindow.restype = wt.BOOL

user32.SetFocus.argtypes = [wt.HWND]
user32.SetFocus.restype = wt.HWND

user32.IsIconic.argtypes = [wt.HWND]
user32.IsIconic.restype = wt.BOOL

user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.ShowWindow.restype = wt.BOOL

user32.BringWindowToTop.argtypes = [wt.HWND]
user32.BringWindowToTop.restype = wt.BOOL

user32.SetActiveWindow.argtypes = [wt.HWND]
user32.SetActiveWindow.restype = wt.HWND

user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wt.UINT

user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostMessageW.restype = wt.BOOL

user32.SendMessageTimeoutW.argtypes = [
    wt.HWND,
    wt.UINT,
    wt.WPARAM,
    wt.LPARAM,
    wt.UINT,
    wt.UINT,
    ctypes.POINTER(ULONG_PTR),
]
user32.SendMessageTimeoutW.restype = ULONG_PTR

user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]
user32.MapVirtualKeyW.restype = wt.UINT

user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetWindowRect.restype = wt.BOOL

user32.GetCursorPos.argtypes = [ctypes.POINTER(wt.POINT)]
user32.GetCursorPos.restype = wt.BOOL

user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = wt.BOOL

kernel32.GetCurrentThreadId.argtypes = []
kernel32.GetCurrentThreadId.restype = wt.DWORD


def get_window_text(hwnd: int) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def list_windows():
    found = []

    @EnumWindowsProc
    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        title = get_window_text(hwnd)
        if not title.strip():
            return True
        found.append((int(hwnd), title))
        return True

    user32.EnumWindows(cb, 0)
    found.sort(key=lambda x: x[1].lower())
    return found


def _click_to_focus(hwnd: wt.HWND):
    rect = wt.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise ctypes.WinError(ctypes.get_last_error())

    cx = int((rect.left + rect.right) / 2)
    cy = int((rect.top + rect.bottom) / 2)

    prev = wt.POINT()
    if not user32.GetCursorPos(ctypes.byref(prev)):
        raise ctypes.WinError(ctypes.get_last_error())

    if not user32.SetCursorPos(cx, cy):
        raise ctypes.WinError(ctypes.get_last_error())

    down = INPUT(type=INPUT_MOUSE, union=_INPUT_UNION(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_LEFTDOWN, time=0, dwExtraInfo=0)))
    up = INPUT(type=INPUT_MOUSE, union=_INPUT_UNION(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_LEFTUP, time=0, dwExtraInfo=0)))
    _send_inputs([down, up])

    user32.SetCursorPos(prev.x, prev.y)


def with_foreground(hwnd: int, fn, *, restore_prev: bool = True, click_to_focus: bool = False):
    hwnd = wt.HWND(hwnd)
    prev = user32.GetForegroundWindow()
    prev_tid = user32.GetWindowThreadProcessId(prev, ctypes.byref(wt.DWORD()))
    target_tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wt.DWORD()))
    cur_tid = kernel32.GetCurrentThreadId()
    try:
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        user32.AttachThreadInput(cur_tid, prev_tid, True)
        user32.AttachThreadInput(cur_tid, target_tid, True)
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
        user32.SetActiveWindow(hwnd)
        user32.SetFocus(hwnd)
        time.sleep(0.06)
        if int(user32.GetForegroundWindow()) != int(hwnd.value):
            raise RuntimeError("Não foi possível focar a janela do jogo.")
        if click_to_focus:
            _click_to_focus(hwnd)
            time.sleep(0.06)
        res = fn()
        time.sleep(0.10)
        return res
    finally:
        try:
            user32.AttachThreadInput(cur_tid, target_tid, False)
        except Exception:
            pass
        try:
            user32.AttachThreadInput(cur_tid, prev_tid, False)
        except Exception:
            pass
        try:
            if restore_prev and prev and prev != hwnd:
                user32.SetForegroundWindow(prev)
        except Exception:
            pass


def _send_inputs(inputs):
    arr = (INPUT * len(inputs))(*inputs)
    sent = user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))
    if sent != len(inputs):
        raise ctypes.WinError(ctypes.get_last_error())


def send_enter_sendinput():
    down = INPUT(type=INPUT_KEYBOARD, union=_INPUT_UNION(ki=KEYBDINPUT(wVk=VK_RETURN, wScan=0, dwFlags=0, time=0, dwExtraInfo=0)))
    up = INPUT(type=INPUT_KEYBOARD, union=_INPUT_UNION(ki=KEYBDINPUT(wVk=VK_RETURN, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)))
    _send_inputs([down, up])


def type_text_sendinput(text: str):
    inputs = []
    for ch in text:
        scan = ord(ch)
        inputs.append(INPUT(type=INPUT_KEYBOARD, union=_INPUT_UNION(ki=KEYBDINPUT(wVk=0, wScan=scan, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0))))
        inputs.append(INPUT(type=INPUT_KEYBOARD, union=_INPUT_UNION(ki=KEYBDINPUT(wVk=0, wScan=scan, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0))))
    _send_inputs(inputs)


def send_sequence_sendinput(hwnd: int, *, restore_prev: bool = True, click_to_focus: bool = False):
    def run():
        send_enter_sendinput()
        time.sleep(0.05)
        type_text_sendinput("/reset")
        time.sleep(0.05)
        send_enter_sendinput()

    return with_foreground(hwnd, run, restore_prev=restore_prev, click_to_focus=click_to_focus)


def send_sequence_postmessage(hwnd: int):
    hwnd = wt.HWND(hwnd)
    if not user32.PostMessageW(hwnd, WM_KEYDOWN, VK_RETURN, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    if not user32.PostMessageW(hwnd, WM_KEYUP, VK_RETURN, 0):
        raise ctypes.WinError(ctypes.get_last_error())


def _send_message_timeout(hwnd: wt.HWND, msg: int, wparam: int, lparam: int, timeout_ms: int = 200):
    result = ULONG_PTR()
    ok = user32.SendMessageTimeoutW(hwnd, msg, wparam, lparam, SMTO_ABORTIFHUNG, timeout_ms, ctypes.byref(result))
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    return result.value


def _send_vk(hwnd: wt.HWND, vk: int):
    scan = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC) & 0xFF
    lparam_down = 1 | (scan << 16)
    lparam_up = 1 | (scan << 16) | (1 << 30) | (1 << 31)
    _send_message_timeout(hwnd, WM_KEYDOWN, vk, lparam_down)
    _send_message_timeout(hwnd, WM_KEYUP, vk, lparam_up)


def send_sequence_background(hwnd: int):
    hwnd = wt.HWND(hwnd)
    _send_vk(hwnd, VK_RETURN)
    time.sleep(0.02)
    for ch in "/reset":
        _send_message_timeout(hwnd, WM_CHAR, ord(ch), 1)
    time.sleep(0.02)
    _send_vk(hwnd, VK_RETURN)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AutoReset")
        self.geometry("820x520")

        self.windows = []
        self.selected_hwnds = set()
        self.match_text = tk.StringVar(value="Level: [400]")
        self.interval_ms = tk.IntVar(value=1000)
        self.verify_delay_ms = tk.IntVar(value=700)
        self.max_retries = tk.IntVar(value=5)
        self.active = tk.BooleanVar(value=False)
        self.success_count = tk.IntVar(value=0)
        self.failure_count = tk.IntVar(value=0)

        self._lock = threading.Lock()
        self._attempt_running_hwnds = set()
        self._attempt_stop = threading.Event()

        self._build_ui()
        self.refresh_windows()
        self.after(250, self._tick)

    def _build_ui(self):
        root = ttk.Frame(self, padding=12)
        root.pack(fill="both", expand=True)

        top = ttk.Frame(root)
        top.pack(fill="x")

        left = ttk.LabelFrame(top, text="Janela do Jogo", padding=10)
        left.pack(side="left", fill="both", expand=True)

        right = ttk.LabelFrame(top, text="Ativação", padding=10)
        right.pack(side="right", fill="y", padx=(10, 0))

        self.listbox = tk.Listbox(left, height=10, selectmode="extended", exportselection=False)
        self.listbox.pack(fill="both", expand=True)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        btns = ttk.Frame(left)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="Atualizar Lista", command=self.refresh_windows).pack(side="left")
        ttk.Button(btns, text="Testar /reset", command=self.test_once).pack(side="left", padx=(8, 0))

        ttk.Label(right, text="Status").pack(anchor="w")
        self.status_label = ttk.Label(right, text="Inativo")
        self.status_label.pack(anchor="w", pady=(0, 8))

        ttk.Button(right, text="Ativar / Desativar", command=self.toggle_active).pack(fill="x")

        ttk.Separator(right).pack(fill="x", pady=10)
        ttk.Label(right, text="String no título").pack(anchor="w")
        ttk.Entry(right, textvariable=self.match_text).pack(fill="x", pady=(2, 8))
        ttk.Label(right, text="Intervalo (ms)").pack(anchor="w")
        ttk.Entry(right, textvariable=self.interval_ms).pack(fill="x", pady=(2, 8))
        ttk.Label(right, text="Aguardar validação (ms)").pack(anchor="w")
        ttk.Entry(right, textvariable=self.verify_delay_ms).pack(fill="x", pady=(2, 8))
        ttk.Label(right, text="Máx. tentativas").pack(anchor="w")
        ttk.Entry(right, textvariable=self.max_retries).pack(fill="x", pady=(2, 8))

        logs = ttk.LabelFrame(root, text="Log (sucessos e erros)", padding=10)
        logs.pack(fill="both", expand=True, pady=(12, 0))

        counters = ttk.Frame(logs)
        counters.pack(fill="x", pady=(0, 8))
        ttk.Label(counters, text="Sucessos:").pack(side="left")
        ttk.Label(counters, textvariable=self.success_count).pack(side="left", padx=(6, 18))
        ttk.Label(counters, text="Falhas:").pack(side="left")
        ttk.Label(counters, textvariable=self.failure_count).pack(side="left", padx=(6, 0))

        self.log_text = tk.Text(logs, height=12, wrap="none", state="disabled")
        self.log_text.pack(fill="both", expand=True)

    def log(self, level: str, msg: str):
        ts = dt.datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {level}: {msg}\n"
        self.log_text.configure(state="normal")
        self.log_text.insert("end", line)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def log_safe(self, level: str, msg: str):
        self.after(0, lambda: self.log(level, msg))

    def _inc_success(self):
        self.success_count.set(int(self.success_count.get()) + 1)

    def _inc_failure(self):
        self.failure_count.set(int(self.failure_count.get()) + 1)

    def inc_success_safe(self):
        self.after(0, self._inc_success)

    def inc_failure_safe(self):
        self.after(0, self._inc_failure)

    def refresh_windows(self):
        try:
            self.windows = list_windows()
        except Exception as e:
            self.log("ERRO", f"Falha ao enumerar janelas: {e}")
            return

        with self._lock:
            selected = set(self.selected_hwnds)

        self.listbox.delete(0, "end")
        for hwnd, title in self.windows:
            self.listbox.insert("end", f"{title}  (HWND={hwnd})")

        self.listbox.selection_clear(0, "end")
        for i, (hwnd, _) in enumerate(self.windows):
            if hwnd in selected:
                self.listbox.selection_set(i)

    def _on_select(self, _):
        sel = self.listbox.curselection()
        selected = set()
        for idx in sel:
            hwnd, _title = self.windows[idx]
            selected.add(hwnd)
        with self._lock:
            self.selected_hwnds = selected
        if selected:
            self.log("OK", f"Janelas selecionadas: {len(selected)}")

    def toggle_active(self):
        if not self.active.get():
            with self._lock:
                has_any = bool(self.selected_hwnds)
            if not has_any:
                messagebox.showwarning("AutoReset", "Selecione uma janela primeiro.")
                return
            self.active.set(True)
            self._attempt_stop.clear()
            self.status_label.configure(text="Ativo")
            self.log("OK", "Monitoramento ativado.")
        else:
            self.active.set(False)
            self._attempt_stop.set()
            self.status_label.configure(text="Inativo")
            self.log("OK", "Monitoramento desativado.")

    def _tick(self):
        if self.active.get():
            self._poll_once()
        self.after(max(100, int(self.interval_ms.get() or 1000)), self._tick)

    def _poll_once(self):
        with self._lock:
            hwnds = list(self.selected_hwnds)
            running = set(self._attempt_running_hwnds)

        match = self.match_text.get().strip()
        if not match:
            return

        for hwnd in hwnds:
            if hwnd in running:
                continue

            try:
                title = get_window_text(hwnd)
            except Exception as e:
                self.log("ERRO", f"Falha ao ler título (HWND={hwnd}): {e}")
                continue

            if match not in title:
                continue

            with self._lock:
                if hwnd in self._attempt_running_hwnds:
                    continue
                self._attempt_running_hwnds.add(hwnd)

            self.log("OK", f"Match encontrado (HWND={hwnd}). Iniciando tentativas.")
            threading.Thread(
                target=self._attempt_reset_loop,
                args=(hwnd, match),
                daemon=True,
            ).start()

    def _attempt_reset_loop(self, hwnd: int, match: str):
        try:
            retries = max(1, int(self.max_retries.get() or 1))
            verify_delay = max(0, int(self.verify_delay_ms.get() or 0)) / 1000.0

            for attempt in range(1, retries + 1):
                if self._attempt_stop.is_set() or not self.active.get():
                    return
                with self._lock:
                    if hwnd not in self.selected_hwnds:
                        return

                try:
                    send_sequence_background(hwnd)
                except Exception as e:
                    self.log_safe("ERRO", f"HWND={hwnd} tentativa {attempt}/{retries}: falha ao enviar: {e}")
                    self.inc_failure_safe()
                    continue

                if verify_delay:
                    time.sleep(verify_delay)

                try:
                    title = get_window_text(hwnd)
                except Exception as e:
                    self.log_safe("ERRO", f"HWND={hwnd} tentativa {attempt}/{retries}: falha ao ler título: {e}")
                    self.inc_failure_safe()
                    continue

                if match not in title:
                    self.inc_success_safe()
                    self.log_safe("OK", f"HWND={hwnd} sucesso. Título atual: {title}")
                    return

                self.inc_failure_safe()
                self.log_safe("ERRO", f"HWND={hwnd} tentativa {attempt}/{retries}: ainda está em '{match}'.")

            self.log_safe("ERRO", f"HWND={hwnd} máximo de tentativas atingido. Aguardando próximo ciclo.")
        finally:
            with self._lock:
                self._attempt_running_hwnds.discard(hwnd)

    def test_once(self):
        with self._lock:
            hwnds = list(self.selected_hwnds)
        if not hwnds:
            messagebox.showwarning("AutoReset", "Selecione uma janela primeiro.")
            return
        for hwnd in hwnds:
            try:
                send_sequence_background(hwnd)
                self.log("OK", f"Teste: tentativa de /reset enviada (segundo plano) HWND={hwnd}.")
            except Exception as e:
                self.log("ERRO", f"Teste falhou (HWND={hwnd}): {e}")


def main():
    ensure_admin()
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
