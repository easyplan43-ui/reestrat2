from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QMessageBox, QApplication)
from constants import *
from conn_to_db import ZaputuTypepoint, ZaputuSkladu, ZaputuAgentu  # клас для підключення до бд
from dodat_classes import FormaVvody, TablManager, WorkwithWidgets, VupadSpusokManager, DictManager, DialogWindow, CheckBoxManager  #  звертаємося до статичних методів класів помічників, щоб не створ екземпляр класу
from registr_error import logger_db_conn   # регистрація помилок в файл
from style import STOCK_STYLE
class InsNewBase(QMainWindow): # Це батьківський клас
    def __init__(self, table, ekzemp_object, povid_pro_error):   # Конструктор
        super().__init__()
        self.table = table    # сюда передаєм назву таблиці із бд, наприкл skladu або agentu
        self.ekzemp_object = ekzemp_object   # сюда передаєм ekzemp_skladu / ekzemp_agentu
        self.povid_pro_error = povid_pro_error
        self.ekzemp_vupad_spusok = None  # це я вводжу тут для підстраховки якщо в дочір класі не буде випад списку
        self.dict_tabl = {}  # буде зберігати це {},
        self.list_widgets = []
        self._init_ui() # метод дає дизайн і вигляд кнопок, випадаючих списків і форми вводу 

    def _init_ui(self):
        QApplication.instance().setStyleSheet(STOCK_STYLE)
           
        central_widget = QWidget()  # Головний контейнер, який може містити інші елементи
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget) # Горизонтальний розподіл: Форма | Таблиця
        left_panel_ins_data = QVBoxLayout()       # ---------------- ЛІВА ПАНЕЛЬ (Введення даних + випадаючий список) -----------------
        right_panel_table = QVBoxLayout()

        self.ekzemp_table        = TablManager(sortyvatu = False)   # Створ екземп класу по роботі із таблицею відображення інфи на екрані
        self.ekzemp_forma_vvody  = FormaVvody()   # поле вводу разом із кнопкою, але сигнал для кнопки є в класі FormaVvody

        left_panel_ins_data.addWidget(self.ekzemp_forma_vvody)  # Випадаюч список
        left_panel_ins_data.addStretch() # Притиснути все вгору
        right_panel_table.addWidget(self.ekzemp_table)  
               
        self.list_widgets = [self.ekzemp_forma_vvody] # Початк список віджетів, що тут додаш, то вже не треба буде редагувати цей список протягом цілого класу      
        WorkwithWidgets.hide_widgets(self.list_widgets)

        # Додаємо панелі в головний лейаут
        main_layout.addLayout(left_panel_ins_data, 2)  # 1 частина ширини
        main_layout.addLayout(right_panel_table, 4) # 2 частини ширини
        self.prepare_form_tabl_forma_vvody() #  динамічно будуємо і наповнюємо нашу форму з БД
                
        # -------------------------------------------------- СИГНАЛИ --------------------------------------------------------------
        # метод get_userdata_from_form є ПІДПИСАНИЙ на сигнал signal_dict із класу FormaVvody 
        self.ekzemp_forma_vvody.signal_dict.connect(self.get_userdata_from_form) 

    def get_extern_widgets(self): # він буде перевизначений в дочірніх класах
        return {}
    
    def get_userdata_from_form(self, data_user): #  метод викликается автомат, коли у формі вводу натискають 'Внести' і дані перевірені і він отрим дані з форми вводу
        # Цей метод є ПІДПИСАНИМ на сигнал data_submitted із класу FormaVvody
        list_user_val = DictManager.get_list_from_val_dict(data_user) # виклик статич метод що вертає список даних які ввів користувач типу ['val1', 'val2', val3]
        self.prepare_to_insert(list_user_val)   # підготовка до INSERT і сам INSERT і передача йому  list_user_val  
    
    def prepare_form_tabl_forma_vvody(self): # підготовка формування таблиці виводу інфи або форми вводу, в залежності від дочірн класу
        list_kort= self.ekzemp_object.get_neccess_stovpci_and_typejoin2(self.table)  
        if list_kort:
            self.dict_tabl = DictManager.form_dictionary(list_kort)  # {'Назва точки': {'type': 'nvarchar', 'size': 50}, 'Тип точки': {'type': 'nvarchar', 'size': 15},
            if self.dict_tabl:        # створ словник із ключем: "Тип точки" для випад списку і  "Активний?" для прапорця
                extern_wid_dict =  self.get_extern_widgets()
                self.ekzemp_forma_vvody.setup_form(self.dict_tabl, extern_wid_dict)   #  формуємо форму вводу із випад списком
                WorkwithWidgets.show_widgets(self.list_widgets)  # Виклик статич метод в класі WorkwithWidgets, який показує віджети
            else: 
                logger_db_conn.error(f"Не вдалося сформувати обєднаний словник стовпців для таблиці: {self.table}")
                DialogWindow.form_dialog_wind("Помилка", f"Не вдалося сформувати обєднаний словник стовпців для таблиці: {self.table}", QMessageBox.Icon.Warning)
                return 
        else:
            logger_db_conn.error(f"Не сформований список кортежів для таблиці: {self.table}")
            DialogWindow.form_dialog_wind("Помилка", f"Не сформований словник для таблиці: {self.table}", QMessageBox.Icon.Warning)
            return   

    def prepare_to_insert(self, list_users_data):
        list_kort_stovp_bezid =  self.ekzemp_object.get_all_stovp_bez_identity_datetime() # для таблиці Skladu отримуєм список стовпців, які підставляємо в INSERT
        if not list_kort_stovp_bezid:
            DialogWindow.form_dialog_wind("Помилка БД", f"Не вдалося отримати стовпці таблиці: {self.ekzemp_object.error_zaputy}", QMessageBox.Icon.Critical)
            return
        list_stovp_bez_id = self.ekzemp_object.form_list_from_kort(list_kort_stovp_bezid)
        kilk_stovp = len(list_kort_stovp_bezid)   #  Кількість стовпців таблиці які потрібно заповнити в запиті INSERT
        result = self.ekzemp_object.insert_in_tables(list_stovp_bez_id, kilk_stovp, list_users_data) 
        if result:  #  Якщо вставка даних в таблицю пройшла успішно
            DialogWindow.form_dialog_wind("Успіх", "Дані успішно занесені в бд.", QMessageBox.Icon.Information)
            if self.ekzemp_vupad_spusok:  # чи є випадаючий список 
               list_key = list(self.dict_tabl.keys()) # дістаєм список назв укр стовпців проходячись по ключах в словнику
               if "Тип точки" in list_key:
                   ind = list_key.index("Тип точки")
               elif'Тип агента' in list_key:
                   ind = list_key.index("Тип агента")
               else: ind = None  # якщо індекс не знайдено 
               if ind is not None:   # якщо ми знайшли в списку текст який шукали то   
                   string = self.ekzemp_vupad_spusok.get_curr_string()
                   list_users_data[ind] = string   #  замінюємо згідно із найденим індексом  елемент в списку із цифри на текст
               else:   # якщо ми не знайшли в списку текст/індекс то виводимов таблиці на екрані просто цифру а не текст
                   logger_db_conn.warning(f"Не знайдено укр. стовпця в таблиці : {self.table}")    
            self.show_recent_date(list_users_data)  # метод який показує введенні дані користув в таблиці справа
            self.ekzemp_forma_vvody.clear_fields()  # Очищаємо поля у формі вводу
        else:  #  Якщо дані не вставлені в бд   
            ex = self.ekzemp_object.error_zaputy  # звертаюсь до атрибута класу WorkDB, щоб отримати код поилки з exceptiona в методі execute_query_insert
            DialogWindow.show_db_error(ex, self.povid_pro_error) # якщо буде вставлення одинакового поля з UNIQUE               

    def show_recent_date(self, users_data):  # Виводить дані які вводить корист щоразу у таблицю виводу
        list_ukr_namestovp = DictManager.get_list_by_key2(self.dict_tabl)  # беремо назви стовпців в обох словниках і склад список укр назв стовпців
        if list_ukr_namestovp: # Якщо існує список укр стовп із 2-х табл типу: ['Артикул', 'Назва товару', 'Опиc']
            self.ekzemp_table.set_headers(list_ukr_namestovp) # Встанов кількість стовпців і їх назви (шабку таблиці)
            self.ekzemp_table.fill_table(users_data, bagatovum=False)  #  Заповнення таблиці даними, False тому що простий список
        else: 
            logger_db_conn.error(f"Не сформовано список українських назв стовпців для таблиці: {self.table}")
            DialogWindow.form_dialog_wind("Помилка", f"Не сформовано список українських назв стовпців для таблиці {self.table}", QMessageBox.Icon.Warning)
    
class InsNewSklad(InsNewBase):    #   Дочір клас наслід клас InsNewBase і реалізує вкладку  - "Адміністратору" -  "+ Новий склад" 
    def __init__(self):
        ekzemp_skladu  = ZaputuSkladu(Table_skladu)  # Створ екземпляр класу для роботи зі складами а саме даними про них
        self.ekzemp_vupad_spusok = None
        super().__init__(Table_skladu, ekzemp_skladu, "Склад із такою назвою вже існує")  # виклик Констр батька
                 
    def get_extern_widgets(self):  # перевизнач метод із батька
        ekzemp_typepoint = ZaputuTypepoint(Table_typepoint)  # Створюємо екземпляр класу для роботи з типами точок
        self.ekzemp_vupad_spusok = VupadSpusokManager(lambda: ekzemp_typepoint.get_type_points("Typid", "Type"), "Виберіть тип точки") 
        ekzemp_checkbox     = CheckBoxManager("Активний") # Створ екземп класу по роботі із прапорцями
        return { "Тип точки": self.ekzemp_vupad_spusok, "Активний?": ekzemp_checkbox }  
  
class InsNewAgent(InsNewBase):    #   Дочір клас наслід клас InsNewBase і реалізує вкладку  - "Адміністратору" -  "+ Новий контрагент" 
    def __init__(self):
        ekzemp_agent    = ZaputuAgentu(Table_agentu)  # Створ екземпляр класу для роботи зі агентами а саме даними про них 
        self.ekzemp_vupad_spusok = None  
        super().__init__(Table_agentu, ekzemp_agent, "Контрагент із таким кодом ЄДРПОУ вже існує")  # виклик Констр батька
        
    def get_extern_widgets(self):    # перевизнач метод із батька
        ekzemp_typeagent = ZaputuTypepoint(Table_typeagent)   # Створюємо екземпляр класу для роботи з типами точок,
        self.ekzemp_vupad_spusok = VupadSpusokManager(lambda: ekzemp_typeagent.get_type_points("Rolid", "Rolename"), "Виберіть тип ролі")
        return { "Тип агента": self.ekzemp_vupad_spusok }  
   