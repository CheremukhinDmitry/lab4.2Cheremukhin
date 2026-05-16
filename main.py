import os, sys, ctypes, tkinter as tk
from tkinter import messagebox

C, CPP, PY = "C", "C++", "Python"
DIR = os.path.dirname(os.path.abspath(__file__))
EXT = "dll" if sys.platform == "win32" else "so"

# ── загрузка библиотек ────────────────────────────────────────────

def _annotate(lib, prefix, i, p):
    for name, rt, at in [
        ("new",      i, []),
        ("push",     i, [i, i]),
        ("pop",      i, [i, p]),
        ("peek",     i, [i, p]),
        ("is_empty", i, [i]),
        ("size",     i, [i]),
        ("get",      i, [i, p, i]),
        ("clear",    i, [i]),
        ("delete",   None, [i]),
    ]:
        fn = getattr(lib, f"{prefix}{name}")
        fn.restype, fn.argtypes = rt, at

def _load(filename):
    path = os.path.join(DIR, f"{filename}.{EXT}")
    if not os.path.exists(path): return None
    try:    lib = ctypes.CDLL(path)
    except: return None
    i, p = ctypes.c_int, ctypes.POINTER(ctypes.c_int)
    _annotate(lib, f"stack_{filename.split('_')[-1]}_", i, p)
    return lib

def _load_py():
    from stack_lib import PyStackLib
    return PyStackLib()

# ── адаптер ───────────────────────────────────────────────────────

class Stack:
    _PRE = {C: "stack_c_", CPP: "stack_cpp_", PY: "stack_"}

    def __init__(self, lib, lang):
        self._native = lang != PY
        pre = self._PRE[lang]
        self._f = {k: getattr(lib, f"{pre}{k}")
                   for k in ("push","pop","peek","is_empty","size","get","clear","delete")}
        self._h = getattr(lib, f"{pre}new")()

    def _out(self, k):
        if self._native:
            v = ctypes.c_int(0); ok = self._f[k](self._h, ctypes.byref(v)); return ok, v.value
        v = [0]; ok = self._f[k](self._h, v); return ok, v[0]

    def push(self, x):  self._f["push"](self._h, x)
    def pop(self):      return self._out("pop")
    def peek(self):     return self._out("peek")
    def empty(self):    return bool(self._f["is_empty"](self._h))
    def clear(self):    self._f["clear"](self._h)
    def destroy(self):  self._f["delete"](self._h)
    def items(self):
        n = self._f["size"](self._h)
        if not n: return []
        if self._native:
            b = (ctypes.c_int * n)(); r = self._f["get"](self._h, b, n); return list(b[:r])
        b = [0]*n; r = self._f["get"](self._h, b, n); return b[:r]

# ── GUI ───────────────────────────────────────────────────────────

class App(tk.Tk):
    BG="#1e1e2e"; PAN="#2a2a3e"; STK="#12121c"
    ACC="#7c6af7"; ACH="#9b8dff"
    RED="#e05c6a"; REH="#ff7a85"
    ORG="#e0855c"; ORH="#ffaa7a"
    GRN="#56b06e"; GRH="#70d48a"
    BLU="#4a9eda"; BLH="#6ab8f5"
    FG="#cdd6f4";  DIM="#6c7086"
    LOK="#a6e3a1"; LER="#f38ba8"; LIN="#89b4fa"
    SI="#313244";  ST="#4c3f91"
    LC={C:"#e8c46a", CPP:"#6ab8f5", PY:"#70d48a"}
    ORDER=[C, CPP, PY]

    def __init__(self):
        super().__init__()
        libs = {C: _load("stack_lib_c"), CPP: _load("stack_lib_cpp"), PY: _load_py()}
        self._avail = {l: libs[l] is not None for l in self.ORDER}
        self._avail[PY] = True
        self._libs  = libs
        self._lang  = next(l for l in self.ORDER if self._avail[l])
        self._stack = Stack(self._libs[self._lang], self._lang)
        self._build()
        avail = ", ".join(l for l in self.ORDER if self._avail[l])
        self._log(f"Реализация: {self._lang} | Доступно: {avail}", "i")

    def _next(self):
        idx = self.ORDER.index(self._lang)
        for s in range(1, len(self.ORDER)+1):
            c = self.ORDER[(idx+s) % len(self.ORDER)]
            if self._avail[c]: return c
        return self._lang

    def _switch(self):
        nxt = self._next()
        if nxt == self._lang: self._log("Доступна только одна реализация.", "e"); return
        saved = list(reversed(self._stack.items()))
        self._stack.destroy()
        self._lang = nxt
        self._stack = Stack(self._libs[nxt], nxt)
        for v in saved: self._stack.push(v)
        self._lbl.config(text=f"⚙ {nxt}", fg=self.LC[nxt])
        self._swb.config(text=f"⇄ на {self._next()}")
        self._log(f"Переключено: {nxt}", "ok"); self._redraw()

    def _btn(self, parent, text, cmd, bg, hov, **kw):
        b = tk.Button(parent, text=text, command=cmd, font=("Consolas",10,"bold"),
                      bg=bg, fg="#fff", activebackground=hov, activeforeground="#fff",
                      bd=0, cursor="hand2", relief=tk.FLAT, pady=10, **kw)
        b.bind("<Enter>", lambda e: b.config(bg=hov))
        b.bind("<Leave>", lambda e: b.config(bg=bg))
        return b

    def _build(self):
        self.title("Стек"); self.geometry("860x680")
        self.minsize(720,560); self.configure(bg=self.BG)
        self.protocol("WM_DELETE_WINDOW", self._close)

        # заголовок
        h = tk.Frame(self, bg=self.PAN, pady=12); h.pack(fill=tk.X)
        tk.Label(h, text="⟨/⟩ Управление стеком", font=("Consolas",18,"bold"),
                 bg=self.PAN, fg=self.ACC).pack()
        tk.Label(h, text="LIFO — Last In, First Out", font=("Consolas",10),
                 bg=self.PAN, fg=self.DIM).pack()
        row = tk.Frame(h, bg=self.PAN); row.pack(pady=(4,0))
        for l in self.ORDER:
            tk.Label(row, text=f"{'●' if self._avail[l] else '○'} {l}",
                     font=("Consolas",8), bg=self.PAN, padx=6,
                     fg=self.LC[l] if self._avail[l] else self.DIM).pack(side=tk.LEFT)
        self._lbl = tk.Label(h, text=f"⚙ {self._lang}", font=("Consolas",10,"bold"),
                             bg=self.PAN, fg=self.LC[self._lang])
        self._lbl.pack(pady=(4,0))

        # тело
        body = tk.Frame(self, bg=self.BG)
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0,10))
        body.columnconfigure(0, weight=3); body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        # левая панель — стек
        lf = tk.Frame(body, bg=self.PAN)
        lf.grid(row=0, column=0, sticky="nsew", padx=(0,10), pady=10)
        lf.rowconfigure(1, weight=1); lf.columnconfigure(0, weight=1)
        tk.Label(lf, text="▸ Стек (сверху вниз)", font=("Consolas",11,"bold"),
                 bg=self.PAN, fg=self.FG, anchor="w", padx=12, pady=8).grid(row=0,column=0,sticky="ew")
        box = tk.Frame(lf, bg=self.STK)
        box.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0,10))
        box.rowconfigure(0, weight=1); box.columnconfigure(0, weight=1)
        cv = tk.Canvas(box, bg=self.STK, highlightthickness=0)
        sb = tk.Scrollbar(box, orient="vertical", command=cv.yview)
        self._sf = tk.Frame(cv, bg=self.STK)
        self._sf.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0), window=self._sf, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.grid(row=0,column=0,sticky="nsew"); sb.grid(row=0,column=1,sticky="ns")
        self._cnt = tk.StringVar(value="Элементов: 0")
        tk.Label(lf, textvariable=self._cnt, font=("Consolas",9),
                 bg=self.PAN, fg=self.DIM, anchor="e", padx=12, pady=4).grid(row=2,column=0,sticky="ew")

        # правая панель — управление
        rf = tk.Frame(body, bg=self.PAN)
        rf.grid(row=0, column=1, sticky="nsew", pady=10); rf.columnconfigure(0, weight=1)
        tk.Label(rf, text="▸ Операции", font=("Consolas",11,"bold"),
                 bg=self.PAN, fg=self.FG, anchor="w", padx=12, pady=8).pack(fill=tk.X)

        ef = tk.Frame(rf, bg=self.PAN, padx=12, pady=4); ef.pack(fill=tk.X)
        tk.Label(ef, text="Значение:", font=("Consolas",10),
                 bg=self.PAN, fg=self.DIM).pack(anchor="w")
        brd = tk.Frame(ef, bg=self.ACC, pady=1, padx=1); brd.pack(fill=tk.X, pady=(2,0))
        self._ev = tk.StringVar()
        self._en = tk.Entry(brd, textvariable=self._ev, font=("Consolas",13),
                            bg=self.BG, fg=self.FG, insertbackground=self.ACC,
                            bd=0, highlightthickness=0)
        self._en.pack(fill=tk.X, ipady=6, padx=2, pady=2)
        self._en.bind("<Return>", lambda e: self._push())

        bx = tk.Frame(rf, bg=self.PAN, padx=12, pady=6)
        bx.pack(fill=tk.BOTH, expand=True); bx.columnconfigure(0, weight=1)
        for i,(t,cmd,bg,hv) in enumerate([
            ("⊕ Push",     self._push,    self.GRN, self.GRH),
            ("⊖ Pop",      self._pop,     self.RED, self.REH),
            ("◉ Peek",     self._peek,    self.ACC, self.ACH),
            ("≡ Показать", self._display, self.ACC, self.ACH),
            ("✕ Очистить", self._clear,   self.ORG, self.ORH),
        ]):
            self._btn(bx, t, cmd, bg, hv).grid(row=i, column=0, sticky="ew", pady=4)

        self._swb = self._btn(rf, f"⇄ на {self._next()}", self._switch, self.BLU, self.BLH)
        self._swb.pack(fill=tk.X, padx=12, pady=4)
        ex = tk.Button(rf, text="⏻ Выход", font=("Consolas",10),
                       bg=self.BG, fg=self.DIM, activebackground=self.PAN,
                       activeforeground=self.FG, bd=0, cursor="hand2",
                       relief=tk.FLAT, command=self._close, pady=8)
        ex.pack(fill=tk.X, padx=12, pady=(0,10))
        ex.bind("<Enter>", lambda e: ex.config(bg=self.PAN))
        ex.bind("<Leave>", lambda e: ex.config(bg=self.BG))

        # лог
        lf2 = tk.Frame(self, bg=self.PAN); lf2.pack(fill=tk.X, padx=20, pady=(0,10))
        tk.Label(lf2, text="▸ Журнал", font=("Consolas",9,"bold"),
                 bg=self.PAN, fg=self.DIM, anchor="w", padx=12, pady=4).pack(fill=tk.X)
        self._lw = tk.Text(lf2, height=5, font=("Consolas",9), bg=self.STK, fg=self.FG,
                           bd=0, highlightthickness=0, state=tk.DISABLED, padx=8, pady=4)
        self._lw.pack(fill=tk.X, padx=10, pady=(0,8))
        self._lw.tag_config("ok", foreground=self.LOK)
        self._lw.tag_config("e",  foreground=self.LER)
        self._lw.tag_config("i",  foreground=self.LIN)
        tk.Label(self, text="Enter — добавить  |  ⇄ — C → C++ → Python → …",
                 font=("Consolas",8), bg=self.BG, fg=self.DIM).pack(pady=(0,4))

    def _log(self, msg, tag="i"):
        p = {"ok":"✔","e":"✘","i":"ℹ"}.get(tag,"•")
        self._lw.config(state=tk.NORMAL)
        self._lw.insert(tk.END, f" {p}  {msg}\n", tag)
        self._lw.see(tk.END); self._lw.config(state=tk.DISABLED)

    def _redraw(self):
        for w in self._sf.winfo_children(): w.destroy()
        items = self._stack.items()
        if not items:
            tk.Label(self._sf, text="— стек пуст —", font=("Consolas",11),
                     bg=self.STK, fg=self.DIM, pady=20).pack(fill=tk.X, padx=10)
        else:
            for i,v in enumerate(items):
                top=i==0; bg=self.ST if top else self.SI
                r=tk.Frame(self._sf,bg=bg); r.pack(fill=tk.X,padx=8,pady=2)
                tk.Label(r,text="▶ TOP" if top else f"  [{len(items)-i}]",
                         font=("Consolas",8),bg=bg,fg=self.ACC if top else self.DIM,
                         padx=6).pack(side=tk.LEFT)
                tk.Label(r,text=str(v),font=("Consolas",13,"bold"),bg=bg,
                         fg="#fff" if top else self.FG,
                         pady=7,padx=10).pack(side=tk.LEFT,fill=tk.X,expand=True)
        self._cnt.set(f"Элементов: {len(items)}")

    def _push(self):
        raw = self._ev.get().strip()
        if not raw: self._log("Введите значение.", "e"); return
        try:    v = int(raw)
        except: self._log(f'"{raw}" — не число.', "e"); return
        self._stack.push(v); self._log(f"Добавлен: {v}", "ok")
        self._ev.set(""); self._en.focus(); self._redraw()

    def _pop(self):
        ok,v = self._stack.pop()
        self._log(f"Удалён: {v}" if ok else "Стек пуст!", "ok" if ok else "e"); self._redraw()

    def _peek(self):
        ok,v = self._stack.peek()
        self._log(f"Верхний: {v}" if ok else "Стек пуст.", "i" if ok else "e")

    def _display(self):
        it = self._stack.items()
        self._log("Стек: "+" → ".join(map(str,it)) if it else "Стек пуст.", "i" if it else "e")

    def _clear(self):
        if self._stack.empty(): self._log("Стек уже пуст.", "e"); return
        if messagebox.askyesno("Подтверждение", "Очистить стек?"):
            self._stack.clear(); self._log("Стек очищен.", "ok"); self._redraw()

    def _close(self):
        if messagebox.askyesno("Выход", "Выйти?"):
            self._stack.destroy(); self.destroy()

if __name__ == "__main__":
    App().mainloop()