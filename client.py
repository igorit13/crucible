
import threading
from socket import *
from customtkinter import *


class MainWindow(CTk):
    def __init__(self):
        super().__init__()

        self.geometry('400x300')
        self.title("Мій чат")

        # Меню
        self.menu_frame = CTkFrame(self, width=30, height=300)
        self.menu_frame.pack_propagate(False)
        self.menu_frame.place(x=0, y=0)

        self.is_show_menu = False

        self.btn = CTkButton(
            self,
            text='▶️',
            command=self.toggle_show_menu,
            width=30
        )
        self.btn.place(x=0, y=0)

        # Поле чату
        self.chat_field = CTkTextbox(
            self,
            font=('Arial', 14, 'bold'),
            state='disabled'
        )

        # Поле вводу
        self.message_entry = CTkEntry(
            self,
            placeholder_text='Введіть повідомлення:',
            height=40
        )

        self.message_entry.bind(
            '<Return>',
            lambda event: self.send_message()
        )

        # Кнопка відправки
        self.send_button = CTkButton(
            self,
            text='>',
            width=50,
            height=40,
            command=self.send_message
        )

        self.username = "Artem"

        # Підключення до сервера
        self.sock = socket(AF_INET, SOCK_STREAM)

        try:
            self.sock.connect(('localhost', 8080))

            threading.Thread(
                target=self.recv_message,
                daemon=True
            ).start()

        except Exception as e:
            self.add_message(f"Помилка підключення: {e}")

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.adaptive_ui()

    # Відкриття меню
    def toggle_show_menu(self):
        self.is_show_menu = not self.is_show_menu

        if self.is_show_menu:
            self.btn.configure(text='◀️')

            self.label = CTkLabel(
                self.menu_frame,
                text='Імʼя'
            )
            self.label.pack(pady=30)

            self.entry = CTkEntry(self.menu_frame)
            self.entry.insert(0, self.username)
            self.entry.pack()

            CTkButton(
                self.menu_frame,
                text="Зберегти",
                command=self.change_username
            ).pack(pady=5)

        else:
            self.btn.configure(text='▶️')

            self.label.destroy()
            self.entry.destroy()

            # Видалення кнопки збереження
            for widget in self.menu_frame.winfo_children():
                if isinstance(widget, CTkButton):
                    widget.destroy()

        self.show_menu()

    # Зміна імені
    def change_username(self):
        new_name = self.entry.get().strip()

        if new_name:
            self.username = new_name

    # Анімація меню
    def show_menu(self):
        width = self.menu_frame.winfo_width()

        if self.is_show_menu and width < 200:
            self.menu_frame.configure(width=min(width + 5, 200))
            self.after(10, self.show_menu)

        elif not self.is_show_menu and width > 30:
            self.menu_frame.configure(width=max(width - 5, 30))
            self.after(10, self.show_menu)

    # Адаптивний інтерфейс
    def adaptive_ui(self):
        if not self.winfo_exists():
            return

        self.menu_frame.configure(height=self.winfo_height())

        menu_width = self.menu_frame.winfo_width()

        chat_width = max(100, self.winfo_width() - menu_width)
        chat_height = max(100, self.winfo_height() - 40)

        self.chat_field.place(
            x=menu_width,
            y=0
        )

        self.chat_field.configure(
            width=chat_width,
            height=chat_height
        )

        self.send_button.place(
            x=self.winfo_width() - 50,
            y=self.winfo_height() - 40
        )

        self.message_entry.place(
            x=menu_width,
            y=self.winfo_height() - 40
        )

        self.message_entry.configure(
            width=max(50, self.winfo_width() - menu_width - 50)
        )

        self.after(50, self.adaptive_ui)

    # Відображення повідомлення
    def add_message(self, text):
        self.chat_field.configure(state='normal')
        self.chat_field.insert('end', text + '\n')
        self.chat_field.configure(state='disabled')
        self.chat_field.see('end')

    # Відправка повідомлення
    def send_message(self):
        message = self.message_entry.get().strip()

        if message:
            data = f"{self.username}@{message}\n"

            try:
                self.sock.sendall(data.encode('utf-8'))
                self.add_message(f"Я: {message}")

            except Exception as e:
                self.add_message(f"Помилка відправки: {e}")

            self.message_entry.delete(0, END)

    # Отримання повідомлень
    def recv_message(self):
        buffer = ""

        while True:
            try:
                data = self.sock.recv(4096).decode('utf-8')

                if not data:
                    break

                buffer += data

                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)

                    if '@' in line:
                        name, message = line.split('@', 1)

                        self.after(
                            0,
                            self.add_message,
                            f"{name}: {message}"
                        )

            except Exception:
                break

    # Закриття програми
    def on_close(self):
        try:
            self.sock.shutdown(SHUT_RDWR)
            self.sock.close()
        except OSError:
            pass

        self.destroy()


win = MainWindow()
win.mainloop()