import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QScrollArea, QSizePolicy, QFormLayout, QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import pyqtSignal

# --- 1. Допоміжні заглушки для ваших зовнішніх класів ---
class InputValidator:
    @staticmethod
    def check_entered_data(pole, datatype, size):
        # Тут ваша логіка валідації (наприклад, QRegularExpressionValidator)
        if size:
            pole.setMaxLength(size)

class CheckBoxManager(QWidget): pass
class VupadSpusokManager(QWidget): pass

# --- 2. Ваш клас FormaVvody (з доданими відсутніми методами для запуску) ---
class FormaVvody(QWidget):
    signal_dict = pyqtSignal(dict)

    def __init__(self): 
        super().__init__()
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.prokrytka = QScrollArea()
        self.prokrytka.setWidgetResizable(True)
        self.prokrytka.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.forma_vvody = QWidget()
        self.text_forma_vvody = QFormLayout(self.forma_vvody)
        self.prokrytka.setWidget(self.forma_vvody)
        self.layout.addWidget(self.prokrytka, 1)
        self.dict_input = {}

    def create_pidkazku_placehold(self, datatype, size):
        if size:
            return f"Введіть значення (макс. {size} симв.)"
        return "Введіть значення"

    def receive_users_data_check_empty(self):
        result = {}
        for key, widget in self.dict_input.items():
            if isinstance(widget, QLineEdit):
                text = widget.text().strip()
                if not text:
                    QMessageBox.warning(self, "Помилка", f"Заповніть поле '{key}'!")
                    return None
                result[key] = text
        return result
         
    def setup_form(self, diction, ext_widgets=None):
        if ext_widgets is None:
            ext_widgets = {}
       
        while self.text_forma_vvody.count():
            item = self.text_forma_vvody.takeAt(0)
            widget = item.widget()
            if widget:
                if widget in ext_widgets.values():
                    widget.setParent(None)
                else:
                    widget.deleteLater()
        
        self.dict_input = {}
        for key, inner_dict in diction.items():
            if key in ext_widgets:
                pole_vvody = ext_widgets[key]
            else:
                datatype = inner_dict.get('type')
                size = inner_dict.get('size')
                pidkazka = self.create_pidkazku_placehold(datatype, size)
                pole_vvody = QLineEdit()
                pole_vvody.setPlaceholderText(pidkazka)
                InputValidator.check_entered_data(pole_vvody, datatype, size)
            
            if isinstance(pole_vvody, CheckBoxManager):
                self.text_forma_vvody.addRow("", pole_vvody)
            else:
                self.text_forma_vvody.addRow(f"{key}:", pole_vvody)
            self.dict_input[key] = pole_vvody
                          
        self.btn = QPushButton("Внести")
        self.btn.setFixedWidth(120)
        self.btn.clicked.connect(self.obrobka_press_btn)
        self.text_forma_vvody.addRow("", self.btn)
       
    def obrobka_press_btn(self):
        users_data = self.receive_users_data_check_empty()
        if users_data is None:
            return
        self.signal_dict.emit(users_data)
        for name, field in self.dict_input.items():
            if isinstance(field, VupadSpusokManager):
                pass
            elif isinstance(field, CheckBoxManager): 
                field.setChecked(True)
            elif isinstance(field, QLineEdit) and field.isReadOnly():
                continue    
            else:
                field.clear()


# --- 3. ПРИКЛАД ВИКОРИСТАННЯ У ГОЛОВНОМУ ВІКНІ ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Додавання контрагента")
        self.resize(400, 250)

        # 1. Створюємо екземпляр вашої форми
        self.forma = FormaVvody()
        self.setCentralWidget(self.forma)

        # 2. Підписуємося на сигнал, щоб отримати дані після натискання "Внести"
        self.forma.signal_dict.connect(self.on_data_received)

        # 3. Описуємо структуру наших 4 полів (у форматі, який очікує ваш код)
        fields_config = {
            "Ім'я": {
                "name": "FirstName", 
                "type": "varchar", 
                "size": 50
            },
            "Адреса": {
                "name": "Address", 
                "type": "varchar", 
                "size": 150
            },
            "Телефон": {
                "name": "Phone", 
                "type": "varchar", 
                "size": 15
            },
            "ЄДРПОУ": {
                "name": "EDRPOU", 
                "type": "int",      # або 'varchar', залежно від того, як працює ваш InputValidator
                "size": 8           # стандартна довжина коду ЄДРПОУ для юросіб
            }
        }

        # 4. Будуємо форму
        self.forma.setup_form(fields_config)

    def on_data_received(self, data: dict):
        # Цей метод спрацює автоматично, коли користувач заповнить форму і натисне "Внести"
        print("Отримано дані з форми:", data)
        QMessageBox.information(self, "Успіх", f"Дані успішно зібрано:\n{data}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
