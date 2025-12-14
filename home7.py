import sys
import sqlite3
from functools import partial
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QCheckBox, QAbstractItemView, QStatusBar
)
from PyQt6.QtCore import Qt

DB_NAME = "tasks.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            is_done INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

class TasksApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Список задач")
        self.setFixedSize(600, 400)

        # Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout()
        central.setLayout(main_layout)

        # Top: input + add button
        top_layout = QHBoxLayout()
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("Введите текст задачи...")
        self.add_btn = QPushButton("Добавить")
        top_layout.addWidget(self.input_edit)
        top_layout.addWidget(self.add_btn)
        main_layout.addLayout(top_layout)

        # Middle: tasks table
        self.table = QTableWidget()
        # колонки: id(hidden), title, done(чекбокс)
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["id", "Задача", "Выполнено"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        # скрываем колонку id
        self.table.setColumnHidden(0, True)
        main_layout.addWidget(self.table)

        # Bottom: delete button
        bottom_layout = QHBoxLayout()
        self.delete_btn = QPushButton("Удалить выбранную")
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.delete_btn)
        main_layout.addLayout(bottom_layout)

        # Сигналы
        self.add_btn.clicked.connect(self.add_task)
        self.delete_btn.clicked.connect(self.delete_selected_task)

        # Инициализация БД и загрузка задач
        init_db()
        self.load_tasks()

    def load_tasks(self):
        """Загрузить все задачи из базы в таблицу."""
        self.table.setRowCount(0)
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, title, is_done FROM tasks ORDER BY id")
        rows = cur.fetchall()
        conn.close()

        for row in rows:
            id_, title, is_done = row
            self._insert_row(id_, title, bool(is_done))

    def _insert_row(self, id_, title, is_done):
        """Вставка строки в QTableWidget с чекбоксом; не редактируемые ячейки."""
        row_pos = self.table.rowCount()
        self.table.insertRow(row_pos)

        id_item = QTableWidgetItem(str(id_))
        id_item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
        title_item = QTableWidgetItem(title)
        title_item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

        # чекбокс как виджет
        cb = QCheckBox()
        cb.setChecked(is_done)
        # когда чекбокс меняется — обновляем БД
        cb.stateChanged.connect(partial(self.on_checkbox_state_changed, id_))

        self.table.setItem(row_pos, 0, id_item)
        self.table.setItem(row_pos, 1, title_item)
        self.table.setCellWidget(row_pos, 2, cb)

    def add_task(self):
        title = self.input_edit.text().strip()
        if not title:
            self.status.showMessage("Введите текст задачи", 3000)
            return

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO tasks (title, is_done) VALUES (?, 0)", (title,))
        conn.commit()
        new_id = cur.lastrowid
        conn.close()

        # добавить в таблицу
        self._insert_row(new_id, title, False)
        self.input_edit.clear()
        self.status.showMessage("Задача добавлена", 3000)

    def on_checkbox_state_changed(self, task_id, state):
        """Обработка изменения чекбокса — обновляем поле is_done в БД."""
        is_done = 1 if state == Qt.CheckState.Checked.value else 0
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE tasks SET is_done = ? WHERE id = ?", (is_done, task_id))
        conn.commit()
        conn.close()
        self.status.showMessage("Состояние задачи обновлено", 2000)

    def delete_selected_task(self):
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.information(self, "Удалить", "Выберите задачу для удаления.")
            return

        # Получаем id из скрытой колонки
        id_item = self.table.item(selected, 0)
        if id_item is None:
            QMessageBox.warning(self, "Ошибка", "Не удалось определить выбранную задачу.")
            return

        task_id = int(id_item.text())
        # Подтверждение
        reply = QMessageBox.question(
            self, "Подтвердите удаление",
            "Удалить выбранную задачу?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()
            conn.close()

            self.table.removeRow(selected)
            self.status.showMessage("Задача удалена", 3000)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TasksApp()
    window.show()
    sys.exit(app.exec())
