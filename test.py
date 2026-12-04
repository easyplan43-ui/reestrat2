class Person:
    def __init__(self, first_name, last_name):
        self.first_name = first_name
        self.last_name = last_name

    @property # маскуємо метод під звичайну зміну класу
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @full_name.setter  # дозволяємо змінювати full_name через знак "=" (ЗАПИС)
    def full_name(self, new_full_name):
        name, surname = new_full_name.split()  # розбиваємо рядок на 2 слова по пробілу
        self.first_name = name
        self.last_name = surname



# --- ПРАКТИКА ---
user = Person("Іван", "Франко")

# 1. Викликаємо метод БЕЗ дужок, ніби це звичайна змінна!
print(user.full_name)  # Виведе: Іван Франко

# 2. Змінюємо ім'я — full_name оновиться самостійно
user.first_name = "Петро"
print(user.full_name) 

user.full_name = "Іво Бобол"
print(user.first_name)