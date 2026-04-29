import json
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

class ExpenseTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("Expense Tracker - Личный трекер расходов")
        self.root.geometry("900x600")

        # Данные
        self.expenses = []
        self.next_id = 1
        self.filename = "expenses.json"

        # Категории
        self.categories = ["Еда", "Транспорт", "Развлечения", "Здоровье", "Другое"]
        self.load_data()

        # Создание интерфейса
        self.create_widgets()

        # Заполнение таблицы
        self.update_table()

    # ==================== Работа с JSON ====================
    def load_data(self):
        """Загрузка расходов из JSON-файла"""
        if os.path.exists(self.filename):
            try:
                with open(self.filename, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.expenses = data.get("expenses", [])
                    self.next_id = data.get("next_id", 1)
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить данные:\n{e}")
                self.expenses = []

    def save_data(self):
        """Сохранение расходов в JSON-файл"""
        data = {
            "expenses": self.expenses,
            "next_id": self.next_id
        }
        try:
            with open(self.filename, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить данные:\n{e}")

    # ==================== Валидация ввода ====================
    @staticmethod
    def validate_amount(amount_str):
        """Проверка, что сумма – положительное число"""
        try:
            amount = float(amount_str)
            if amount > 0:
                return True, amount
            else:
                return False, None
        except ValueError:
            return False, None

    @staticmethod
    def validate_date(date_str):
        """Проверка формата даты ГГГГ-ММ-ДД"""
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    # ==================== Добавление расхода ====================
    def add_expense(self):
        """Добавление новой записи из полей ввода"""
        amount_str = self.entry_amount.get().strip()
        category = self.combo_category.get()
        date_str = self.entry_date.get().strip()

        # Валидация
        valid_amount, amount = self.validate_amount(amount_str)
        if not valid_amount:
            messagebox.showerror("Ошибка", "Сумма должна быть положительным числом.")
            return
        if not self.validate_date(date_str):
            messagebox.showerror("Ошибка", "Дата должна быть в формате ГГГГ-ММ-ДД")
            return

        # Создание записи
        expense = {
            "id": self.next_id,
            "amount": amount,
            "category": category,
            "date": date_str
        }
        self.expenses.append(expense)
        self.next_id += 1

        # Очистка полей
        self.entry_amount.delete(0, tk.END)
        self.entry_date.delete(0, tk.END)
        self.combo_category.set(self.categories[0])

        # Сохранение и обновление таблицы
        self.save_data()
        self.apply_filter()  # обновляем таблицу с учётом текущих фильтров

    # ==================== Удаление расхода ====================
    def delete_expense(self):
        """Удаление выбранной записи из таблицы"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите запись для удаления.")
            return
        # Получаем ID расхода
        item = self.tree.item(selected[0])
        expense_id = item["values"][0]  # ID в первом столбце
        # Удаляем из списка
        self.expenses = [e for e in self.expenses if e["id"] != expense_id]
        # Сохраняем и обновляем
        self.save_data()
        self.apply_filter()

    # ==================== Фильтрация ====================
    def apply_filter(self):
        """Применяет фильтры по категории и диапазону дат, обновляет таблицу"""
        filter_category = self.filter_combo_category.get()
        from_date = self.filter_entry_from.get().strip()
        to_date = self.filter_entry_to.get().strip()

        filtered = self.expenses[:]

        # Фильтр по категории (если не "Все")
        if filter_category != "Все":
            filtered = [e for e in filtered if e["category"] == filter_category]

        # Фильтр по диапазону дат
        if from_date:
            if self.validate_date(from_date):
                filtered = [e for e in filtered if e["date"] >= from_date]
            else:
                messagebox.showerror("Ошибка", "Неверный формат даты 'от' фильтра")
                return
        if to_date:
            if self.validate_date(to_date):
                filtered = [e for e in filtered if e["date"] <= to_date]
            else:
                messagebox.showerror("Ошибка", "Неверный формат даты 'до' фильтра")
                return

        self.display_table(filtered)

    def reset_filter(self):
        """Сбрасывает фильтры и показывает все расходы"""
        self.filter_combo_category.set("Все")
        self.filter_entry_from.delete(0, tk.END)
        self.filter_entry_to.delete(0, tk.END)
        self.display_table(self.expenses)

    # ==================== Отображение таблицы ====================
    def update_table(self):
        """Обновляет таблицу данными (без дополнительной фильтрации)"""
        self.display_table(self.expenses)

    def display_table(self, expenses_list):
        """Заполняет Treeview переданным списком расходов"""
        # Очистка таблицы
        for row in self.tree.get_children():
            self.tree.delete(row)

        for exp in expenses_list:
            self.tree.insert("", tk.END, values=(
                exp["id"],
                f"{exp['amount']:.2f}",
                exp["category"],
                exp["date"]
            ))

    # ==================== Подсчёт суммы за период ====================
    def calculate_sum_for_period(self):
        """Вычисляет сумму расходов за указанный период и показывает в label"""
        from_date = self.sum_entry_from.get().strip()
        to_date = self.sum_entry_to.get().strip()

        total = 0.0
        for exp in self.expenses:
            # Проверка даты
            if from_date and exp["date"] < from_date:
                continue
            if to_date and exp["date"] > to_date:
                continue
            total += exp["amount"]

        self.sum_label_result.config(text=f"Сумма за период: {total:.2f} руб.")

    # ==================== Создание интерфейса ====================
    def create_widgets(self):
        # --- Панель добавления расхода ---
        frame_add = ttk.LabelFrame(self.root, text="Добавить расход", padding=10)
        frame_add.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(frame_add, text="Сумма:").grid(row=0, column=0, padx=5, pady=5)
        self.entry_amount = ttk.Entry(frame_add, width=15)
        self.entry_amount.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame_add, text="Категория:").grid(row=0, column=2, padx=5, pady=5)
        self.combo_category = ttk.Combobox(frame_add, values=self.categories, width=12)
        self.combo_category.set(self.categories[0])
        self.combo_category.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(frame_add, text="Дата (ГГГГ-ММ-ДД):").grid(row=0, column=4, padx=5, pady=5)
        self.entry_date = ttk.Entry(frame_add, width=12)
        self.entry_date.grid(row=0, column=5, padx=5, pady=5)

        btn_add = ttk.Button(frame_add, text="Добавить расход", command=self.add_expense)
        btn_add.grid(row=0, column=6, padx=10, pady=5)

        btn_delete = ttk.Button(frame_add, text="Удалить выбранное", command=self.delete_expense)
        btn_delete.grid(row=0, column=7, padx=5, pady=5)

        # --- Таблица расходов ---
        frame_table = ttk.LabelFrame(self.root, text="Все расходы", padding=10)
        frame_table.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("ID", "Сумма", "Категория", "Дата")
        self.tree = ttk.Treeview(frame_table, columns=columns, show="headings")
        self.tree.heading("ID", text="ID")
        self.tree.heading("Сумма", text="Сумма")
        self.tree.heading("Категория", text="Категория")
        self.tree.heading("Дата", text="Дата")
        self.tree.column("ID", width=50)
        self.tree.column("Сумма", width=100)
        self.tree.column("Категория", width=120)
        self.tree.column("Дата", width=100)

        scrollbar = ttk.Scrollbar(frame_table, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # --- Панель фильтрации ---
        frame_filter = ttk.LabelFrame(self.root, text="Фильтрация", padding=10)
        frame_filter.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(frame_filter, text="Категория:").grid(row=0, column=0, padx=5, pady=5)
        self.filter_combo_category = ttk.Combobox(frame_filter, values=["Все"] + self.categories, width=12)
        self.filter_combo_category.set("Все")
        self.filter_combo_category.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame_filter, text="Дата от:").grid(row=0, column=2, padx=5, pady=5)
        self.filter_entry_from = ttk.Entry(frame_filter, width=12)
        self.filter_entry_from.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(frame_filter, text="Дата до:").grid(row=0, column=4, padx=5, pady=5)
        self.filter_entry_to = ttk.Entry(frame_filter, width=12)
        self.filter_entry_to.grid(row=0, column=5, padx=5, pady=5)

        btn_filter = ttk.Button(frame_filter, text="Применить фильтр", command=self.apply_filter)
        btn_filter.grid(row=0, column=6, padx=5, pady=5)

        btn_reset = ttk.Button(frame_filter, text="Сбросить фильтр", command=self.reset_filter)
        btn_reset.grid(row=0, column=7, padx=5, pady=5)

        # --- Панель подсчёта суммы за период ---
        frame_sum = ttk.LabelFrame(self.root, text="Подсчёт суммы за период", padding=10)
        frame_sum.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(frame_sum, text="Период от:").grid(row=0, column=0, padx=5, pady=5)
        self.sum_entry_from = ttk.Entry(frame_sum, width=12)
        self.sum_entry_from.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame_sum, text="Период до:").grid(row=0, column=2, padx=5, pady=5)
        self.sum_entry_to = ttk.Entry(frame_sum, width=12)
        self.sum_entry_to.grid(row=0, column=3, padx=5, pady=5)

        btn_calc = ttk.Button(frame_sum, text="Рассчитать сумму", command=self.calculate_sum_for_period)
        btn_calc.grid(row=0, column=4, padx=5, pady=5)

        self.sum_label_result = ttk.Label(frame_sum, text="Сумма за период: 0.00 руб.", font=("Arial", 10, "bold"))
        self.sum_label_result.grid(row=0, column=5, padx=20, pady=5)

# ==================== Запуск приложения ====================
if __name__ == "__main__":
    root = tk.Tk()
    app = ExpenseTracker(root)
    root.mainloop()