import tkinter as tk
from tkinter import ttk
import threading
import time
import win32gui
import win32con
import win32process
import win32api
import psutil
import pyautogui
import pygame
import queue
import sys
import io
from typing import Optional, Dict, Tuple

# UI Automation для детального чтения элементов
try:
    import comtypes.client
    UIA_AVAILABLE = True
except ImportError:
    UIA_AVAILABLE = False
    print("comtypes не установлен. Установите: pip install comtypes")

# Edge TTS
try:
    import edge_tts
    import asyncio
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
    print("Edge TTS не установлен. Установите: pip install edge-tts")

# Горячие клавиши
try:
    import keyboard
    KEYBOARD_AVAILABLE = True
except ImportError:
    KEYBOARD_AVAILABLE = False

class CompleteScreenReader:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("DauysTech Simple")
        self.root.geometry("450x550")
        self.root.resizable(False, False)
        
        # Состояние
        self.is_active = False
        self.current_language = "ru"
        self.current_voice = "male"
        self.last_element_hash = None
        self.current_speech = None
        
        # Очередь TTS
        self.tts_queue = queue.Queue()
        self.tts_thread = None
        self.stop_tts_thread = False
        
        # Настройки голосов
        self.voice_settings = {
            "ru": {"male": "ru-RU-DmitryNeural", "female": "ru-RU-SvetlanaNeural"},
            "en": {"male": "en-US-GuyNeural", "female": "en-US-AriaNeural"},
            "kk": {"male": "kk-KZ-DauletNeural", "female": "kk-KZ-AigulNeural"}
        }
        
        self.voice_names = {
            "ru": {"male": "Дмитрий (мужской)", "female": "Светлана (женский)"},
            "en": {"male": "Guy (male)", "female": "Aria (female)"},
            "kk": {"male": "Дәулет (еркек)", "female": "Айгүл (әйел)"}
        }
        
        # Переводы
        self.translations = {
            "ru": {
                "button": "Кнопка", "link": "Ссылка", "text": "Текст",
                "input": "Поле ввода", "checkbox": "Флажок", "radio": "Переключатель",
                "menu": "Меню", "window": "Окно", "close": "Закрыть",
                "minimize": "Свернуть", "maximize": "Развернуть", "tab": "Вкладка",
                "list": "Список", "table": "Таблица", "image": "Изображение"
            },
            "en": {
                "button": "Button", "link": "Link", "text": "Text",
                "input": "Input field", "checkbox": "Checkbox", "radio": "Radio button",
                "menu": "Menu", "window": "Window", "close": "Close",
                "minimize": "Minimize", "maximize": "Maximize", "tab": "Tab",
                "list": "List", "table": "Table", "image": "Image"
            },
            "kk": {
                "button": "Түйме", "link": "Сілтеме", "text": "Мәтін",
                "input": "Енгізу өрісі", "checkbox": "Белгіше", "radio": "Ауыстырғыш",
                "menu": "Мәзір", "window": "Терезе", "close": "Жабу",
                "minimize": "Кішірейту", "maximize": "Үлкейту", "tab": "Қойынды",
                "list": "Тізім", "table": "Кесте", "image": "Сурет"
            }
        }
        
        pygame.mixer.init()
        self.create_interface()
        self.monitor_thread = None
        self.stop_monitoring = False
        self.setup_hotkeys()
        self.start_tts_thread()
        
        # UI Automation
        if UIA_AVAILABLE:
            try:
                self.uia = comtypes.client.CreateObject("{ff48dba4-60ef-4201-aa87-54103eef594e}", interface=comtypes.client.GetModule("UIAutomationClient.tlb").IUIAutomation)
            except:
                self.uia = None
        else:
            self.uia = None

    def create_interface(self):
        """Создание интерфейса DauysTech Simple"""
        self.root.configure(bg='#f0f0f0')
        
        # Заголовок
        header_frame = tk.Frame(self.root, bg='#f0f0f0')
        header_frame.pack(pady=20)
        
        logo_frame = tk.Frame(header_frame, bg='#f0f0f0')
        logo_frame.pack()
        
        mic_label = tk.Label(logo_frame, text="🎤", font=("Arial", 24), bg='#f0f0f0')
        mic_label.pack(side=tk.LEFT, padx=(0, 10))
        
        title_label = tk.Label(logo_frame, text="DauysTech Simple", 
                              font=("Arial", 18, "bold"), bg='#f0f0f0', fg='#333333')
        title_label.pack(side=tk.LEFT)
        
        subtitle_label = tk.Label(header_frame, text="Простая система озвучки интерфейса", 
                                 font=("Arial", 10), bg='#f0f0f0', fg='#666666')
        subtitle_label.pack(pady=(5, 0))
        
        # Статус системы
        status_frame = tk.LabelFrame(self.root, text="Статус системы", 
                                    font=("Arial", 12, "bold"), bg='#f0f0f0', fg='#333333')
        status_frame.pack(pady=10, padx=20, fill="x")
        
        tts_status_frame = tk.Frame(status_frame, bg='#f0f0f0')
        tts_status_frame.pack(pady=5, padx=10, anchor="w")
        
        tts_icon = tk.Label(tts_status_frame, text="❌", font=("Arial", 12), bg='#f0f0f0')
        tts_icon.pack(side=tk.LEFT, padx=(0, 5))
        
        self.tts_status_label = tk.Label(tts_status_frame, text="TTS движок недоступен", 
                                        font=("Arial", 10), bg='#f0f0f0', fg='red')
        self.tts_status_label.pack(side=tk.LEFT)
        
        kz_status_frame = tk.Frame(status_frame, bg='#f0f0f0')
        kz_status_frame.pack(pady=5, padx=10, anchor="w")
        
        kz_icon = tk.Label(kz_status_frame, text="🇰🇿", font=("Arial", 12), bg='#f0f0f0')
        kz_icon.pack(side=tk.LEFT, padx=(0, 5))
        
        kz_status_label = tk.Label(kz_status_frame, text="Поддержка казахского языка активна", 
                                  font=("Arial", 10), bg='#f0f0f0', fg='green')
        kz_status_label.pack(side=tk.LEFT)
        
        response_frame = tk.Frame(status_frame, bg='#f0f0f0')
        response_frame.pack(pady=5, padx=10, anchor="w")
        
        response_icon = tk.Label(response_frame, text="⚡", font=("Arial", 12), bg='#f0f0f0')
        response_icon.pack(side=tk.LEFT, padx=(0, 5))
        
        response_label = tk.Label(response_frame, text="Мгновенный отклик (<1мс)", 
                                 font=("Arial", 10), bg='#f0f0f0', fg='orange')
        response_label.pack(side=tk.LEFT)
        
        # Управление
        control_frame = tk.LabelFrame(self.root, text="Управление", 
                                     font=("Arial", 12, "bold"), bg='#f0f0f0', fg='#333333')
        control_frame.pack(pady=10, padx=20, fill="x")
        
        start_frame = tk.Frame(control_frame, bg='#f0f0f0')
        start_frame.pack(pady=10, padx=10)
        
        self.toggle_button = tk.Button(start_frame, text="▶ Запустить", 
                                      command=self.toggle_activation,
                                      font=("Arial", 12, "bold"), bg='#4CAF50', fg='white',
                                      width=15, height=2, relief='flat')
        self.toggle_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.tracking_status_frame = tk.Frame(control_frame, bg='#f0f0f0')
        self.tracking_status_frame.pack(pady=5, padx=10, anchor="w")
        
        self.tracking_icon = tk.Label(self.tracking_status_frame, text="🔴", font=("Arial", 12), bg='#f0f0f0')
        self.tracking_icon.pack(side=tk.LEFT, padx=(0, 5))
        
        self.tracking_status_label = tk.Label(self.tracking_status_frame, text="Отслеживание выключено", 
                                             font=("Arial", 10), bg='#f0f0f0', fg='red')
        self.tracking_status_label.pack(side=tk.LEFT)
        
        # Настройки
        settings_frame = tk.LabelFrame(self.root, text="Настройки", 
                                      font=("Arial", 12, "bold"), bg='#f0f0f0', fg='#333333')
        settings_frame.pack(pady=10, padx=20, fill="x")
        
        language_frame = tk.Frame(settings_frame, bg='#f0f0f0')
        language_frame.pack(pady=10, padx=10, anchor="w")
        
        lang_label = tk.Label(language_frame, text="Язык:", font=("Arial", 10, "bold"), 
                             bg='#f0f0f0', fg='#333333')
        lang_label.pack(side=tk.LEFT, padx=(0, 10))
        
        lang_combo_frame = tk.Frame(language_frame, bg='#f0f0f0')
        lang_combo_frame.pack(side=tk.LEFT)
        
        self.lang_flag_label = tk.Label(lang_combo_frame, text="🇷🇺", font=("Arial", 12), bg='#f0f0f0')
        self.lang_flag_label.pack(side=tk.LEFT, padx=(0, 5))
        
        self.language_var = tk.StringVar(value="Русский")
        language_combo = ttk.Combobox(lang_combo_frame, textvariable=self.language_var,
                                     values=["Русский", "English", "Қазақша"], state="readonly", width=12)
        language_combo.pack(side=tk.LEFT)
        language_combo.bind("<<ComboboxSelected>>", self.on_language_change)
        
        voice_frame = tk.Frame(settings_frame, bg='#f0f0f0')
        voice_frame.pack(pady=15, padx=10, anchor="w", fill="x")
        
        voice_label = tk.Label(voice_frame, text="Голос:", font=("Arial", 10, "bold"), 
                              bg='#f0f0f0', fg='#333333')
        voice_label.pack(side=tk.LEFT, padx=(0, 10))
        
        self.voice_var = tk.StringVar(value="Дмитрий (мужской)")
        self.voice_combo = ttk.Combobox(voice_frame, textvariable=self.voice_var, 
                                       state="readonly", width=25, font=("Arial", 10))
        self.voice_combo.pack(side=tk.LEFT, padx=(0, 0))
        self.voice_combo.bind("<<ComboboxSelected>>", self.on_voice_change)
        
        self.update_tts_status()
        self.update_voice_list()

    def setup_hotkeys(self):
        """Настройка горячих клавиш"""
        if KEYBOARD_AVAILABLE:
            try:
                keyboard.add_hotkey('ctrl+shift+r', self.read_selected_text)
                keyboard.add_hotkey('ctrl+shift+c', self.read_clipboard)
                keyboard.add_hotkey('ctrl+shift+t', self.read_window_title)
            except:
                pass

    def toggle_activation(self):
        """Переключение состояния"""
        self.is_active = not self.is_active
        
        if self.is_active:
            self.toggle_button.config(text="⏸ Остановить", bg="#f44336")
            self.tracking_icon.config(text="🟢")
            self.tracking_status_label.config(text="Отслеживание включено", fg='green')
            self.start_monitoring()
        else:
            self.toggle_button.config(text="▶ Запустить", bg="#4CAF50")
            self.tracking_icon.config(text="🔴")
            self.tracking_status_label.config(text="Отслеживание выключено", fg='red')
            self.stop_monitoring = True

    def on_voice_change(self, event=None):
        """Обработка изменения голоса"""
        voice_text = self.voice_var.get()
        if "мужской" in voice_text.lower() or "male" in voice_text.lower() or "еркек" in voice_text.lower():
            self.current_voice = "male"
        else:
            self.current_voice = "female"

    def on_language_change(self, event=None):
        """Обработка изменения языка"""
        lang_text = self.language_var.get()
        if lang_text == "Русский":
            self.current_language = "ru"
            self.lang_flag_label.config(text="🇷🇺")
        elif lang_text == "English":
            self.current_language = "en"
            self.lang_flag_label.config(text="🇺🇸")
        elif lang_text == "Қазақша":
            self.current_language = "kk"
            self.lang_flag_label.config(text="🇰🇿")
        self.update_voice_list()

    def update_voice_list(self):
        """Обновление списка голосов"""
        try:
            if self.current_language in self.voice_names:
                voices = list(self.voice_names[self.current_language].values())
                self.voice_combo['values'] = voices
                if voices:
                    self.voice_var.set(voices[0])
                    self.current_voice = "male"
        except:
            pass

    def update_tts_status(self):
        """Обновление статуса TTS"""
        if EDGE_TTS_AVAILABLE:
            self.tts_status_label.config(text="TTS движок доступен (Edge TTS)", fg='green')
        else:
            self.tts_status_label.config(text="TTS движок недоступен", fg='red')

    def read_clipboard(self):
        """Чтение буфера обмена"""
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_TEXT):
                data = win32clipboard.GetClipboardData()
                win32clipboard.CloseClipboard()
                if data and len(data.strip()) > 0:
                    self.text_to_speech(f"Текст из буфера обмена: {data.strip()[:500]}")
                    return True
        except:
            pass
        finally:
            try:
                import win32clipboard
                win32clipboard.CloseClipboard()
            except:
                pass
        return False

    def read_selected_text(self):
        """Чтение выделенного текста"""
        try:
            pyautogui.hotkey('ctrl', 'c')
            time.sleep(0.1)
            return self.read_clipboard()
        except:
            return False

    def read_window_title(self):
        """Чтение заголовка окна"""
        try:
            hwnd = win32gui.GetForegroundWindow()
            if hwnd:
                title = win32gui.GetWindowText(hwnd)
                if title:
                    self.text_to_speech(f"Окно: {title}")
                    return True
        except:
            pass
        return False

    def start_monitoring(self):
        """Запуск мониторинга курсора"""
        if self.monitor_thread and self.monitor_thread.is_alive():
            return
        self.stop_monitoring = False
        self.monitor_thread = threading.Thread(target=self.monitor_cursor, daemon=True)
        self.monitor_thread.start()

    def monitor_cursor(self):
        """Мониторинг курсора с моментальным откликом"""
        while not self.stop_monitoring:
            try:
                x, y = pyautogui.position()
                element_info = self.get_detailed_element_info(x, y)
                
                if element_info:
                    element_hash = self.create_element_hash(element_info)
                    
                    if element_hash != self.last_element_hash:
                        self.last_element_hash = element_hash
                        self.stop_current_speech()
                        self.speak_element(element_info)
                
                time.sleep(0.001)  # 1мс задержка для моментального отклика
            except:
                time.sleep(0.01)

    def get_detailed_element_info(self, x: int, y: int) -> Optional[Dict]:
        """Детальное получение информации об элементе под курсором"""
        try:
            hwnd = win32gui.WindowFromPoint((x, y))
            if not hwnd:
                return None
            
            # Получаем окно верхнего уровня
            top_window = self.get_top_level_window(hwnd)
            if not top_window:
                return None
            
            # Проверяем, не панель задач
            class_name = win32gui.GetClassName(top_window)
            if any(skip in class_name.lower() for skip in ["shell_traywnd", "mstasklistwndclass", "tasklistwnd"]):
                return None
            
            # Пробуем UI Automation для детального чтения
            element_info = self.get_element_via_uia(hwnd, x, y)
            if element_info:
                return element_info
            
            # Fallback на Win32 API
            return self.get_element_via_win32(hwnd, top_window, x, y)
        except:
            return None

    def get_element_via_uia(self, hwnd: int, x: int, y: int) -> Optional[Dict]:
        """Получение элемента через UI Automation"""
        if not self.uia:
            return None
        
        try:
            element = self.uia.ElementFromHandle(hwnd)
            if not element:
                return None
            
            # Получаем тип элемента
            control_type = element.CurrentControlType
            name = element.CurrentName or ""
            automation_id = element.CurrentAutomationId or ""
            class_name = element.CurrentClassName or ""
            
            # Определяем тип элемента
            element_type = self.determine_uia_element_type(control_type, class_name, name)
            
            # Получаем текст элемента
            text = name
            if not text:
                try:
                    text = element.CurrentValue or ""
                except:
                    pass
            
            # Если это окно верхнего уровня
            if control_type == 50032:  # WindowControlType
                window_title = win32gui.GetWindowText(hwnd)
                if window_title:
                    return {
                        "type": "window",
                        "text": window_title,
                        "hwnd": hwnd
                    }
            
            # Для других элементов
            if text or element_type != "element":
                return {
                    "type": element_type,
                    "text": text,
                    "hwnd": hwnd,
                    "class": class_name
                }
        except:
            pass
        
        return None

    def determine_uia_element_type(self, control_type: int, class_name: str, name: str) -> str:
        """Определение типа элемента по UI Automation"""
        # Button
        if control_type == 50000 or "button" in class_name.lower():
            name_lower = name.lower()
            if "close" in name_lower or "закрыть" in name_lower:
                return "close"
            elif "minimize" in name_lower or "свернуть" in name_lower:
                return "minimize"
            elif "maximize" in name_lower or "развернуть" in name_lower:
                return "maximize"
            return "button"
        
        # Link
        if control_type == 50017:
            return "link"
        
        # Edit/Input
        if control_type == 50004:
            return "input"
        
        # CheckBox
        if control_type == 50002:
            return "checkbox"
        
        # RadioButton
        if control_type == 50025:
            return "radio"
        
        # Text
        if control_type == 50020:
            return "text"
        
        # Menu
        if control_type == 50018:
            return "menu"
        
        # Tab
        if control_type == 50028:
            return "tab"
        
        return "element"

    def get_element_via_win32(self, hwnd: int, top_window: int, x: int, y: int) -> Optional[Dict]:
        """Получение элемента через Win32 API"""
        try:
            # Получаем текст элемента
            text = self.get_element_text_deep(hwnd)
            
            # Определяем тип элемента
            class_name = win32gui.GetClassName(hwnd)
            element_type = self.determine_element_type(class_name, text)
            
            # Если это окно верхнего уровня
            if hwnd == top_window:
                window_title = win32gui.GetWindowText(hwnd)
                if window_title:
                    return {
                        "type": "window",
                        "text": window_title,
                        "hwnd": hwnd
                    }
            
            # Для других элементов
            if text or element_type != "element":
                return {
                    "type": element_type,
                    "text": text,
                    "hwnd": hwnd,
                    "class": class_name
                }
        except:
            pass
        
        return None

    def get_element_text_deep(self, hwnd: int) -> str:
        """Глубокое получение текста элемента"""
        try:
            # Пробуем GetWindowText
            text = win32gui.GetWindowText(hwnd)
            if text and text.strip():
                return text.strip()
            
            # Пробуем WM_GETTEXT
            length = win32gui.SendMessage(hwnd, win32con.WM_GETTEXTLENGTH, 0, 0)
            if length > 0 and length < 1000:
                buffer = win32gui.PyMakeBuffer(length + 1)
                win32gui.SendMessage(hwnd, win32con.WM_GETTEXT, length + 1, buffer)
                text = buffer[:length].decode('utf-16le', errors='ignore')
                if text and text.strip():
                    return text.strip()
            
            # Рекурсивно ищем текст в дочерних элементах
            texts = []
            def enum_child(hwnd_child, lparam):
                try:
                    child_text = win32gui.GetWindowText(hwnd_child)
                    if child_text and child_text.strip() and len(child_text) < 200:
                        texts.append(child_text.strip())
                except:
                    pass
                return True
            
            win32gui.EnumChildWindows(hwnd, enum_child, None)
            
            if texts:
                return " ".join(texts[:3])  # Максимум 3 текста
        except:
            pass
        
        return ""

    def determine_element_type(self, class_name: str, text: str) -> str:
        """Определение типа элемента"""
        class_lower = class_name.lower()
        text_lower = text.lower()
        
        if "button" in class_lower:
            if "close" in text_lower or "закрыть" in text_lower:
                return "close"
            elif "minimize" in text_lower or "свернуть" in text_lower:
                return "minimize"
            elif "maximize" in text_lower or "развернуть" in text_lower:
                return "maximize"
            return "button"
        
        if "edit" in class_lower or "textbox" in class_lower:
            return "input"
        
        if "static" in class_lower:
            return "text"
        
        if "link" in class_lower:
            return "link"
        
        if "checkbox" in class_lower:
            return "checkbox"
        
        if "radio" in class_lower:
            return "radio"
        
        if "menu" in class_lower:
            return "menu"
        
        return "element"

    def get_top_level_window(self, hwnd: int) -> Optional[int]:
        """Получение окна верхнего уровня"""
        try:
            GA_ROOT = 2
            root = win32gui.GetAncestor(hwnd, GA_ROOT)
            if not root:
                return hwnd
            
            # Пропускаем панель задач
            class_name = win32gui.GetClassName(root)
            if any(skip in class_name.lower() for skip in ["shell_traywnd", "mstasklistwndclass", "tasklistwnd"]):
                return None
            
            return root
        except:
            return hwnd

    def create_element_hash(self, element_info: Dict) -> str:
        """Создание хеша элемента"""
        return f"{element_info.get('hwnd', 0)}_{element_info.get('type', '')}_{element_info.get('text', '')[:50]}"

    def speak_element(self, element_info: Dict):
        """Озвучивание элемента"""
        element_type = element_info.get("type", "element")
        element_text = element_info.get("text", "")
        
        # Получаем переводы
        trans = self.translations.get(self.current_language, self.translations["ru"])
        type_translation = trans.get(element_type, element_type)
        
        # Формируем текст для озвучивания
        if element_type == "window":
            speech_text = f"{trans['window']} '{element_text}'"
        elif element_type == "text" and element_text:
            speech_text = element_text[:200]
        elif element_text:
            speech_text = f"{type_translation} '{element_text}'"
        else:
            speech_text = type_translation
        
        if speech_text:
            self.text_to_speech(speech_text[:200])

    def text_to_speech(self, text: str):
        """Добавление текста в очередь TTS"""
        # Очищаем очередь для моментального прерывания
        while not self.tts_queue.empty():
            try:
                self.tts_queue.get_nowait()
            except:
                break
        self.tts_queue.put(text)

    def start_tts_thread(self):
        """Запуск потока TTS"""
        if self.tts_thread and self.tts_thread.is_alive():
            return
        self.stop_tts_thread = False
        self.tts_thread = threading.Thread(target=self._tts_worker, daemon=True)
        self.tts_thread.start()

    def _tts_worker(self):
        """Рабочий поток TTS"""
        while not self.stop_tts_thread:
            try:
                text = self.tts_queue.get(timeout=0.1)
                if text:
                    self._speak_sync(text)
            except:
                continue

    def _speak_sync(self, text: str):
        """Синхронное озвучивание"""
        try:
            if EDGE_TTS_AVAILABLE:
                self.edge_tts_speak(text)
            else:
                print(f"TTS недоступен: {text}")
        except Exception as e:
            print(f"Ошибка TTS: {e}")

    def edge_tts_speak(self, text: str):
        """Озвучивание через Edge TTS"""
        try:
            voice = self.voice_settings.get(self.current_language, {}).get(self.current_voice, "ru-RU-DmitryNeural")
            
            async def get_audio():
                communicate = edge_tts.Communicate(text, voice)
                audio_data = b""
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio_data += chunk["data"]
                return audio_data
            
            audio_data = asyncio.run(get_audio())
            
            if audio_data:
                pygame.mixer.music.stop()
                pygame.mixer.music.load(io.BytesIO(audio_data))
                pygame.mixer.music.play()
        except Exception as e:
            print(f"Ошибка Edge TTS: {e}")

    def stop_current_speech(self):
        """Остановка текущей озвучки"""
        try:
            pygame.mixer.music.stop()
        except:
            pass

    def run(self):
        """Запуск приложения"""
        self.root.mainloop()

if __name__ == "__main__":
    app = CompleteScreenReader()
    app.run()
