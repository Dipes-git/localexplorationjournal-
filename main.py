import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import os
from datetime import datetime
from PIL import Image, ImageTk

# ============================================================
# LOCAL EXPLORATION JOURNAL (Tkinter + SQLite)
# - Login/Register (with Security Question)
# - Forgot Password (Security Answer verification)
# - CRUD: Add/View/Edit/Delete journal entries
# - Image upload + preview
# - Scrollable Add Form + Scrollable Journal View
# ============================================================

# -------------------- PATHS --------------------

#  Ensure database is always stored in the same folder as this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

#  Security questions shown during registration
SECURITY_QUESTIONS = [
    "What is your pet's name?",
    "What is your favorite food?",
    "What is your mother's name?",
    "What city were you born in?",
    "What is your favorite color?"
]

# -------------------- STYLES (COLORS) --------------------

def setup_styles(root):
    """Setup app-wide ttk styles (colors, fonts, button styles)."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except:
        pass

    #  Base UI look
    style.configure("TFrame", background="#f4f6f9")
    style.configure("TLabel", background="#f4f6f9", font=("Segoe UI", 10), foreground="#2c3e50")
    style.configure("TNotebook", background="#f4f6f9")
    style.configure("TNotebook.Tab", padding=(12, 6), font=("Segoe UI", 10, "bold"))
    style.configure("TEntry", padding=6)
    style.configure("TCombobox", padding=6)

    #  Headings
    style.configure("Header.TLabel", font=("Segoe UI", 18, "bold"), foreground="#2c3e50")
    style.configure("SubHeader.TLabel", font=("Segoe UI", 11, "bold"), foreground="#34495e")

    #  Default button style
    style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=8)

    #  Custom colored buttons
    style.configure("Login.TButton", foreground="white", background="#3498db")
    style.map("Login.TButton", background=[("active", "#2980b9"), ("pressed", "#2471a3")])

    style.configure("Register.TButton", foreground="white", background="#9b59b6")
    style.map("Register.TButton", background=[("active", "#8e44ad"), ("pressed", "#7d3c98")])

    style.configure("Save.TButton", foreground="white", background="#27ae60")
    style.map("Save.TButton", background=[("active", "#1e8449"), ("pressed", "#196f3d")])

    style.configure("Logout.TButton", foreground="white", background="#7f8c8d")
    style.map("Logout.TButton", background=[("active", "#707b7c"), ("pressed", "#616a6b")])

    style.configure("Edit.TButton", foreground="white", background="#2980b9", padding=6, font=("Segoe UI", 9, "bold"))
    style.map("Edit.TButton", background=[("active", "#21618c"), ("pressed", "#1b4f72")])

    style.configure("Delete.TButton", foreground="white", background="#e74c3c", padding=6, font=("Segoe UI", 9, "bold"))
    style.map("Delete.TButton", background=[("active", "#c0392b"), ("pressed", "#a93226")])

    style.configure("Browse.TButton", foreground="white", background="#34495e", padding=6, font=("Segoe UI", 9, "bold"))
    style.map("Browse.TButton", background=[("active", "#2c3e50"), ("pressed", "#22313f")])


    style.configure("Link.TButton", foreground="#2980b9", background="#f4f6f9", padding=6,
                    font=("Segoe UI", 9, "underline"))
    style.map("Link.TButton", foreground=[("active", "#1b4f72")])

    style.configure("Muted.TLabel", background="#f4f6f9", foreground="#7f8c8d")
    style.configure("Hint.TLabel", background="#f4f6f9", foreground="#95a5a6")


# -------------------- DATABASE --------------------

def _table_has_column(conn, table_name, col_name):
    """Check if a table already has a specific column (for safe migrations)."""
    c = conn.cursor()
    c.execute(f"PRAGMA table_info({table_name})")
    cols = [row[1] for row in c.fetchall()]
    return col_name in cols


def init_db():
    """
    Initialize DB tables if not existing.
    Also ensures new columns exist if DB was created previously.
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    #  USERS table (login credentials + security Q/A)
    c.execute(
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            security_question TEXT,
            security_answer TEXT
        )"""
    )

    #  Safe migration if table existed without these columns
    if not _table_has_column(conn, "users", "security_question"):
        c.execute("ALTER TABLE users ADD COLUMN security_question TEXT")
    if not _table_has_column(conn, "users", "security_answer"):
        c.execute("ALTER TABLE users ADD COLUMN security_answer TEXT")

    #  JOURNAL ENTRIES table (CRUD data)
    c.execute(
        """CREATE TABLE IF NOT EXISTS journal_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            address TEXT,
            description TEXT,
            photo_path TEXT,
            rating INTEGER,
            revisit_date TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )"""
    )

    conn.commit()
    conn.close()


# -------------------- UI HELPERS --------------------

def render_stars(rating):
    """Convert rating number (0-5) into star icons."""
    if not rating or rating == 0:
        return "Not rated"
    try:
        r = int(rating)
        r = max(0, min(5, r))
        return "★" * r + "☆" * (5 - r)
    except:
        return "Invalid"


def load_image_for_display(path, size=(150, 150)):
    """Load image safely and resize for display in Tkinter."""
    if not path or not os.path.isfile(path):
        return None
    try:
        img = Image.open(path)
        img.thumbnail(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img)
    except Exception as e:
        print(f"Image error: {e}")
        return None


# -------------------- AUTH & CRUD (DB ACTIONS) --------------------

def validate_login(username, password):
    """ACTION: Validate login credentials and return user_id if correct."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id FROM users WHERE username=? AND password=?", (username, password))
    result = c.fetchone()
    conn.close()
    return result[0] if result else None


def register_user(username, password, security_question, security_answer):
    """ACTION: Create a new user account in DB."""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute(
            "INSERT INTO users (username, password, security_question, security_answer) VALUES (?, ?, ?, ?)",
            (username, password, security_question, security_answer),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False


def get_security_question(username):
    """ACTION: Fetch the saved security question for a username."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT security_question FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()
    return row[0] if row and row[0] else None


def verify_security_answer(username, answer):
    """ACTION: Check if user's given answer matches saved answer (case-insensitive)."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT security_answer FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()
    if not row or row[0] is None:
        return False
    return row[0].strip().lower() == (answer or "").strip().lower()


def reset_password(username, new_password):
    """ACTION: Update user password in DB."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET password=? WHERE username=?", (new_password, username))
    conn.commit()
    changed = c.rowcount > 0
    conn.close()
    return changed


def add_journal_entry(user_id, title, address, description, photo_path, rating, revisit):
    """ACTION: Insert a new journal entry for the logged-in user."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """INSERT INTO journal_entries
           (user_id, title, address, description, photo_path, rating, revisit_date)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user_id, title, address, description, photo_path, rating, revisit),
    )
    conn.commit()
    conn.close()


def get_journal_entries(user_id, sort_by="default"):
    """ACTION: Fetch journal entries with sorting option."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    if sort_by == "rating":
        c.execute(
            "SELECT * FROM journal_entries WHERE user_id=? ORDER BY rating DESC, created_at DESC",
            (user_id,),
        )
    elif sort_by == "revisit":
        c.execute(
            """
            SELECT * FROM journal_entries WHERE user_id=?
            ORDER BY CASE WHEN revisit_date IS NULL OR revisit_date='' THEN 1 ELSE 0 END, revisit_date ASC
            """,
            (user_id,),
        )
    elif sort_by == "alphabetical":
        c.execute("SELECT * FROM journal_entries WHERE user_id=? ORDER BY title ASC", (user_id,))
    else:
        c.execute("SELECT * FROM journal_entries WHERE user_id=? ORDER BY created_at DESC", (user_id,))

    entries = c.fetchall()
    conn.close()
    return entries


def update_journal_entry(entry_id, title, address, description, photo_path, rating, revisit):
    """ACTION: Update an existing journal entry by ID."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """UPDATE journal_entries SET
           title=?, address=?, description=?, photo_path=?, rating=?, revisit_date=?
           WHERE id=?""",
        (title, address, description, photo_path, rating, revisit, entry_id),
    )
    conn.commit()
    conn.close()


def delete_journal_entry(entry_id):
    """ACTION: Delete a journal entry by ID."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM journal_entries WHERE id=?", (entry_id,))
    conn.commit()
    conn.close()


# -------------------- MAIN APP --------------------

class LocalExplorationApp(tk.Tk):
    def __init__(self):
        super().__init__()

        #  Apply styles (colors/fonts)
        setup_styles(self)

        #  Window settings
        self.title("Local Exploration Journal")
        self.geometry("900x700")
        self.minsize(850, 650)
        self.configure(background="#f4f6f9")

        #  Session variables (current logged-in user)
        self.current_user_id = None
        self.current_username = ""

        #  Ensure DB is ready before UI loads
        init_db()

        #  Start app with login screen
        self.show_login_screen()

    # ========================================================
    # SCREEN: LOGIN
    # ========================================================

    def show_login_screen(self):
        """ACTION: Display login screen UI."""
        for widget in self.winfo_children():
            widget.destroy()

        frame = ttk.Frame(self, padding=25)
        frame.pack(expand=True)

        ttk.Label(frame, text="Local Exploration Journal", style="Header.TLabel").pack(pady=(0, 8))
        ttk.Label(frame, text="Log in to continue", style="Muted.TLabel").pack(pady=(0, 20))

        #  Username input
        ttk.Label(frame, text="Username:", style="SubHeader.TLabel").pack(anchor="w", pady=(10, 2))
        self.username_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.username_var, width=34).pack()

        #  Password input
        ttk.Label(frame, text="Password:", style="SubHeader.TLabel").pack(anchor="w", pady=(12, 2))
        self.password_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.password_var, show="*", width=34).pack()

        #  Buttons: Login + Register
        btn_row = ttk.Frame(frame)
        btn_row.pack(pady=18)

        ttk.Button(btn_row, text="Login", command=self.login, style="Login.TButton").pack(side="left", padx=6, ipadx=10)
        ttk.Button(btn_row, text="Register", command=self.open_register_window, style="Register.TButton").pack(
            side="left", padx=6, ipadx=10
        )

        #  Forgot password
        ttk.Button(frame, text="Forgot Password?", style="Link.TButton", command=self.open_forgot_password).pack(pady=(0, 6))
        ttk.Label(frame, text="Tip: Use a strong password.", style="Hint.TLabel").pack(pady=(10, 0))

    # ========================================================
    # SCREEN: MAIN APP (TABS)
    # ========================================================

    def show_main_app(self):
        """ACTION: Display the main app interface after successful login."""
        for widget in self.winfo_children():
            widget.destroy()

        #  Top bar with Welcome + Logout
        top = ttk.Frame(self, padding=(12, 10))
        top.pack(fill="x")

        ttk.Label(top, text=f"Welcome, {self.current_username}!", style="SubHeader.TLabel").pack(side="left")
        ttk.Button(top, text="Logout", command=self.logout, style="Logout.TButton").pack(side="right")

        #  Tabs
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # TAB 1: Add entry (scrollable form)
        self.add_tab = ttk.Frame(notebook)
        notebook.add(self.add_tab, text="Add New Place")
        self.create_add_form_scrollable()

        # TAB 2: View entries
        self.view_tab = ttk.Frame(notebook, padding=12)
        notebook.add(self.view_tab, text="My Journal")

        #  Default sort filter
        self.current_filter = "default"
        self.refresh_view_tab()

    # ========================================================
    # AUTH ACTIONS
    # ========================================================

    def login(self):
        """ACTION: Attempt to login using provided username/password."""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        #  Validate user input
        if not username or not password:
            messagebox.showwarning("Warning", "Please enter username and password.")
            return

        #  Check DB login
        user_id = validate_login(username, password)
        if user_id:
            self.current_user_id = user_id
            self.current_username = username
            self.show_main_app()
        else:
            messagebox.showerror("Error", "Invalid credentials")

    def open_register_window(self):
        """ACTION: Open register window for creating account."""
        win = tk.Toplevel(self)
        win.title("Register")
        win.geometry("450x520")
        win.configure(background="#f4f6f9")
        win.grab_set()  #  Lock focus to this window

        frame = ttk.Frame(win, padding=18)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Create Account", style="Header.TLabel").pack(pady=(0, 12))

        #  Form variables
        username_var = tk.StringVar()
        password_var = tk.StringVar()
        question_var = tk.StringVar(value=SECURITY_QUESTIONS[0])
        answer_var = tk.StringVar()

        #  Username
        ttk.Label(frame, text="Username:", style="SubHeader.TLabel").pack(anchor="w", pady=(6, 2))
        ttk.Entry(frame, textvariable=username_var, width=38).pack(anchor="w")

        #  Password
        ttk.Label(frame, text="Password:", style="SubHeader.TLabel").pack(anchor="w", pady=(10, 2))
        ttk.Entry(frame, textvariable=password_var, show="*", width=38).pack(anchor="w")

        #  Security Question
        ttk.Label(frame, text="Security Question:", style="SubHeader.TLabel").pack(anchor="w", pady=(10, 2))
        ttk.Combobox(frame, textvariable=question_var, values=SECURITY_QUESTIONS, state="readonly", width=36).pack(anchor="w")

        #  Security Answer
        ttk.Label(frame, text="Security Answer:", style="SubHeader.TLabel").pack(anchor="w", pady=(10, 2))
        ttk.Entry(frame, textvariable=answer_var, width=38).pack(anchor="w")

        def do_register():
            """ACTION: Validate fields and create new user in DB."""
            u = username_var.get().strip()
            p = password_var.get().strip()
            q = question_var.get().strip()
            a = answer_var.get().strip()

            if not u or not p or not q or not a:
                messagebox.showwarning("Warning", "Please fill all fields (including security question & answer).")
                return

            ok = register_user(u, p, q, a)
            if ok:
                messagebox.showinfo("Success", "Registered! Please log in.")
                win.destroy()
            else:
                messagebox.showerror("Error", "Username already exists.")

        ttk.Button(frame, text="Register", style="Register.TButton", command=do_register).pack(pady=18, ipadx=12)
        ttk.Label(
            frame,
            text="Remember your security answer.\nYou will need it to reset your password.",
            style="Hint.TLabel",
            justify="left"
        ).pack(anchor="w", pady=(8, 0))

    def open_forgot_password(self):
        """ACTION: Open password reset window (security Q/A)."""
        win = tk.Toplevel(self)
        win.title("Forgot Password")
        win.geometry("520x420")
        win.configure(background="#f4f6f9")
        win.grab_set()

        frame = ttk.Frame(win, padding=18)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Reset Password", style="Header.TLabel").pack(pady=(0, 15))

        #  Variables
        username_var = tk.StringVar()
        question_var = tk.StringVar(value="")
        answer_var = tk.StringVar()
        newpass_var = tk.StringVar()

        ttk.Label(frame, text="Username:", style="SubHeader.TLabel").pack(anchor="w", pady=(6, 2))
        ttk.Entry(frame, textvariable=username_var, width=40).pack(anchor="w")

        #  Display question here after loading
        q_lbl = ttk.Label(frame, text="Security Question will appear here", style="Muted.TLabel", wraplength=460)
        q_lbl.pack(anchor="w", pady=(12, 6))

        def load_question():
            """ACTION: Load and display the user's security question from DB."""
            u = username_var.get().strip()
            if not u:
                messagebox.showwarning("Warning", "Enter username first.")
                return

            q = get_security_question(u)
            if not q:
                messagebox.showerror("Error", "User not found or security question not set.")
                q_lbl.config(text="Security Question will appear here")
                question_var.set("")
                return

            question_var.set(q)
            q_lbl.config(text=f"Q: {q}")

        ttk.Button(frame, text="Load Question", style="Login.TButton", command=load_question).pack(pady=(0, 10), ipadx=8)

        ttk.Label(frame, text="Your Answer:", style="SubHeader.TLabel").pack(anchor="w", pady=(6, 2))
        ttk.Entry(frame, textvariable=answer_var, width=40).pack(anchor="w")

        ttk.Label(frame, text="New Password:", style="SubHeader.TLabel").pack(anchor="w", pady=(10, 2))
        ttk.Entry(frame, textvariable=newpass_var, show="*", width=40).pack(anchor="w")

        def do_reset():
            """ACTION: Verify security answer and update password in DB."""
            u = username_var.get().strip()
            a = answer_var.get().strip()
            np = newpass_var.get().strip()

            if not u or not a or not np:
                messagebox.showwarning("Warning", "Fill username, answer, and new password.")
                return

            #  Ensure user exists
            q = get_security_question(u)
            if not q:
                messagebox.showerror("Error", "User not found.")
                return

            #  Validate answer
            if not verify_security_answer(u, a):
                messagebox.showerror("Error", "Security answer is incorrect.")
                return

            #  Update password
            if reset_password(u, np):
                messagebox.showinfo("Success", "Password changed! You can log in now.")
                win.destroy()
            else:
                messagebox.showerror("Error", "Could not update password.")

        ttk.Button(frame, text="Reset Password", style="Save.TButton", command=do_reset).pack(pady=18, ipadx=12)

    def logout(self):
        """ACTION: Clear session and return to login screen."""
        self.current_user_id = None
        self.current_username = ""
        self.show_login_screen()

    # ========================================================
    # ADD FORM (SCROLLABLE)
    # ========================================================

    def create_add_form_scrollable(self):
        """ACTION: Create a scrollable container for the Add Entry form."""
        canvas = tk.Canvas(self.add_tab, highlightthickness=0, background="#f4f6f9")
        scrollbar = ttk.Scrollbar(self.add_tab, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        #  Inner form frame inside canvas
        self.add_form = ttk.Frame(canvas, padding=14)
        win_id = canvas.create_window((0, 0), window=self.add_form, anchor="nw")

        #  Update scroll region when content changes
        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        #  Make inner frame width match canvas width
        def on_canvas_configure(event):
            canvas.itemconfig(win_id, width=event.width)

        self.add_form.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_configure)

        #  Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _bind_wheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
            canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
            canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

        def _unbind_wheel(event):
            canvas.unbind_all("<MouseWheel>")
            canvas.unbind_all("<Button-4>")
            canvas.unbind_all("<Button-5>")

        self.add_form.bind("<Enter>", _bind_wheel)
        self.add_form.bind("<Leave>", _unbind_wheel)

        #  Build the form controls
        self._build_add_form_ui()

    def _build_add_form_ui(self):
        """ACTION: Build Add Entry form fields and buttons."""
        self.title_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.desc_var = tk.StringVar()
        self.photo_path_var = tk.StringVar()
        self.rating_var = tk.StringVar(value="0")
        self.revisit_var = tk.StringVar()

        ttk.Label(self.add_form, text="Add a place you visited", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 10))

        #  Input fields
        for label, var in [
            ("Place Title *:", self.title_var),
            ("Address *:", self.address_var),
            ("Description:", self.desc_var),
            ("Revisit Date (YYYY-MM-DD):", self.revisit_var),
        ]:
            ttk.Label(self.add_form, text=label).pack(anchor="w", pady=(10, 2))
            ttk.Entry(self.add_form, textvariable=var, width=65).pack(anchor="w")

        #  Rating dropdown
        ttk.Label(self.add_form, text="Rating (0–5):").pack(anchor="w", pady=(10, 2))
        ttk.Combobox(
            self.add_form,
            textvariable=self.rating_var,
            values=["0", "1", "2", "3", "4", "5"],
            state="readonly",
            width=62,
        ).pack(anchor="w")

        #  Photo picker
        ttk.Label(self.add_form, text="Photo (optional):").pack(anchor="w", pady=(10, 2))
        photo_f = ttk.Frame(self.add_form)
        photo_f.pack(fill="x", pady=(0, 6))

        ttk.Entry(photo_f, textvariable=self.photo_path_var, width=52).pack(side="left", fill="x", expand=True)
        ttk.Button(photo_f, text="Browse", command=self.browse_photo, style="Browse.TButton", width=10).pack(
            side="right", padx=(8, 0)
        )

        #  Preview label
        self.photo_preview = ttk.Label(self.add_form, text="No image selected", style="Hint.TLabel")
        self.photo_preview.pack(pady=(0, 12))

        #  Save button
        ttk.Button(self.add_form, text="Save Entry", command=self.save_entry, style="Save.TButton").pack(
            pady=10, ipadx=14
        )

        ttk.Label(self.add_form, text="", style="TLabel").pack(pady=10)

    def browse_photo(self):
        """ACTION: Browse image file and show preview."""
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.gif")])
        if path:
            self.photo_path_var.set(path)
            img = load_image_for_display(path, (220, 220))
            if img:
                self.photo_preview.config(image=img, text="")
                self.photo_preview.image = img
            else:
                self.photo_preview.config(image="", text="Preview failed")

    def save_entry(self):
        """ACTION: Validate and save a new journal entry into DB."""
        title = self.title_var.get().strip()
        address = self.address_var.get().strip()
        description = self.desc_var.get().strip()
        photo = self.photo_path_var.get().strip()
        revisit = self.revisit_var.get().strip()

        #  Required fields validation
        if not title or not address:
            messagebox.showwarning("Warning", "Title & Address required!")
            return

        #  Date format validation
        if revisit:
            try:
                datetime.strptime(revisit, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Invalid date", "Revisit date must be in YYYY-MM-DD format.")
                return

        #  Rating conversion
        try:
            rating = int(self.rating_var.get())
        except:
            rating = 0

        #  Save to DB
        add_journal_entry(self.current_user_id, title, address, description, photo, rating, revisit)

        messagebox.showinfo("Success", "Entry saved!")
        self.clear_add_form()
        self.refresh_view_tab()

    def clear_add_form(self):
        """ACTION: Reset form fields after saving."""
        self.title_var.set("")
        self.address_var.set("")
        self.desc_var.set("")
        self.photo_path_var.set("")
        self.rating_var.set("0")
        self.revisit_var.set("")
        self.photo_preview.config(image="", text="No image selected")

    # ========================================================
    # VIEW / SORT ENTRIES
    # ========================================================

    def refresh_view_tab(self):
        """ACTION: Reload entries and redraw the journal list."""
        for widget in self.view_tab.winfo_children():
            widget.destroy()

        #  Sorting dropdown
        filter_frame = ttk.Frame(self.view_tab)
        filter_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(filter_frame, text="Sort:", style="SubHeader.TLabel").pack(side="left", padx=(0, 10))

        options = {"default": "All (Newest)", "rating": "By Rating", "revisit": "By Revisit", "alphabetical": "A–Z"}
        self.filter_var = tk.StringVar(value=options[self.current_filter])

        combo = ttk.Combobox(
            filter_frame,
            textvariable=self.filter_var,
            values=list(options.values()),
            state="readonly",
            width=25
        )
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", lambda e: self._apply_filter(combo.get(), options))

        #  Load entries from DB
        entries = get_journal_entries(self.current_user_id, self.current_filter)
        if not entries:
            ttk.Label(self.view_tab, text="No entries yet!", style="Muted.TLabel").pack(pady=30)
            return

        #  Scrollable journal list
        canvas = tk.Canvas(self.view_tab, highlightthickness=0, background="#f4f6f9")
        scrollbar = ttk.Scrollbar(self.view_tab, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollable = ttk.Frame(canvas)
        win_id = canvas.create_window((0, 0), window=scrollable, anchor="nw")

        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def on_canvas_configure(event):
            canvas.itemconfig(win_id, width=event.width)

        scrollable.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_configure)

        #  Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _bind_wheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
            canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
            canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

        def _unbind_wheel(event):
            canvas.unbind_all("<MouseWheel>")
            canvas.unbind_all("<Button-4>")
            canvas.unbind_all("<Button-5>")

        scrollable.bind("<Enter>", _bind_wheel)
        scrollable.bind("<Leave>", _unbind_wheel)

        #  Create entry cards
        for entry in entries:
            self._create_card(scrollable, entry)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _apply_filter(self, selected_label, options_map):
        """ACTION: Convert label to key and refresh view."""
        reverse = {v: k for k, v in options_map.items()}
        self.current_filter = reverse.get(selected_label, "default")
        self.refresh_view_tab()

    def _create_card(self, parent, entry):
        """ACTION: Create a UI card for one journal entry."""
        card = tk.Frame(parent, bg="white", bd=1, relief="solid", highlightthickness=0)
        card.pack(fill="x", pady=8, padx=2)

        #  Header (title + created date)
        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(header, text=str(entry[2]), bg="white", fg="#2c3e50",
                 font=("Segoe UI", 12, "bold")).pack(side="left")

        created = (entry[8] or "")[:10]
        tk.Label(header, text=created, bg="white", fg="#7f8c8d",
                 font=("Segoe UI", 9)).pack(side="right")

        #  Optional photo preview inside card
        if entry[5]:
            img = load_image_for_display(entry[5], (200, 200))
            if img:
                img_lbl = tk.Label(card, image=img, bg="white")
                img_lbl.image = img
                img_lbl.pack(pady=8)

        #  Body details
        body = tk.Frame(card, bg="white")
        body.pack(fill="x", padx=12, pady=(0, 8))

        items = [
            ("📍", entry[3]),
            ("📝", entry[4]),
            ("⭐", render_stars(entry[6])),
            ("📅", entry[7] or "Not set")
        ]

        for icon, val in items:
            if val and val != "Not set":
                row = tk.Frame(body, bg="white")
                row.pack(fill="x", pady=2)
                tk.Label(row, text=icon, bg="white", fg="#2c3e50",
                         font=("Segoe UI", 10)).pack(side="left")
                tk.Label(
                    row, text=str(val), bg="white", fg="#2c3e50",
                    font=("Segoe UI", 10), wraplength=650, justify="left"
                ).pack(side="left", padx=(6, 0))

        #  Buttons: Edit / Delete
        btns = ttk.Frame(card, padding=(10, 0, 10, 10))
        btns.pack(fill="x")

        ttk.Button(btns, text="Edit",
                   command=lambda e=entry: self._open_edit(e),
                   style="Edit.TButton").pack(side="left", padx=5)

        ttk.Button(btns, text="Delete",
                   command=lambda i=entry[0]: self.delete_entry(i),
                   style="Delete.TButton").pack(side="left", padx=5)

    # ========================================================
    # EDIT ENTRY
    # ========================================================

    def _open_edit(self, entry):
        """ACTION: Open edit window with pre-filled entry values."""
        win = tk.Toplevel(self)
        win.title("Edit Entry")
        win.geometry("600x620")
        win.configure(background="#f4f6f9")

        container = ttk.Frame(win, padding=16)
        container.pack(fill="both", expand=True)

        #  Create variables from entry values
        vars = {k: tk.StringVar(value=v) for k, v in zip(
            ["title", "addr", "desc", "photo", "rating", "revisit"],
            [entry[i] for i in [2, 3, 4, 5, 6, 7]]
        )}
        vars["rating"].set(str(entry[6] if entry[6] is not None else "0"))
        vars["revisit"].set(entry[7] if entry[7] else "")

        ttk.Label(container, text="Edit your place", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 10))

        #  Entry fields
        for label, key in [
            ("Title *:", "title"),
            ("Address *:", "addr"),
            ("Description:", "desc"),
            ("Revisit (YYYY-MM-DD):", "revisit")
        ]:
            ttk.Label(container, text=label).pack(anchor="w", pady=(10, 2))
            ttk.Entry(container, textvariable=vars[key], width=65).pack(anchor="w")

        # Rating dropdown
        ttk.Label(container, text="Rating:").pack(anchor="w", pady=(10, 2))
        ttk.Combobox(container, textvariable=vars["rating"],
                     values=["0", "1", "2", "3", "4", "5"],
                     state="readonly", width=62).pack(anchor="w")

        #  Photo browse
        ttk.Label(container, text="Photo:").pack(anchor="w", pady=(10, 2))
        photo_f = ttk.Frame(container)
        photo_f.pack(fill="x", pady=(0, 6))
        ttk.Entry(photo_f, textvariable=vars["photo"], width=52).pack(side="left", fill="x", expand=True)
        ttk.Button(photo_f, text="Browse",
                   command=lambda: self._browse_edit(vars["photo"]),
                   style="Browse.TButton", width=10).pack(side="right", padx=(8, 0))

        #  Update button
        ttk.Button(container, text="Update",
                   command=lambda: self._update_and_close(win, entry[0], vars),
                   style="Save.TButton").pack(pady=18, ipadx=12)

    def _browse_edit(self, var):
        """ACTION: Browse photo for edit window and set path."""
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.gif")])
        if path:
            var.set(path)

    def _update_and_close(self, win, eid, vars):
        """ACTION: Validate and update entry in DB, then refresh UI."""
        title = vars["title"].get().strip()
        addr = vars["addr"].get().strip()
        desc = vars["desc"].get().strip()
        photo = vars["photo"].get().strip()
        revisit = vars["revisit"].get().strip()

        if not title or not addr:
            messagebox.showwarning("Warning", "Title & Address required!")
            return

        if revisit:
            try:
                datetime.strptime(revisit, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Invalid date", "Revisit date must be in YYYY-MM-DD format.")
                return

        try:
            rating = int(vars["rating"].get())
        except:
            rating = 0

        update_journal_entry(eid, title, addr, desc, photo, rating, revisit)
        messagebox.showinfo("Success", "Updated!")
        win.destroy()
        self.refresh_view_tab()

    # ========================================================
    # DELETE ENTRY
    # ========================================================

    def delete_entry(self, eid):
        """ACTION: Confirm and delete entry from DB."""
        if messagebox.askyesno("Confirm", "Delete this entry?"):
            delete_journal_entry(eid)
            messagebox.showinfo("Deleted", "Entry removed.")
            self.refresh_view_tab()


# -------------------- APP START --------------------

if __name__ == "__main__":
    #  Start the application
    app = LocalExplorationApp()
    app.mainloop()