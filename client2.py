import os
from socket import *
import threading
from customtkinter import *
from PIL import Image, ImageSequence

GIFS = {
    "Не Анемированые": [
        "gifs/funny1.jpeg",
        "gifs/funny2.jpeg",
        "gifs/brilliant.jpeg",
    ],
    "Анемированые": [
        "gifs/other1.webp",
        "gifs/other2.webp",
        "gifs/other3.webp",
    ],
}


# --- Виджет анимированной гифки ---
class AnimatedGif(CTkLabel):

  def __init__(self, master, gif_path, size=(100, 100), command=None, **kwargs):
    super().__init__(master, text="", **kwargs)
    self.gif_path = gif_path
    self.size = size
    self.command = command
    self.frames = []
    self.delay = 50
    self.current_frame = 0
    self.is_playing = False
    self._after_id = None

    self._load_gif()

    if self.command:
      self.configure(cursor="hand2")
      self.bind("<Button-1>", lambda e: self.command(self.gif_path))

  def _load_gif(self):
    if not os.path.exists(self.gif_path):
      self.configure(text=f"[Нет файла:\n{os.path.basename(self.gif_path)}]")
      return

    img = Image.open(self.gif_path)
    self.delay = img.info.get("duration", 50) or 50
    for frame in ImageSequence.Iterator(img):
      frame_rgba = frame.convert("RGBA")
      ctk_img = CTkImage(
          light_image=frame_rgba, dark_image=frame_rgba, size=self.size
      )
      self.frames.append(ctk_img)

  def start(self):
    if not self.is_playing and self.frames:
      self.is_playing = True
      self._animate()

  def stop(self):
    self.is_playing = False
    if self._after_id:
      self.after_cancel(self._after_id)
      self._after_id = None

  def _animate(self):
    if not self.is_playing or not self.winfo_exists():
      return
    self.configure(image=self.frames[self.current_frame])
    self.current_frame = (self.current_frame + 1) % len(self.frames)
    self._after_id = self.after(self.delay, self._animate)


# --- Отдельное окно с категориями гифок ---
class GifWindow(CTkToplevel):

  def __init__(self, master, gifs_dict, on_select):
    super().__init__(master)
    self.title("Виберіть GIF")
    self.geometry("340x320")
    self.resizable(False, False)
    self.attributes("-topmost", True)

    self.on_select = on_select
    self.active_gifs = []

    # Вкладки по категориям из словаря GIFS
    self.tabview = CTkTabview(self)
    self.tabview.pack(fill="both", expand=True, padx=10, pady=10)

    for category, paths in gifs_dict.items():
      tab = self.tabview.add(category)
      scroll = CTkScrollableFrame(tab)
      scroll.pack(fill="both", expand=True)

      # Сетка по 3 гифки в ряд
      for idx, path in enumerate(paths):
        if not path:  # Пропускаем пустые строки
          continue
        row, col = divmod(idx, 3)
        gif_widget = AnimatedGif(
            scroll, gif_path=path, size=(85, 85), command=self.select_gif
        )
        gif_widget.grid(row=row, column=col, padx=5, pady=5)
        gif_widget.start()
        self.active_gifs.append(gif_widget)

    self.protocol("WM_DELETE_WINDOW", self.close_window)

  def select_gif(self, gif_path):
    self.on_select(gif_path)
    self.close_window()

  def close_window(self):
    for g in self.active_gifs:
      g.stop()
    self.destroy()


# --- Главное окно чата ---
class MainWindow(CTk):

  def __init__(self):
    super().__init__()

    self.geometry("450x350")
    self.title("Мій чат")
    self.gif_window = None

    # Меню
    self.menu_frame = CTkFrame(self, width=30, height=350)
    self.menu_frame.pack_propagate(False)
    self.menu_frame.place(x=0, y=0)

    self.is_show_menu = False

    self.btn = CTkButton(
        self, text="▶️", command=self.toggle_show_menu, width=30
    )
    self.btn.place(x=0, y=0)

    # Поле чату (заменили на CTkScrollableFrame, чтобы отображать гифки)
    self.chat_field = CTkScrollableFrame(self, fg_color=("gray90", "gray16"))

    # Поле вводу
    self.message_entry = CTkEntry(
        self, placeholder_text="Введіть повідомлення:", height=40
    )
    self.message_entry.bind("<Return>", lambda event: self.send_message())

    # Кнопка відкриття вікна гіфок
    self.gif_button = CTkButton(
        self, text="GIF", width=45, height=40, command=self.open_gif_window
    )

    # Кнопка відправки
    self.send_button = CTkButton(
        self, text=">", width=45, height=40, command=self.send_message
    )

    self.username = "1gorit"

    # Підключення до сервера
    self.sock = socket(AF_INET, SOCK_STREAM)

    try:
      self.sock.connect(("localhost", 8080))
      threading.Thread(target=self.recv_message, daemon=True).start()
    except Exception as e:
      self.add_message(f"Помилка підключення: {e}")

    self.protocol("WM_DELETE_WINDOW", self.on_close)
    self.adaptive_ui()

  # Открытие/фокус окна с гифками
  def open_gif_window(self):
    if self.gif_window is not None and self.gif_window.winfo_exists():
      self.gif_window.focus()
    else:
      self.gif_window = GifWindow(self, GIFS, on_select=self.send_gif)

  # Відкриття меню
  def toggle_show_menu(self):
    self.is_show_menu = not self.is_show_menu

    if self.is_show_menu:
      self.btn.configure(text="◀️")
      self.label = CTkLabel(self.menu_frame, text="Імʼя")
      self.label.pack(pady=30)

      self.entry = CTkEntry(self.menu_frame)
      self.entry.insert(0, self.username)
      self.entry.pack()

      CTkButton(
          self.menu_frame, text="Зберегти", command=self.change_username
      ).pack(pady=5)
    else:
      self.btn.configure(text="▶️")
      self.label.destroy()
      self.entry.destroy()
      for widget in self.menu_frame.winfo_children():
        if isinstance(widget, CTkButton):
          widget.destroy()

    self.show_menu()

  def change_username(self):
    new_name = self.entry.get().strip()
    if new_name:
      self.username = new_name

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

    w = self.winfo_width()
    h = self.winfo_height()

    self.menu_frame.configure(height=h)
    menu_width = self.menu_frame.winfo_width()

    chat_width = max(100, w - menu_width - 15)
    chat_height = max(100, h - 50)

    self.chat_field.place(x=menu_width, y=0)
    self.chat_field.configure(width=chat_width, height=chat_height)

    # Кнопка отправки справа
    self.send_button.place(x=w - 48, y=h - 42)
    # Кнопка GIF левее кнопки отправки
    self.gif_button.place(x=w - 96, y=h - 42)

    # Поле ввода занимает оставшееся место
    self.message_entry.place(x=menu_width + 2, y=h - 42)
    self.message_entry.configure(width=max(50, w - menu_width - 102))

    # Поднимаем меню поверх поля чата при открытии
    self.menu_frame.lift()
    self.btn.lift()

    self.after(50, self.adaptive_ui)

  # Прокрутка чата вниз
  def _scroll_to_bottom(self):
    self.update_idletasks()
    self.chat_field._parent_canvas.yview_moveto(1.0)

  # Відображення текстового повідомлення
  def add_message(self, text):
    lbl = CTkLabel(
        self.chat_field,
        text=text,
        font=("Arial", 14, "bold"),
        anchor="w",
        justify="left",
        wraplength=280,
    )
    lbl.pack(fill="x", padx=8, pady=2)
    self._scroll_to_bottom()

  # Відображення гіфки в чаті
  def add_gif_message(self, sender, gif_path):
    msg_box = CTkFrame(self.chat_field, fg_color="transparent")
    msg_box.pack(fill="x", padx=8, pady=4)

    lbl = CTkLabel(
        msg_box, text=f"{sender}:", font=("Arial", 14, "bold"), anchor="w"
    )
    lbl.pack(anchor="w")

    gif_widget = AnimatedGif(msg_box, gif_path=gif_path, size=(120, 120))
    gif_widget.pack(anchor="w", pady=2)
    gif_widget.start()

    self._scroll_to_bottom()

  # Відправка текстового повідомлення
  def send_message(self):
    message = self.message_entry.get().strip()
    if message:
      data = f"{self.username}@{message}\n"
      try:
        self.sock.sendall(data.encode("utf-8"))
        self.add_message(f"Я: {message}")
      except Exception as e:
        self.add_message(f"Помилка відправки: {e}")

      self.message_entry.delete(0, END)

  # Відправка гіфки по сокету
  def send_gif(self, gif_path):
    # Используем префикс GIF:, чтобы клиент отличал гифку от обычного текста
    data = f"{self.username}@GIF:{gif_path}\n"
    try:
      self.sock.sendall(data.encode("utf-8"))
      self.add_gif_message("Я", gif_path)
    except Exception as e:
      self.add_message(f"Помилка відправки GIF: {e}")

  # Отримання повідомлень
  def recv_message(self):
    buffer = ""
    while True:
      try:
        data = self.sock.recv(4096).decode("utf-8")
        if not data:
          break

        buffer += data

        while "\n" in buffer:
          line, buffer = buffer.split("\n", 1)

          if "@" in line:
            name, message = line.split("@", 1)

            # Проверяем, это гифка или обычный текст
            if message.startswith("GIF:"):
              gif_path = message[4:]
              self.after(0, self.add_gif_message, name, gif_path)
            else:
              self.after(0, self.add_message, f"{name}: {message}")
      except Exception:
        break

  def on_close(self):
    try:
      self.sock.shutdown(SHUT_RDWR)
      self.sock.close()
    except OSError:
      pass
    self.destroy()


win = MainWindow()
win.mainloop()