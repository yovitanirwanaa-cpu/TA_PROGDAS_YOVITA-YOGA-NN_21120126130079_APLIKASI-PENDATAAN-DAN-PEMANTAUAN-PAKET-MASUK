from collections import deque
import hashlib
import os
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog, ttk
from tkinter import font as tkfont

GREEN, DARK, LIME = "#105666", "#0A3323", "#6F8449"  # GREEN = midnight green, DARK = dark green
MINT, BG, WHITE = "#E3E8C6", "#faf9f2", "#FFFEF6"  # BG = beige
SOFT = "#DAD8B0"
ROSY = "#D3968C"  # rosy brown
PINK, PINK_DARK, PINK_LIGHT = "#CB8D95", "#A7626B", "#E79897"  # aksen pink halaman login
YEL, TEXT, MUTED, RED = "#839958", "#14291F", "#6B7358", "#A8564B"  # YEL = moss green
REG_CODE = "TITIP2026"  # kode untuk mendaftarkan petugas baru (ubah sesuai kebutuhan)
FONT = "Segoe UI"
EKSPEDISI = ["JNE", "J&T", "SiCepat", "Anteraja", "Pos Indonesia", "Shopee Express",
             "GoSend/Grab", "Ninja Xpress", "Lainnya"]
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "titip.db")
NOW = lambda: datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------- Database ----------
class DB:
    def __init__(self):
        self.c = sqlite3.connect(DB_PATH)
        self.c.row_factory = sqlite3.Row
        self.c.execute("""CREATE TABLE IF NOT EXISTS paket(
            id INTEGER PRIMARY KEY AUTOINCREMENT, resi TEXT, penerima TEXT, unit TEXT,
            ekspedisi TEXT, pengirim TEXT, catatan TEXT, petugas TEXT, tgl_terima TEXT,
            status TEXT DEFAULT 'Menunggu', tgl_ambil TEXT, pengambil TEXT)""")
        self.c.execute("CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, nama TEXT, salt TEXT, hash TEXT)")
        self.c.commit()
        if not self.q("SELECT 1 FROM users"):
            self.add_user("admin", "Administrator", "admin123")

    def q(self, sql, a=()):
        return self.c.execute(sql, a).fetchall()

    def x(self, sql, a=()):
        cur = self.c.execute(sql, a)
        self.c.commit()
        return cur.lastrowid

    @staticmethod
    def hp(salt, pw):
        return hashlib.sha256((salt + pw).encode()).hexdigest()

    def add_user(self, u, nama, pw):
        salt = os.urandom(8).hex()
        self.x("INSERT INTO users VALUES(?,?,?,?)", (u, nama, salt, self.hp(salt, pw)))

    def check(self, u, pw):
        r = self.q("SELECT * FROM users WHERE username=?", (u.strip().lower(),))
        return r[0] if r and r[0]["hash"] == self.hp(r[0]["salt"], pw) else None


# ---------- Struktur data: Queue & Stack ----------
class AntreanPaket:
    """QUEUE (FIFO): paket yang lebih dulu diterima, lebih dulu dilayani."""
    def __init__(s):
        s._d = deque()

    def enqueue(s, pid):
        s._d.append(pid)

    def dequeue(s):
        return s._d.popleft() if s._d else None

    def peek(s):
        return s._d[0] if s._d else None

    def hapus(s, pid):
        if pid in s._d:
            s._d.remove(pid)

    def muat(s, ids):
        s._d = deque(ids)

    def daftar(s):
        return list(s._d)

    def __len__(s):
        return len(s._d)


class TumpukanUndo:
    """STACK (LIFO): tindakan terakhir dibatalkan lebih dulu."""
    def __init__(s, batas=50):
        s._l, s.batas = [], batas

    def push(s, jenis, data):
        s._l.append((jenis, data))
        if len(s._l) > s.batas:
            s._l.pop(0)

    def pop(s):
        return s._l.pop() if s._l else None

    def peek(s):
        return s._l[-1] if s._l else None

    def kosong(s):
        return not s._l

    def __len__(s):
        return len(s._l)


# ---------- Komponen rounded ----------
def FH():
    
    return tkfont.Font(family=FONT, size=10).metrics("linespace") + 24


def rrect(c, x1, y1, x2, y2, r, **kw):
    p = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2, x2-r, y2,
         x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1]
    return c.create_polygon(p, smooth=True, **kw)


class Card(tk.Canvas):
   
    def __init__(s, parent, fill=WHITE, radius=14, pad=16, height=None, border=None):
        super().__init__(parent, bg=parent["bg"], highlightthickness=0, height=height or 10)
        s.fill, s.r, s.pad, s.border = fill, radius, pad, border or (SOFT if fill == WHITE else fill)
        s.inner = tk.Frame(s, bg=fill)
        s.win = s.create_window(pad, pad, window=s.inner, anchor="nw")
        s.bind("<Configure>", s._draw)

    def _draw(s, e):
        s.delete("bg")
        rrect(s, 1, 1, e.width-1, e.height-1, s.r, fill=s.fill, outline=s.border, tags="bg")
        s.tag_lower("bg")
        s.itemconfig(s.win, width=max(e.width-2*s.pad, 1), height=max(e.height-2*s.pad, 1))


class RBtn(tk.Canvas):
   
    def __init__(s, parent, text, cmd, bg=GREEN, fg=WHITE, hover=DARK, w=130, h=40):
        super().__init__(parent, width=w, height=h, bg=parent["bg"], highlightthickness=0, cursor="hand2")
        s.w, s.h, s.t, s.cmd = w, h, text, cmd
        s.style(bg, fg, hover)
        s.bind("<Enter>", lambda e: s.draw(s.hv))
        s.bind("<Leave>", lambda e: s.draw(s.bg))
        s.bind("<Button-1>", lambda e: s.cmd())

    def style(s, bg, fg, hover):
        s.bg, s.fg, s.hv = bg, fg, hover
        s.draw(bg)

    def draw(s, c):
        s.delete("all")
        rrect(s, 1, 1, s.w-1, s.h-1, 10, fill=c, outline=c)
        s.create_text(s.w/2, s.h/2, text=s.t, fill=s.fg, font=(FONT, 10, "bold"))


def rounded_entry(parent, var, bg=WHITE, width=None, show=''):
    box = Card(parent, fill=BG, radius=10, pad=8, height=FH(), border=MINT)
    e = tk.Entry(box.inner, textvariable=var, relief="flat", bg=BG, fg=TEXT, font=(FONT, 10),
                 insertbackground=DARK, highlightthickness=0, width=width or 20, show=show)
    e.pack(fill="both", expand=True)
    return box, e


class Field(tk.Frame):
    def __init__(s, parent, label, values=None, secret=False):
        super().__init__(parent, bg=WHITE)
        tk.Label(s, text=label, bg=WHITE, fg=DARK, font=(FONT, 9, "bold")).pack(anchor="w")
        s.var = tk.StringVar()
        if values:
            box = Card(s, fill=BG, radius=10, pad=6, height=FH(), border=MINT)
            ttk.Combobox(box.inner, textvariable=s.var, values=values, style="T.TCombobox").pack(fill="both", expand=True)
        else:
            box, _ = rounded_entry(s, s.var, show='•' if secret else '')
        box.pack(fill="x", pady=(3, 10))


class ScrollFrame(tk.Frame):
    
    def __init__(s, parent, bg=WHITE):
        super().__init__(parent, bg=bg)
        s.cv = tk.Canvas(s, bg=bg, highlightthickness=0, yscrollincrement=24)
        sb = ttk.Scrollbar(s, orient="vertical", command=s.cv.yview)
        s.cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        s.cv.pack(side="left", fill="both", expand=True)
        s.body = tk.Frame(s.cv, bg=bg)
        s.win = s.cv.create_window(0, 0, window=s.body, anchor="nw")
        s.body.bind("<Configure>", lambda e: s.cv.configure(scrollregion=s.cv.bbox("all")))
        s.cv.bind("<Configure>", lambda e: s.cv.itemconfig(s.win, width=e.width))
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            s.bind_all(ev, s._wheel, add="+")

    def _wheel(s, e):
        if not s.winfo_exists():
            return
        w = s.winfo_containing(*s.winfo_pointerxy())
        while w is not None and w is not s:
            w = w.master
        if w is s:
            s.cv.yview_scroll(-1 if (e.num == 4 or e.delta > 0) else 1, "units")


def make_tree(parent, cols, widths, height=5):
    f = tk.Frame(parent, bg=WHITE)
    t = ttk.Treeview(f, columns=[c[0] for c in cols], show="headings", height=height, style="T.Treeview")
    for (k, label), w in zip(cols, widths):
        t.heading(k, text=label)
        t.column(k, width=w, anchor="w")
    sb = ttk.Scrollbar(f, orient="vertical", command=t.yview)
    t.configure(yscrollcommand=sb.set)
    t.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    t.tag_configure("wait", background="#F4E2DD")
    t.tag_configure("done", background=WHITE)
    return f, t


def heading(parent, text, sub=None):
    tk.Label(parent, text=text, bg=parent["bg"], fg=DARK, font=(FONT, 20, "bold")).pack(anchor="w")
    if sub:
        tk.Label(parent, text=sub, bg=parent["bg"], fg=MUTED, font=(FONT, 10)).pack(anchor="w", pady=(0, 12))


# ---------- Halaman: Beranda ----------
class Beranda(tk.Frame):
    def __init__(s, app):
        super().__init__(app.body, bg=BG)
        s.app = app
        heading(s, f"Halo, {app.user['nama']}", "Ringkasan paket hari ini di pos Anda.")
        row = tk.Frame(s, bg=BG)
        row.pack(fill="x", pady=(0, 14))
        s.stat = {}
        for i, (k, label, fill, fg) in enumerate([("total", "Total Paket", GREEN, WHITE),
                                                   ("wait", "Menunggu Diambil", YEL, DARK),
                                                   ("out", "Diambil Hari Ini", ROSY, DARK)]):
            row.columnconfigure(i, weight=1, uniform="a")
            c = Card(row, fill=fill, height=110)
            c.grid(row=0, column=i, sticky="ew", padx=6)
            s.stat[k] = tk.Label(c.inner, text="0", bg=fill, fg=fg, font=(FONT, 32, "bold"))
            s.stat[k].pack(anchor="w")
            tk.Label(c.inner, text=label, bg=fill, fg=fg, font=(FONT, 10, "bold")).pack(anchor="w")
        card = Card(s)
        card.pack(fill="both", expand=True, padx=6)
        top = tk.Frame(card.inner, bg=WHITE)
        top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text="Antrean paket menunggu (urut datang)", bg=WHITE, fg=DARK, font=(FONT, 12, "bold")).pack(side="left")
        RBtn(top, "Tandai Diambil", s.layani, w=150, h=36).pack(side="right")
        tk.Label(card.inner, text="Pilih paket mana pun yang diambil pemiliknya. Pengambilan tidak harus berurutan.",
                 bg=WHITE, fg=MUTED, font=(FONT, 9)).pack(anchor="w", pady=(0, 6))
        f, s.tree = make_tree(card.inner, [("no", "No."), ("resi", "No. Resi"), ("penerima", "Penerima"), ("unit", "Unit/Ruang"),
                                           ("eks", "Ekspedisi"), ("tgl", "Diterima")], [50, 140, 160, 110, 110, 130])
        f.pack(fill="both", expand=True)

    def refresh(s):
        db = s.app.db
        today = datetime.now().strftime("%Y-%m-%d")
        s.stat["total"].config(text=db.q("SELECT COUNT(*) n FROM paket")[0]["n"])
        s.stat["wait"].config(text=db.q("SELECT COUNT(*) n FROM paket WHERE status='Menunggu'")[0]["n"])
        s.stat["out"].config(text=db.q("SELECT COUNT(*) n FROM paket WHERE tgl_ambil LIKE ?", (today+"%",))[0]["n"])
        s.tree.delete(*s.tree.get_children())
        for n, pid in enumerate(s.app.antrean.daftar()[:30], 1):
            rows = db.q("SELECT * FROM paket WHERE id=?", (pid,))
            if rows:
                r = rows[0]
                s.tree.insert("", "end", iid=pid, tags=("wait",),
                              values=(n, r["resi"], r["penerima"], r["unit"], r["ekspedisi"], r["tgl_terima"]))

    def layani(s):
        """Tandai paket TERPILIH diambil. Urutan datang tidak mengikat: paket di posisi mana pun keluar dari antrean (hapus)."""
        a, sel = s.app, s.tree.selection()
        if not sel:
            return messagebox.showinfo("TITIP", "Pilih paket yang diambil dari daftar terlebih dahulu.")
        pid = int(sel[0])
        r = a.db.q("SELECT * FROM paket WHERE id=?", (pid,))[0]
        who = simpledialog.askstring("Pengambilan Paket", f"Paket {r['resi']} untuk {r['penerima']} ({r['unit']}).\nNama pengambil:",
                                     initialvalue=r["penerima"])
        if who:
            a.undo.push("diambil", dict(r))
            a.antrean.hapus(pid)
            a.db.x("UPDATE paket SET status='Diambil', tgl_ambil=?, pengambil=? WHERE id=?", (NOW(), who.strip(), pid))
            s.refresh()


# ---------- Halaman: Catat Paket ----------
class Catat(tk.Frame):
    def __init__(s, app):
        super().__init__(app.body, bg=BG)
        s.app, s.edit_id = app, None
        s.title = tk.Label(s, bg=BG, fg=DARK, font=(FONT, 20, "bold"))
        s.title.pack(anchor="w")
        tk.Label(s, text="Isi data paket yang baru diterima.", bg=BG, fg=MUTED, font=(FONT, 10)).pack(anchor="w", pady=(0, 12))
        card = Card(s, pad=22)
        card.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        bar = tk.Frame(card.inner, bg=WHITE)
        bar.pack(side="bottom", anchor="e", pady=(8, 0))
        RBtn(bar, "Reset", s.reset, bg=MINT, fg=DARK, hover="#DCD9AF", w=110).pack(side="left", padx=6)
        RBtn(bar, "Simpan Paket", s.save, w=160).pack(side="left")
        sf = ScrollFrame(card.inner)
        sf.pack(fill="both", expand=True)
        g = sf.body
        g.columnconfigure((0, 1), weight=1, uniform="c")
        names = [("resi", "No. Resi *"), ("ekspedisi", "Ekspedisi"), ("penerima", "Nama Penerima *"),
                 ("unit", "Unit / Ruang / Alamat *"), ("pengirim", "Nama Pengirim"), ("petugas", "Petugas Penerima"),
                 ("catatan", "Catatan (opsional)")]
        s.f = {}
        for i, (k, lbl) in enumerate(names):
            s.f[k] = Field(g, lbl, EKSPEDISI if k == "ekspedisi" else None)
            if k == "catatan":
                s.f[k].grid(row=3, column=0, columnspan=2, sticky="ew", padx=8)
            else:
                s.f[k].grid(row=i//2, column=i % 2, sticky="ew", padx=8)
        s.reset()

    def reset(s):
        s.edit_id = None
        s.title.config(text="Catat Paket Baru")
        last = s.f["petugas"].var.get() or s.app.user["nama"]
        for f in s.f.values():
            f.var.set("")
        s.f["petugas"].var.set(last)

    def load(s, r):
        s.edit_id = r["id"]
        s.title.config(text="Ubah Data Paket")
        for k, f in s.f.items():
            f.var.set(r[k] or "")

    def save(s):
        v = {k: f.var.get().strip() for k, f in s.f.items()}
        if not (v["resi"] and v["penerima"] and v["unit"]):
            return messagebox.showwarning("TITIP", "No. resi, penerima, dan unit wajib diisi.")
        db = s.app.db
        dup = db.q("SELECT id FROM paket WHERE resi=? AND id IS NOT ?", (v["resi"], s.edit_id))
        if dup and not messagebox.askyesno("TITIP", "No. resi ini sudah tercatat. Tetap simpan?"):
            return
        if s.edit_id:
            s.app.undo.push("ubah", dict(db.q("SELECT * FROM paket WHERE id=?", (s.edit_id,))[0]))
            db.x("""UPDATE paket SET resi=?,penerima=?,unit=?,ekspedisi=?,pengirim=?,catatan=?,petugas=? WHERE id=?""",
                 (v["resi"], v["penerima"], v["unit"], v["ekspedisi"], v["pengirim"], v["catatan"], v["petugas"], s.edit_id))
            msg = "Data paket diperbarui."
        else:
            pid = db.x("""INSERT INTO paket(resi,penerima,unit,ekspedisi,pengirim,catatan,petugas,tgl_terima)
                    VALUES(?,?,?,?,?,?,?,?)""",
                 (v["resi"], v["penerima"], v["unit"], v["ekspedisi"], v["pengirim"], v["catatan"], v["petugas"], NOW()))
            s.app.antrean.enqueue(pid)
            s.app.undo.push("tambah", pid)
            msg = "Paket berhasil dicatat."
        messagebox.showinfo("TITIP", msg)
        s.reset()
        s.app.show("data")

    def refresh(s):
        pass


# ---------- Halaman: Data Paket & Riwayat ----------
class Daftar(tk.Frame):
    def __init__(s, app, mode):
        super().__init__(app.body, bg=BG)
        s.app, s.mode = app, mode
        if mode == "data":
            heading(s, "Data Paket", "Cari, ubah, dan perbarui status pengambilan.")
        else:
            heading(s, "Riwayat Paket", "Arsip paket yang sudah diambil.")
        card = Card(s, pad=18)
        card.pack(fill="both", expand=True, padx=6)
        top = tk.Frame(card.inner, bg=WHITE)
        top.pack(fill="x", pady=(0, 10))
        s.q = tk.StringVar()
        box, _ = rounded_entry(top, s.q, width=34)
        box.pack(side="left", fill="x", expand=True, padx=(0, 10))
        s.q.trace_add("write", lambda *a: s.refresh())
        s.st = tk.StringVar(value="Semua")
        if mode == "data":
            cb = ttk.Combobox(top, textvariable=s.st, values=["Semua", "Menunggu", "Diambil"], width=11,
                              state="readonly", style="T.TCombobox")
            cb.pack(side="left", padx=(0, 10))
            cb.bind("<<ComboboxSelected>>", lambda e: s.refresh())
            cols = [("resi", "No. Resi"), ("penerima", "Penerima"), ("unit", "Unit/Ruang"), ("eks", "Ekspedisi"),
                    ("tgl", "Diterima"), ("status", "Status")]
            w = [140, 160, 110, 110, 130, 90]
        else:
            
            cols = [("resi", "No. Resi"), ("penerima", "Penerima"), ("unit", "Unit/Ruang"), ("tgl", "Diterima"),
                    ("ambil", "Diambil"), ("oleh", "Pengambil")]
            w = [140, 150, 100, 130, 130, 130]
        bar = tk.Frame(card.inner, bg=WHITE)
        bar.pack(side="bottom", fill="x", pady=(10, 0))
        f, s.tree = make_tree(card.inner, cols, w, height=6)
        f.pack(fill="both", expand=True)
        s.tree.bind("<Double-1>", lambda e: s.detail())
        RBtn(bar, "Detail", s.detail, bg=MINT, fg=DARK, hover="#DCD9AF", w=100).pack(side="left", padx=(0, 6))
        if mode == "data":
            RBtn(bar, "Tandai Diambil", s.take, w=150).pack(side="left", padx=6)
            RBtn(bar, "Ubah", s.edit, bg=YEL, fg=DARK, hover="#6F8449", w=90).pack(side="left", padx=6)
            RBtn(bar, "Hapus", s.delete, bg=RED, hover="#8A463D", w=90).pack(side="right")
            RBtn(bar, "Urungkan", s.app.urungkan, bg=MINT, fg=DARK, hover="#DCD9AF", w=100).pack(side="right", padx=6)
        else:
            RBtn(bar, "Batalkan Pengambilan", s.undo, bg=ROSY, fg=DARK, hover="#C0817A", w=190).pack(side="left", padx=6)

    def sel(s):
        i = s.tree.selection()
        if not i:
            messagebox.showinfo("TITIP", "Pilih salah satu paket terlebih dahulu.")
            return None
        return s.app.db.q("SELECT * FROM paket WHERE id=?", (i[0],))[0]

    def refresh(s):
        like = f"%{s.q.get().strip()}%"
        sql = "SELECT * FROM paket WHERE (resi LIKE ? OR penerima LIKE ? OR unit LIKE ? OR ekspedisi LIKE ? OR pengirim LIKE ?)"
        a = [like] * 5
        if s.mode == "riwayat":
            sql += " AND status='Diambil'"
        elif s.st.get() != "Semua":
            sql += " AND status=?"
            a.append(s.st.get())
        s.rows = s.app.db.q(sql + " ORDER BY id DESC", a)
        s.tree.delete(*s.tree.get_children())
        for r in s.rows:
            if s.mode == "data":
                vals = (r["resi"], r["penerima"], r["unit"], r["ekspedisi"], r["tgl_terima"], r["status"])
            else:
                vals = (r["resi"], r["penerima"], r["unit"], r["tgl_terima"], r["tgl_ambil"], r["pengambil"])
            s.tree.insert("", "end", iid=r["id"], values=vals, tags=("wait" if r["status"] == "Menunggu" else "done",))

    def detail(s):
        r = s.sel()
        if r:
            t = (f"No. Resi      : {r['resi']}\nEkspedisi     : {r['ekspedisi']}\nPenerima      : {r['penerima']}\n"
                 f"Unit/Ruang    : {r['unit']}\nPengirim      : {r['pengirim'] or '-'}\nPetugas       : {r['petugas'] or '-'}\n"
                 f"Diterima      : {r['tgl_terima']}\nStatus        : {r['status']}\n"
                 f"Diambil       : {r['tgl_ambil'] or '-'}\nPengambil     : {r['pengambil'] or '-'}\nCatatan       : {r['catatan'] or '-'}")
            messagebox.showinfo("Detail Paket", t)

    def take(s):
        r = s.sel()
        if not r:
            return
        if r["status"] == "Diambil":
            return messagebox.showinfo("TITIP", "Paket ini sudah ditandai diambil.")
        who = simpledialog.askstring("Pengambilan Paket", f"Nama pengambil paket {r['resi']}:", initialvalue=r["penerima"])
        if who:
            s.app.undo.push("diambil", dict(r))
            s.app.antrean.hapus(r["id"])
            s.app.db.x("UPDATE paket SET status='Diambil', tgl_ambil=?, pengambil=? WHERE id=?", (NOW(), who.strip(), r["id"]))
            s.refresh()

    def undo(s):
        r = s.sel()
        if r and messagebox.askyesno("TITIP", "Kembalikan status paket menjadi Menunggu?"):
            s.app.db.x("UPDATE paket SET status='Menunggu', tgl_ambil=NULL, pengambil=NULL WHERE id=?", (r["id"],))
            s.app.sinkron()
            s.refresh()

    def edit(s):
        r = s.sel()
        if r:
            s.app.pages["catat"].load(r)
            s.app.show("catat")

    def delete(s):
        r = s.sel()
        if r and messagebox.askyesno("TITIP", f"Hapus data paket {r['resi']}? (Bisa diurungkan dengan tombol Urungkan atau Ctrl+Z.)"):
            s.app.undo.push("hapus", dict(r))
            s.app.antrean.hapus(r["id"])
            s.app.db.x("DELETE FROM paket WHERE id=?", (r["id"],))
            s.refresh()



# ---------- Login ----------
class Login(tk.Frame):
    def __init__(s, app):
        super().__init__(app, bg=BG)
        s.app, s.reg = app, False
        left = tk.Frame(s, bg=DARK, width=380)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        tk.Frame(left, bg=PINK, width=8).pack(side="right", fill="y")
        tk.Label(left, text="TITIP", bg=DARK, fg=WHITE, font=(FONT, 40, "bold")).pack(anchor="w", padx=42, pady=(170, 0))
        tk.Label(left, text="Terima, Titip, Info Paket", bg=DARK, fg=PINK_LIGHT, font=(FONT, 12, "bold")).pack(anchor="w", padx=42)
        tk.Label(left, text="Catat paket masuk, pantau status pengambilan, dan simpan riwayatnya dengan rapi.",
                 bg=DARK, fg="#B9C4A0", font=(FONT, 10), wraplength=290, justify="left").pack(anchor="w", padx=42, pady=16)
        right = tk.Frame(s, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        s.card = Card(right, pad=32, radius=18)
        s.card.place(relx=.5, rely=.5, anchor="center", width=410, height=440)
        i = s.card.inner
        s.h = tk.Label(i, bg=WHITE, fg=DARK, font=(FONT, 22, "bold"))
        s.h.pack(anchor="w")
        s.sub = tk.Label(i, bg=WHITE, fg=MUTED, font=(FONT, 10))
        s.sub.pack(anchor="w", pady=(0, 16))
        s.nama = Field(i, "Nama Lengkap")
        s.user = Field(i, "Username")
        s.pw = Field(i, "Kata Sandi", secret=True)
        s.kode = Field(i, "Kode Registrasi", secret=True)
        s.btn = RBtn(i, "", s.submit, bg=PINK, hover=PINK_DARK, w=344, h=44)
        s.link = tk.Label(i, bg=WHITE, fg=PINK, font=(FONT, 9, "bold"), cursor="hand2")
        s.link.bind("<Button-1>", lambda e: s.toggle())
        s.hint = tk.Label(i, bg=WHITE, fg=MUTED, font=(FONT, 8))
        app.bind("<Return>", lambda e: s.submit())
        s.render()

    def toggle(s):
        s.reg = not s.reg
        s.render()

    def render(s):
        for w in (s.nama, s.user, s.pw, s.kode, s.btn, s.link, s.hint):
            w.pack_forget()
        r = s.reg
        s.h.config(text="Daftar Petugas" if r else "Selamat Datang")
        s.sub.config(text="Buat akun petugas baru." if r else "Masuk untuk mengelola paket.")
        if r:
            s.nama.pack(fill="x")
        s.user.pack(fill="x")
        s.pw.pack(fill="x")
        if r:
            s.kode.pack(fill="x")
        s.btn.t = "Daftar" if r else "Masuk"
        s.btn.draw(s.btn.bg)
        s.btn.pack(pady=(6, 10))
        s.link.config(text="Sudah punya akun? Masuk" if r else "Petugas baru? Daftar di sini")
        s.link.pack()
        if not r and s.app.db.check("admin", "admin123"):
            s.hint.config(text="Usn / pass awal: admin / admin123")
            s.hint.pack(pady=(8, 0))
        s.card.place_configure(height=560 if r else 440)

    def submit(s):
        if not s.winfo_exists():
            return
        db, u, p = s.app.db, s.user.var.get().strip().lower(), s.pw.var.get()
        if not s.reg:
            r = db.check(u, p)
            if r:
                s.app.enter(r)
            else:
                messagebox.showwarning("TITIP", "Username atau kata sandi salah.")
            return
        n = s.nama.var.get().strip()
        if not (n and len(u) >= 3 and len(p) >= 6):
            return messagebox.showwarning("TITIP", "Lengkapi data. Username minimal 3 karakter dan kata sandi minimal 6 karakter.")
        if s.kode.var.get() != REG_CODE:
            return messagebox.showwarning("TITIP", "Kode registrasi salah.")
        try:
            db.add_user(u, n, p)
        except sqlite3.IntegrityError:
            return messagebox.showwarning("TITIP", "Username sudah dipakai.")
        if u != "admin" and db.check("admin", "admin123"):
            db.x("DELETE FROM users WHERE username='admin'")  # akun bawaan dihapus setelah ada petugas asli
        messagebox.showinfo("TITIP", "Akun petugas berhasil dibuat. Silakan masuk.")
        s.pw.var.set("")
        s.kode.var.set("")
        s.reg = False
        s.render()


# ---------- Aplikasi utama ----------
class App(tk.Tk):
    def __init__(s):
        super().__init__()
        s.title("TITIP — Terima, Titip, Informasi Paket")
        w, h = min(1040, s.winfo_screenwidth() - 40), min(720, s.winfo_screenheight() - 110)
        s.geometry(f"{w}x{h}+{max((s.winfo_screenwidth() - w) // 2, 0)}+{max((s.winfo_screenheight() - h) // 2 - 20, 0)}")
        s.minsize(860, 480)
        s.configure(bg=BG)
        s.db, s.user = DB(), None
        s.antrean, s.undo = AntreanPaket(), TumpukanUndo()
        st = ttk.Style(s)
        st.theme_use("clam")
        st.configure("T.Treeview", rowheight=32, font=(FONT, 10), background=WHITE, fieldbackground=WHITE,
                     foreground=TEXT, borderwidth=0)
        st.configure("T.Treeview.Heading", background=DARK, foreground=WHITE, font=(FONT, 10, "bold"), relief="flat", padding=6)
        st.map("T.Treeview", background=[("selected", MINT)], foreground=[("selected", DARK)])
        st.map("T.Treeview.Heading", background=[("active", GREEN)])
        st.configure("T.TCombobox", fieldbackground=BG, background=MINT, borderwidth=0, arrowcolor=DARK)
        s.login()

    def clear(s):
        if getattr(s, "anim", None):
            s.after_cancel(s.anim)
            s.anim = None
        for w in s.winfo_children():
            w.destroy()

    def login(s):
        s.clear()
        s.user = None
        s.unbind("<Control-z>")
        Login(s).pack(fill="both", expand=True)

    def enter(s, user):
        s.unbind("<Return>")
        s.user = user
        s.undo = TumpukanUndo()
        s.sinkron()
        s.clear()
        s.main()
        s.bind("<Control-z>", lambda e: s.urungkan())

    def sinkron(s):
        """Muat ulang queue dari database (paket Menunggu, urut penerimaan)."""
        s.antrean.muat([r["id"] for r in s.db.q("SELECT id FROM paket WHERE status='Menunggu' ORDER BY id")])

    def urungkan(s):
        """Pop dari stack lalu balikkan tindakan terakhir."""
        if not s.user:
            return
        t = s.undo.pop()
        if not t:
            return messagebox.showinfo("TITIP", "Tidak ada tindakan yang bisa diurungkan.")
        jenis, d = t
        if jenis == "tambah":
            s.db.x("DELETE FROM paket WHERE id=?", (d,))
        else:  # hapus / ubah / diambil: kembalikan baris lama
            k = list(d)
            s.db.x(f"INSERT OR REPLACE INTO paket({','.join(k)}) VALUES({','.join('?' * len(k))})", [d[c] for c in k])
        s.sinkron()
        for p in s.pages.values():
            p.refresh()
        messagebox.showinfo("TITIP", f"Tindakan '{jenis}' berhasil diurungkan.")

    def logout(s):
        if messagebox.askyesno("TITIP", "Keluar dari akun petugas?"):
            s.login()

    def main(s):
        nav = tk.Frame(s, bg=DARK, height=72)
        nav.pack(fill="x")
        nav.pack_propagate(False)
        tk.Label(nav, text="TITIP", bg=DARK, fg=WHITE, font=(FONT, 22, "bold")).pack(side="left", padx=(28, 8))
        RBtn(nav, "Keluar", s.logout, bg="#124530", fg=WHITE, hover=RED, w=88, h=36).pack(side="right", padx=(6, 24), pady=18)
        tk.Label(nav, text=s.user["nama"], bg=DARK, fg=MINT, font=(FONT, 10, "bold")).pack(side="right", padx=6)
        menu = tk.Frame(nav, bg=DARK)
        menu.pack(side="right", padx=14)
        s.body = tk.Frame(s, bg=BG)
        s.body.pack(fill="both", expand=True, padx=20, pady=18)
        s.pages = {"beranda": Beranda(s), "catat": Catat(s), "data": Daftar(s, "data"), "riwayat": Daftar(s, "riwayat")}
        s.nav = {}
        for k, label in [("beranda", "Beranda"), ("catat", "Catat Paket"), ("data", "Data Paket"), ("riwayat", "Riwayat")]:
            b = RBtn(menu, label, lambda k=k: s.show(k), w=112, h=38)
            b.pack(side="left", padx=3, pady=17)
            s.nav[k] = b
        s.show("beranda")

    def show(s, k):
        if getattr(s, "anim", None):
            s.after_cancel(s.anim)
            s.anim = None
        for n, p in s.pages.items():
            p.place_forget()
            s.nav[n].style(*((YEL, DARK, "#6F8449") if n == k else (DARK, MINT, "#124530")))
        p = s.pages[k]
        p.refresh()
        s.slide(p, 0)

    def slide(s, p, step, steps=12, dist=70):
        """Animasi singkat: halaman meluncur masuk dari kanan dengan efek ease-out."""
        t = step / steps
        dx = int(dist * (1 - t) ** 3)
        p.place(x=dx, y=0, relwidth=1, relheight=1, width=-dx)
        if step < steps:
            s.anim = s.after(14, lambda: s.slide(p, step + 1))
        else:
            s.anim = None


if __name__ == "__main__":
    App().mainloop()