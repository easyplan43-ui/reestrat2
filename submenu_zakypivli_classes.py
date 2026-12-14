from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QComboBox, QLineEdit, QFrame, QHeaderView, 
                             QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QFormLayout, QRadioButton,
                             QPushButton, QDateEdit, QApplication, QMessageBox)
from PyQt6.QtCore import Qt
from constants import *
from datetime import datetime
from conn_to_db import ZaputuTypepoint, ZaputuSkladu, ZaputuAgentu, ZaputuCategoriesDB, ZaputuProductDB, ZaputuNakladna  # клас для підключення до бд
#  звертаємося до статичних методів класів помічників, щоб не створ екземпляр класу
from dodat_classes import DialogWindow, TablManager, WorkwithWidgets, VupadSpusokManager, DictManager, CellDataManag, FormaVvody, NakladTablManager  
from registr_error import logger_db_conn   # регистрація помилок в файл
from style import STOCK_STYLE
# Тільки класи для реалізації підменю "Склад". Незабудь новий створюваний клас відмітити в файлі: string_to_class
class BasicZakyp(QMainWindow):       #      Універс. Батьківський клас для Складу / Контрагенту
    def __init__(self, table_type):  # сюда ми в дочір класах запихаємо назву таблиці яку нам потрібно: типи складів або типи агентів
        super().__init__()
        self.list_widgets = []
        self.list_widgets_block = []  # список відж які блокуємо в шапці документу після нажаття кнопки Внести
        self.cat_tag = None   #  Це тег взятий з табл: Categories, щоби знати яку вибирати табл: Memory_det, Processor_det, ....
        self.pered_func_stovp = None  # Це властивість із захистом, для передачі назви методу
        self.dict_stovp_name = {}  # Словник типу {'Артикул': {'name': 'artukyl', 'type': 'varchar', 'size': 25}, для таблиці Цін
        self.dict_stovp_unique = {}
        self.dict_stovp_zalush = {} # Словник типу {'Артикул': {'name': 'artukyl', 'type': 'varchar', 'size': 25}, для таблиці Залишків
        self.dict_ext_widgets = {}  # Словник для зберігання {Назва_стовпця: <widget>}
        QApplication.instance().setStyleSheet(STOCK_STYLE)   # Встановлюємо стиль із файлу стилів
        self.data_komirka = CellDataManag()   # створюєм екземпл по роботі із коміркою виводу і вибору дати накладної
        
        self.nomer_podat_nakl = QLineEdit()   # поле для вводу номера податкової накладної
        self.nomer_podat_nakl.setPlaceholderText("Введіть номер накладної")
        
        self.ekzemp_cat_prod = ZaputuCategoriesDB(Table_category)    # Створюємо екземпляр класу для роботи з категоріями товарів
        self.ekzemp_product = ZaputuProductDB(Table_main_product)    # Створюємо екземпляр класу для роботи з товарами  
        self.ekzemp_type_kontr = ZaputuTypepoint(table_type)         # Створ екземпляр класу для роботи з типами точок/контрагентів, передаючи назву таблиці
        self.ekzemp_vupad_spusok_catprod  = VupadSpusokManager(self.ekzemp_cat_prod.get_category_and_id, "Виберіть категорію товара") # Створ екземп класу по роботі з випад списками
        self.ekzemp_vupad_spusok_subcat   = VupadSpusokManager(self.ekzemp_cat_prod.get_subcategory_by_id, "Виберіть підкатегорію товара")  
        self.ekzemp_vupad_spusok_product  = VupadSpusokManager(self.ekzemp_product.get_product_short_detail, "Виберіть сам товар")
        self.ekzemp_forma_vvody           =  FormaVvody()   # поле вводу разом із кнопкою, але сигнал для кнопки є в класі FormaVvody
        self.ekzemp_table = NakladTablManager(sortyvatu = True)  # Створ екземп класу по роботі із таблицею відображення інфи на екрані
        self.lbl_total_sum = QLabel("Всього 0.0")   # Виводимо загальну суму по стовпцю внизу таблиці виводу інфи
        self.lbl_total_sum.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        self.central_widget = QWidget()  # Головний віджет
        self.setCentralWidget(self.central_widget)
        self.main_layout            = QVBoxLayout(self.central_widget) # Вертикальний розподіл: вгорі категорії, підкатегорії пошук, внизу - таблиця
        self.shapka_layout          = QHBoxLayout()        #  Створюємо Горизонт панель-шапка документа де розміщено вибір постачальн, складу, дата, ... 
        self.middle_layout          = QHBoxLayout()     # Найбільш центр макет: ділиться на ліву вводу і праву виводу
        self.left_inputmid_layout   = QVBoxLayout()     # Ліва центр панель вводу
        self.right_outputmid_layout = QVBoxLayout()     # Права центр панель виводу
        self.foot_layout            = QHBoxLayout()     # Нижня панель для кнопок
        self.foot_layout.addStretch() # пружина яка стягне все в цьому макеті --->

        self.main_layout.addLayout(self.shapka_layout)  # додаємо шапку до головного макету
        self.main_layout.addLayout(self.middle_layout)
        self.middle_layout.addLayout(self.left_inputmid_layout, 1)     # Додаємо ліву центр панель до Найбільш центр макет 
        self.middle_layout.addLayout(self.right_outputmid_layout, 2)   # Додаємо праву центр панель до Найбільш центр макет 
        self.main_layout.addLayout(self.foot_layout)  # додаємо нижній макет із кнопками до головного макету

    @property
    def pered_func_stovp(self):  # виклик автоматично при операції читання, наприкл if self.pered_func_stovp is None:  
        return self._pered_func_stovp  # де  _pered_func_stovp йде із _ бо це внутр назва - сховище

    @pered_func_stovp.setter   
    def pered_func_stovp(self, func): # виклик автоматично при операц = десь в коді, наприкл  self.pered_func_stovp = якась_функція
        if func is not None and not callable(func): # якщо щось передано і воно/вона не викликається
           logger_db_conn.error("Не задано pered_func_stovp, або ця функція не викликається.")
           self._pered_func_stovp = None
        else:   
            self._pered_func_stovp = func       # у внутр зміну кладемо назву якоїсь функції(методу)

    def _get_spusok_stovp_transl(self, tablename):  # //not tested that variant// для конкр таблиці дістає Словник стовпців, які треба перек на україн і вивести в таблицю на екран
            if self.pered_func_stovp is None:  # тобто викликаєм @property
                logger_db_conn.error("Не задано pered_func_stovp.")
                return {}
            try:
               if tablename is None: #  Не передано назву таблиці
                   list_kort= self.pered_func_stovp() # дочір класи перед різні назви методів, щоб витягнути різні стовпці із бд типу: [('Артикул', 'artukyl', 'varchar', 25), ('Назва товару', 'nazva_tov', 'nvarchar', 50),
               else:                 #  Передано назву таблиці
                   list_kort = self.pered_func_stovp(tablename) # дочір класи перед різні назви методів, щоб витягнути різні стовпці із бд [("Тип пам'яті", 'mem_type', 'varchar', 50), ("Обє'м Гб", 'capacity', 'int', 10),
            except Exception as ex:
                 logger_db_conn.error(f"Помилка при виклику self.pered_func_stovp() для таблиці: {tablename}: {ex}")
                 return {}   
            if not list_kort:
                 logger_db_conn.error(f"Для таблиці: {tablename} отримано пустий результат: {list_kort} ") 
                 return {} 
            result = DictManager.form_dictionary(list_kort)  # зверт до статичного методу, щоб отрим словник зі списку кортежів      
            if not isinstance(result, dict): # Якщо DictManager повернув не словник 
                 logger_db_conn.warning(f"DictManager повернув не словник для таблиці {tablename}, а тип: {type(result)}")
                 return {}
            return result
            # повертаємо словник типу : {'Артикул': ('artukyl', 'varchar', 25), 'Назва товару': ('nazva_tov', 'nvarchar', 50), 'Опис': ('description', 'nvarchar', 200),    

class IncomeTovar(BasicZakyp):    #----------------  ДОЧІРНІЙ клас реалізує вкладку  - надходження товару ---------------------------- 
    def __init__(self):
        super().__init__(Table_typeagent)   # Виконати спочатку все що є в конструкторі базового класу, тобто запускаєм констр базового класу спочатку
        self._init_ui() # виклик початк методу з базового класу  дає дизайн і вигляд кнопок, випадаючих списків
                       
    def _init_ui(self):
        self.list_dani_zform   = [] # список для даних із форми вводу
        self.ekzemp_agent      = ZaputuAgentu(Table_agentu)        #  Створюємо екземпляр класу для роботи із агентами 
        self.ekzemp_type_sklad = ZaputuTypepoint(Table_typepoint)  #  Створ екземпляр по роботі із типами складів
        self.ekzemp_sklad      = ZaputuSkladu(Table_skladu)        #  Створюємо екземпляр класу для роботи із складами 
        self.ekzemp_type_price = ZaputuTypepoint(Table_typeprice)  #  Створ екземпляр по роботі із типами цін
        self.ekzemp_naklad     = ZaputuNakladna(Table_nakladshap)  #  Створ екземпляр по роботі із накладними 
        self.btn_cancel = QPushButton("Скасувати")
        self.btn_save   = QPushButton("Провести накладну")
        type_stovp = self.ekzemp_type_kontr.get_name_all_stovpciv_table() # дістаємо назви стовп таблиці, щоб  жорстко не прописувати їх в коді
        self.ekzemp_vupad_spusok_typekontr = VupadSpusokManager( # Створ екземп класу по роботі з типами контрагентів
                    lambda *args: self.ekzemp_type_kontr.get_type_points(  # де WHERE [{type_stovp[0][0]}] IN (2, 4) - це це необовязковий SQL додаток в методі get_type_points
                        type_stovp[0][0], type_stovp[1][0], filtr_kogo_pokaz=f"WHERE [{type_stovp[0][0]}] IN (2, 4)"  # тобто вибираємо тільки постачальників і перевізників у випад спис
                    ), "Виберіть тип агента")    # Створ екземп класу по роботі з випад списками
        self.ekzemp_vupad_spusok_agent     = VupadSpusokManager(self.ekzemp_agent.get_agent_short_details_by_categ, "Виберіть агента")    
        type_stovp2 = self.ekzemp_type_sklad.get_name_all_stovpciv_table() # дістаємо назви стовп таблиці, щоб  жорстко не прописувати їх в коді і передати їх через lambda
        self.ekzemp_vupad_spusok_typesklad = VupadSpusokManager(lambda *args: self.ekzemp_type_sklad.get_type_points(type_stovp2[0][0], type_stovp2[1][0]), "Виберіть тип точки") # Створ екземп класу по роботі з випад списками
        self.ekzemp_vupad_spusok_sklad = VupadSpusokManager(self.ekzemp_sklad.get_sklad_short_details_by_categ, "Виберіть склад") # Створ екземп класу по роботі з випад списками
       
        self.shapka_layout.addWidget(self.data_komirka)                      # екземпляри класів/віджети додаємо до панелі пошуку інформації
        self.shapka_layout.addWidget(self.nomer_podat_nakl)
        self.shapka_layout.addWidget(self.ekzemp_vupad_spusok_typekontr)
        self.shapka_layout.addWidget(self.ekzemp_vupad_spusok_agent)
        self.shapka_layout.addWidget(self.ekzemp_vupad_spusok_typesklad)     
        self.shapka_layout.addWidget(self.ekzemp_vupad_spusok_sklad)

        self.left_inputmid_layout.addWidget(self.ekzemp_vupad_spusok_catprod)
        self.left_inputmid_layout.addWidget(self.ekzemp_vupad_spusok_subcat)
        self.left_inputmid_layout.addWidget(self.ekzemp_forma_vvody, 1)
        self.left_inputmid_layout.addStretch()

        self.right_outputmid_layout.addWidget(self.ekzemp_table)
        self.right_outputmid_layout.addWidget(self.lbl_total_sum)


        self.foot_layout.addWidget(self.btn_cancel)
        self.foot_layout.addWidget(self.btn_save)

        self.shapka_layout.addSpacing(20)  # Відступ між елементами в шапці
        self.shapka_layout.addStretch()  # Ця "пружина" штовхає все що є в цьому макеті вниз 
          # Початк список віджетів, що тут додаш, то вже не треба буде редагувати цей список протягом цілого класу 
        self.list_widgets = [self.ekzemp_vupad_spusok_typekontr,  # індекс [0]
                             self.ekzemp_vupad_spusok_agent,      # індекс [1]
                             self.ekzemp_vupad_spusok_typesklad,  # індекс [2]
                             self.ekzemp_vupad_spusok_sklad,      # індекс [3] 
                             self.ekzemp_vupad_spusok_catprod,    # індекс [4]
                             self.ekzemp_vupad_spusok_subcat,     # індекс [5] 
                             self.ekzemp_vupad_spusok_product,    # індекс [6]
                             self.ekzemp_forma_vvody,             # індекс [7] 
                             self.ekzemp_table,                   # індекс [8] 
                             self.lbl_total_sum]                  # індекс [9]  
       
        self.list_widgets_block = [self.nomer_podat_nakl,               # індекс [0]    список відж які блокуємо в шапці документу
                                   self.ekzemp_vupad_spusok_typekontr,  # індекс [1]     після нажаття на кнопку Внести
                                   self.ekzemp_vupad_spusok_agent,      # індекс [2]
                                   self.ekzemp_vupad_spusok_typesklad,  # індекс [3]
                                   self.ekzemp_vupad_spusok_sklad]      # індекс [4] 
                                                                                    
        WorkwithWidgets.hide_widgets(self.list_widgets[1:])  # Викликаємо служб статичн метод в класі WorkwithWidgets який приховує кнопки і поле Search і 
               
        # ---------------------------------------------------------- Сигнали ------------------------------------------------------------------ 
        # Коли юзер вибирає щось у випад списку то спрацьовує сигнал signal_select_val і передає вибране значення у ф-ю obrob_kaskad_vupad_spus
        self.ekzemp_vupad_spusok_typekontr.signal_select_val.connect(lambda *args: self.obrob_kaskad_vupad_spus(curr_ind = 0, next_ind = 1))  
        self.ekzemp_vupad_spusok_agent.signal_select_val.connect(lambda *args: self.obrob_kaskad_vupad_spus(curr_ind = 1, next_ind = 2))  
        self.ekzemp_vupad_spusok_typesklad.signal_select_val.connect(lambda *args: self.obrob_kaskad_vupad_spus(curr_ind = 2, next_ind = 3)) 
        self.ekzemp_vupad_spusok_sklad.signal_select_val.connect(lambda *args: self.obrob_kaskad_vupad_spus(curr_ind = 3, next_ind = 4))  
        self.ekzemp_vupad_spusok_catprod.signal_select_val.connect(lambda *args: self.obrob_kaskad_vupad_spus(curr_ind = 4, next_ind = 5))  
        self.ekzemp_vupad_spusok_subcat.signal_select_val.connect(self.prepare_form_tabl_forma_vvody)
        self.ekzemp_vupad_spusok_product.signal_select_val.connect(self.contin_form_tabl_forma_vvody) 
        self.ekzemp_forma_vvody.signal_dict.connect(self.get_userdata_from_form)  # тут спрац сигнал signal_dict і перед значен у ф-ю get_userdata_from_form
        self.btn_cancel.clicked.connect(self.onclick_canc) # При нажаті на кнопку Cancel - йдем до методу який очищає багато що
        self.btn_save.clicked.connect(self.get_shapkdata_tabldat) # При нажаті на кнопку збираємо всі дані із шабки і від таблиці відобр 
        self.ekzemp_table.signal_tot_sum.connect(self.onov_sumu_for_qlabel) # підписуємо метод на сигнал щоб отримати від ного суму
                
    def _perevir_default(self, vupad_spus, reset_forma_vvody = False, hide_from_widg = None): # Перевіряємо чи не обрав юзер часом дефолтні значення у випад списку
         index = vupad_spus.get_curr_index() # вивод текуч індекс/номер вибраного елементу в вип_списку - 0,1,2,3,...
         if index == -1: # Коли оператор клацнув на текст в випад списку і він став пустим і оператор наразі нічого не ввів
            return False
         elif  index == 0:
            if reset_forma_vvody: # Заново перестворюємо форму вводу
               self.ekzemp_forma_vvody.setup_form(self.dict_stovp_name, ext_widgets = self.dict_ext_widgets) # Перестворюємо форму вводу ще раз  
            if  hide_from_widg:  # З якого віджету ховаємо елементи у списку віджетів
               porad_nomer = self.list_widgets.index(hide_from_widg) # шукаємо в списку list_widgets елем hide_from_widg і вертає його пор номер
               WorkwithWidgets.hide_widgets(self.list_widgets[porad_nomer:])
            return False
         else: # Все ОK користувач вибрав не дефолтний пункт
            return True # Все ОK користувач вибрав не дефолтний пункт
       
    def  obrob_kaskad_vupad_spus(self, curr_ind, next_ind):   #  каскадне одне за другим виклик і обробка тільки ВИПАДАЮЧ СПИСКІВ від 1-го до останього   
         curr_vupad_spus = self.list_widgets[curr_ind]
         next_vupad_spus = self.list_widgets[next_ind] 
         result = self._perevir_default(curr_vupad_spus, hide_from_widg = self.list_widgets[next_ind]) # Виклик метод по перевірці вибраної катег 
         if result:  # Якщо обрано не дефолтне значення/категорію юзером у випад списку 
            returned_val = curr_vupad_spus.get_curr_data()  # Якщо вибрано реальне значення, беремо його ID із бд
            if returned_val is not None:
               select_id = returned_val[0]   # Беремо перший елемент — це ID з бази даних, це не є поряд індекс в випад списку
               next_vupad_spus.add_items(select_id)    # Заповнюємо наступний список, передаючи туди цей ID 
               WorkwithWidgets.show_widgets([next_vupad_spus])  # Виклик статич метод в класі WorkwithWidgets, який показує віджети   
               self._find_cat_tag(curr_ind, returned_val)  # щоб для випад спис із категоріями товарів встановити self.cat_tag

    def _find_cat_tag(self, curr_ind, data):
         ind_catprod = self.list_widgets.index(self.ekzemp_vupad_spusok_catprod) # для вип спис із катег товару шукаємо поряд ном в списку
         if curr_ind == ind_catprod: # якщо це випад список із категорією товарів, який має дати нам щей додатково cat_tag, наприклад cpu 
              if len(data) > 2: # якщо є дані типу [3, 'Процесори', 'cpu'] 
                  self.cat_tag = data[2]  # виклик @cat_tag.setter
           
    def prepare_form_tabl_forma_vvody(self): # підготовка формування таблиці виводу інфи або форми вводу, в залежності від дочірн класу
        result = self._perevir_default(self.ekzemp_vupad_spusok_subcat, hide_from_widg = self.ekzemp_vupad_spusok_product)
        if  result: # Якщо обрано не дефолтне значення/категорію юзером у випад списку
            curr_data = self.ekzemp_vupad_spusok_subcat.get_curr_data()   #  curr_data = [id з бази, 'Підкатегорія товару']
            if not curr_data or curr_data[0] is None: # Якщо не існує списку або перший його елемент = None
                logger_db_conn.warning(f"Не вдалося отримати підкатегорію товару в таблиці: {Table_main_product}") 
                return False
            sub_cat_id = curr_data[0]   # беремо id категорії товару із бази
            self.pered_func_stovp = self.ekzemp_product.get_only_nonclusindex # у зміну pered_func_stovp зберіг посилання на саму функцію
            self.dict_stovp_name = self._get_spusok_stovp_transl(Table_main_product) # дістаємо назви полів: Назва товару
            if self.dict_stovp_name: # Якщо є словники типу: {'Назва товару': {'type': 'varchar', 'size': 15}}
                self.ekzemp_vupad_spusok_product.add_items(sub_cat_id) # по id_підкат внести всі продукти у випад список
                list_name = list(self.dict_stovp_name) # отримуємо назву першого ключа в словнику
                self.dict_ext_widgets = {list_name[0]: self.ekzemp_vupad_spusok_product} # випад список кладемо в словник 
                self.ekzemp_forma_vvody.setup_form(self.dict_stovp_name, ext_widgets = self.dict_ext_widgets)
                WorkwithWidgets.show_widgets(self.list_widgets[6:8])  # Виклик статич метод в класі WorkwithWidgets, який показує віджети
                return True
            else:    
                logger_db_conn.error(f"Не сформований словник для таблиці: {Table_main_product} або {Table_nakladdet}") 
                DialogWindow.form_dialog_wind("Помилка", f"Не сформований словник для таблиці: {Table_main_product} або {Table_nakladdet}", QMessageBox.Icon.Warning) 
                return False 

    def contin_form_tabl_forma_vvody(self, prod_data): # Виводимо наступні елементи у формі вводу після того як ми вивели перший елемент Назва
        result = self._perevir_default(self.ekzemp_vupad_spusok_product, reset_forma_vvody = True, hide_from_widg = self.ekzemp_table)
        if  result: # Якщо обрано не дефолтне значення/категорію юзером у випад списку
            if not prod_data or prod_data is None:
                return False 
            self.pered_func_stovp = self.ekzemp_product.get_stovpci_unique # у зміну pered_func_stovp зберіг посилання на саму функцію
            self.dict_stovp_unique = self._get_spusok_stovp_transl(Table_main_product)  # {'Артикул': {'name': 'Artukyl', 'type': 'varchar', 
            self.pered_func_stovp = self.ekzemp_product.get_neccess_stovpci_and_typejoin    
            self.dict_stovp_zalush = self._get_spusok_stovp_transl(Table_nakladdet) # дістаємо назви полів Кількість, Ціна, Сума 
            if not self.dict_stovp_unique or not self.dict_stovp_zalush:
                 logger_db_conn.error(f"Не сформований словник для таблиці: {Table_main_product} або {Table_nakladdet}") 
                 DialogWindow.form_dialog_wind("Помилка", f"Не сформований словник для таблиці: {Table_main_product} або {Table_nakladdet}", QMessageBox.Icon.Warning)
                 return False
            union_dict_NAK = DictManager.union_dicts(self.dict_stovp_name, self.dict_stovp_unique) # diction with name, artukyl, kode
            union_dict_comp = DictManager.union_dicts(union_dict_NAK, self.dict_stovp_zalush) # diction with name, artukyl, kode, kilkist, cina, suma
            
            list_artuk_ukr = DictManager.get_list_by_key2(self.dict_stovp_unique) # Беремо ключі і кладемо в список укр назв стовпців
            
            dict_ext_widgets1 = {} # створ пустий словник віджетів типу ReadOnly щоб було куди додавати елементи
            
            for one_elem in list_artuk_ukr: # створ пусті віджети і кладемо їх в словник згідно із ключем зі списку  list_artuk_ukr
                widget = QLineEdit()
                widget.setReadOnly(True)
                dict_ext_widgets1[one_elem] = widget  # Словник[key] віджетів типу ReadOnly
            art_zart_val = self.ekzemp_product.get_artuk_zartuk(prod_data[0]) # берем із бд кортеж із 2-х елемент ('знач_artuk','знач_zartuk')
            if art_zart_val:
                for key, value in zip(list_artuk_ukr, art_zart_val): # обєднуємо список і кортеж поелементно
                    dict_ext_widgets1[key].setText(str(value)) 

            union_ext_widg = DictManager.union_dicts(self.dict_ext_widgets, dict_ext_widgets1)    
            self.ekzemp_forma_vvody.setup_form(union_dict_comp, ext_widgets = union_ext_widg)
            WorkwithWidgets.show_widgets(self.list_widgets)  # Виклик статич метод в класі WorkwithWidgets, який показує віджети
            return True
               
    def show_recent_date(self, users_data):  # Виводить дані які вводить корист щоразу у таблицю виводу на екран
        if not users_data: # Якщо Користувач не ввів дані в поля вводу 
            return False
        list_ukr_namestovp = DictManager.get_list_by_key2(self.dict_stovp_name, self.dict_stovp_unique, self.dict_stovp_zalush)  # беремо назви стовпців в обох словниках і склад список укр назв стовпців
        if list_ukr_namestovp: # Якщо існує список укр стовп із 2-х табл типу: ['Артикул', 'Назва товару', 'Опис', 'Кількість',,,,]
            stovp_to_find = 'Сума' # Будемо шукати таке слово в списку стовпців із бд
            if stovp_to_find in  list_ukr_namestovp: 
                nomer_stovp = list_ukr_namestovp.index(stovp_to_find)  # беремо порядковий  номер цього слова в списку
            else: 
                logger_db_conn.error(f"Не можливо знайти стовпець {stovp_to_find} в списку стовпців {list_ukr_namestovp}") 
                nomer_stovp = None
            self.ekzemp_table.colom_with_sum = nomer_stovp      
            self.ekzemp_table.set_headers(list_ukr_namestovp) # Встанов кількість стовпців і їх назви (шабку таблиці)
            self.ekzemp_table.fill_table(users_data, bagatovum=False)  #  Заповнення таблиці даними, False тому що простий список
            WorkwithWidgets.show_widgets(self.list_widgets)  # Виклик статич метод в класі WorkwithWidgets, який показує віджети
            return True
        else: 
            logger_db_conn.error(f"Не сформовано список українських назв стовпців для таблиці {Table_main_product}")
            DialogWindow.form_dialog_wind("Помилка", f"Не сформовано список українських назв стовпців", QMessageBox.Icon.Warning)
            return False 
                  
    def onov_sumu_for_qlabel(self, suma_from_sign): # метод є підпис на сигнал і отримує від нього суму і дальше цю оновлює в QLabel
        self.lbl_total_sum.setText(f"Всього: {suma_from_sign}")

    def onclick_canc(self): # Очищає список із даними з форми вводу, очищаємо таблицю і розблуковує вип списки в шапці і очищаєм total_sum
        self.ekzemp_table.clear_table()
        self.list_dani_zform.clear() # Очищаємо із памяті список даних  які ввів юзер при заповнені форми для ведення накладної
        for vup_spusku in self.list_widgets_block:   # Розблокуємо випад списки бо нажата кнопка Cancel
            vup_spusku.setEnabled(True)  # а саме розблуковуємо вип списки ті що в шапці вікна, агенти склади типи
        self.nomer_podat_nakl.clear()    
            
    def get_userdata_from_form(self, data_user): #  метод викликается автомат, коли у формі вводу натискають 'Внести' і дані перевірені і він отрим дані з форми вводу
               # Цей метод є ПІДПИСАНИМ на сигнал signal_dict із класу FormaVvody
                if not self.nomer_podat_nakl.text().strip(): # Якщо не введено номер подат накладної  
                    DialogWindow.form_dialog_wind("Увага", "Введіть номер податкової накладної", QMessageBox.Icon.Warning)
                    self.nomer_podat_nakl.setFocus() # ставимо зразу фокус в поле введення накладної
                    return
                list_user_val = DictManager.get_list_from_val_dict(data_user) # виклик статич метод що вертає список даних які ввів користувач типу ['val1', 'val2', val3]
                if self.show_recent_date(list_user_val):  # Якщо вдалий вивід даних введених юзером в таблицю на екрані
                    list_ins_neopdanux = [list_user_val[0][0]] + list_user_val[3:] # беремо тільки id suma kilkist cina, бо для вставки в бд тільки це і тре
                    self.list_dani_zform.append(list_ins_neopdanux) # додаємо перший до другого і тд рядки із таблиці вводу накладної
                    for vup_spusku in self.list_widgets_block:   # Блокуємо випад списки бо 1 накладна призначена для 1 складу і 1 агента 
                       vup_spusku.setEnabled(False)  # а саме блокує вип списки ті що в шапці вікна, агенти склади типи

    def get_shapkdata_tabldat(self): # Збираємо всі дані від шабки документу і всі дані які відобр в таблиці + tot_sum
        if not self.list_dani_zform:
            DialogWindow.form_dialog_wind("Увага", "Таблиця введення накладної пуста. Додайте товари перед проведенням.", QMessageBox.Icon.Warning)                 
            return
        kils_radk = len(self.list_dani_zform) # кількість елем у list_dani_zform - це і кільк рядків в таблиці відображення 
        agent_data  = self.ekzemp_vupad_spusok_agent.get_curr_data() 
        sklad_data  = self.ekzemp_vupad_spusok_sklad.get_curr_data()
        nomer_nakl = self.nomer_podat_nakl.text().strip()
        agent_id = agent_data[0]
        sklad_id = sklad_data[0]
        data_nakl = self.data_komirka.get_date()
        data_vnesen = self.get_curr_datetime_sql() 
        tot_sum = self.ekzemp_table.get_colom_sum()
        list_shapk_data = [nomer_nakl, data_nakl, data_vnesen, agent_id, sklad_id, tot_sum, TypeMove.ZAKYP]
        for spus in self.list_dani_zform: # Додаємо поелемент із списка списків list_dani_zform у list_shapk_data
            list_shapk_data.extend(spus)  # Роблячи загальн список [шапка_дані, дані_з_форми]
        list_kort_stovp_shapk = self.ekzemp_naklad.get_all_stovpci_bez_primkey() # дістаєм список кортежів - назв стовпців для табл: шапка
        list_kort_stovp_detal = self.ekzemp_naklad.get_all_stovpci_bez_primkey(Table_nakladdet) # те самі тільки для табл - detail
        if not list_kort_stovp_shapk or not list_kort_stovp_detal: 
           DialogWindow.form_dialog_wind("Помилка БД", f"Не вдалося отримати стовпці таблиці: {self.ekzemp_naklad.error_zaputy}", QMessageBox.Icon.Critical)
           return
        list_stovp_bez_pk_shapk = self.ekzemp_naklad.form_list_from_kort(list_kort_stovp_shapk)  #  в такому виді будемо передавати список у запит SQL
        list_stovp_bez_pk_det = self.ekzemp_naklad.form_list_from_kort(list_kort_stovp_detal)    #  в такому виді будемо передавати список у запит SQL
        kilk_stovp = len(list_kort_stovp_shapk)
        result = self.ekzemp_naklad.insert_in_tables(list_stovp_bez_pk_shapk, list_stovp_bez_pk_det, kilk_stovp, list_shapk_data, kils_radk, Table_nakladdet) 
        if result:  #  Якщо вставка даних в таблицю пройшла успішно
           DialogWindow.form_dialog_wind("Успіх", "Дані успішно занесені в бд.", QMessageBox.Icon.Information)
           self.onclick_canc() # робимо очищення і онулення таблиці і суми загальної і роблуков випад списки в шапці
        else:  #  Якщо дані не вставлені в бд   
            ex = self.ekzemp_naklad.error_zaputy  # звертаюсь до атрибута класу WorkDB, щоб отримати код поилки з exceptiona в методі execute_query_insert
            DialogWindow. show_db_error("Помилка", f" Помилка бд при виконанні запиту: {ex}", QMessageBox.Icon.Critical)
           
    def get_curr_datetime_sql(self): # вертає текучу дату і час для вставки в sql
        return datetime.now().replace(microsecond=0)

           
