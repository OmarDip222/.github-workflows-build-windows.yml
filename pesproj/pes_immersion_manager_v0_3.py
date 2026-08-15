import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import struct, os, json, shutil, re, binascii

PES21_KEY = bytes.fromhex(
"90 61 D8 66 43 77 24 F8 92 BA B8 71 21 C7 60 63 "
"F0 91 9A 7D ED 47 80 DE 51 F5 DD D1 08 FE 32 84 "
"F5 09 92 00 B2 3E 88 9F EB 24 43 05 58 76 00 22 "
"9B FE EC F6 50 00 29 D3 42 75 50 B9 EC D2 F6 75")


def u32(x): return x & 0xffffffff

def rol(a, s): return u32((a << s) | (a >> (32-s)))

def ror(a, s): return u32((a >> s) | (a << (32-s)))


class MT:
    def __init__(self, keybytes):
        key = [struct.unpack_from('<I', keybytes, i)[0] for i in range(0, 64, 4)]
        N = 624
        self.mt = [0] * N
        self.mt[0] = 19650218
        for i in range(1, N):
            self.mt[i] = u32(1812433253 * (self.mt[i-1] ^ (self.mt[i-1] >> 30)) + i)
        i = 1; j = 0
        for _ in range(max(N, len(key))):
            self.mt[i] = u32((self.mt[i] ^ ((self.mt[i-1] ^ (self.mt[i-1] >> 30)) * 1664525)) + key[j] + j)
            i += 1; j += 1
            if i >= N: self.mt[0] = self.mt[N-1]; i = 1
            if j >= len(key): j = 0
        for _ in range(N-1):
            self.mt[i] = u32((self.mt[i] ^ ((self.mt[i-1] ^ (self.mt[i-1] >> 30)) * 1566083941)) - i)
            i += 1
            if i >= N: self.mt[0] = self.mt[N-1]; i = 1
        self.mt[0] = 0x80000000
        self.idx = N

    def gen(self):
        N = 624; M = 397
        if self.idx >= N:
            for k in range(N-M):
                y = (self.mt[k] & 0x80000000) | (self.mt[k+1] & 0x7fffffff)
                self.mt[k] = u32(self.mt[k+M] ^ (y >> 1) ^ (0x9908b0df if y & 1 else 0))
            for k in range(N-M, N-1):
                y = (self.mt[k] & 0x80000000) | (self.mt[k+1] & 0x7fffffff)
                self.mt[k] = u32(self.mt[k+(M-N)] ^ (y >> 1) ^ (0x9908b0df if y & 1 else 0))
            y = (self.mt[N-1] & 0x80000000) | (self.mt[0] & 0x7fffffff)
            self.mt[N-1] = u32(self.mt[M-1] ^ (y >> 1) ^ (0x9908b0df if y & 1 else 0))
            self.idx = 0
        y = self.mt[self.idx]; self.idx += 1
        y ^= y >> 11; y ^= (y << 7) & 0x9d2c5680; y ^= (y << 15) & 0xefc60000; y ^= y >> 18
        return u32(y)


def reverse_longs(x):
    return b''.join(x[i:i+8][::-1] for i in range(0, 64, 8))


def xor_rep(out, inp):
    out = bytearray(out)
    for i, b in enumerate(inp): out[i & 63] ^= b
    return bytes(out)


def xor_param(inp, p):
    q = struct.pack('<Q', p)
    return bytes(b ^ q[i & 7] for i, b in enumerate(inp))


def crypt_stream(inp, key):
    mt = MT(key); out = bytearray(len(inp))
    c0, c1, c2, c3 = [mt.gen() for _ in range(4)]
    words = len(inp) // 4
    for i in range(words):
        c4 = mt.gen()
        x = struct.unpack_from('<I', inp, i*4)[0]
        struct.pack_into('<I', out, i*4, u32(c4 ^ c3 ^ c2 ^ c1 ^ c0 ^ x))
        c0 = ror(c1, 15); c1 = rol(c2, 11); c2 = rol(c3, 7); c3 = ror(c4, 13)
    rem = len(inp) & 3
    if rem:
        off = words * 4
        rest = int.from_bytes(inp[off:off+rem], 'little') ^ mt.gen() ^ c3 ^ c2 ^ c1 ^ c0
        out[off:off+rem] = rest.to_bytes(4, 'little')[:rem]
    return bytes(out)


def cstr(blob):
    return blob.split(b'\0', 1)[0].decode('utf-8', 'replace')


def extract_printable_strings(data, min_len=4):
    found = []
    # ASCII
    for m in re.finditer(rb'[\x20-\x7e]{%d,}' % min_len, data):
        s = m.group().decode('ascii', 'replace')
        if not s.startswith(('http://', 'https://')):
            found.append((m.start(), 'ASCII', s))
    # UTF-16LE
    for m in re.finditer(rb'(?:[\x20-\x7e]\x00){%d,}' % min_len, data):
        raw = m.group()
        try: s = raw.decode('utf-16le').rstrip('\x00')
        except UnicodeDecodeError: continue
        if s: found.append((m.start(), 'UTF-16LE', s))
    # Deduplicate and keep useful-looking strings.
    unique = []
    seen = set()
    for item in sorted(found, key=lambda x: x[0]):
        key = (item[0], item[2])
        if key not in seen:
            seen.add(key); unique.append(item)
    return unique[:500]


def decrypt_save(path, outdir):
    raw = open(path, 'rb').read()
    if len(raw) < 528: raise ValueError('Archivo demasiado pequeño.')
    enc = raw[:320]
    header_key = xor_rep(enc[256:320], reverse_longs(PES21_KEY))
    enc_header = crypt_stream(enc, header_key)
    enc_header = enc_header[:256] + enc[256:320]
    rolling = xor_rep(enc_header[:64], enc_header[64:320])

    fh = crypt_stream(raw[320:528], xor_param(rolling, 208))
    data_size, logo_size, desc_size, serial_len = struct.unpack_from('<IIII', fh, 64)
    if data_size <= 0 or data_size > len(raw):
        raise ValueError('No parece un save PES21/FL26 válido o la clave no coincide.')

    pos = 528
    desc = crypt_stream(raw[pos:pos+desc_size], xor_param(rolling, 0)); pos += desc_size
    logo = crypt_stream(raw[pos:pos+logo_size], xor_param(rolling, 1)); pos += logo_size
    data = crypt_stream(raw[pos:pos+data_size], xor_param(rolling, 2)); pos += data_size
    serial = crypt_stream(raw[pos:pos+serial_len*2], xor_param(rolling, 3))

    os.makedirs(outdir, exist_ok=True)
    for name, content in {
        'encryptHeader.dat': enc_header, 'header.dat': fh, 'description.dat': desc,
        'logo.png': logo, 'data.dat': data, 'version.txt': serial
    }.items():
        open(os.path.join(outdir, name), 'wb').write(content)

    filetype = cstr(fh[144:176]); gamever = cstr(fh[176:208]); description = cstr(desc)
    strings = extract_printable_strings(data)
    report = {
        'file': os.path.basename(path), 'size': len(raw), 'type': filetype,
        'game_version': gamever, 'description': description,
        'data_size': data_size, 'logo_size': logo_size, 'description_size': desc_size,
        'serial_length': serial_len, 'decrypted_directory': outdir,
        'string_candidates': len(strings),
        'analysis_stage': 'container decrypted; internal data structure not yet decoded'
    }
    open(os.path.join(outdir, 'report.json'), 'w', encoding='utf-8').write(json.dumps(report, ensure_ascii=False, indent=2))
    return report, data, strings


def demo_report():
    data = b'\x00' * 128 + 'Liga Master Demo'.encode() + b'\x00' * 20 + 'SP Football Life 2026'.encode() + b'\x00' * 40
    strings = [(128, 'ASCII', 'Liga Master Demo'), (164, 'ASCII', 'SP Football Life 2026')]
    report = {
        'file': 'ML00000000 [DEMO]', 'size': 18_742_392, 'type': 'ML',
        'game_version': 'SP Football Life 2026', 'description': 'Liga Máster 01',
        'data_size': 17_932_800, 'logo_size': 12_288, 'description_size': 96,
        'serial_length': 32, 'decrypted_directory': 'DEMO', 'string_candidates': len(strings),
        'analysis_stage': 'demo UI; no real save loaded'
    }
    return report, data, strings


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('PES Immersion Manager — Prototype v0.3')
        self.geometry('1000x720'); self.minsize(900, 620)
        self.configure(bg='#0b1016')
        self.report = None; self.data = b''; self.strings = []; self.path = None
        self.style = ttk.Style(self); self.style.theme_use('clam')
        self.style.configure('TFrame', background='#0b1016')
        self.style.configure('TLabel', background='#0b1016', foreground='#e8edf2')
        self.style.configure('Title.TLabel', font=('Segoe UI', 20, 'bold'), foreground='#ffffff')
        self.style.configure('Sub.TLabel', font=('Segoe UI', 10), foreground='#9aa7b5')
        self.style.configure('Accent.TButton', padding=9, font=('Segoe UI', 10, 'bold'))
        self.style.configure('Treeview', background='#111923', foreground='#e8edf2', fieldbackground='#111923', rowheight=28)
        self.style.configure('Treeview.Heading', background='#182330', foreground='#ffffff')
        self._build()
        self.load_demo()

    def _build(self):
        top = ttk.Frame(self); top.pack(fill='x', padx=24, pady=(20, 8))
        ttk.Label(top, text='⚽ PES IMMERSION MANAGER', style='Title.TLabel').pack(side='left')
        ttk.Label(top, text='Save Analyzer • Prototype', style='Sub.TLabel').pack(side='left', padx=14, pady=(7,0))
        ttk.Button(top, text='Abrir Save', command=self.open_file).pack(side='right')
        ttk.Button(top, text='Demo', command=self.load_demo).pack(side='right', padx=8)

        self.info = ttk.Label(self, text='Selecciona un save ML/BL para comenzar.', style='Sub.TLabel')
        self.info.pack(anchor='w', padx=24, pady=(0, 12))

        self.tabs = ttk.Notebook(self); self.tabs.pack(fill='both', expand=True, padx=24, pady=5)
        self.dashboard = ttk.Frame(self.tabs); self.details = ttk.Frame(self.tabs); self.raw = ttk.Frame(self.tabs); self.logs = ttk.Frame(self.tabs)
        self.tabs.add(self.dashboard, text='  Dashboard  '); self.tabs.add(self.details, text='  Save Info  '); self.tabs.add(self.raw, text='  Data.dat  '); self.tabs.add(self.logs, text='  Logs  ')

        self.cards = ttk.Frame(self.dashboard); self.cards.pack(fill='x', padx=18, pady=18)
        self.card_type = self._card(self.cards, 'TIPO', '—'); self.card_desc = self._card(self.cards, 'SAVE', '—'); self.card_ver = self._card(self.cards, 'VERSIÓN', '—'); self.card_data = self._card(self.cards, 'DATA.DAT', '—')
        for i in range(4): self.cards.columnconfigure(i, weight=1)
        ttk.Label(self.dashboard, text='Estado del análisis', style='Sub.TLabel').pack(anchor='w', padx=18, pady=(15,5))
        self.stage = ttk.Label(self.dashboard, text='Esperando save…', font=('Segoe UI', 13, 'bold'))
        self.stage.pack(anchor='w', padx=18)
        ttk.Label(self.dashboard, text='El prototipo ya descifra el contenedor. La siguiente fase es interpretar las estructuras internas de data.dat.', style='Sub.TLabel', wraplength=850).pack(anchor='w', padx=18, pady=10)

        self.detail_tree = self._tree(self.details, ('Campo','Valor'), (240, 620))
        self.raw_tree = self._tree(self.raw, ('Offset','Codificación','Texto'), (100, 120, 650))
        ttk.Label(self.raw, text='Candidatos de texto encontrados en data.dat (heurística, no significa que sean campos definitivos).', style='Sub.TLabel').pack(anchor='w', padx=12, pady=10)
        self.raw_tree.pack_configure(fill='both', expand=True, padx=12, pady=(0,12))

        self.log_text = tk.Text(self.logs, bg='#0f1720', fg='#dbe4ed', insertbackground='white', relief='flat', font=('Consolas', 10))
        self.log_text.pack(fill='both', expand=True, padx=12, pady=12)

        bottom = ttk.Frame(self); bottom.pack(fill='x', padx=24, pady=15)
        ttk.Button(bottom, text='Extraer save descifrado', command=self.extract).pack(side='left')
        ttk.Button(bottom, text='Exportar JSON', command=self.export_report).pack(side='left', padx=8)
        ttk.Button(bottom, text='Abrir carpeta de análisis', command=self.open_analysis_folder).pack(side='left')
        self.status = ttk.Label(bottom, text='Demo cargada.', style='Sub.TLabel'); self.status.pack(side='right')

    def _card(self, parent, label, value):
        f = ttk.Frame(parent); f.grid(row=0, column=len(parent.winfo_children()), sticky='nsew', padx=5)
        ttk.Label(f, text=label, style='Sub.TLabel').pack(anchor='w', padx=12, pady=(10,0))
        lab = ttk.Label(f, text=value, font=('Segoe UI', 13, 'bold')); lab.pack(anchor='w', padx=12, pady=(4,12))
        return lab

    def _tree(self, parent, cols, widths):
        t = ttk.Treeview(parent, columns=cols, show='headings')
        for c,w in zip(cols,widths): t.heading(c,text=c); t.column(c,width=w,anchor='w')
        return t

    def log(self, msg):
        self.log_text.insert('end', msg + '\n'); self.log_text.see('end')

    def load_demo(self):
        self.report, self.data, self.strings = demo_report(); self.path = None
        self.render(); self.log('DEMO: interfaz cargada con datos sintéticos.'); self.status.config(text='Demo cargada')

    def open_file(self):
        p = filedialog.askopenfilename(title='Seleccionar save PES', filetypes=[('PES Save','ML* BL*'),('Todos los archivos','*.*')])
        if not p: return
        self.path = p; self.status.config(text='Analizando…'); self.log('Abriendo: ' + p)
        try:
            tmp = os.path.join(os.path.dirname(p), '_immersion_tmp')
            if os.path.exists(tmp): shutil.rmtree(tmp)
            self.report, self.data, self.strings = decrypt_save(p, tmp)
            self.render(); self.log(f"OK: {self.report['type']} / {self.report['description']} / {len(self.strings)} strings candidatos")
            self.status.config(text='Descifrado OK')
        except Exception as e:
            self.log('ERROR: ' + str(e)); self.status.config(text='Error'); messagebox.showerror('Error al analizar', str(e))

    def render(self):
        r = self.report; mode = 'Liga Master' if r['type']=='ML' else 'Ser una Leyenda' if r['type']=='BL' else r['type']
        self.info.config(text=f"Save detectado → {mode} • {r['game_version']}")
        self.card_type.config(text=r['type']); self.card_desc.config(text=r['description'] or '—'); self.card_ver.config(text=r['game_version'] or '—'); self.card_data.config(text=f"{r['data_size']:,} B")
        self.stage.config(text=r['analysis_stage'])
        for i in self.detail_tree.get_children(): self.detail_tree.delete(i)
        for k,v in r.items(): self.detail_tree.insert('', 'end', values=(k, str(v)))
        for i in self.raw_tree.get_children(): self.raw_tree.delete(i)
        for off, enc, text in self.strings:
            self.raw_tree.insert('', 'end', values=(f'0x{off:08X}', enc, text[:160]))

    def extract(self):
        if not self.path: return messagebox.showinfo('Demo', 'La demo no contiene un save real. Abre un ML/BL para extraerlo.')
        d = filedialog.askdirectory(title='Carpeta destino')
        if not d: return
        out = os.path.join(d, os.path.basename(self.path) + '_decrypted')
        try:
            r,_,_ = decrypt_save(self.path, out)
            messagebox.showinfo('Listo', f"Save descifrado correctamente.\n\n{out}\n\nTipo: {r['type']}\nVersión: {r['game_version']}")
        except Exception as e: messagebox.showerror('Error', str(e))

    def export_report(self):
        if not self.report: return
        p = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('JSON','*.json')], initialfile='pes_immersion_report.json')
        if p:
            with open(p,'w',encoding='utf-8') as f: json.dump(self.report,f,ensure_ascii=False,indent=2)
            self.status.config(text='JSON exportado')

    def open_analysis_folder(self):
        folder = self.report.get('decrypted_directory') if self.report else None
        if folder and os.path.isdir(folder): os.startfile(folder) if os.name == 'nt' else None
        else: messagebox.showinfo('Carpeta', 'No hay una carpeta de análisis real. Ejecuta el análisis de un save.')


if __name__ == '__main__':
    App().mainloop()
