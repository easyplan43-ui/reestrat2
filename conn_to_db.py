import pyodbc # some test comments
from PyQt6.QtWidgets import QMessageBox
from constants import *      # Для загрузки переменных і констант из .файла
from registr_error import logger_db_conn

class DBConnector:   
    def __init__(self):   # self — это ссылка на конкретный экземпляр (объект) класса, который создается в данный момент.
        self.connection_string = (
           f"DRIVER={{ODBC Driver 18 for SQL Server}};"  
           #f"DRIVER={{SQL Server}};"  # Это «встроенный» старий драйвер, который присутствует в любой версии Windows по умолчанию.
           f"SERVER={sql_server};"
           f"DATABASE={database};"
           f"Trusted_Connection=yes;"
           f"Encrypt=yes;"
           f"TrustServerCertificate=yes;"  # Обязательно, если сертификат самоподписанный
        )
        self.connection = None
    
    def __enter__(self):     #     Устанавливает соединение с базой данных, при удаче вертає обєкт, при неудаче - None
        try:
            self.connection = pyodbc.connect(self.connection_string, timeout = 4)   # Ссылка на объект соединения (connection), ето "труба" к базе данных.
            return self.connection  # Повертає обєкт зєднання
        except pyodbc.Error as ex:
            sqlstate = ex.args[0] if ex.args else None    # получаем стандартизированный 5-символьный код ошибки, который сообщает база данных
            if sqlstate == '28000':
                QMessageBox.critical(None, "Помилка аутентификації", f" Проверьте логин и пароль. Детали:  {ex}")
                logger_db_conn.error(f"Помилка аутентификації при підключені к серверу SQL. Детали: {ex}")         # logger з файлу ragistr_error
            else:
                QMessageBox.critical(None, "Помилка зєднання", f"Не удалось подключиться к серверу SQL. Детали: {ex}")
                logger_db_conn.error(f"Не удалось подключиться к серверу SQL. Детали: {ex}")         # logger з файлу ragistr_error
            return None    
        
    def __exit__(self, exc_type, exc_val, exc_tb): # Магич метод автоматически вызывается при выходе из блока with, гарантируя корректное закрытие ресурсов 
        if self.connection:
            self.connection.close()

class  WorkDB:   # Базовий клас, працює із бд, надсилає запити до бд і отримує дані або [], робить логування в файл, можливо пізніше зроби його АБСТРАКТНИМ
    def __init__(self, name_table):
       self._name_table = name_table    # _name_table - private, внутр логіка класу, не чіпати ззовні  
       self.error_zaputy = None  # використ щоб передати текст помилки при виконані запиту десь у зовнішн код, ця зміна використ в методі execute_query_insert

    def execute_onequery(self, query, params=None):  # метод виконує запит до бд, типу SELECT через try і повертає кортеж ('.....')
        # Використовувати коли треба дістати один рядок FETCHONE
        with DBConnector() as conn:    # conn — це об'єкт Connection або труба двері до бд
            if not conn:
                return None     # ПОВЕРТАЄМО None
            try:     
                with conn.cursor() as cursor:    # Створюємо посередника між Python-кодом і базою даних і курсор буде гарант закрит після отрим даних
                    cursor.execute(query, params or ())    # Виконуємо запит через курсор, де params or () - перетворює None на порожній кортеж (), що робить виклик безпечним
                    return cursor.fetchone()               # Збирає всі знайдені рядки з бази даних і повертає їх у вигляді списку: кортежів  
            except Exception as ex:
                logger_db_conn.error(f"Не вдалося виконати запит до: {self._name_table} . Детали: {ex}")         # logger з файлу ragistr_error
                self.error_zaputy = ex  # текст помилки передаємо на зовн код, щоб вивести в діалог вікні
                return None      # ПОВЕРТАЄМО None

    def execute_query(self, query, params=None):  # метод виконує запит до бд, типу SELECT через try і повертає список кортежів [('.....'), ('...')] 
        # Використовувати коли треба дістати пару рядків  FETCHALL
        with DBConnector() as conn:    # conn — це об'єкт Connection або труба двері до бд
            if not conn:
                return []     # ПОВЕРТАЄМО ПОРОЖНІЙ СПИСОК, ЯКЩО НЕМАЄ З'ЄДНАННЯ
            try:     
                with conn.cursor() as cursor:    # Створюємо посередника між Python-кодом і базою даних і курсор буде гарант закрит після отрим даних
                    cursor.execute(query, params or ())    # Виконуємо запит через курсор, де params or () - перетворює None на порожній кортеж (), що робить виклик безпечним
                    return cursor.fetchall()               # Збирає всі знайдені рядки з бази даних і повертає їх у вигляді списку: кортежів  
            except Exception as ex:
                logger_db_conn.error(f"Не вдалося виконати запит до: {self._name_table} . Детали: {ex}")         # logger з файлу ragistr_error
                self.error_zaputy = ex  # текст помилки передаємо на зовн код, щоб вивести в діалог вікні
                return []      # ПОВЕРТАЄМО ПОРОЖНІЙ СПИСОК ПРИ ПОМИЛЦІ ЗАПИТУ
    
    def execute_query_insert(self, query, params=None): # метод виконує запит до бд, типу INSERT/DELETE через try
        with DBConnector() as conn:    # conn — це об'єкт Connection або труба двері до бд
            if not conn:
                return False     # ПОВЕРТАЄМО ПОРОЖНІЙ СПИСОК, ЯКЩО НЕМАЄ З'ЄДНАННЯ
            try:     
                with conn.cursor() as cursor:    # Створюємо посередника між Python-кодом і базою даних і курсор буде гарант закрит після отрим даних
                    cursor.execute(query, params or ())    # Виконуємо запит через курсор, де params or () - перетворює None на порожній кортеж (), що робить виклик безпечним
                    conn.commit()              # Запиши зміни на диск назавжди 
                    return True
            except pyodbc.Error as ex:
                if conn:
                    conn.rollback()     #   відкатуємо транзакцію при помилці Бд
                # Этот блок ловить ошибку, которую пробросил THROW из SQL
                logger_db_conn.error(f" Помилка бд при виконанні запиту. Детали: {ex}")
                self.error_zaputy = ex  # текст помилки передаємо на зовн код, щоб вивести в діалог вікні
                return False    
            except Exception as ex:
                # Ловить помилки самого Python (наприклад, помилки логіки або типів)
                logger_db_conn.error(f"Не вдалося виконати запит до: {self._name_table} . Детали: {ex}")         # logger з файлу ragistr_error
                self.error_zaputy = ex  # текст помилки передаємо на зовн код, щоб вивести в діалог вікні
                return False

    def execute_manyquery(self, query, params):   # виконує МАСОВИЙ INSERT/UPDAT/DELETE через try, тобто коли маємо багато позицій і за раз вставляємо
        if not params:  # params - це список кортежів типу [(artuk, id), (artuk, id), ...] бо такий тип вимагає executemany
            return False
        with DBConnector() as conn:    # conn — це об'єкт Connection або труба двері до бд
            if not conn:
                return False     # ПОВЕРТАЄМО ПОРОЖНІЙ СПИСОК, ЯКЩО НЕМАЄ З'ЄДНАННЯ
            try:     
                with conn.cursor() as cursor:    # Створюємо посередника між Python-кодом і базою даних і курсор буде гарант закрит після отрим даних
                    cursor.executemany(query, params)    # Виконуємо запит через курсор, де params or () - перетворює None на порожній кортеж (), що робить виклик безпечним
                    conn.commit()              # Запиши зміни на диск назавжди 
                    return True
            except pyodbc.Error as ex:
                if conn:
                    conn.rollback()     #   відкатуємо транзакцію при помилці Бд
                # Этот блок ловить ошибку, которую пробросил THROW из SQL
                logger_db_conn.error(f" Помилка бд при виконанні масового запиту. Детали: {ex}")
                self.error_zaputy = ex  # текст помилки передаємо на зовн код, щоб вивести в діалог вікні
                return False    
            except Exception as ex:
                # Ловить помилки самого Python (наприклад, помилки логіки або типів)
                logger_db_conn.error(f"Не вдалося виконати масовий запит до: {self._name_table} . Детали: {ex}")         # logger з файлу ragistr_error
                self.error_zaputy = ex  # текст помилки передаємо на зовн код, щоб вивести в діалог вікні
                return False  

    def _get_target_table(self, table): # Допоміжний внутр. метод для вибору таблиці (якась нова передана таблиця або та що по дефолту)
        if table: #  Якщо передали назву якоїсь таблиці — беремо її
            return table
        else:  #  Якщо передали None, або нічого не передали то беремо ту, що в __init__ в конструкторі
            return  self._name_table

    def form_list_from_kort(self, list_kort_stovp): # Приводить список кортежів - назв стовпців таблиці до списку назв стовпців таблиці
                new_list = []                         
                for corteg in list_kort_stovp:
                    new_list.append(corteg[0])
                list_stovp_bez_pk = ", ".join(new_list)  # кінцевий варіант типу string list_stovp_bez_pk - готовий до вставки в бд 
                return list_stovp_bez_pk

    def get_name_all_stovpciv_table(self, table = None ):  # Отримуємо назви всіх стовпців в таблиці через звернення до системних таблиць sys
        target_table = self._get_target_table(table)
        query = f"SELECT name AS Column_Name FROM sys.columns WHERE object_id = OBJECT_ID('{target_table}');" 
        return self.execute_query(query)   

    def get_tag_nametable(self, table = None):    #  Зчитує всю таблицю за раз і вертає tag, table_name,.....
        target_table = self._get_target_table(table)  
        query = f"SELECT tag, table_name FROM {target_table}";  
        return self.execute_query(query)   # Виконуємо запит через курсор і передаємо tag, table_name  як кортеж 
    
    def get_display_ukrtext2(self, table = None, sel_tabl = None):   # Зчитує табл перекладів стовпців на укр, одним махом 
        target_table = self._get_target_table(table) 
        query = f"SELECT eng_namestovp, ukr_namestovp FROM {target_table} WHERE table_name =?";
        return self.execute_query(query, (sel_tabl,))   # повертає список кортежів типу[('назва_табл', 'eng_stovp', 'ukr_stovp'),.......і так до кінця таблиці 
    
    def get_all_stovp_bez_identity(self, table = None):  # Отримуємо назви всіх стовпців в таблиці крім тих, які з властив Identity id і foreign keys
        target_table = self._get_target_table(table)
        query = f"""SELECT T.ukr_namestovp, T.eng_namestovp, C.DATA_TYPE, COALESCE(C.CHARACTER_MAXIMUM_LENGTH, 
             COLUMNPROPERTY(OBJECT_ID(C.TABLE_SCHEMA + '.' + C.TABLE_NAME), C.COLUMN_NAME, 'precision')) as [Length] 
             FROM INFORMATION_SCHEMA.COLUMNS C LEFT JOIN [hardware].[Transl_stovpci2] T
             ON LOWER(C.COLUMN_NAME) = LOWER(T.eng_namestovp) AND LOWER(T.table_name) = LOWER('{target_table}')
             WHERE (C.TABLE_SCHEMA + '.' + C.TABLE_NAME) = '{target_table}'
             AND COLUMNPROPERTY(OBJECT_ID(C.TABLE_SCHEMA + '.' + C.TABLE_NAME), C.COLUMN_NAME, 'IsIdentity') = 0
             AND C.COLUMN_NAME NOT IN (
                 SELECT KCU.COLUMN_NAME FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE KCU
                 JOIN INFORMATION_SCHEMA.TABLE_CONSTRAINTS TC 
                 ON KCU.CONSTRAINT_NAME = TC.CONSTRAINT_NAME
                 AND KCU.TABLE_SCHEMA = TC.TABLE_SCHEMA
                 WHERE TC.CONSTRAINT_TYPE = 'FOREIGN KEY'
                 AND (TC.TABLE_SCHEMA + '.' + TC.TABLE_NAME) = '{target_table}');"""
        return self.execute_query(query)

    def get_all_stovpci_bez_primkey(self, table = None): # Отримуємо назви всіх стовпців в таблиці крім тиого що є primary key
        target_table = self._get_target_table(table)
        query = f"""SELECT c.name FROM sys.columns c
                    WHERE c.object_id = OBJECT_ID('{target_table}')
                    AND c.column_id NOT IN ( SELECT ic.column_id
                    FROM sys.indexes i INNER JOIN sys.index_columns ic 
                    ON i.object_id = ic.object_id AND i.index_id = ic.index_id
                    WHERE i.object_id = OBJECT_ID('{target_table}')
                    AND i.is_primary_key = 1);"""
        return self.execute_query(query)
        
    def get_stovpci_unique(self, table = None):  # Отримуємо назви всіх  стовпців на Укр в таблиці із властивістю UNIQUE але крім стовпця Primary key
        target_table = self._get_target_table(table)
        #query = f""" SELECT T.ukr_namestovp, c.name AS ColumnName, isc.DATA_TYPE AS DataType,
        query = f""" SELECT T.ukr_namestovp, isc.DATA_TYPE AS DataType,
            COALESCE(isc.CHARACTER_MAXIMUM_LENGTH, COLUMNPROPERTY(i.object_id, c.name, 'precision')) AS [Length]
            FROM sys.indexes i JOIN sys.index_columns ic 
            ON i.object_id = ic.object_id AND i.index_id = ic.index_id
            JOIN sys.columns c  
            ON ic.object_id = c.object_id AND ic.column_id = c.column_id
            JOIN INFORMATION_SCHEMA.COLUMNS isc
            ON OBJECT_ID(isc.TABLE_SCHEMA + '.' + isc.TABLE_NAME) = i.object_id
            AND isc.COLUMN_NAME = c.name
            LEFT JOIN [hardware].[Transl_stovpci2] T 
            ON LOWER(c.name) = LOWER(T.eng_namestovp) AND LOWER(T.table_name) = LOWER('{target_table}')
            WHERE i.object_id = OBJECT_ID('{target_table}')
            AND i.is_unique = 1 
            AND i.is_primary_key = 0  
            AND ic.is_included_column = 0;"""
        return self.execute_query(query)

    def get_stovpci_nonclindex(self, table = None): # Отримуємо назви всіх стовпців на Укр, що входять до складу nonclustered індексів в таблиці
        target_table = self._get_target_table(table)
        query =f"""SELECT T.ukr_namestovp, isc.DATA_TYPE AS DataType,
            COALESCE(isc.CHARACTER_MAXIMUM_LENGTH, COLUMNPROPERTY(i.object_id, c.name, 'precision')) AS [Length]
            FROM sys.indexes i JOIN sys.index_columns ic 
            ON i.object_id = ic.object_id AND i.index_id = ic.index_id
            JOIN sys.columns c 
            ON ic.object_id = c.object_id AND ic.column_id = c.column_id
            JOIN INFORMATION_SCHEMA.COLUMNS isc
            ON OBJECT_ID(isc.TABLE_SCHEMA + '.' + isc.TABLE_NAME) = i.object_id
            AND isc.COLUMN_NAME = c.name
            LEFT JOIN [hardware].[Transl_stovpci2] T 
            ON LOWER(c.name) = LOWER(T.eng_namestovp) AND LOWER(T.table_name) = LOWER('hardware.products')
            WHERE i.object_id = OBJECT_ID('hardware.products')
            AND i.type_desc = 'NONCLUSTERED'
            AND i.is_primary_key = 0       
            AND i.is_unique = 1            
            AND i.is_unique_constraint = 0  
            AND i.has_filter = 0           
            AND ic.is_included_column = 0 ;  """
        return self.execute_query(query)

    def get_only_nonclusindex(self, table = None):  # Отримуємо назви всіх стовпців на Укр, що входять до складу тільки  nonclustered індексів в таблиці і все
        target_table = self._get_target_table(table)
        query =f"""SELECT T.ukr_namestovp, isc.DATA_TYPE AS DataType,
            COALESCE(isc.CHARACTER_MAXIMUM_LENGTH, COLUMNPROPERTY(i.object_id, c.name, 'precision')) AS [Length]
            FROM sys.indexes i JOIN sys.index_columns ic 
            ON i.object_id = ic.object_id AND i.index_id = ic.index_id
            JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
            JOIN INFORMATION_SCHEMA.COLUMNS isc
            ON OBJECT_ID(isc.TABLE_SCHEMA + '.' + isc.TABLE_NAME) = i.object_id
            AND isc.COLUMN_NAME = c.name
            LEFT JOIN [hardware].[Transl_stovpci2] T 
            ON LOWER(c.name) = LOWER(T.eng_namestovp) AND LOWER(T.table_name) = LOWER('{target_table}')
            WHERE i.object_id = OBJECT_ID('{target_table}')
            AND i.type_desc = 'NONCLUSTERED'
            AND i.is_primary_key = 0        -- виключає Primary Key
            AND i.is_unique = 0             -- виключає і UNIQUE INDEX, і UNIQUE CONSTRAINT
            AND i.is_unique_constraint = 0  -- додаткова перевірка на UNIQUE CONSTRAINT
            AND i.has_filter = 0            -- виключає фільтровані індекси (WHERE ...), якщо потрібно
            AND ic.is_included_column = 0 ;"""
        return self.execute_query(query)
         
    def get_foreignkey(self, table = None):    # Отримуємо 1) - назву стовпця з властивістью Foreign key і 2) - назву стовпця на який 1 стовпець зсилається
        target_table = self._get_target_table(table)
        query = f"""SELECT COL_NAME(fc.parent_object_id, fc.parent_column_id) AS ColumnName,
                COL_NAME(fc.referenced_object_id, fc.referenced_column_id) AS ReferencedColumnName
                FROM sys.foreign_keys AS f INNER JOIN 
                sys.foreign_key_columns AS fc 
                ON f.object_id = fc.constraint_object_id
                WHERE f.parent_object_id = OBJECT_ID('{target_table}')
                ORDER BY ColumnName;  """ 
        return self.execute_query(query) 

    def get_all_stovp_bez_identity_datetime(self, table = None):  # Отримуємо назви всіх стовпців в таблиці крім тих, які з властив Identity id і datetime
        target_table = self._get_target_table(table) 
        query = f"""SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS 
                   WHERE (TABLE_SCHEMA + '.' + TABLE_NAME) = '{target_table}'
                       AND COLUMNPROPERTY(OBJECT_ID(TABLE_SCHEMA + '.' + TABLE_NAME), COLUMN_NAME, 'IsIdentity') = 0
                       AND DATA_TYPE NOT IN ('datetime', 'datetime2', 'timestamp')"""
        return self.execute_query(query) 
 
    def get_all_stovp_varchar(self, table = None):  # Видає назви всіх стовпців з типом даних varchar або nvarchar, використ join
        target_table = self._get_target_table(table) 
        query = f"""SELECT T.ukr_namestovp FROM INFORMATION_SCHEMA.COLUMNS C LEFT JOIN [hardware].[Transl_stovpci2] T
             ON LOWER(C.COLUMN_NAME) = LOWER(T.eng_namestovp) AND LOWER(T.table_name) = LOWER('{target_table}')
             WHERE (C.TABLE_SCHEMA + '.' + C.TABLE_NAME) = '{target_table}'
             AND C.DATA_TYPE IN ('varchar', 'nvarchar');"""
        return self.execute_query(query) 
    
    def get_neccess_stovpci_and_type(self, table = None):    # по назві таблиці вертає АНГЛ назви не всіх стовпців, їх тип і max кількість символів яка відведена для даного стовпця
        # Не всіх стовпців, тобто виключаємо 1) id з властив identity, 2) datetime, 3) Foreign Keys  
        target_table = self._get_target_table(table)
        query = f"""SELECT COLUMN_NAME, DATA_TYPE,  COALESCE(CHARACTER_MAXIMUM_LENGTH, 
          COLUMNPROPERTY(OBJECT_ID(TABLE_SCHEMA + '.' + TABLE_NAME), COLUMN_NAME, 'precision')) as [Length] FROM INFORMATION_SCHEMA.COLUMNS 
                   WHERE (TABLE_SCHEMA + '.' + TABLE_NAME) = '{target_table}'
                       AND COLUMNPROPERTY(OBJECT_ID(TABLE_SCHEMA + '.' + TABLE_NAME), COLUMN_NAME, 'IsIdentity') = 0
                       AND DATA_TYPE NOT IN ('datetime', 'datetime2', 'timestamp')
                       AND COLUMN_NAME NOT IN (
                            SELECT KCU.COLUMN_NAME FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE KCU
                               JOIN INFORMATION_SCHEMA.TABLE_CONSTRAINTS TC 
                               ON KCU.CONSTRAINT_NAME = TC.CONSTRAINT_NAME
                               AND KCU.TABLE_SCHEMA = TC.TABLE_SCHEMA
                               WHERE TC.CONSTRAINT_TYPE = 'FOREIGN KEY'
                               AND (TC.TABLE_SCHEMA + '.' + TC.TABLE_NAME) = '{target_table}'); """ 
        return self.execute_query(query)
    
    def get_neccess_stovpci_and_typejoin(self, table = None): # по назві таблиці вертає УКР назви не всіх стовпців, їх тип і max кількість символів яка відведена для даного стовпця
        # це той запит із join з таблицею перекладу назв стовпців на укр мову
        # Не всіх стовпців, тобто виключаємо 1) id з властив identity, 2) datetime, 3) Foreign Keys 
        target_table = self._get_target_table(table)
        query = f"""SELECT T.ukr_namestovp, C.DATA_TYPE, COALESCE(C.CHARACTER_MAXIMUM_LENGTH, 
             COLUMNPROPERTY(OBJECT_ID(C.TABLE_SCHEMA + '.' + C.TABLE_NAME), C.COLUMN_NAME, 'precision')) as [Length] 
             FROM INFORMATION_SCHEMA.COLUMNS C INNER JOIN [hardware].[Transl_stovpci2] T
             ON LOWER(C.COLUMN_NAME) = LOWER(T.eng_namestovp) AND LOWER(T.table_name) = LOWER('{target_table}')
             WHERE (C.TABLE_SCHEMA + '.' + C.TABLE_NAME) = '{target_table}'
             AND COLUMNPROPERTY(OBJECT_ID(C.TABLE_SCHEMA + '.' + C.TABLE_NAME), C.COLUMN_NAME, 'IsIdentity') = 0
             AND C.DATA_TYPE NOT IN ('datetime', 'datetime2', 'timestamp')
             AND C.COLUMN_NAME NOT IN (
                 SELECT KCU.COLUMN_NAME FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE KCU
                 JOIN INFORMATION_SCHEMA.TABLE_CONSTRAINTS TC 
                 ON KCU.CONSTRAINT_NAME = TC.CONSTRAINT_NAME
                 AND KCU.TABLE_SCHEMA = TC.TABLE_SCHEMA
                 WHERE TC.CONSTRAINT_TYPE = 'FOREIGN KEY'
                 AND (TC.TABLE_SCHEMA + '.' + TC.TABLE_NAME) = '{target_table}')
                 ORDER BY ORDINAL_POSITION;"""
        return self.execute_query(query)

    def get_neccess_stovpci_and_typejoin2(self, table = None): # по назві таблиці вертає УКР назви не всіх стовпців, їх тип і max кількість символів яка відведена для даного стовпця
         # це той запит із join з таблицею перекладу назв стовпців на укр мову
                # Не всіх стовпців, тобто виключаємо 1) id з властив identity, 2) datetime
        target_table = self._get_target_table(table)        
        query = f"""SELECT T.ukr_namestovp, C.DATA_TYPE, COALESCE(C.CHARACTER_MAXIMUM_LENGTH, 
                     COLUMNPROPERTY(OBJECT_ID(C.TABLE_SCHEMA + '.' + C.TABLE_NAME), C.COLUMN_NAME, 'precision')) as [Length] 
                     FROM INFORMATION_SCHEMA.COLUMNS C INNER JOIN [hardware].[Transl_stovpci2] T
                     ON LOWER(C.COLUMN_NAME) = LOWER(T.eng_namestovp) AND LOWER(T.table_name) = LOWER('{target_table}')
                     WHERE (C.TABLE_SCHEMA + '.' + C.TABLE_NAME) = '{target_table}'
                     AND COLUMNPROPERTY(OBJECT_ID(C.TABLE_SCHEMA + '.' + C.TABLE_NAME), C.COLUMN_NAME, 'IsIdentity') = 0
                     AND C.DATA_TYPE NOT IN ('datetime', 'datetime2', 'timestamp')
                     ORDER BY ORDINAL_POSITION;"""    
        return self.execute_query(query)                 
        
class ZaputuCategoriesDB(WorkDB):   # наслідує клас WorkDB і містить методи із запитами які стосуються категорій до бд
    def get_category_and_id(self, *args):    #  Отримуємо назви категорії товару і її id і її tag щоб знати яку таблицю використ: чи Process_det чи Memory_det, ...
        query = f"SELECT Catid, Catname, tag FROM {self._name_table} WHERE Parentid IS NULL;"
        return self.execute_query(query)  # звертаємося до методу класу WorkDB, щоб той повернув або cursor.fetchall() або []

    def get_subcategory_by_id(self, *args):  # Отримуємо назви підкатегорій товару за вказаним id, який летить в кошик args
        # Безпечно дістаємо cat_id. Якщо args порожній (наприклад, викликали вручну), ставимо None
        if args:
            id = args[0]
        else: id = None    # Якщо не передано аргументів то 
        if id is not None:  # Якщо ID передано, фільтруємо підкатегорії по Parentid
            query = f"SELECT Catid, Catname FROM {self._name_table} WHERE Parentid = ?;"
            return self.execute_query(query, id) # передаємо cat_id як параметр запиту
        else:  #  якщо чомусь ID не прийшов, повертаємо порожній список, щоб не було помилки
            return []

class ZaputuProductDB(WorkDB):  # наслідує клас WorkDB і містить методи із запитами які виводять дані про продукт із двох таблиць JOIN  
    # Цей метод виводить всі характеристики продукта з двох таблиць WHERE за вибраною підкатегорією в sub випадаючому списку:
    def get_product_details(self, all_columns, depend_table, cortege_fk_prim_key, cortege_fk_prim_key_where, sub_cat_id):
        query = f"""SELECT {all_columns} FROM {self._name_table} AS m INNER JOIN 
               {depend_table} AS d ON m.{cortege_fk_prim_key[0][1]} = d.{cortege_fk_prim_key[0][0]} 
                WHERE m.{cortege_fk_prim_key_where[0][0]} = ?;"""
        return self.execute_query(query, (sub_cat_id,))

    # виводить короткі дані про продукт в залежності від підкатегорії яку обрав користув в випадаючому списку
    def get_product_short_detail(self, *args):
        # Безпечно дістаємо cat_id. Якщо args порожній (наприклад, викликали вручну), ставимо None
        if args:
            id = args[0]
        else: id = None    
        if id is not None:  # Якщо ID передано,
            query = f"""SELECT [Prodid], [Nazva_tov] FROM {self._name_table} WHERE [Category_catid] = ?;"""
            return self.execute_query(query, (id,))
        else:  #  якщо чомусь ID не прийшов, повертаємо порожній список, щоб не було помилки
            return []
    
    def get_artuk_zartuk(self, *args): # виводить артикул, зовн_артикул
        if args:
           id = args[0]  
        else: id = None     # Якщо аргументів нема то і нема id
        if id:  # Якщо ID передано, тобто ID існує   
            query = f"""SELECT [Artukyl], [ZArtukyl] FROM {self._name_table} WHERE [Prodid] = ?;"""
            result = self.execute_onequery(query, (id,))
            if result is None or len(result) < 2: # якщо result немає або довжина < за 2 елемети
                return (None, None)
            return result
        else: # ID немає
            return (None, None)
        
    # Цей метод виводить всі характеристики продукта з двох таблиць згідно тексту який ввів користув в полі пошуку Search
    def get_product_details_by_search(self, all_columns, depend_table, cortege_fk_prim_key, query_text, eng_criteria):
        query = f"""SELECT {all_columns} FROM {self._name_table} AS m INNER JOIN 
                    {depend_table} AS d ON m.{cortege_fk_prim_key[0][1]} = d.{cortege_fk_prim_key[0][0]} 
                     WHERE m.{eng_criteria} LIKE ?;"""
        param = f"%{query_text}%"  # захист від SQL Injection
        return self.execute_query(query, (param,))
    
    def insert_in_tables(self, depend_tabl, list_stovp_bezid_maintabl, list_stovp_deptabl, kilk_stovp_main_tabl, kilk_stovp_depend_tabl, params):
        query = f"""SET NOCOUNT ON;  -- <--- без цього коду Python не сприймає ошибки через THROW
                        BEGIN TRY
                           BEGIN TRANSACTION; 
                               DECLARE @Tablinsid TABLE (InsId INT);
                               DECLARE @LastInsId INT; 
                               INSERT INTO {self._name_table} ({list_stovp_bezid_maintabl}) 
                               OUTPUT INSERTED.Prodid INTO @Tablinsid
                                  VALUES ({', '.join(['?'] * kilk_stovp_main_tabl)});
                               SELECT @LastInsId = InsId FROM @Tablinsid;
                               INSERT INTO {depend_tabl} ({list_stovp_deptabl}) 
                                  VALUES (@LastInsId, {', '.join(['?'] * kilk_stovp_depend_tabl)});
                           COMMIT TRANSACTION;
                        END TRY
                        BEGIN CATCH
                           IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
                            THROW;     -- <--- ОБЯЗАТЕЛЬНО: перерве виконання і пробрасывает ошибку в Python
                        END CATCH"""
        return self.execute_query_insert(query, params)

    def select_all_id(self):  # Витягаємо всі id, наразі я використовува для вставки ZArtukyl 
        query = f"SELECT prodid FROM {self._name_table} ORDER BY prodid"   
        return self.execute_query(query)   #  Повертає список кортежів ids

    def update_zartukyl(self, artuk_id):  # Масово Вставляє/Оновлює ZArtukyls
        query = f"UPDATE {self._name_table} SET ZArtukyl = ? WHERE prodid = ?"
        return self.execute_manyquery(query, artuk_id)
      
class ZaputuTypepoint(WorkDB):   # наслідує клас WorkDB і містить методи із запитами для типів складів/магазинів/цін і для контрагентів до бд
    def get_type_points(self, id_col, name_col, filtr_kogo_pokaz=""):       # Викор для зчитування довідників одним запитом цілу таблицю
        query = f"SELECT [{id_col}], [{name_col}] FROM {self._name_table} {filtr_kogo_pokaz} ORDER BY [{name_col}];" # де filtr_kogo_pokaz - це необовязковий SQL додаток
        return self.execute_query(query) #  Повертає пару (ID, Назва) для будь-якої таблиці.

class ZaputuSkladu(WorkDB):   # наслідує клас WorkDB і містить методи із запитами які виводять дані про назви складів і їх адреси
    def insert_in_tables(self, list_stovp_bez_id, kilk_stovp, params):     # метод додавання нової позиції складу/магазину
        query = f"""INSERT INTO {self._name_table} ({list_stovp_bez_id}) VALUES ({', '.join(['?'] * kilk_stovp)});"""
        return self.execute_query_insert(query, params)

    #  виводить дані про склади/магазини в залежності від типу точки яку обрав користувач в випад списку
    def get_sklad_details_by_categ(self, all_columns, id):
                query = f"""SELECT {all_columns} FROM {self._name_table} WHERE [Typeid] = ?;"""
                return self.execute_query(query, (id,))

    #  виводить короткі дані про склади/магазини в залежності від типу точки яку обрав користувач в випад списку
    def get_sklad_short_details_by_categ(self, id=None): # id = None щоб програма не падала при старті
                query = f"""SELECT [Locid], [Name] FROM {self._name_table} WHERE [Typeid] = ?;"""
                return self.execute_query(query, (id,))
    
    
    # Цей метод виводить всі характеристики складу згідно тексту який ввів користув в полі пошуку Search
    def get_sklad_details_by_search(self, all_columns, query_text, eng_criteria):
            query = f"""SELECT {all_columns} FROM {self._name_table} WHERE {eng_criteria} LIKE ?;"""
            param = f"%{query_text}%"  # захист від SQL Injection
            return self.execute_query(query, (param,))

class ZaputuAgentu(WorkDB): # наслідує клас WorkDB і містить методи із запитами які виводять дані про назви контагентів і їх адреси, телеф     
    def insert_in_tables(self, list_stovp_bez_id, kilk_stovp, params):     # метод додавання нового контрагента
        query = f"""INSERT INTO {self._name_table} ({list_stovp_bez_id}) VALUES ({', '.join(['?'] * kilk_stovp)});"""
        return self.execute_query_insert(query, params)
    
        #  виводить дані про агента в залежності від його типу яку обрав користувач в випад списку
    def get_agent_details_by_categ(self, all_columns, id):
        query = f"""SELECT {all_columns} FROM {self._name_table} WHERE [Roleid] = ?;"""
        return self.execute_query(query, (id,))

        #  виводить короткі дані про агента в залежності від його типу яку обрав користувач в випад списку
    def get_agent_short_details_by_categ(self, id=None):
        query = f"""SELECT [Contid], [Agentname] + '_' + [Edprou] FROM {self._name_table} WHERE [Roleid] = ?;"""
        return self.execute_query(query, (id,))
    
        # Цей метод виводить всі характеристики агента згідно тексту який ввів користув в полі пошуку Search
    def get_agent_details_by_search(self, all_columns, query_text, eng_criteria):
        query = f"""SELECT {all_columns} FROM {self._name_table} WHERE {eng_criteria} LIKE ?;"""
        param = f"%{query_text}%"  # захист від SQL Injection
        return self.execute_query(query, (param,))

class ZaputuNakladna(WorkDB): # наслідує клас WorkDB і містить методи із запитами які
    def insert_in_tables(self, list_stovp_bez_pk_shapk, list_stovp_bez_pk_det, kilk_stovp, params, kilk_radk, sec_tabl):
        query =f"""SET NOCOUNT ON; 
            DECLARE @Tablinsid TABLE (NomerNakl INT); 
            DECLARE @Insid INT;
            INSERT INTO {self._name_table} ({list_stovp_bez_pk_shapk})
            OUTPUT INSERTED.Naklid INTO @Tablinsid 
            VALUES ({', '.join(['?'] * kilk_stovp)});
            SELECT @Insid = NomerNakl FROM @Tablinsid;
            INSERT INTO {sec_tabl} ({list_stovp_bez_pk_det})
            VALUES {', '.join(['(@Insid, ?, ?, ?, ?)'] * kilk_radk)}"""
        return self.execute_query_insert(query, params)

   