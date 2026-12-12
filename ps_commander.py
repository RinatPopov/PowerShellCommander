# Блок 1 Импорт библиотек и определение путей для автономного EXE
import tkinter as tk
from tkinter import ttk, filedialog
import subprocess
import configparser
import winreg
import os
import sys
import shutil
import hashlib
from datetime import datetime

def get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def resource_path(relative_path):
    base_path = getattr(sys, "_MEIPASS", get_app_dir())
    return os.path.join(base_path, relative_path)



# Блок 2 Константы программы, пути к файлам и цветовая палитра
APP_NAME = "PowerShell Master Commander"
APP_VERSION = "v2.3 Pro"
REG_PATH = r"Software\PSMasterCommander"
APP_DIR = get_app_dir()
INI_FILE = os.path.join(APP_DIR, "commands.ini")
LOG_FILE = os.path.join(APP_DIR, "history_log.doc")
MANUAL_FILE = "Manual.docx"

BG_MAIN = "#1E1E2E"
BG_PANEL = "#2A2A3C"
BG_INPUT = "#313244"
FG_TEXT = "#CDD6F4"
ACCENT_BLUE = "#89B4FA"
ACCENT_GREEN = "#A6E3A1"
ACCENT_RED = "#F38BA8"
ACCENT_YELLOW = "#F9E2AF"
PS_BG = "#012456"


# Блок 3 Функция центрирования окна по центру родителя или рабочего стола
def center_window(win, width, height, parent=None):
    win.update_idletasks()
    if parent and parent.winfo_viewable():
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = px + (pw // 2) - (width // 2)
        y = py + (ph // 2) - (height // 2)
    else:
        x = (win.winfo_screenwidth() // 2) - (width // 2)
        y = (win.winfo_screenheight() // 2) - (height // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")


# Блок 4 Функции хеширования и работы с паролем в реестре Windows
def hash_password(pwd):
    return hashlib.sha256(pwd.encode("utf-8")).hexdigest()

def get_password_hash():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ)
        pwd_hash, _ = winreg.QueryValueEx(key, "PasswordHash")
        winreg.CloseKey(key)
        return pwd_hash
    except FileNotFoundError:
        default_hash = hash_password("admin")
        set_password_hash(default_hash)
        return default_hash

def set_password_hash(new_pwd_hash):
    key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_PATH)
    winreg.SetValueEx(key, "PasswordHash", 0, winreg.REG_SZ, new_pwd_hash)
    winreg.CloseKey(key)


# Блок 5 Кастомное окно запроса текста или пароля по центру приложения
def ask_centered_dialog(title, prompt, is_password=False, initial_value=""):
    parent = tk._default_root
    dialog = tk.Toplevel(parent, bg=BG_MAIN)
    dialog.title(title)
    center_window(dialog, 380, 160, parent)
    dialog.resizable(False, False)
    dialog.grab_set()
    result = [None]
    tk.Label(dialog, text=prompt, bg=BG_MAIN, fg=FG_TEXT, font=("Segoe UI", 10), pady=12).pack()
    entry = tk.Entry(dialog, show="*" if is_password else "", width=42, bg=BG_INPUT, fg="white", insertbackground="white", relief="flat", font=("Segoe UI", 10))
    entry.insert(0, initial_value)
    entry.pack(pady=5, ipady=4)
    entry.focus_set()
    entry.select_range(0, tk.END)
    def on_ok(event=None):
        result[0] = entry.get()
        dialog.destroy()
    entry.bind("<Return>", on_ok)
    tk.Button(dialog, text="Подтвердить", bg=ACCENT_BLUE, fg="#11111B", font=("Segoe UI", 9, "bold"), relief="flat", width=14, command=on_ok).pack(pady=10)
    dialog.wait_window()
    return result[0]




# Блок 6 Кастомное информационное окно уведомлений по центру приложения
def show_centered_info(title, message):
    parent = tk._default_root
    dialog = tk.Toplevel(parent, bg=BG_MAIN)
    dialog.title(title)
    center_window(dialog, 340, 140, parent)
    dialog.resizable(False, False)
    dialog.grab_set()
    tk.Label(dialog, text=message, bg=BG_MAIN, fg=FG_TEXT, font=("Segoe UI", 10), wraplength=300, pady=18).pack()
    tk.Button(dialog, text="ОК", bg=ACCENT_BLUE, fg="#11111B", font=("Segoe UI", 9, "bold"), relief="flat", width=12, command=dialog.destroy).pack()
    dialog.wait_window()




# Блок 7 Инициализация главного класса приложения и авторизация
class PSCommanderApp:
    def __init__(self, root):
        self.root = root
        self.root.withdraw()
        pwd = ask_centered_dialog("Авторизация", "Введите пароль для доступа к системе:", is_password=True)
        if not pwd or hash_password(pwd) != get_password_hash():
            show_centered_info("Ошибка доступа", "Неверный пароль! Запуск отклонен.")
            self.root.destroy()
            return
        self.root.deiconify()
        self.setup_main_window()

# Блок 8 Настройка главного окна, иконки, стилей и инициализация данных
    def setup_main_window(self):
        self.root.title(f"{APP_NAME} — {APP_VERSION}")
        self.root.configure(bg=BG_MAIN)
        icon_file = resource_path("app_icon.ico")
        if os.path.exists(icon_file):
            self.root.iconbitmap(icon_file)
        center_window(self.root, 880, 680)
        self.root.minsize(780, 620)
        self.setup_styles()
        self.commands_data = {}
        self.load_commands()
        self.create_top_widgets()
        self.init_log()


# Блок 9 Настройка современных стилей для выпадающего списка
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=BG_INPUT, background=BG_PANEL, foreground="white", arrowcolor=ACCENT_BLUE, borderwidth=0)
        style.map("TCombobox", fieldbackground=[("readonly", BG_INPUT)], selectbackground=[("readonly", BG_INPUT)])



# Блок 10 Создание файла логов при первом запуске
    def init_log(self):
        if not os.path.exists(LOG_FILE):
            with open(LOG_FILE, "w", encoding="utf-8") as f:
                f.write(f"Журнал работы {APP_NAME} {APP_VERSION}\n{'='*55}\n\n")


# Блок 11 Загрузка команд и их описаний из INI файла
    def load_commands(self):
        config = configparser.ConfigParser()
        if os.path.exists(INI_FILE):
            config.read(INI_FILE, encoding="utf-8")
            if "COMMANDS" in config:
                for key, cmd in config["COMMANDS"].items():
                    desc = config["DESCRIPTIONS"].get(key, "Описание отсутствует.") if "DESCRIPTIONS" in config else ""
                    self.commands_data[cmd] = desc
        else:
            self.commands_data = {
                "Get-Process": "Выводит список всех запущенных процессов в системе в реальном времени.",
                "Get-Service": "Отображает статус всех системных служб Windows (работающие и остановленные).",
                "Get-Date": "Показывает текущую системную дату и точное время."
            }
            self.save_commands()


# Блок 12 Сохранение команд и описаний в INI файл
    def save_commands(self):
        config = configparser.ConfigParser()
        config["COMMANDS"] = {}
        config["DESCRIPTIONS"] = {}
        for i, (cmd, desc) in enumerate(self.commands_data.items()):
            config["COMMANDS"][f"cmd_{i}"] = cmd
            config["DESCRIPTIONS"][f"cmd_{i}"] = desc
        with open(INI_FILE, "w", encoding="utf-8") as f:
            config.write(f)


# Блок 13 Создание шапки и верхней панели ввода новой команды с кнопкой очистки
    def create_top_widgets(self):
        header = tk.Label(self.root, text=f"⚡ {APP_NAME} {APP_VERSION}", bg=BG_MAIN, fg=ACCENT_BLUE, font=("Segoe UI", 12, "bold"), anchor="w")
        header.pack(fill=tk.X, padx=15, pady=(10, 5))
        top_frame = tk.Frame(self.root, bg=BG_MAIN, padx=15, pady=4)
        top_frame.pack(fill=tk.X)
        tk.Button(top_frame, text="✖ Очистить", bg=BG_PANEL, fg=ACCENT_RED, font=("Segoe UI", 9, "bold"), relief="flat", width=9, command=self.clear_top_entry).pack(side=tk.LEFT, padx=(0, 6), ipady=2)
        self.entry_cmd = tk.Entry(top_frame, bg=BG_INPUT, fg="white", insertbackground="white", relief="flat", font=("Consolas", 11))
        self.entry_cmd.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5, padx=(0, 8))
        tk.Button(top_frame, text="▶ Выполнить", bg=ACCENT_BLUE, fg="#11111B", font=("Segoe UI", 9, "bold"), relief="flat", width=13, command=self.run_top_cmd).pack(side=tk.LEFT, padx=3, ipady=2)
        tk.Button(top_frame, text="➕ Добавить", bg=ACCENT_GREEN, fg="#11111B", font=("Segoe UI", 9, "bold"), relief="flat", width=13, command=self.add_cmd).pack(side=tk.LEFT, padx=(3, 0), ipady=2)
        self.create_middle_widgets()



# Блок 14 Создание панели живого поиска и выбора сохраненных команд
    def create_middle_widgets(self):
        search_frame = tk.Frame(self.root, bg=BG_MAIN, padx=15, pady=4)
        search_frame.pack(fill=tk.X)
        tk.Label(search_frame, text="🔍 Поиск:", bg=BG_MAIN, fg="#A6ADC8", font=("Segoe UI", 9), width=9, anchor="w").pack(side=tk.LEFT, padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.filter_commands)
        tk.Entry(search_frame, textvariable=self.search_var, bg=BG_INPUT, fg=ACCENT_YELLOW, insertbackground="white", relief="flat", font=("Segoe UI", 9)).pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3)
        mid_frame = tk.Frame(self.root, bg=BG_MAIN, padx=15, pady=4)
        mid_frame.pack(fill=tk.X)
        cmd_list = list(self.commands_data.keys())
        self.combo_cmd = ttk.Combobox(mid_frame, values=cmd_list, font=("Consolas", 11), state="readonly")
        self.combo_cmd.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4, padx=(0, 8))
        self.combo_cmd.bind("<<ComboboxSelected>>", self.update_description_box)
        tk.Button(mid_frame, text="▶ Выполнить", bg=ACCENT_BLUE, fg="#11111B", font=("Segoe UI", 9, "bold"), relief="flat", width=13, command=self.run_bot_cmd).pack(side=tk.LEFT, padx=3, ipady=2)
        tk.Button(mid_frame, text="✖ Удалить", bg=ACCENT_RED, fg="#11111B", font=("Segoe UI", 9, "bold"), relief="flat", width=13, command=self.delete_cmd).pack(side=tk.LEFT, padx=(3, 0), ipady=2)
        self.create_desc_and_ps_widgets(cmd_list)


# Блок 15 Создание динамического поля описания с кнопкой редактирования
    def create_desc_and_ps_widgets(self, cmd_list):
        desc_frame = tk.Frame(self.root, bg=BG_MAIN, padx=15, pady=5)
        desc_frame.pack(fill=tk.X)
        desc_top = tk.Frame(desc_frame, bg=BG_MAIN)
        desc_top.pack(fill=tk.X, pady=(0, 3))
        tk.Label(desc_top, text="Описание выбранной команды:", bg=BG_MAIN, fg="#A6ADC8", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        tk.Button(desc_top, text="✏️ Изменить описание", bg=BG_PANEL, fg=ACCENT_YELLOW, font=("Segoe UI", 8, "bold"), relief="flat", padx=8, command=self.edit_description).pack(side=tk.RIGHT)
        self.desc_box = tk.Text(desc_frame, bg=BG_PANEL, fg=ACCENT_GREEN, font=("Segoe UI", 10), relief="flat", wrap=tk.WORD, height=1, padx=8, pady=6)
        self.desc_box.pack(fill=tk.X)
        self.desc_box.config(state=tk.DISABLED)
        if cmd_list:
            self.combo_cmd.current(0)
            self.update_description_box()
        self.create_ps_console_and_footer()



# Блок 16 Создание терминала PowerShell и нижней панели управления
    def create_ps_console_and_footer(self):
        out_frame = tk.Frame(self.root, bg=BG_MAIN, padx=15, pady=4)
        out_frame.pack(fill=tk.BOTH, expand=True)
        self.text_out = tk.Text(out_frame, bg=PS_BG, fg="white", font=("Consolas", 10), relief="flat", padx=8, pady=8)
        self.text_out.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = tk.Scrollbar(out_frame, command=self.text_out.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_out.config(yscrollcommand=scroll.set)
        bot_frame = tk.Frame(self.root, bg=BG_MAIN, pady=10, padx=15)
        bot_frame.pack(fill=tk.X)
        tk.Button(bot_frame, text="🔑 Сменить пароль", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9), relief="flat", padx=10, pady=4, command=self.change_pwd).pack(side=tk.LEFT)
        tk.Button(bot_frame, text="🧹 Очистить экран", bg=BG_PANEL, fg=ACCENT_YELLOW, font=("Segoe UI", 9), relief="flat", padx=10, pady=4, command=self.clear_screen).pack(side=tk.LEFT, padx=8)
        tk.Button(bot_frame, text="🗑️ Очистить лог", bg=BG_PANEL, fg=ACCENT_RED, font=("Segoe UI", 9), relief="flat", padx=10, pady=4, command=self.clear_log_file).pack(side=tk.LEFT)
        tk.Button(bot_frame, text="📄 Просмотр лога (.doc)", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9), relief="flat", padx=10, pady=4, command=self.open_log).pack(side=tk.RIGHT)
        tk.Button(bot_frame, text="ℹ️ Инфо", bg=BG_PANEL, fg=ACCENT_BLUE, font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4, command=self.info_dialog).pack(side=tk.RIGHT, padx=(0, 8))



# Блок 17 Динамическая подстройка высоты поля описания под количество строк
    def update_description_box(self, event=None):
        cmd = self.combo_cmd.get()
        desc = self.commands_data.get(cmd, "Описание отсутствует.")
        self.desc_box.config(state=tk.NORMAL)
        self.desc_box.delete("1.0", tk.END)
        self.desc_box.insert("1.0", desc)
        self.root.update_idletasks()
        line_count = self.desc_box.count("1.0", "end", "displaylines")
        count = line_count[0] if isinstance(line_count, tuple) else (line_count or 1)
        lines = max(1, min(int(count), 8))
        self.desc_box.config(height=lines, state=tk.DISABLED)


# Блок 18 Добавление новой команды с запросом комментария и сохранением
    def add_cmd(self):
        cmd = self.entry_cmd.get().strip()
        if not cmd:
            show_centered_info("Внимание", "Введите команду в верхнюю строку перед добавлением.")
            return
        desc = ask_centered_dialog("Описание команды", f"Введите комментарий для:\n{cmd}")
        if desc is None:
            return
        self.commands_data[cmd] = desc.strip() if desc.strip() else "Без описания."
        self.combo_cmd["values"] = list(self.commands_data.keys())
        self.combo_cmd.set(cmd)
        self.update_description_box()
        self.save_commands()
        show_centered_info("Успех", "Команда и её описание сохранены!")


# Блок 19 Удаление команды, редактирование описания и очистка полей
    def delete_cmd(self):
        cmd = self.combo_cmd.get().strip()
        if cmd in self.commands_data:
            del self.commands_data[cmd]
            keys = list(self.commands_data.keys())
            self.combo_cmd["values"] = keys
            self.combo_cmd.set(keys if keys else "")
            self.update_description_box()
            self.save_commands()
            show_centered_info("Удалено", "Команда и её описание удалены.")

    def edit_description(self):
        cmd = self.combo_cmd.get().strip()
        if not cmd:
            return
        old_desc = self.commands_data.get(cmd, "")
        new_desc = ask_centered_dialog("Редактирование", f"Измените описание для:\n{cmd}", initial_value=old_desc)
        if new_desc is not None:
            self.commands_data[cmd] = new_desc.strip() if new_desc.strip() else "Без описания."
            self.update_description_box()
            self.save_commands()
            show_centered_info("Обновлено", "Описание команды успешно изменено!")

    def clear_screen(self):
        self.text_out.delete("1.0", tk.END)

    def clear_top_entry(self):
        self.entry_cmd.delete(0, tk.END)
        self.entry_cmd.focus_set()



# Блок 20 Запуск команд и запись журнала выполнения
    def run_top_cmd(self):
        self.execute_ps(self.entry_cmd.get().strip())

    def run_bot_cmd(self):
        self.execute_ps(self.combo_cmd.get().strip())

    def execute_ps(self, command):
        if not command:
            return
        self.text_out.insert(tk.END, f"\nPS > {command}\n")
        self.root.update()
        try:
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            proc = subprocess.run(["powershell", "-Command", command], capture_output=True, text=True, encoding="cp866", startupinfo=si)
            output = proc.stdout if proc.stdout else proc.stderr
        except Exception as e:
            output = str(e)
        self.text_out.insert(tk.END, output + "\n")
        self.text_out.see(tk.END)
        self.write_log(command, output)

    def write_log(self, command, output):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{now}] КОМАНДА: {command}\nРЕЗУЛЬТАТ:\n{output}\n{'-'*45}\n")

    def open_log(self):
        if os.path.exists(LOG_FILE):
            os.startfile(LOG_FILE)


# Блок 20А Фильтрация выпадающего списка команд по поисковому запросу
    def filter_commands(self, *args):
        query = self.search_var.get().strip().lower()
        filtered = [c for c, d in self.commands_data.items() if query in c.lower() or query in d.lower()]
        self.combo_cmd["values"] = filtered
        if filtered:
            self.combo_cmd.current(0)
            self.update_description_box()
        else:
            self.combo_cmd.set("")
            self.update_description_box()


# Блок 20Б Очистка файла лога, просмотр и выгрузка руководства в Word
    def clear_log_file(self):
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.write(f"Журнал работы {APP_NAME} {APP_VERSION} (очищен {datetime.now().strftime('%Y-%m-%d %H:%M:%S')})\n{'='*55}\n\n")
        show_centered_info("Журнал очищен", "Файл history_log.doc успешно очищен!")

    def info_dialog(self):
        manual_src = resource_path(MANUAL_FILE)
        if not os.path.exists(manual_src):
            show_centered_info("Ошибка", "Встроенный файл руководства не найден.")
            return
        dlg = tk.Toplevel(self.root, bg=BG_MAIN)
        dlg.title("Справка и руководство")
        center_window(dlg, 360, 145, self.root)
        dlg.resizable(False, False)
        dlg.grab_set()
        tk.Label(dlg, text="Выберите действие с руководством пользователя:", bg=BG_MAIN, fg=FG_TEXT, font=("Segoe UI", 10), pady=15).pack()
        btn_box = tk.Frame(dlg, bg=BG_MAIN)
        btn_box.pack(pady=5)
        def do_open():
            dlg.destroy()
            os.startfile(manual_src)
        def do_export():
            dlg.destroy()
            dest = filedialog.asksaveasfilename(defaultextension=".docx", initialfile=MANUAL_FILE, filetypes=[("Документ Word", "*.docx")])
            if dest:
                shutil.copyfile(manual_src, dest)
                show_centered_info("Успех", "Руководство успешно выгружено в файл Word!")
        tk.Button(btn_box, text="📖 Открыть", bg=ACCENT_BLUE, fg="#11111B", font=("Segoe UI", 9, "bold"), relief="flat", width=13, command=do_open).pack(side=tk.LEFT, padx=6)
        tk.Button(btn_box, text="💾 Выгрузить (.docx)", bg=ACCENT_GREEN, fg="#11111B", font=("Segoe UI", 9, "bold"), relief="flat", width=16, command=do_export).pack(side=tk.LEFT, padx=6)


# Блок 21 Логика смены пароля с хешированием и точка входа в программу
    def change_pwd(self):
        old_p = ask_centered_dialog("Смена пароля", "Введите текущий пароль:", is_password=True)
        if old_p and hash_password(old_p) == get_password_hash():
            new_p = ask_centered_dialog("Смена пароля", "Введите новый пароль:", is_password=True)
            if new_p:
                set_password_hash(hash_password(new_p))
                show_centered_info("Успех", "Новый пароль успешно сохранен в реестре!")
        else:
            show_centered_info("Ошибка", "Неверный текущий пароль!")

if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = PSCommanderApp(root)
        root.mainloop()
    except Exception as e:
        show_centered_info("Критическая ошибка", str(e))


