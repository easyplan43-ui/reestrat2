from PyQt6.QtWidgets import QTableWidgetItem, QHeaderView, QMessageBox, QWidget, QHBoxLayout, QComboBox, QTableWidget, QFormLayout, QLineEdit, QPushButton, QScrollArea
from PyQt6.QtWidgets import QVBoxLayout, QCheckBox, QDateEdit, QCompleter, QSizePolicy
from PyQt6.QtCore import Qt, QDate, QRegularExpression, pyqtSignal, QObject, QEvent, QTimer # для спілкування обєктів між собою для сигналів і випад списків
from PyQt6.QtGui import QRegularExpressionValidator
from decimal import Decimal
import datetime
import sys
import os
from constants import SUBMENU_FILE

class FormaVvody(QWidget):  # клас по роботі з полем вводу і кнопкою "Внести" що залеж від нього
    signal_dict = pyqtSignal(dict)  #  Створюємо сигнал для надсилання словника від корист на ззовні, бо цей сигн працює тільки з даними типу dict
    def __init__(self): 
        super().__init__()
        self.layout = QVBoxLayout(self)           # головн layout для самого класу
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.prokrytka = QScrollArea()            # Створюємо область прокрутки
        self.prokrytka.setWidgetResizable(True)   # Щоб форма розтягувалася по ширині
        #  Дозволяємо області прокрутки розтягуватися максимально по ширині та висоті:
        self.prokrytka.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.forma_vvody = QWidget()
        self.text_forma_vvody = QFormLayout(self.forma_vvody)  #  створюємо сітку для зручного розміщення елементів у форматі «label — input_field
        self.prokrytka.setWidget(self.forma_vvody)
        self.layout.addWidget(self.prokrytka, 1) # щоб зайняти весь доступний простір із коефіц розтягування 1
        self.dict_input = {}  # Словник для доступу до полів вводу за назвою
         
    def setup_form(self, diction, ext_widgets = None):  # очищаємо старі назви полів вводу і динамічно будуємо нові назви полів вводу 
        # але якщо заданий в ext_widgets якийсь зовніш віджет, наприк випад список то виводимо його
        if ext_widgets is None:  # ext_widgets: словник виду {"Назва поля": об'єкт_віджета}
            ext_widgets = {}
       
        while self.text_forma_vvody.count():  # Очищаємо форму поки є елементи, якщо там вже щось було (про всяк випадок)
            item = self.text_forma_vvody.takeAt(0)      # Видаляє посилання на перший елемент (з індексом 0) з нашого органайзера text_forma_vvody
            widget = item.widget()  # дивимось в середину шуфляди, і дістаємо віджет(кнопка, вип список) який леж в серед цієї  шуфляди 
            if widget:           # якщо в серед  шуфляди лежить якийсь віджет 
                if widget in ext_widgets.values():   # Якщо цей віджет є серед зовнішніх
                    widget.setParent(None)   # ми його просто відключаємо від форми, але НЕ видаляємо з пам'яті , бо він нам ще знадобиться!
                else:   # Якщо цей віджет не є серед зовнішніх то: 
                    widget.deleteLater()   #   безпечно видаляє віджет із пам'яті, щоб він не залиш при переключені між
        
        self.dict_input = {}
        for key, inner_dict in diction.items():    # key = Артикул, inner_dict — це внутр слов {'name': 'Artukyl', 'type': 'varchar', 'size': 25}
            if key in ext_widgets:   # логіка для наприклад випад списку чи прапорця
                pole_vvody = ext_widgets[key]  # де pole_vvody це посилання на обєкт віджета із ext_widgets 
            else:    # Стандартна логіка для QLineEdit    
                datatype = inner_dict.get('type')      # Безпечно дістаємо тип та розмір (якщо size немає, поверне None)
                size = inner_dict.get('size')
                pidkazka = self.create_pidkazku_placehold(datatype, size)
                pole_vvody = QLineEdit()                     # Створюємо поле вводу
                pole_vvody.setPlaceholderText(pidkazka)      # Встановлюємо створену підказку всередину поля!
                InputValidator.check_entered_data(pole_vvody, datatype, size)   # Виклик клас (декоратор методу) для накладання обмежень при вводі даних користув в форму вводу
            
            if isinstance(pole_vvody, CheckBoxManager):  # Якщо це прапорець
                self.text_forma_vvody.addRow("", pole_vvody)    # додаємо його в макет БЕЗ лівого підпису (передаємо порожній рядок "")
            else:      # Для всіх інших віджетів (наприклад, QLineEdit) залишаємо стандартний підпис із двокрапкою                 
                self.text_forma_vvody.addRow(f"{key}:", pole_vvody)
            self.dict_input[key] = pole_vvody  # зберіг кожне поле у словнику за ключем щоб не втратити доступ до поля
                          
        self.btn = QPushButton("Внести")
        self.btn.setFixedWidth(120)
        self.btn.clicked.connect(self.obrobka_press_btn) # ------------------------------ СИГНАЛ --------------------------------------------
        self.text_forma_vvody.addRow("", self.btn)  # добавляємо невелику кнопку  у сітку форми QFormLayout, де "" - робить кнопку невеликою
       
    def obrobka_press_btn(self):    #  Цей метод викликається кнопкою автоматично, отримує дані від юзера та пускає їх далі
        users_data = self.receive_users_data_check_empty() # отримує дані які ввів користув після перевірки
        if users_data is None:   # корист не ввів всі поля
            return    # зупиняємо роботу
        self.signal_dict.emit(users_data)   # активуємо наш сигнал і передаємо словник users_data усім хто на нього підписався
        # Очищаємо поля вводу 
    
    def clear_fields(self): # Очищає поля вводу 
        for name, field in self.dict_input.items(): # items перетвор словник на (ключ, значення)
           if isinstance(field, VupadSpusokManager):
               field.vupad_spusok.setCurrentIndex(0) # Скидаємо випадаючий список на найперший елемент (зазвичай це індекс 0)
           elif isinstance(field, CheckBoxManager): 
               field.setChecked(True)                 #  Скидаємо прапорець в True 
           elif isinstance(field, QLineEdit) and field.isReadOnly(): # Не очищаємо поле із властив ReadOnly
               continue    
           else:
              field.clear()     # Для звичайних полів QLineEdit просто очищаємо текст
               
    def receive_users_data_check_empty(self):   # Отримує користувацькі дані з форми вводу, перевіряє на пусті поля,
        list_empty_fields = [] # список пустих полів
        valid_dict = {} 
        for name, field in self.dict_input.items(): # отрим дані від корист та фіксуємо пусті поля: де name = Назва товару, field = <PyQt6.QtWidgets.QLineEdit object at 0x0000010>  
            if isinstance(field, VupadSpusokManager): # якщо field належить до класу VupadSpusokManager
                val = field.get_curr_data()  # виклик метод класу VupadSpusokManager який повертає вибране корист значення в випад списку 
                if val: # Якщо корист вибрав щось у вип списку
                    raw_data = val[0] # беремо індекс із -  [інд_з_бд, 'текст']
                else: raw_data = None
            elif isinstance(field, CheckBoxManager): # якщо field належить до класу CheckBoxManager, це клас по роботі із прапорцями
                # Для чекбокса пустих значень не буває (він або True, або False)
                valid_dict[name] = field.get_value()  # зверт до методу класу CheckBoxManager щоб дізнатися стан прапорця True/False
                continue      # Одразу переходимо до наступного віджета, пропускаючи перевірку на порожнечу
            else:  # Звичайне поле QLineEdit    
                raw_data = field.text().strip()
                       
            if not raw_data:   # Якшо юзер не вибрав щось у випад списку або не ввів даних у поле вводу
                list_empty_fields.append(name)  # до списку пустих полів додаємо назви тих полів які корист не заповнив
            else:  # Якшо юзер вибрав щось із випад списку або ввів  щось у поле вводу  
                valid_dict[name] = raw_data   # в словник по ключу вказує на дані які юзер або вибрав у вип списку або ввів у полі вводу   
        
        if list_empty_fields:   # якщо є пості поля що незаповнив користувач
            QMessageBox.warning(self, "Попередження", "Всі поля мають бути заповнені!") 
            return None
        else:  # якщо немає пустих полів
            return valid_dict  #  повертає словн типу  {'Назва точки': 'tocka4', 'Тип точки': ['Роздрібний магазин'], 'Місто': 'Kahar', 'Адреса': 'shemelovska 4', 'Активний?': True}
            
    def create_pidkazku_placehold(self, datatype, size):  # Створює підказки для Placeholderiv, тобто в середині поля вводу
        if datatype == 'decimal':   # Це блок підказок в полі вводу 
            max_digits = size - 2
            pidkazka = f"Напр.: {'9' * max_digits}.99"
        elif datatype in ('varchar', 'nvarchar'): 
            pidkazka = f"Макс к-ть симв.: {size}"  
        elif datatype == "int":
            pidkazka = f"Тільки цілі числа, напр. 1234"    
        else: 
            return ""    
        return pidkazka          

class DialogWindow:   #  Клас-помічник формує діалогове вікно про помилку, увагу, повідомлення
    # щоб скористатися пиши в коді: DialogWindow.form_dialog_wind("Помилка", f"Файл формування підменю: {SUBMENU_FILE} не знайдено за шляхом:\n{conf_path}", QMessageBox.Icon.Critical)
    @staticmethod   # декоратор, що перетв метод в звичайну функцію
    def form_dialog_wind(title_text, tilo_text, icon_type): # Формує діалогове вікно виводу помилок, повідомлень
        msg = QMessageBox()   #  Створ обєкт спец класу для виводу діалог вікна
        msg.setWindowTitle(title_text)
        msg.setText(tilo_text)
        msg.setIcon(icon_type)   # Тип іконки: чи помилка чи Увага
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()   # Показуємо вікно

    @staticmethod
    def show_db_error(code_pomulk, povid = "Запис із таким унікальним значенням вже існує!"):  # виводить помилку    
        str_code_pom = str(code_pomulk) # перетвор на текст рядок
        if "2627" in str_code_pom or "2601" in str_code_pom or "UNIQUE KEY" in str_code_pom:  # коли вставляється той самий UNIQUE
            DialogWindow.form_dialog_wind("Увага (Дублікат)", povid, QMessageBox.Icon.Warning)
        else:   # для всіх інших випадків
            DialogWindow.form_dialog_wind("Помилка", f"Помилка бд при виконанні запиту: {str_code_pom}", QMessageBox.Icon.Critical)     

class WorkwithWidgets: # Клас помічник по роботі з кнопками, випадаючими списками, полями пошуку
    @staticmethod  # декоратор, що перетв метод в звичайну функцію
    def hide_widgets(list_widgets):  #  Ховає всі віджети, передані у списку list_widgets
        for widget in list_widgets:
            if widget is not None:  # щоб програма не "впала", якщо якийсь віджет ще не встиг ініціалізуватися
               widget.hide()

    @staticmethod  # декоратор, що перетв метод в звичайну функцію    
    def show_widgets(list_widgets):  #  Показує всі віджети, передані у списку list_widgets   
        for widget in list_widgets:
            if widget is not None:  # щоб програма не "впала", якщо якийсь віджет ще не встиг ініціалізуватися
               widget.show()   
   
class FileManager:
    @staticmethod  # декоратор, що перетв метод в звичайну функцію, яка просто бере вхідні дані та видає результат
    def return_path(): # Метод - вірт зміна вертає шлях в залеж від запуску проги, використовую суто для auto-py-to-exe при складані проекту
        if getattr(sys, 'frozen', False):   # запущена программа как обычный скрипт или как замороженный исполняемый файл (собранный через PyInstaller,
            return os.path.dirname(sys.executable)     # Це коли використано - auto-py-to-exe, бо він додає прапорець 'frozen' 
        else:
            return os.path.dirname(os.path.abspath(__file__))   # Це коли простий запуск Run або python main.py
   
class InputValidator:  # Клас-помічник, використ його у момент динамічного створення віджету,  QLineEdit() - поля вводу
    @staticmethod   #  Декоратор, дозволяє викликати метод без створення екземпляра класу (просто InputValidator.check_entered_data(...))
    def check_entered_data(widget, datatype, size):   # це звичайна функція, яку просто «сховали» всередину класу для кращої організації коду.
        pattern = ""  
        
        if datatype.upper() in ["INT", "INTEGER"]:   #  Переход в верхній регістр 
            pattern = rf"^\d{{0,{size}}}$"    # Тільки цифри, довжина від 0 до size
            
        elif datatype.upper() in ["DECIMAL", "NUMERIC"]:    # Цифри з однією крапкою, довжина до size
            # Примітка: спрощений паттерн, можна уточнити під (10,2)
            pattern = rf"^\d{{0,{size}}}(\.\d{{0,2}})?$"
            
        elif "NVARCHAR" in datatype.upper():
            # \w — букви та цифри, \s — пробіли. Спецсимволи (напр. @, #, $) заборонені.
            pattern = rf"^[a-zA-Zа-яА-ЯіІїЇєЄґҐ0-9\s.,\-]{{0,{size}}}$"

        elif "VARCHAR" in datatype.upper():
            # \w — букви та цифри, \s — пробіли. Спецсимволи (напр. @, #, $) заборонені.
            pattern = rf"^[a-zA-Z0-9\s\-]{{0,{size}}}$"    

        if pattern:   #   Якщо тип даних розпізнано і патерн сформовано:
            regex = QRegularExpression(pattern)   #   Створює об'єкт регулярного виразу Qt на основі обраного рядка.
            validator = QRegularExpressionValidator(regex, widget)   #  Створює сам об'єкт-валідатор, який буде фільтрувати введення «на льоту»
            widget.setValidator(validator)   #  Прив’язує валідатор до віджета, після чого користувач просто не зможе натиснути клавішу, яка порушує правило. 

class VupadSpusokManager(QWidget): # Створює наповнює випад список із пошуком і вводом, а наслідує пусту панель QWidget, бо це складний міні-інтерфейс
    signal_select_val = pyqtSignal(object)  # Створюємо зміну-сигнал, до якого ззовні підключемо інші функції, і потім цей сигнал передає це значення 
    def __init__(self, peredana_func, default_item, parent=None):
        super().__init__(parent)     # Ініціалізує базовий клас QWidget
        self.peredana_func = peredana_func      # Зберігаємо посилання на функцію як зміну
        self.default_item = default_item        # для тексту підказки
        self.layout = QHBoxLayout(self)         # створ горизон макет
        self.vupad_spusok = QComboBox()         # створ реальний випад список
        self.vupad_spusok.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon) # не розтяг спивок під найдовш текст
        self.vupad_spusok.setMinimumContentsLength(16)  # мінімум 16 символів видно завжди
        self.vupad_spusok.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed) # розтягуватися на всю доступну ширину екрана, але не вилазити за нього
        self.vupad_spusok.setEditable(True)     # Дозволяє вводити текст користувачу, вмонтовуємо тескт поле QLineEdit в середину вип. списку
        self.vupad_spusok.setInsertPolicy(QComboBox.InsertPolicy.NoInsert) # щоб в кінець списка не додалося той текст із помилкою який ввів корист
        self.layout.addWidget(self.vupad_spusok)  # запих випад список в середину макета layout
        self._on_click_defaulttext()  # метод спрацьовує при клікані курсором на дефолтне значення в випад списку
        self.add_items()      # виклик методу який заповнює/загружає список даними
        # Як тільки юзер клацне на інший рядок в вип_списку, негайно виконуй код у _handle_change
        self.vupad_spusok.currentIndexChanged.connect(self._handle_change)   # коли корист вибирає інший елемент у вип списку то викон функцію

    def _handle_change(self):  # внутрішній «обробник», який спрацьовує, коли ти вибираєш новий пункт у випадаючому списку
        data = self.vupad_spusok.currentData()  # data типу: [3, 'Процесори', 'cpu'] або [5, 'AMD Ryzen']
        self.signal_select_val.emit(data) # Сигнал signal_select_val передає дані в той  метод який підключ до сигналу  десь в зовн коді

    def _on_click_defaulttext(self):  #  Перехоплює клік мишкою по дефолтному тексту у випад списку та очищає текст для вводу
        line_edit = self.vupad_spusok.lineEdit() # дістаєм прихов текстове поле всередині випад списку
        if line_edit:
            class DetectClicking(QObject):  # створ новий ВКЛАДЕНИЙ клас - детектор, який регує на клік всеред комірки і на реакція на отримання фокусу
                def __init__(self, manager, le): # manager - посиланя на головн клас VupadSpusokManager, щоб викон manager.vupad_spusok.showPopup()
                    super().__init__(manager) # виклик конструктор класу QObject і передаєм туди manager 
                    self.manager = manager
                    self.le = le   # le -  посилання на те саме текстове поле line_edit
                # Цей метод не виклик явно, його запускає Qt коли корист зробив якусь дію над випад. списком.  
                def eventFilter(self, obj, event):    # Відловлюємо саме клік мишкою (MouseButtonPress) або фокус
                    if event.type() == QEvent.Type.MouseButtonPress or event.type() == QEvent.Type.FocusIn:  # поле отримало фокус 
                       if self.manager.vupad_spusok.currentIndex() != -1:  # якщо корист у випад списку вибрав щось і воно не пусте
                          QTimer.singleShot(30, self.delayed_clear) # після 30 мс виклик метод delayed_clear
                    return super().eventFilter(obj, event) # передаємо подію далі батькові QObject у його внутр метод внутрішній метод eventFilter

                def delayed_clear(self):   # очищає старий текст із комірки і відкрив порожній список для пошуку
                    if not self.le.hasFocus():   # Перевірка: чи користувач досі тримає фокус на цьому полі
                        return
                    self.manager.vupad_spusok.blockSignals(True) # Блокуємо сигнали, щоб зміна індексу на -1 не викликала передчасно каскад методів
                    try:
                       self.manager.vupad_spusok.setCurrentIndex(-1)  # скидаємо індекс в -1 (нічого не обрано, пустий рядок)
                       self.le.clear()   # Очищаємо текст повністю
                       self.manager.vupad_spusok.showPopup()  #  Відкриваємо випадаючий список — тепер він відкриється ПУСТИМ
                    finally:
                       self.manager.vupad_spusok.blockSignals(False)

            self._focus_filter = DetectClicking(self, line_edit) # створ екземп класу і перед йому посил на line_edit
            line_edit.installEventFilter(self._focus_filter) # коли відбув подія із line_edit, то відсил цю подію до _focus_filter на перевірку

    def add_items(self, *args):   # ПОЛІМОРФІЗМ працює як із статичними даними в памяті так і з SQL, добавл до випад списку дефолтний і нові значення
        self.vupad_spusok.blockSignals(True)  # виключ сигнал currentIndexChanged, щоб при clear або заповн не запускати інші функц які реагують
        self.vupad_spusok.clear()   # очистка перед завантаженням нових значень
        self.vupad_spusok.addItem(self.default_item, None)  # додаємо дефолт текст до початку із прихов даними - None
        if self.peredana_func is None:  # Якщо функція не передана то -
            self.vupad_spusok.blockSignals(False)  # роєзблуковуємо віджет
            return    #  виходимо із методу
        try:
           data_list = self.peredana_func(*args)  # динам виклик функц посилання на яку збереж у peredana_func
           if data_list: # список кортежів [(7, 'Брокер'), (1, 'Клієнт'), (5, 'Комітент'), (4, 'Перевізник'),...
             name_for_search = []  # цей список створ для completer бо він вміє працюв лише із текстов рядком str
             for item in data_list: # в списку кортежів, item - це кортеж
                try:
                    if len(item) > 1:         # Оскільки pyodbc.Row веде себе як список, просто перевіряємо довжину кортежу
                        name = str(item[1])   # Якщо елементів більше 1, беремо саме другий (індекс 1):  'Брокер', 'Клієнт'
                    else:
                        name = str(item[0])   # беремо перший елемент - це id із бд
                except:
                    name = str(item)   # Якщо item не є списком або сталася інша помилка, просто перетворюємо весь об'єкт на рядок.
                self.vupad_spusok.addItem(name, list(item)) # name — те, що бачить користувач, list(item) — приховані дані (весь рядок БД),
                name_for_search.append(name) # зберігаємо чистий текст для completer
             completer = QCompleter(name_for_search, self)  # Налаштовуємо автодоповнення та розумний пошук (Completer)
             completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)  # Пошук буде працювати незалежно від великої/малої літери  
             completer.setFilterMode(Qt.MatchFlag.MatchContains)   # Шукає збіг у будь-якій частині назви (наприклад, ввели "Трейд" -> знайшло "ТОВ 'Агро-Трейд'")
             self.vupad_spusok.setCompleter(completer)   # зєднуємо пошуковий рушій completer до нашого випад. списку
        finally:
            self.vupad_spusok.blockSignals(False)  # знову вмикаємо сигнали віджета, щоб він знову став "живим" для користувача

    def get_curr_data(self): # вертає список типу: [11, 'HDD'], те шо користув сам обрав в вип_списку і прихований id саме із бази
        result = self.vupad_spusok.currentData()
        return result  

    def get_curr_string(self): # Метод повертає що вибрав або ввів користувач - звичайний рядок
        return self.vupad_spusok.currentText()

    def get_curr_index(self): # вертає індекс/пор номер вибраного елемента в випад списку: 0,1,2,3,...
        return self.vupad_spusok.currentIndex()
        
class TablManager(QTableWidget):  # Клас по роботі із таблицями, її шабками, заповнення даними із бд, вкл/викл сортуванння по стовпцях     
    def __init__(self, sortyvatu = False):   
        super().__init__() # виклик конструкт батьківського класу із методу __init__ дочір класу, бо хочу доповнити функціонал батька тут у нащад
        self.sortyvatu = sortyvatu    # де sortyvatu - це флажок який каже чи таблицю можна сортувати чи ні 
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.setSortingEnabled(self.sortyvatu)
            
             # Цей метод викликається з методу fill_table, а не ззовні
    def create_komirka(self, value):  # метод по створені та форматуванні комірки для таблиці відображення даних на екрані
       komirka = QTableWidgetItem()  #  Створ порожню (елемент) комірку для таблиці
       komirka.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)  # заборон редагування, дозволяємо лише: активність (Enabled) та виділення (Selectable) 
       if isinstance(value, (list, tuple)) and len(value) == 2:
           hidden_id, disp_text = value  # Розпаковуємо ID та текст для екрана
           komirka.setData(Qt.ItemDataRole.UserRole, hidden_id) # ховаємо ID в невидиме місце клітинки де і текст запихаємо
           value = disp_text 
       if isinstance(value, (int, float, Decimal)):        # чи є значення числом 
           dec_val = float(value) if isinstance(value, Decimal) else value  # Перетвор Decimal в Float
           komirka.setData(Qt.ItemDataRole.EditRole, dec_val)  #  записуємо дані "всередину" комірки так, щоб таблиця розуміла їхній справжній тип (число, дата тощо), а не просто бачила в них набір символів
       elif isinstance(value, (datetime.date, datetime.datetime)):       # чи є значення датою 
           date = QDate(value.year, value.month, value.day)   # створюємо об'єкт дати у форматі, який «розуміє» бібліотека
           komirka.setData(Qt.ItemDataRole.EditRole, date)  
       else:    # Якщо в базі щось є (is not None) — перетвори це на текст. А якщо там порожньо — покажи просто порожній рядок
           komirka.setData(Qt.ItemDataRole.EditRole, str(value) if value is not None else "") 
       return komirka 
    
    def fill_table(self, rows, bagatovum =  True):   # Заповнює таблицю відобр даних, rows може бути як простим списком так і списком кортежів/списків
        self.setSortingEnabled(False)   # Вимикаємо сортування на час заповнення, щоб програма не "гальмувала"
        if bagatovum: # Коли на вх поступ список кортежів/списків, тобто [(),(),()] або [[],[],[]]
           self.setRowCount(len(rows))     # Твердо встановлюємо количество строк
           for row_index, row_data in enumerate(rows): #   0 ('SAS-SG-360', 'Диск SAS Seagate 360 ', '2 SFF', 5, Decimal('87.00'), datetime.datetime(2026, 3, 31, 17, 16, 17, 570000), 'SAS-2', 360, 6000) 1 () 2 (),....
              for col_index, value in enumerate(row_data): #  0 NVME-WD-720  1 Диск NVME Western Digital 720  2 PCIe 40  3 11  4 231.00 5 2026-03-31 04:43:06.980000
                 komirka = self.create_komirka(value)   #  Використовуємо метод для створення об'єкта комірки для таблиці
                 self.setItem(row_index, col_index, komirka) # Розміщуємо створений об'єкт комірки у конкретну клітинку таблиці
        else:         # Коли на вх поступає одновимір список, тобто [, , , , ] 
           start_row = self.rowCount()         # Дізнаємося поточну кількість рядків яка вже є в таблиці бд, а під час першого виклику буде = 0
           self.setRowCount(start_row + 1)     # Додаємо рівно одне порожнє місце внизу
           for col_index, value in enumerate(rows): # де col_index = 0,1,2,3,.. value - значення яке ввів корист
               komirka = self.create_komirka(value)
               self.setItem(start_row, col_index, komirka)
        if self.sortyvatu:
           self.setSortingEnabled(True) 
        
    def set_headers(self, stovpci):    # Налаштовує колонки та їх назви - шабка таблиці 
        self.setColumnCount(len(stovpci))   # Встановлюємо кількість колонок
        self.setHorizontalHeaderLabels(stovpci) # зверт до обєкту таблиці і встановл назви стовпців
        stovpci = self.horizontalHeader() # звертаємось до верхнього рядка (заголовка) в таблиці з назвами стовпців
        stovpci.setMinimumSectionSize(100) # наприклад, 100 пікселів      

    def clear_table(self):     # Робить повне очищення таблиці 
        self.setRowCount(0)

class NakladTablManager(TablManager):   # Дочірн клас УСПАДКОВУЄ від TablManager все , і додатково вміє рахувати суму стовпців
    signal_tot_sum = pyqtSignal(float) # сигнал передає нову суму колонки/стовпця на ззовні  
    def __init__(self, colom_with_sum = None, sortyvatu = False): # Конструкт дочірнього класу
        super().__init__(sortyvatu=sortyvatu) # Виклик конструктор батьківського класу із передачею значен sortyvatu від дитини до батька
        self.colom_with_sum = colom_with_sum  # номер стовпця в якому треба порахувати суму, але це необовязковий параметр

    def get_colom_sum(self): # Рахує суму стовпця
        total = 0.0
        if self.colom_with_sum is None: # Якщо не задано номер стовпця в якому рахуємо суму
            return total 
        else:   #  Якщо ж задано номер стовпця  
            for radok in range(self.rowCount()): # проходимся по рядках таблиці
               komirka = self.item(radok, self.colom_with_sum)  # дістаєм з таблиці контейнер конкретної клітинки  <PyQt6.QtWidgets.QTableWi0>
               if komirka is not None:   # Якщо комірка-контейнер не пуста
                  val = komirka.data(Qt.ItemDataRole.EditRole) # дістаємо саме значення (число) із контейнера
                  if isinstance(val, str):  # Якщо значення  типу string
                     total = float(val) + total  # то перетвор на float і рахуємо далі
                  elif isinstance(val, (int, float)): 
                     total = val + total
            return round(total, 2)   

    def fill_table(self, rows, bagatovum =  True):  # Перевизначаємо цей метод від батька
        super().fill_table(rows, bagatovum)         #  спочатку виконується метод в батьківському класі     
        self.signal_tot_sum.emit(self.get_colom_sum())  # Табл бере суму, запаковує її в сигнал і видає цю суму всім хто підписаний на нього  

    def clear_table(self):          # Перевизначаємо цей метод від батька
        super().clear_table()   # спочатку виконується метод в батьківському класі
        self.signal_tot_sum.emit(0.0)  # Табл бере 0.0, запаковує її в сигнал і видає цю суму всім хто підписаний на нього 
         
class DictManager:   # Клас-помічник по роботі із словниками
    @staticmethod  # він статич бо не корист ніякими методами і атрибутами класу     //tested//
    def form_dictionary(list_kortegiv): # Універ метод, перетвор список кортежів різної кількості елем в словник
        table_dict = {} 
        for row in list_kortegiv:
            if len(row) == 4: # для випадку: [('Артикул', 'Artukyl', 'varchar', 25), ('Назва_тов', 'Nazva_tov', 'nvarchar', 50), ('Description', '
                ukr_name, name, tup, size = row  # розпаковка кортежу
                table_dict[ukr_name] = {"name": name, "type": tup, "size": size}  # table_dict[ukr_name] = {'name': 'artukyl', 'type': 'varchar', 'size': 25}
            elif len(row) == 3:   # для випадку: [('Artukyl', 'varchar', 25), ('Nazva_tov', 'nvarchar', 50), ('Description', 'nvarchar', 200), ('Kilkist', 'int', 10), ('Price', 'decimal', 5)]
               name, tup, size = row     # розпаковка кортежу
               table_dict[name] = {"type": tup, "size": size}
            elif len(row) == 2:  # для випадку: [('key', 'value'), ('key', 'value'),...] 
               key, value = row     # розпаковка кортежу
               table_dict[key] = value   
            elif len(row) == 1:  # на виході дасть {'Artukyl': '', 'Nazva_tov': '', 'Description': '',
               key = row[0]   
               table_dict[key] = ""   # порожній рядок
            else:    # На випадок, якщо прилетить кортеж іншої довжини напр:  [('Artukyl', 'varchar', 25, 'NOT NULL', 'DEFAULT')] - 5 елементів  
               table_dict[row[0]] = row[1:] # якщо прил таке із 5 елем то буде таке: table_dict['Artukyl'] = ('varchar', 25, 'NOT NULL', 'DEFAULT'))
        return  table_dict  
    
    @staticmethod   
    def union_dicts(diction1, diction2):    # Обєднує два словники в один
            return diction1 | diction2 
    
    @staticmethod    
    def get_list_from_val_dict(data_dict):  # отрим словник типу {key:value, key2:value2} збирає в ньому всі value/value2,.. і створ зних список [value1, value2, ...]
        list_val = []
        for value in data_dict.values(): # values() - дай мені самі дані зі словника типу {key:value, key2:value2}
            list_val.append(value) 
        return  list_val   # повертає словник [value1, value2, ...]
    
    @staticmethod 
    def get_list_by_key2(*dicts, target = 'ukr_key'): #  служб унів метод на вхід прймає любу к-сть словників виду:
        # {'Артикул': {'type': 'varchar', 'size': 25}, 'Назва товару'.....  і повертає список значень за параметром target
        # Викликається так: DictManager.get_list_by_key2(diction1, diction2, і тд, target = 'type')
        diction = {}
        for slovn in dicts: # перебираємо кожен словник 
            diction.update(slovn) # додаємо всі пари {ключ: значен} зі словн slovn в кінець сдовника diction
        vubir = ('ukr_key', 'type', 'size')
        list_value = []
        if target == vubir[0]: # для 'ukr_key'
            list_value = list(diction.keys()) # повертає список ключів зі словника        
            return list_value
        elif target == vubir[1]:   # для type
            for key in diction.keys():
               list_value.append(diction[key][vubir[1]]) 
            return list_value
        elif target == vubir[2]:  # для size
            for key in diction.keys():
               list_value.append(diction[key][vubir[2]]) 
            return list_value
        else: 
            return []
        
        
        

 
       
    @staticmethod
    # Для укр_назви_стовпця видати - анл_назву стовпця, де param - це укр_назва_стовпця
    def get_eng_name_stov(diction, param):  # поверт name із словн типу {'назва_стовп':{'name':'eng_name', 'type': ' ', 'size': ' '}, де param == key 
        search_param = str(param).strip().lower()    # Приводим входящий параметр к нижнему регистру и убираем лишние пробелы
        for key, eng_name in diction.items():  # Проходим по словарю метаданных
            if search_param == str(key).strip().lower():  # якщо укр_назва_стовпця == назві key із словника
                return eng_name['name']  # повертає анг_назву_стовпця
        return  None   # Если ничего не нашли   

class CheckBoxManager(QCheckBox): # Клас реалізує прапорець
    def __init__(self, text="", checked_default = True, parent = None):   # text ="" відобраз праворуч від квадратика прапорця
        super().__init__(text, parent) # беремо оригін конструктор QCheckBox і запускаємо його, передавши йому text та parent
        self.setChecked(checked_default)  # Налаштовуємо початковий стан (за замовчуванням увімкнений)
        self.setStyleSheet("font-size: 12px;") 
    
    def get_value(self):   #  Повертає стан прапорця  True/False
        return self.isChecked() 

class CellDataManag(QDateEdit): # Керує роботою комірки із вибором дати
    def __init__(self, parent=None):
        super().__init__(parent) # виклик конструкт батьківського класу 
        self._init_settings()

    def _init_settings(self):                 # Початкова ініціалізація
        today = QDate.currentDate()           # отримуємо поточну дату на сьогодні  
        self.setDate(today)                   # встановлюємо цю дату за замовчуванням
        self.setCalendarPopup(True)           # Вмикаємо режим календарної сітки (робить його саме ВИПАДАЮЧИМ календарем)
        self.setDisplayFormat("yyyy-MM-dd")   # Формат виводу дати (ДД.ММ.РРРР)
        self.setMaximumDate(today)            # ЗАБОРОНЯЄМО вибір майбутніх дат (максимум — це сьогодні)

    def get_date(self): # Повертає дату у безпечному та правильному форматі для MS SQL Server
        return self.date().toString("yyyy-MM-dd")        
   



