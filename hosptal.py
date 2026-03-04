import sqlite3
import os
import re
from tkinter import *
from tkinter import messagebox
from tkinter import ttk
import tkinter.font as tkfont

# Optional: use Pillow for better image handling (logo)
try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

# ------------------- DATABASE -------------------
conn = sqlite3.connect('hospital.db')
c = conn.cursor()

# Create tables if they do not exist
c.execute('''CREATE TABLE IF NOT EXISTS Patients(
    patient_id INTEGER PRIMARY KEY,
    patient_name TEXT,
    age INTEGER,
    gender TEXT,
    phone TEXT
)''')

c.execute('''CREATE TABLE IF NOT EXISTS Doctors(
    doctor_id INTEGER PRIMARY KEY,
    doctor_name TEXT,
    specialization TEXT,
    phone TEXT
)''')

c.execute('''CREATE TABLE IF NOT EXISTS Appointments(
    appointment_id INTEGER PRIMARY KEY,
    patient_id INTEGER,
    doctor_id INTEGER,
    appointment_date TEXT,
    FOREIGN KEY(patient_id) REFERENCES Patients(patient_id),
    FOREIGN KEY(doctor_id) REFERENCES Doctors(doctor_id)
)''')

conn.commit()

# ------------------- FUNCTIONS -------------------
def add_patient():
    pid = entry_pid.get().strip()
    name = entry_pname.get().strip()
    age = entry_page.get().strip()
    gender = gender_var.get()
    phone = entry_pphone.get().strip()
    pin = entry_ppin.get().strip()
    
    if pid == "" or name == "":
        messagebox.showerror("Error", "Patient ID and Name are required")
        return

    # Name: letters, spaces, apostrophes and hyphen allowed
    if not re.match(r"^[A-Za-z\s'""-]+$", name):
        messagebox.showerror('Error', 'Name must contain only letters and spaces')
        return

    if age and not age.isdigit():
        messagebox.showerror('Error', 'Age must be a number')
        return

    if phone and not phone.isdigit():
        messagebox.showerror('Error', 'Phone must contain only digits')
        return

    try:
        c.execute("INSERT INTO Patients VALUES (?, ?, ?, ?, ?)", (pid, name, age, gender, phone))
        # store PIN if provided
        if pin:
            # upsert into PatientAccounts
            c.execute('REPLACE INTO PatientAccounts (patient_id, pin) VALUES (?, ?)', (pid, pin))
        conn.commit()
        messagebox.showinfo("Success", f"Patient {name} added successfully!")
        entry_pid.delete(0, END)
        entry_pname.delete(0, END)
        entry_page.delete(0, END)
        entry_pphone.delete(0, END)
        entry_ppin.delete(0, END)
        refresh_stats()
    except Exception as e:
        messagebox.showerror("Error", str(e))

def add_doctor():
    did = entry_did.get().strip()
    name = entry_dname.get().strip()
    spec = entry_dspec.get().strip()
    phone = entry_dphone.get().strip()
    
    if did == "" or name == "":
        messagebox.showerror("Error", "Doctor ID and Name are required")
        return

    # Name validation
    if not re.match(r"^[A-Za-z\s'""-]+$", name):
        messagebox.showerror('Error', 'Name must contain only letters and spaces')
        return

    if phone and not phone.isdigit():
        messagebox.showerror('Error', 'Phone must contain only digits')
        return
    
    try:
        c.execute("INSERT INTO Doctors VALUES (?, ?, ?, ?)", (did, name, spec, phone))
        conn.commit()
        messagebox.showinfo("Success", f"Doctor {name} added successfully!")
        entry_did.delete(0, END)
        entry_dname.delete(0, END)
        entry_dspec.delete(0, END)
        entry_dphone.delete(0, END)
        refresh_stats()
    except Exception as e:
        messagebox.showerror("Error", str(e))

def add_appointment():
    appt_id = entry_aid.get().strip()
    pid = entry_apid.get().strip()
    did = entry_adid.get().strip()
    date = entry_adate.get().strip()
    
    if appt_id == "" or pid == "" or did == "":
        messagebox.showerror("Error", "Appointment ID, Patient ID, and Doctor ID are required")
        return

    if date:
        try:
            from datetime import datetime
            datetime.strptime(date, "%Y-%m-%d")
        except Exception:
            messagebox.showerror('Error', 'Date must be in YYYY-MM-DD format')
            return
    
    try:
        c.execute("INSERT INTO Appointments VALUES (?, ?, ?, ?)", (appt_id, pid, did, date))
        conn.commit()
        messagebox.showinfo("Success", f"Appointment booked successfully!")
        entry_aid.delete(0, END)
        entry_apid.delete(0, END)
        entry_adid.delete(0, END)
        entry_adate.delete(0, END)
        refresh_stats()
    except Exception as e:
        messagebox.showerror("Error", str(e))

# --- Helpers: sorting and date formatting ---
from datetime import datetime

def format_date_display(date_str):
    """Convert YYYY-MM-DD to DD-MM-YYYY for display. If not parseable, return original."""
    if not date_str:
        return ''
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d')
        return dt.strftime('%d-%m-%Y')
    except Exception:
        return date_str


def treeview_sort_column(tv, col, reverse=False):
    """Sort a ttk.Treeview by column."""
    try:
        l = [(tv.set(k, col), k) for k in tv.get_children('')]
    except Exception:
        # fallback to text
        l = [(tv.item(k)['values'][tv['columns'].index(col)], k) for k in tv.get_children('')]
    # try numeric
    try:
        l.sort(key=lambda t: float(t[0]) if t[0] not in [None,''] else float('-inf'), reverse=reverse)
    except Exception:
        l.sort(key=lambda t: t[0], reverse=reverse)
    # rearrange
    for index, (val, k) in enumerate(l):
        tv.move(k, '', index)
    # reverse sort next time
    tv.heading(col, command=lambda: treeview_sort_column(tv, col, not reverse))

def view_patients():
    view_window = Toplevel(root)
    view_window.title("Patients List")
    view_window.geometry("900x500")
    view_window.configure(bg=BG)
    frame = Frame(view_window, bg=CARD, padx=10, pady=10)
    frame.pack(fill=BOTH, expand=True, padx=20, pady=20)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(1, weight=1)

    # Search + actions
    search_frame = Frame(frame, bg=CARD)
    search_frame.grid(row=0, column=0, sticky='we', pady=(0,8))
    search_var = StringVar()
    Entry(search_frame, textvariable=search_var, font=('Segoe UI',11)).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(search_frame, text='Search', style='Ghost.TButton', command=lambda: do_search()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Clear', style='Ghost.TButton', command=lambda: clear_search()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Edit Selected', style='Ghost.TButton', command=lambda: edit_selected()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Delete Selected', style='Ghost.TButton', command=lambda: delete_selected()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Export CSV', style='Ghost.TButton', command=lambda: export_csv()).pack(side=LEFT)

    tree = ttk.Treeview(frame, columns=("ID","Name","Age","Gender","Phone"), show='headings', style='Treeview')
    tree.heading("ID", text="Patient ID", command=lambda: treeview_sort_column(tree, 'ID', False))
    tree.heading("Name", text="Name", command=lambda: treeview_sort_column(tree, 'Name', False))
    tree.heading("Age", text="Age", command=lambda: treeview_sort_column(tree, 'Age', False))
    tree.heading("Gender", text="Gender", command=lambda: treeview_sort_column(tree, 'Gender', False))
    tree.heading("Phone", text="Phone", command=lambda: treeview_sort_column(tree, 'Phone', False))
    tree.column("ID", width=100)
    tree.column("Name", width=250)
    tree.column("Age", width=80)
    tree.column("Gender", width=120)
    tree.column("Phone", width=150)

    scrollbar = ttk.Scrollbar(frame, orient=VERTICAL, command=tree.yview)
    tree.configure(yscroll=scrollbar.set)
    tree.grid(row=1, column=0, sticky='nsew')
    scrollbar.grid(row=1, column=1, sticky='ns')

    def populate(rows):
        for i in tree.get_children():
            tree.delete(i)
        for row in rows:
            tree.insert("", END, values=row)

    def do_search():
        term = search_var.get().strip()
        q = "SELECT * FROM Patients WHERE patient_name LIKE ? OR phone LIKE ? OR CAST(patient_id AS TEXT) LIKE ?"
        params = (f"%{term}%", f"%{term}%", f"%{term}%")
        c.execute(q, params)
        populate(c.fetchall())

    def clear_search():
        search_var.set("")
        c.execute("SELECT * FROM Patients")
        populate(c.fetchall())

    def delete_selected():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection', 'Please select a row to delete')
            return
        if not messagebox.askyesno('Confirm', 'Delete selected patient(s)?'):
            return
        ids = []
        for s in sel:
            vals = tree.item(s)['values']
            ids.append(str(vals[0]))
        for _id in ids:
            c.execute('DELETE FROM Patients WHERE patient_id=?', (_id,))
        conn.commit()
        clear_search()
        refresh_stats()

    def export_csv():
        import csv
        rows = [tree.item(i)['values'] for i in tree.get_children()]
        if not rows:
            messagebox.showinfo('Export', 'No rows to export')
            return
        fname = 'patients_export.csv'
        with open(fname, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Patient ID','Name','Age','Gender','Phone'])
            writer.writerows(rows)
        messagebox.showinfo('Export', f'Exported {len(rows)} rows to {fname}')

    def edit_selected():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection', 'Please select a row to edit')
            return
        if len(sel) > 1:
            messagebox.showwarning('Multiple', 'Please select a single row to edit')
            return
        vals = tree.item(sel[0])['values']
        # create editor window
        win = Toplevel(view_window)
        win.title('Edit Patient')
        win.geometry('400x300')
        Frame(win, bg=CARD, padx=10, pady=10).pack(fill=BOTH, expand=True)
        Label(win, text='Patient ID').pack(pady=(8,0))
        e_id = ttk.Entry(win)
        e_id.pack(fill=X, padx=12)
        e_id.insert(0, vals[0])
        e_id.config(state='disabled')
        Label(win, text='Name').pack(pady=(8,0))
        e_name = ttk.Entry(win)
        e_name.pack(fill=X, padx=12)
        e_name.insert(0, vals[1])
        Label(win, text='Age').pack(pady=(8,0))
        e_age = ttk.Entry(win)
        e_age.pack(fill=X, padx=12)
        e_age.insert(0, vals[2])
        Label(win, text='Gender').pack(pady=(8,0))
        e_gender = ttk.Combobox(win, values=['Male','Female'], state='readonly')
        e_gender.pack(fill=X, padx=12)
        e_gender.set(vals[3])
        Label(win, text='Phone').pack(pady=(8,0))
        e_phone = ttk.Entry(win)
        e_phone.pack(fill=X, padx=12)
        e_phone.insert(0, vals[4])

        def save_edit():
            new_name = e_name.get().strip()
            new_age = e_age.get().strip()
            new_gender = e_gender.get()
            new_phone = e_phone.get().strip()
            if new_age and not new_age.isdigit():
                messagebox.showerror('Error', 'Age must be numeric')
                return
            if new_phone and not new_phone.isdigit():
                messagebox.showerror('Error', 'Phone must be digits only')
                return
            c.execute('UPDATE Patients SET patient_name=?, age=?, gender=?, phone=? WHERE patient_id=?', (new_name, new_age, new_gender, new_phone, vals[0]))
            conn.commit()
            populate(c.execute('SELECT * FROM Patients').fetchall())
            refresh_stats()
            messagebox.showinfo('Saved', 'Patient updated')
            win.destroy()

        ttk.Button(win, text='Save', style='Accent.TButton', command=save_edit).pack(pady=12, padx=12, fill=X)

    c.execute("SELECT * FROM Patients")
    populate(c.fetchall())

def manage_patient_account():
    win = Toplevel(root)
    win.title('Manage Patient Account')
    win.geometry('360x260')
    Frame(win, bg=CARD, padx=12, pady=12).pack(fill=BOTH, expand=True)
    Label(win, text='Patient ID').pack(pady=(6,0))
    e_pid = ttk.Entry(win)
    e_pid.pack(fill=X, padx=12)
    Label(win, text='Set/Change PIN').pack(pady=(6,0))
    e_pin = ttk.Entry(win, show='*')
    e_pin.pack(fill=X, padx=12)

    def save_pin():
        pid = e_pid.get().strip()
        pin = e_pin.get().strip()
        if not pid or not pin:
            messagebox.showerror('Error','Patient ID and PIN required')
            return
        c.execute('SELECT patient_id FROM Patients WHERE patient_id=?', (pid,))
        if not c.fetchone():
            messagebox.showerror('Error','No such patient')
            return
        c.execute('REPLACE INTO PatientAccounts (patient_id, pin) VALUES (?, ?)', (pid, pin))
        conn.commit()
        messagebox.showinfo('Saved','PIN set')
        win.destroy()

    ttk.Button(win, text='Save', style='Accent.TButton', command=save_pin).pack(pady=12, padx=12, fill=X)


def view_doctors():
    view_window = Toplevel(root)
    view_window.title("Doctors List")
    view_window.geometry("900x500")
    view_window.configure(bg=BG)
    frame = Frame(view_window, bg=CARD, padx=10, pady=10)
    frame.pack(fill=BOTH, expand=True, padx=20, pady=20)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(1, weight=1)

    # Search + actions
    search_frame = Frame(frame, bg=CARD)
    search_frame.grid(row=0, column=0, sticky='we', pady=(0,8))
    search_var = StringVar()
    Entry(search_frame, textvariable=search_var, font=('Segoe UI',11)).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(search_frame, text='Search', style='Ghost.TButton', command=lambda: do_search()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Clear', style='Ghost.TButton', command=lambda: clear_search()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Edit Selected', style='Ghost.TButton', command=lambda: edit_selected()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Delete Selected', style='Ghost.TButton', command=lambda: delete_selected()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Export CSV', style='Ghost.TButton', command=lambda: export_csv()).pack(side=LEFT)

    tree = ttk.Treeview(frame, columns=("ID","Name","Specialization","Phone"), show='headings', style='Treeview')
    tree.heading("ID", text="Doctor ID", command=lambda: treeview_sort_column(tree, 'ID', False))
    tree.heading("Name", text="Name", command=lambda: treeview_sort_column(tree, 'Name', False))
    tree.heading("Specialization", text="Specialization", command=lambda: treeview_sort_column(tree, 'Specialization', False))
    tree.heading("Phone", text="Phone", command=lambda: treeview_sort_column(tree, 'Phone', False))
    tree.column("ID", width=100)
    tree.column("Name", width=250)
    tree.column("Specialization", width=200)
    tree.column("Phone", width=150)

    scrollbar = ttk.Scrollbar(frame, orient=VERTICAL, command=tree.yview)
    tree.configure(yscroll=scrollbar.set)
    tree.grid(row=1, column=0, sticky='nsew')
    scrollbar.grid(row=1, column=1, sticky='ns')

    def populate(rows):
        for i in tree.get_children():
            tree.delete(i)
        for row in rows:
            tree.insert("", END, values=row)

    def do_search():
        term = search_var.get().strip()
        q = "SELECT * FROM Doctors WHERE doctor_name LIKE ? OR specialization LIKE ? OR phone LIKE ? OR CAST(doctor_id AS TEXT) LIKE ?"
        params = (f"%{term}%", f"%{term}%", f"%{term}%", f"%{term}%")
        c.execute(q, params)
        populate(c.fetchall())

    def clear_search():
        search_var.set("")
        c.execute("SELECT * FROM Doctors")
        populate(c.fetchall())

    def delete_selected():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection', 'Please select a row to delete')
            return
        if not messagebox.askyesno('Confirm', 'Delete selected doctor(s)?'):
            return
        ids = []
        for s in sel:
            vals = tree.item(s)['values']
            ids.append(str(vals[0]))
        for _id in ids:
            c.execute('DELETE FROM Doctors WHERE doctor_id=?', (_id,))
        conn.commit()
        clear_search()
        refresh_stats()

    def export_csv():
        import csv
        rows = [tree.item(i)['values'] for i in tree.get_children()]
        if not rows:
            messagebox.showinfo('Export', 'No rows to export')
            return
        fname = 'doctors_export.csv'
        with open(fname, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Doctor ID','Name','Specialization','Phone'])
            writer.writerows(rows)
        messagebox.showinfo('Export', f'Exported {len(rows)} rows to {fname}')

    def edit_selected():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection', 'Please select a row to edit')
            return
        if len(sel) > 1:
            messagebox.showwarning('Multiple', 'Please select a single row to edit')
            return
        vals = tree.item(sel[0])['values']
        win = Toplevel(view_window)
        win.title('Edit Doctor')
        win.geometry('400x280')
        Frame(win, bg=CARD, padx=10, pady=10).pack(fill=BOTH, expand=True)
        Label(win, text='Doctor ID').pack(pady=(8,0))
        e_id = ttk.Entry(win)
        e_id.pack(fill=X, padx=12)
        e_id.insert(0, vals[0])
        e_id.config(state='disabled')
        Label(win, text='Name').pack(pady=(8,0))
        e_name = ttk.Entry(win)
        e_name.pack(fill=X, padx=12)
        e_name.insert(0, vals[1])
        Label(win, text='Specialization').pack(pady=(8,0))
        e_spec = ttk.Entry(win)
        e_spec.pack(fill=X, padx=12)
        e_spec.insert(0, vals[2])
        Label(win, text='Phone').pack(pady=(8,0))
        e_phone = ttk.Entry(win)
        e_phone.pack(fill=X, padx=12)
        e_phone.insert(0, vals[3])

        def save_edit():
            new_name = e_name.get().strip()
            new_spec = e_spec.get().strip()
            new_phone = e_phone.get().strip()
            if new_phone and not new_phone.isdigit():
                messagebox.showerror('Error', 'Phone must be digits only')
                return
            c.execute('UPDATE Doctors SET doctor_name=?, specialization=?, phone=? WHERE doctor_id=?', (new_name, new_spec, new_phone, vals[0]))
            conn.commit()
            populate(c.execute('SELECT * FROM Doctors').fetchall())
            refresh_stats()
            messagebox.showinfo('Saved', 'Doctor updated')
            win.destroy()

        ttk.Button(win, text='Save', style='Accent.TButton', command=save_edit).pack(pady=12, padx=12, fill=X)

    c.execute("SELECT * FROM Doctors")
    populate(c.fetchall())

def view_appointments():
    view_window = Toplevel(root)
    view_window.title("Appointments List")
    view_window.geometry("900x500")
    view_window.configure(bg=BG)
    frame = Frame(view_window, bg=CARD, padx=10, pady=10)
    frame.pack(fill=BOTH, expand=True, padx=20, pady=20)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(1, weight=1)

    # Search + actions
    search_frame = Frame(frame, bg=CARD)
    search_frame.grid(row=0, column=0, sticky='we', pady=(0,8))
    search_var = StringVar()
    Entry(search_frame, textvariable=search_var, font=('Segoe UI',11)).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(search_frame, text='Search', style='Ghost.TButton', command=lambda: do_search()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Clear', style='Ghost.TButton', command=lambda: clear_search()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Delete Selected', style='Ghost.TButton', command=lambda: delete_selected()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Export CSV', style='Ghost.TButton', command=lambda: export_csv()).pack(side=LEFT)

    ttk.Button(search_frame, text='Search', style='Ghost.TButton', command=lambda: do_search()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Clear', style='Ghost.TButton', command=lambda: clear_search()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Edit Selected', style='Ghost.TButton', command=lambda: edit_selected()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Delete Selected', style='Ghost.TButton', command=lambda: delete_selected()).pack(side=LEFT, padx=6)
    ttk.Button(search_frame, text='Export CSV', style='Ghost.TButton', command=lambda: export_csv()).pack(side=LEFT)

    tree = ttk.Treeview(frame, columns=("ApptID","PatientID","DoctorID","Date"), show='headings', style='Treeview')
    tree.heading("ApptID", text="Appointment ID", command=lambda: treeview_sort_column(tree, 'ApptID', False))
    tree.heading("PatientID", text="Patient ID", command=lambda: treeview_sort_column(tree, 'PatientID', False))
    tree.heading("DoctorID", text="Doctor ID", command=lambda: treeview_sort_column(tree, 'DoctorID', False))
    tree.heading("Date", text="Date", command=lambda: treeview_sort_column(tree, 'Date', False))
    tree.column("ApptID", width=120)
    tree.column("PatientID", width=120)
    tree.column("DoctorID", width=120)
    tree.column("Date", width=180)

    scrollbar = ttk.Scrollbar(frame, orient=VERTICAL, command=tree.yview)
    tree.configure(yscroll=scrollbar.set)
    tree.grid(row=1, column=0, sticky='nsew')
    scrollbar.grid(row=1, column=1, sticky='ns')

    def populate(rows):
        for i in tree.get_children():
            tree.delete(i)
        for row in rows:
            # format date for display
            r = list(row)
            r[3] = format_date_display(r[3])
            tree.insert("", END, values=r)

    def do_search():
        term = search_var.get().strip()
        q = "SELECT * FROM Appointments WHERE CAST(appointment_id AS TEXT) LIKE ? OR CAST(patient_id AS TEXT) LIKE ? OR CAST(doctor_id AS TEXT) LIKE ? OR appointment_date LIKE ?"
        params = (f"%{term}%", f"%{term}%", f"%{term}%", f"%{term}%")
        c.execute(q, params)
        populate(c.fetchall())

    def clear_search():
        search_var.set("")
        c.execute("SELECT * FROM Appointments")
        populate(c.fetchall())

    def edit_selected():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection', 'Please select a row to edit')
            return
        if len(sel) > 1:
            messagebox.showwarning('Multiple', 'Please select a single row to edit')
            return
        vals = tree.item(sel[0])['values']
        # date displayed as DD-MM-YYYY, convert back if needed
        win = Toplevel(view_window)
        win.title('Edit Appointment')
        win.geometry('420x300')
        Frame(win, bg=CARD, padx=10, pady=10).pack(fill=BOTH, expand=True)
        Label(win, text='Appointment ID').pack(pady=(8,0))
        e_id = ttk.Entry(win)
        e_id.pack(fill=X, padx=12)
        e_id.insert(0, vals[0])
        e_id.config(state='disabled')
        Label(win, text='Patient ID').pack(pady=(8,0))
        e_pid = ttk.Entry(win)
        e_pid.pack(fill=X, padx=12)
        e_pid.insert(0, vals[1])
        Label(win, text='Doctor ID').pack(pady=(8,0))
        e_did = ttk.Entry(win)
        e_did.pack(fill=X, padx=12)
        e_did.insert(0, vals[2])
        Label(win, text='Date (YYYY-MM-DD)').pack(pady=(8,0))
        e_date = ttk.Entry(win)
        e_date.pack(fill=X, padx=12)
        # convert displayed date back if it's in DD-MM-YYYY
        try:
            dd = datetime.strptime(vals[3], '%d-%m-%Y')
            e_date.insert(0, dd.strftime('%Y-%m-%d'))
        except Exception:
            e_date.insert(0, vals[3])

        def save_edit():
            n_pid = e_pid.get().strip()
            n_did = e_did.get().strip()
            n_date = e_date.get().strip()
            if n_date:
                try:
                    datetime.strptime(n_date, '%Y-%m-%d')
                except Exception:
                    messagebox.showerror('Error', 'Date must be YYYY-MM-DD')
                    return
            c.execute('UPDATE Appointments SET patient_id=?, doctor_id=?, appointment_date=? WHERE appointment_id=?', (n_pid, n_did, n_date, vals[0]))
            conn.commit()
            populate(c.execute('SELECT * FROM Appointments').fetchall())
            refresh_stats()
            messagebox.showinfo('Saved', 'Appointment updated')
            win.destroy()

        ttk.Button(win, text='Save', style='Accent.TButton', command=save_edit).pack(pady=12, padx=12, fill=X)

    def delete_selected():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection', 'Please select a row to delete')
            return
        if not messagebox.askyesno('Confirm', 'Delete selected appointment(s)?'):
            return
        ids = []
        for s in sel:
            vals = tree.item(s)['values']
            ids.append(str(vals[0]))
        for _id in ids:
            c.execute('DELETE FROM Appointments WHERE appointment_id=?', (_id,))
        conn.commit()
        clear_search()
        refresh_stats()

    def export_csv():
        import csv
        rows = [tree.item(i)['values'] for i in tree.get_children()]
        if not rows:
            messagebox.showinfo('Export', 'No rows to export')
            return
        fname = 'appointments_export.csv'
        with open(fname, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Appointment ID','Patient ID','Doctor ID','Date'])
            writer.writerows(rows)
        messagebox.showinfo('Export', f'Exported {len(rows)} rows to {fname}')

    c.execute("SELECT * FROM Appointments")
    populate(c.fetchall())
    def do_search():
        term = search_var.get().strip()
        q = "SELECT * FROM Appointments WHERE CAST(appointment_id AS TEXT) LIKE ? OR CAST(patient_id AS TEXT) LIKE ? OR CAST(doctor_id AS TEXT) LIKE ? OR appointment_date LIKE ?"
        params = (f"%{term}%", f"%{term}%", f"%{term}%", f"%{term}%")
        c.execute(q, params)
        populate(c.fetchall())

    def clear_search():
        search_var.set("")
        c.execute("SELECT * FROM Appointments")
        populate(c.fetchall())

    def delete_selected():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection', 'Please select a row to delete')
            return
        if not messagebox.askyesno('Confirm', 'Delete selected appointment(s)?'):
            return
        ids = []
        for s in sel:
            vals = tree.item(s)['values']
            ids.append(str(vals[0]))
        for _id in ids:
            c.execute('DELETE FROM Appointments WHERE appointment_id=?', (_id,))
        conn.commit()
        clear_search()
        refresh_stats()

    def export_csv():
        import csv
        rows = [tree.item(i)['values'] for i in tree.get_children()]
        if not rows:
            messagebox.showinfo('Export', 'No rows to export')
            return
        fname = 'appointments_export.csv'
        with open(fname, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Appointment ID','Patient ID','Doctor ID','Date'])
            writer.writerows(rows)
        messagebox.showinfo('Export', f'Exported {len(rows)} rows to {fname}')

    c.execute("SELECT * FROM Appointments")
    populate(c.fetchall())

# --- Patient portal: login and report viewer ---
def patient_portal_login():
    win = Toplevel(root)
    win.title('Patient Portal Login')
    win.geometry('360x220')
    Frame(win, bg=CARD, padx=12, pady=12).pack(fill=BOTH, expand=True)
    Label(win, text='Patient ID').pack(pady=(6,0))
    e_pid = ttk.Entry(win)
    e_pid.pack(fill=X, padx=12)
    Label(win, text='PIN').pack(pady=(6,0))
    e_pin = ttk.Entry(win, show='*')
    e_pin.pack(fill=X, padx=12)

    def do_login():
        pid = e_pid.get().strip()
        pin = e_pin.get().strip()
        if pid=='' or pin=='':
            messagebox.showerror('Error','Please enter Patient ID and PIN')
            return
        c.execute('SELECT pin FROM PatientAccounts WHERE patient_id=?', (pid,))
        row = c.fetchone()
        if not row or row[0] != pin:
            messagebox.showerror('Login Failed','Invalid ID or PIN')
            return
        win.destroy()
        open_patient_portal(pid)

    ttk.Button(win, text='Login', style='Accent.TButton', command=do_login).pack(pady=12, padx=12, fill=X)


def open_patient_portal(patient_id):
    # fetch patient info
    c.execute('SELECT * FROM Patients WHERE patient_id=?', (patient_id,))
    p = c.fetchone()
    if not p:
        messagebox.showerror('Error','Patient not found')
        return
    view = Toplevel(root)
    view.title(f'Patient Portal - {p[1]}')
    view.geometry('800x500')
    frame = Frame(view, bg=CARD, padx=10, pady=10)
    frame.pack(fill=BOTH, expand=True, padx=12, pady=12)

    Label(frame, text=f"Name: {p[1]}", bg=CARD, font=('Segoe UI',12,'bold')).pack(anchor='w')
    Label(frame, text=f"Age: {p[2]}    Gender: {p[3]}    Phone: {p[4]}", bg=CARD, font=('Segoe UI',10)).pack(anchor='w')
    Label(frame, text='Reports', bg=CARD, font=('Segoe UI',11,'bold')).pack(anchor='w', pady=(8,4))

    tree = ttk.Treeview(frame, columns=('ID','Title','Date'), show='headings')
    tree.heading('ID', text='ID')
    tree.heading('Title', text='Title')
    tree.heading('Date', text='Date')
    tree.column('ID', width=60)
    tree.column('Title', width=440)
    tree.column('Date', width=120)
    tree.pack(fill=BOTH, expand=True)

    def load_reports():
        for i in tree.get_children():
            tree.delete(i)
        c.execute('SELECT report_id, title, report_date FROM Reports WHERE patient_id=? ORDER BY report_date DESC', (patient_id,))
        for r in c.fetchall():
            tree.insert('', END, values=(r[0], r[1], format_date_display(r[2])))

    def view_report():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection','Select a report to view')
            return
        rid = tree.item(sel[0])['values'][0]
        c.execute('SELECT title, report_date, content FROM Reports WHERE report_id=?', (rid,))
        rr = c.fetchone()
        if not rr:
            messagebox.showerror('Error','Report not found')
            return
        win = Toplevel(view)
        win.title(rr[0])
        win.geometry('600x400')
        Frame(win, bg=CARD, padx=10, pady=10).pack(fill=BOTH, expand=True)
        Label(win, text=rr[0], bg=CARD, font=('Segoe UI',12,'bold')).pack(anchor='w')
        Label(win, text=f"Date: {format_date_display(rr[1])}", bg=CARD, font=('Segoe UI',10)).pack(anchor='w')
        txt = Text(win, wrap=WORD)
        txt.pack(fill=BOTH, expand=True, padx=8, pady=8)
        txt.insert('1.0', rr[2] or '')
        txt.config(state=DISABLED)

    def download_report():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('No selection','Select a report to download')
            return
        rid = tree.item(sel[0])['values'][0]
        c.execute('SELECT title, report_date, content FROM Reports WHERE report_id=?', (rid,))
        rr = c.fetchone()
        if not rr:
            messagebox.showerror('Error','Report not found')
            return
        fname = f"report_{rid}.txt"
        with open(fname, 'w', encoding='utf-8') as f:
            f.write(rr[0] + '\n')
            f.write('Date: ' + format_date_display(rr[1]) + '\n\n')
            f.write(rr[2] or '')
        messagebox.showinfo('Downloaded', f'Saved to {fname}')

    btn_frame = Frame(frame, bg=CARD)
    btn_frame.pack(fill=X, pady=(8,0))
    ttk.Button(btn_frame, text='View Report', style='Ghost.TButton', command=view_report).pack(side=LEFT, padx=6)
    ttk.Button(btn_frame, text='Download', style='Ghost.TButton', command=download_report).pack(side=LEFT)

    load_reports()


def add_report():
    win = Toplevel(root)
    win.title('Add Report')
    win.geometry('420x420')
    Frame(win, bg=CARD, padx=12, pady=12).pack(fill=BOTH, expand=True)
    Label(win, text='Patient ID').pack(pady=(6,0))
    # combobox of patients
    c.execute('SELECT patient_id, patient_name FROM Patients')
    patients = [f"{r[0]} - {r[1]}" for r in c.fetchall()]
    cb = ttk.Combobox(win, values=patients)
    cb.pack(fill=X, padx=12)
    Label(win, text='Title').pack(pady=(6,0))
    e_title = ttk.Entry(win)
    e_title.pack(fill=X, padx=12)
    Label(win, text='Date (YYYY-MM-DD)').pack(pady=(6,0))
    e_date = ttk.Entry(win)
    e_date.pack(fill=X, padx=12)
    e_date.insert(0, datetime.now().strftime('%Y-%m-%d'))
    Label(win, text='Content').pack(pady=(6,0))
    txt = Text(win, height=10)
    txt.pack(fill=BOTH, expand=True, padx=12, pady=6)

    def save_report():
        sel = cb.get().strip()
        if not sel:
            messagebox.showerror('Error','Select patient')
            return
        pid = sel.split(' - ')[0]
        title = e_title.get().strip()
        rdate = e_date.get().strip()
        content = txt.get('1.0', END).strip()
        if rdate:
            try:
                datetime.strptime(rdate, '%Y-%m-%d')
            except Exception:
                messagebox.showerror('Error','Date must be YYYY-MM-DD')
                return
        c.execute('INSERT INTO Reports (patient_id, title, report_date, content) VALUES (?, ?, ?, ?)', (pid, title, rdate, content))
        conn.commit()
        messagebox.showinfo('Saved','Report added')
        win.destroy()

    ttk.Button(win, text='Save', style='Accent.TButton', command=save_report).pack(pady=12, padx=12, fill=X)

# ------------------- TKINTER GUI -------------------
root = Tk()
root.title("Hospital Management System")
root.state('zoomed')  # start maximized on Windows

# --- Theme / Colors / Fonts ---
PRIMARY = '#0A3D62'   # deep navy (clean hospital look)
ACCENT = '#007BFF'    # crisp blue accent (american hospital feel)
BG = '#F6F9FC'        # extra light neutral
CARD = '#FFFFFF'
TEXT = '#0F1720'
HIGHLIGHT = '#EAF4FF'
LOGO_PATH = 'logo.png'  # place logo here in project root
DEVELOPER = 'Ammar Ali'
HOSPITAL_NAME = 'Ammar Hospital'
HOSPITAL_LOCATION = 'Lahore, Pakistan'
HOSPITAL_EMERGENCY = '+92 42 1234 567'    # replace with real number

root.configure(bg=BG)
default_font = tkfont.nametofont("TkDefaultFont")
default_font.configure(size=10, family="Segoe UI")
header_font = tkfont.Font(family="Segoe UI", size=18, weight="bold")
sub_font = tkfont.Font(family="Segoe UI", size=11)

style = ttk.Style()
style.theme_use('clam')
style.configure('TNotebook', background=BG, borderwidth=0)
style.configure('TNotebook.Tab', padding=[12,8], font=('Segoe UI', 11, 'bold'))
style.configure('Accent.TButton', foreground='white', background=ACCENT, font=('Segoe UI',11,'bold'), padding=10)
style.map('Accent.TButton', background=[('active', '#007A9E')])
style.configure('Ghost.TButton', foreground=PRIMARY, background=CARD, font=('Segoe UI',10,'bold'))
style.configure('Card.TFrame', background=CARD)
style.configure('Card.TLabel', background=CARD, foreground=TEXT, font=('Segoe UI',11))
style.configure('Header.TLabel', background=PRIMARY, foreground='white', font=('Segoe UI',18,'bold'))
# Treeview styling (heading colors)
style.configure('Treeview', background='white', foreground=TEXT, fieldbackground='white')
style.map('Treeview', background=[('selected', HIGHLIGHT)])

# Header (logo + hospital, location, emergency and developer + live clock)
header = Frame(root, bg=PRIMARY, height=92)
header.pack(side=TOP, fill=X)

# Left: logo
logo_frame = Frame(header, bg=PRIMARY)
logo_frame.pack(side=LEFT, padx=12, pady=10)
logo_label = Label(logo_frame, bg=PRIMARY)
if os.path.exists(LOGO_PATH):
    try:
        if HAS_PIL:
            img = Image.open(LOGO_PATH)
            img = img.resize((64,64), Image.ANTIALIAS)
            logo_img = ImageTk.PhotoImage(img)
            logo_label.configure(image=logo_img)
            logo_label.image = logo_img
        else:
            logo_img = PhotoImage(file=LOGO_PATH)
            logo_label.configure(image=logo_img)
            logo_label.image = logo_img
    except Exception:
        logo_label.configure(text="🏥", fg='white', font=('Segoe UI',22), bg=PRIMARY)
else:
    logo_label.configure(text="🏥", fg='white', font=('Segoe UI',22), bg=PRIMARY)
logo_label.pack()

# Center: hospital info
title_frame = Frame(header, bg=PRIMARY)
title_frame.pack(side=LEFT, fill=BOTH, expand=True)
Label(title_frame, text=HOSPITAL_NAME, bg=PRIMARY, fg='white', font=('Segoe UI',18,'bold')).pack(anchor='w', padx=4, pady=(6,0))
Label(title_frame, text=f"{HOSPITAL_LOCATION} — Emergency: {HOSPITAL_EMERGENCY}", bg=PRIMARY, fg='white', font=('Segoe UI',10)).pack(anchor='w', padx=4)

# Right: live clock and developer
dev_frame = Frame(header, bg=PRIMARY)
dev_frame.pack(side=RIGHT, padx=16, pady=6)
clock_lbl = Label(dev_frame, text='', bg=PRIMARY, fg='white', font=('Segoe UI',11))
clock_lbl.pack(anchor='e')
Label(dev_frame, text=f"Developed by {DEVELOPER}", bg=PRIMARY, fg='white', font=('Segoe UI',9)).pack(anchor='e')

def update_clock():
    now = datetime.now().strftime('%a, %d %b %Y %H:%M:%S')
    clock_lbl.config(text=now)
    root.after(1000, update_clock)

update_clock()

# Main container
container = Frame(root, bg=BG)
container.pack(fill=BOTH, expand=True, padx=20, pady=20)

# Left sidebar for quick stats/actions + main content area
sidebar = Frame(container, bg=CARD, width=260, padx=12, pady=12)
sidebar.pack(side=LEFT, fill=Y, padx=(0,12), pady=12)
content = Frame(container, bg=BG)
content.pack(side=RIGHT, fill=BOTH, expand=True)

tab_control = ttk.Notebook(content)

# ------------------- PATIENT TAB -------------------
tab1 = Frame(tab_control, bg=BG)
tab_control.add(tab1, text='Add Patient')

card = Frame(tab1, bg=CARD, padx=20, pady=20)
card.pack(fill=BOTH, expand=True, padx=40, pady=20)
card.columnconfigure(1, weight=1)

Label(card, text="Patient ID", bg=CARD, font=('Segoe UI',11)).grid(row=0, column=0, padx=10, pady=8, sticky='w')
entry_pid = ttk.Entry(card, font=('Segoe UI',11))
entry_pid.grid(row=0, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Name", bg=CARD, font=('Segoe UI',11)).grid(row=1, column=0, padx=10, pady=8, sticky='w')
entry_pname = ttk.Entry(card, font=('Segoe UI',11))
entry_pname.grid(row=1, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Age", bg=CARD, font=('Segoe UI',11)).grid(row=2, column=0, padx=10, pady=8, sticky='w')
entry_page = ttk.Entry(card, font=('Segoe UI',11))
entry_page.grid(row=2, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Gender", bg=CARD, font=('Segoe UI',11)).grid(row=3, column=0, padx=10, pady=8, sticky='w')
gender_var = StringVar()
gender_combobox = ttk.Combobox(card, textvariable=gender_var, values=["Male","Female"], state='readonly', font=('Segoe UI',11))
gender_combobox.current(0)
gender_combobox.grid(row=3, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Phone", bg=CARD, font=('Segoe UI',11)).grid(row=4, column=0, padx=10, pady=8, sticky='w')
entry_pphone = ttk.Entry(card, font=('Segoe UI',11))
entry_pphone.grid(row=4, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Portal PIN (optional)", bg=CARD, font=('Segoe UI',11)).grid(row=5, column=0, padx=10, pady=8, sticky='w')
entry_ppin = ttk.Entry(card, font=('Segoe UI',11), show='*')
entry_ppin.grid(row=5, column=1, padx=10, pady=8, sticky='we')

ttk.Button(card, text="Add Patient", command=add_patient, style='Accent.TButton').grid(row=6, column=0, columnspan=2, pady=14, padx=10, sticky='we')
ttk.Button(card, text="View Patients", command=view_patients, style='Accent.TButton').grid(row=7, column=0, columnspan=2, pady=0, padx=10, sticky='we')
ttk.Button(card, text="Manage Account", command=lambda: manage_patient_account(), style='Ghost.TButton').grid(row=8, column=0, columnspan=2, pady=8, padx=10, sticky='we')

# ------------------- DOCTOR TAB -------------------
tab2 = Frame(tab_control, bg=BG)
tab_control.add(tab2, text='Add Doctor')

card = Frame(tab2, bg=CARD, padx=20, pady=20)
card.pack(fill=BOTH, expand=True, padx=40, pady=20)
card.columnconfigure(1, weight=1)

Label(card, text="Doctor ID", bg=CARD, font=('Segoe UI',11)).grid(row=0, column=0, padx=10, pady=8, sticky='w')
entry_did = ttk.Entry(card, font=('Segoe UI',11))
entry_did.grid(row=0, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Name", bg=CARD, font=('Segoe UI',11)).grid(row=1, column=0, padx=10, pady=8, sticky='w')
entry_dname = ttk.Entry(card, font=('Segoe UI',11))
entry_dname.grid(row=1, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Specialization", bg=CARD, font=('Segoe UI',11)).grid(row=2, column=0, padx=10, pady=8, sticky='w')
entry_dspec = ttk.Entry(card, font=('Segoe UI',11))
entry_dspec.grid(row=2, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Phone", bg=CARD, font=('Segoe UI',11)).grid(row=3, column=0, padx=10, pady=8, sticky='w')
entry_dphone = ttk.Entry(card, font=('Segoe UI',11))
entry_dphone.grid(row=3, column=1, padx=10, pady=8, sticky='we')

ttk.Button(card, text="Add Doctor", command=add_doctor, style='Accent.TButton').grid(row=4, column=0, columnspan=2, pady=14, padx=10, sticky='we')
ttk.Button(card, text="View Doctors", command=view_doctors, style='Accent.TButton').grid(row=5, column=0, columnspan=2, pady=0, padx=10, sticky='we')

# ------------------- APPOINTMENT TAB -------------------
tab3 = Frame(tab_control, bg=BG)
tab_control.add(tab3, text='Book Appointment')

card = Frame(tab3, bg=CARD, padx=20, pady=20)
card.pack(fill=BOTH, expand=True, padx=40, pady=20)
card.columnconfigure(1, weight=1)

Label(card, text="Appointment ID", bg=CARD, font=('Segoe UI',11)).grid(row=0, column=0, padx=10, pady=8, sticky='w')
entry_aid = ttk.Entry(card, font=('Segoe UI',11))
entry_aid.grid(row=0, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Patient ID", bg=CARD, font=('Segoe UI',11)).grid(row=1, column=0, padx=10, pady=8, sticky='w')
entry_apid = ttk.Entry(card, font=('Segoe UI',11))
entry_apid.grid(row=1, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Doctor ID", bg=CARD, font=('Segoe UI',11)).grid(row=2, column=0, padx=10, pady=8, sticky='w')
entry_adid = ttk.Entry(card, font=('Segoe UI',11))
entry_adid.grid(row=2, column=1, padx=10, pady=8, sticky='we')

Label(card, text="Date (YYYY-MM-DD)", bg=CARD, font=('Segoe UI',11)).grid(row=3, column=0, padx=10, pady=8, sticky='w')
entry_adate = ttk.Entry(card, font=('Segoe UI',11))
entry_adate.grid(row=3, column=1, padx=10, pady=8, sticky='we')

ttk.Button(card, text="Book Appointment", command=add_appointment, style='Accent.TButton').grid(row=4, column=0, columnspan=2, pady=14, padx=10, sticky='we')
ttk.Button(card, text="View Appointments", command=view_appointments, style='Accent.TButton').grid(row=5, column=0, columnspan=2, pady=0, padx=10, sticky='we')

# ------------------- SIDEBAR (Dashboard) -------------------
# Stats labels
Label(sidebar, text="Dashboard", bg=CARD, fg=PRIMARY, font=('Segoe UI',14,'bold')).pack(anchor='w', pady=(2,10))
stat_frame = Frame(sidebar, bg=CARD)
stat_frame.pack(fill=X, pady=(0,10))

lbl_patients_title = Label(stat_frame, text='Patients', bg=CARD, fg=TEXT, font=('Segoe UI',10))
lbl_patients_title.grid(row=0, column=0, sticky='w')
lbl_patients_val = Label(stat_frame, text='0', bg=CARD, fg=PRIMARY, font=('Segoe UI',16,'bold'))
lbl_patients_val.grid(row=1, column=0, sticky='w')

lbl_doctors_title = Label(stat_frame, text='Doctors', bg=CARD, fg=TEXT, font=('Segoe UI',10))
lbl_doctors_title.grid(row=0, column=1, sticky='w', padx=(20,0))
lbl_doctors_val = Label(stat_frame, text='0', bg=CARD, fg=PRIMARY, font=('Segoe UI',16,'bold'))
lbl_doctors_val.grid(row=1, column=1, sticky='w', padx=(20,0))

lbl_appts_title = Label(stat_frame, text='Appointments', bg=CARD, fg=TEXT, font=('Segoe UI',10))
lbl_appts_title.grid(row=2, column=0, sticky='w', pady=(10,0))
lbl_appts_val = Label(stat_frame, text='0', bg=CARD, fg=PRIMARY, font=('Segoe UI',16,'bold'))
lbl_appts_val.grid(row=3, column=0, sticky='w')

# Quick actions
Label(sidebar, text='Quick Actions', bg=CARD, fg=TEXT, font=('Segoe UI',11,'bold')).pack(anchor='w', pady=(12,4))
ttk.Button(sidebar, text='Add Patient', style='Accent.TButton', command=lambda: tab_control.select(tab1)).pack(fill=X, pady=6)
ttk.Button(sidebar, text='Add Doctor', style='Accent.TButton', command=lambda: tab_control.select(tab2)).pack(fill=X, pady=6)
ttk.Button(sidebar, text='Book Appointment', style='Accent.TButton', command=lambda: tab_control.select(tab3)).pack(fill=X, pady=6)
# Patient Portal and report actions
ttk.Button(sidebar, text='Patient Portal', style='Ghost.TButton', command=lambda: patient_portal_login()).pack(fill=X, pady=6)
ttk.Button(sidebar, text='Add Report', style='Ghost.TButton', command=lambda: add_report()).pack(fill=X, pady=6)

# Theme selector
Label(sidebar, text='Theme', bg=CARD, fg=TEXT, font=('Segoe UI',10,'bold')).pack(anchor='w', pady=(12,2))
theme_combo = ttk.Combobox(sidebar, values=['Default','Calm'], state='readonly')
theme_combo.set('Default')
theme_combo.pack(fill=X)

def apply_theme(name):
    theme_map = {
        'Default': {'PRIMARY':'#0A3D62','ACCENT':'#007BFF','BG':'#F6F9FC','HIGHLIGHT':'#EAF4FF'},
        'Calm': {'PRIMARY':'#2E8B57','ACCENT':'#FF6F61','BG':'#F4F7FA','HIGHLIGHT':'#E6F4FF'}
    }
    t = theme_map.get(name, theme_map['Default'])
    global PRIMARY, ACCENT, BG, HIGHLIGHT
    PRIMARY = t['PRIMARY']
    ACCENT = t['ACCENT']
    BG = t['BG']
    HIGHLIGHT = t['HIGHLIGHT']
    style.configure('Accent.TButton', background=ACCENT)
    style.configure('Ghost.TButton', foreground=PRIMARY)
    header.configure(bg=PRIMARY)
    for w in header.winfo_children():
        try:
            w.configure(bg=PRIMARY)
        except Exception:
            pass
    root.configure(bg=BG)

theme_combo.bind('<<ComboboxSelected>>', lambda e: apply_theme(theme_combo.get()))

# Refresh stats function
def refresh_stats():
    c.execute('SELECT COUNT(*) FROM Patients')
    lbl_patients_val.config(text=str(c.fetchone()[0]))
    c.execute('SELECT COUNT(*) FROM Doctors')
    lbl_doctors_val.config(text=str(c.fetchone()[0]))
    c.execute('SELECT COUNT(*) FROM Appointments')
    lbl_appts_val.config(text=str(c.fetchone()[0]))

# Refresh button
ttk.Button(sidebar, text='Refresh', style='Ghost.TButton', command=refresh_stats).pack(fill=X, pady=(12,6))

# Footer in sidebar
Label(sidebar, text=f"{DEVELOPER}", bg=CARD, fg='gray20', font=('Segoe UI',9)).pack(side=BOTTOM, pady=6)

# Pack tabs inside main content
tab_control.pack(expand=1, fill='both')

# initial stats load
refresh_stats()

root.mainloop()
