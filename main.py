import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import random
import traceback


COLORS = {
    "bg_main": "#F0F2F5",       # Фон окна
    "bg_table": "#FFFFFF",      # Фон белых строк
    "bg_table_alt": "#E1E4E8",  # Фон серых строк (четкий контраст)
    "header_bg": "#2C3E50",     # Шапка таблицы
    "header_fg": "#FFFFFF",     # Текст шапки
    "accent": "#3498DB",        # Цвет выделения
    "success": "#27AE60",       # Зеленый
    "warning": "#F39C12",       # Оранжевый
    "danger": "#E74C3C",        # Красный
    "text": "#2C3E50"           # Цвет текста
}

FONT_MAIN = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
DB_FILE = "employees_db.json"

class EmployeeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Управление персоналом")
        self.root.geometry("1100x650")
        self.root.configure(bg=COLORS["bg_main"])

        self.employees = []
        self.columns_map = {
            "name": "ФИО сотрудника",
            "department": "Подразделение",
            "position": "Должность",
            "salary": "Оклад"
        }

        
        style = ttk.Style()
        style.theme_use('clam')

        
        style.configure("Treeview.Heading", 
                        font=("Segoe UI", 11, "bold"),
                        background=COLORS["header_bg"],
                        foreground=COLORS["header_fg"],
                        relief="flat")
        
        
        style.configure("Treeview", 
                        font=FONT_MAIN,
                        rowheight=35,
                        fieldbackground=COLORS["bg_table"],
                        borderwidth=0)
        
        
        style.map("Treeview", background=[('selected', COLORS["accent"])])

        
        control_frame = tk.Frame(root, bg=COLORS["bg_main"], pady=15, padx=15)
        control_frame.pack(fill=tk.X)

        
        btn_frame = tk.Frame(control_frame, bg=COLORS["bg_main"])
        btn_frame.pack(side=tk.LEFT)
        
        self.create_button(btn_frame, "✚ Добавить", COLORS["success"], self.add_employee)
        self.create_button(btn_frame, "✎ Изменить", COLORS["warning"], self.edit_employee)
        self.create_button(btn_frame, "✖ Удалить", COLORS["danger"], self.delete_employee)

        
        filter_frame = tk.Frame(control_frame, bg=COLORS["bg_main"])
        filter_frame.pack(side=tk.RIGHT)
        
        tk.Label(filter_frame, text="Фильтрация:", font=FONT_BOLD, bg=COLORS["bg_main"], fg=COLORS["text"]).pack(side=tk.LEFT, padx=5)
        
        self.filter_var = tk.StringVar()
        self.filter_combo = ttk.Combobox(filter_frame, textvariable=self.filter_var, state="readonly", font=FONT_MAIN, width=20)
        self.filter_combo.pack(side=tk.LEFT)
        self.filter_combo.bind("<<ComboboxSelected>>", self.on_filter_change)

        
        table_frame = tk.Frame(root, bg="white", bd=1, relief="solid")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

        columns = ("name", "department", "position", "salary")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        
        for col_id, title in self.columns_map.items():
            self.tree.heading(col_id, text=title, command=lambda c=col_id: self.sort_column(c, False))

        self.tree.column("name", width=300)
        self.tree.column("department", width=200)
        self.tree.column("position", width=200)
        self.tree.column("salary", width=120, anchor="e")

        
        self.tree.tag_configure("oddrow", background=COLORS["bg_table"])
        self.tree.tag_configure("evenrow", background=COLORS["bg_table_alt"])

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        
        self.status_bar = tk.Label(root, text="Система готова", bd=1, relief=tk.SUNKEN, anchor=tk.W, bg="#E0E0E0", font=("Segoe UI", 9))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        
        self.load_data()
        self.update_filter_options()
        self.filter_combo.set("Все отделы")
        self.refresh_table()

    
    def create_button(self, parent, text, color, command):
        btn = tk.Button(parent, text=text, bg=color, fg="white", 
                        font=("Segoe UI", 10, "bold"),
                        activebackground=color,
                        activeforeground="white",
                        relief="flat", padx=15, pady=5, cursor="hand2", command=command)
        btn.pack(side=tk.LEFT, padx=5)
        
        def on_enter(e):
            darker = self.adjust_color_brightness(color, 0.85)
            btn['bg'] = darker
            btn['activebackground'] = darker 

        def on_leave(e):
            btn['bg'] = color
            btn['activebackground'] = color

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    def adjust_color_brightness(self, color_hex, factor):
        r, g, b = int(color_hex[1:3], 16), int(color_hex[3:5], 16), int(color_hex[5:7], 16)
        r = max(0, min(255, int(r * factor)))
        g = max(0, min(255, int(g * factor)))
        b = max(0, min(255, int(b * factor)))
        return f"#{r:02x}{g:02x}{b:02x}"

    
    def load_data(self):
        if os.path.exists(DB_FILE):
            try:
                with open(DB_FILE, "r", encoding="utf-8") as f:
                    self.employees = json.load(f)
            except:
                self.employees = []
        else:
            self.generate_test_data()
            self.save_data()

    def generate_test_data(self):
        departments = {
            "IT Департамент": ["Backend Разработчик", "Frontend Разработчик", "DevOps", "QA Инженер"],
            "Финансы": ["Бухгалтер", "Финансовый аналитик", "Экономист"],
            "Продажи": ["Менеджер", "Аккаунт-менеджер", "РОП"],
            "HR": ["HR-менеджер", "Рекрутер"]
        }
        last_names = ["Иванов(а)", "Петров(а)", "Сидоров(а)", "Смирнов(а)", "Кузнецов(а)", "Попов(а)", "Васильев(а)"]
        first_names = ["Александр", "Мария", "Дмитрий", "Елена", "Сергей", "Анна", "Андрей", "Ольга"]
        
        self.employees = []
        for dept, positions in departments.items():
            for _ in range(10):
                self.employees.append({
                    "name": f"{random.choice(last_names)} {random.choice(first_names)}",
                    "department": dept,
                    "position": random.choice(positions),
                    "salary": random.randint(50, 200) * 1000
                })
        self.employees.sort(key=lambda x: x["name"])

    def save_data(self):
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(self.employees, f, ensure_ascii=False, indent=4)

    def get_all_departments(self):
        return sorted(list(set(e.get("department", "") for e in self.employees)))

    def update_filter_options(self):
        self.filter_combo['values'] = ["Все отделы"] + self.get_all_departments()

    def on_filter_change(self, event):
        self.refresh_table()

    def refresh_table(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        
        selected_dept = self.filter_var.get()
        count = 0 
        
        for emp in self.employees:
            dept = emp.get("department", "Нет отдела")
            
            
            if selected_dept == "Все отделы" or dept == selected_dept:
                
                tag = "evenrow" if count % 2 == 0 else "oddrow"
                
                self.tree.insert("", tk.END, values=(
                    emp.get("name", ""), 
                    dept, 
                    emp.get("position", ""), 
                    f"{emp.get('salary', 0):,} ₽".replace(",", " ")
                ), tags=(tag,))
                count += 1
        
        self.status_bar.config(text=f"Всего сотрудников: {count} | Файл базы: {DB_FILE}")

    def sort_column(self, col, reverse):
        for c_id, title in self.columns_map.items():
            self.tree.heading(c_id, text=title)
        
        try:
            if col == "salary":
                self.employees.sort(key=lambda x: int(x.get(col, 0)), reverse=reverse)
            else:
                self.employees.sort(key=lambda x: x.get(col, "").lower(), reverse=reverse)
        except: pass
        
        arrow = " ▼" if reverse else " ▲"
        self.tree.heading(col, text=self.columns_map[col] + arrow, command=lambda: self.sort_column(col, not reverse))
        self.refresh_table()

   
    def add_employee(self):
        dialog = EmployeeDialog(self.root, "Новый сотрудник", existing_depts=self.get_all_departments())
        self.root.wait_window(dialog.top)
        if dialog.result:
            self.employees.append(dialog.result)
            self.save_data()
            self.update_filter_options()
            self.refresh_table()

    def edit_employee(self):
        selected = self.tree.selection()
        if not selected: return
        values = self.tree.item(selected[0])['values']
        idx = -1
        for i, emp in enumerate(self.employees):
            if emp.get('name') == values[0]:
                idx = i; break
        if idx != -1:
            dialog = EmployeeDialog(self.root, "Редактирование", self.employees[idx], self.get_all_departments())
            self.root.wait_window(dialog.top)
            if dialog.result:
                self.employees[idx] = dialog.result
                self.save_data()
                self.update_filter_options()
                self.refresh_table()

    def delete_employee(self):
        selected = self.tree.selection()
        if not selected: return
        name = self.tree.item(selected[0])['values'][0]
        if messagebox.askyesno("Удаление", f"Удалить сотрудника:\n{name}?"):
            self.employees = [e for e in self.employees if e.get('name') != name]
            self.save_data()
            self.refresh_table()

class EmployeeDialog:
    def __init__(self, parent, title, data=None, existing_depts=None):
        self.top = tk.Toplevel(parent)
        self.top.title(title)
        self.top.geometry("400x380")
        self.top.configure(bg=COLORS["bg_main"])
        self.result = None
        
        self.create_lbl("ФИО:")
        self.entry_name = ttk.Entry(self.top, font=FONT_MAIN); self.entry_name.pack(fill=tk.X, padx=20)
        
        self.create_lbl("Отдел (выберите или введите):")
        self.combo_dept = ttk.Combobox(self.top, values=existing_depts or [], font=FONT_MAIN)
        self.combo_dept.pack(fill=tk.X, padx=20)
        
        self.create_lbl("Должность:")
        self.entry_pos = ttk.Entry(self.top, font=FONT_MAIN); self.entry_pos.pack(fill=tk.X, padx=20)
        
        self.create_lbl("Оклад (₽):")
        self.entry_sal = ttk.Entry(self.top, font=FONT_MAIN); self.entry_sal.pack(fill=tk.X, padx=20)

        if data:
            self.entry_name.insert(0, data.get('name', ''))
            self.combo_dept.set(data.get('department', ''))
            self.entry_pos.insert(0, data.get('position', ''))
            self.entry_sal.insert(0, str(data.get('salary', 0)))

        tk.Button(self.top, text="Сохранить", bg=COLORS["success"], fg="white", font=FONT_BOLD, 
                  activebackground=COLORS["success"], activeforeground="white",
                  command=self.on_save).pack(pady=25)

    def create_lbl(self, text):
        tk.Label(self.top, text=text, bg=COLORS["bg_main"], font=FONT_MAIN, anchor="w").pack(fill=tk.X, padx=20, pady=(10,0))

    def on_save(self):
        try: sal = int(str(self.entry_sal.get()).replace(" ", "").replace("₽", ""))
        except: sal = 0
        self.result = {
            "name": self.entry_name.get(), 
            "department": self.combo_dept.get().strip() or "Общий",
            "position": self.entry_pos.get(), 
            "salary": sal
        }
        self.top.destroy()

if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = EmployeeApp(root)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("Ошибка", traceback.format_exc())