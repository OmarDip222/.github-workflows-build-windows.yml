import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import struct, os, re, json, shutil

PES21_KEY = bytes.fromhex(
"90 61 D8 66 43 77 24 F8 92 BA B8 71 21 C7 60 63 "
"F0 91 9A 7D ED 47 80 DE 51 F5 DD D1 08 FE 32 84 "
"F5 09 92 00 B2 3E 88 9F EB 24 43 05 58 76 00 22 "
"9B FE EC F6 50 00 29 D3 42 75 50 B9 EC D2 F6 75")

def u32(x): return x & 0xffffffff
def rol(a,s): return u32((a<<s)|(a>>(32-s)))
def ror(a,s): return u32((a>>s)|(a<<(32-s)))

class MT:
    def __init__(self,keybytes):
        key=[struct.unpack_from("<I",keybytes,i)[0] for i in range(0,64,4)]
        N=624; self.mt=[0]*N
        self.mt[0]=19650218
        for i in range(1,N):
            self.mt[i]=u32(1812433253*(self.mt[i-1]^(self.mt[i-1]>>30))+i)
        i=1; j=0
        for _ in range(max(N,len(key))):
            self.mt[i]=u32((self.mt[i]^((self.mt[i-1]^(self.mt[i-1]>>30))*1664525))+key[j]+j)
            i+=1; j+=1
            if i>=N: self.mt[0]=self.mt[N-1]; i=1
            if j>=len(key): j=0
        for _ in range(N-1):
            self.mt[i]=u32((self.mt[i]^((self.mt[i-1]^(self.mt[i-1]>>30))*1566083941))-i)
            i+=1
            if i>=N: self.mt[0]=self.mt[N-1]; i=1
        self.mt[0]=0x80000000; self.idx=N
    def gen(self):
        N=624; M=397
        if self.idx>=N:
            for k in range(N-M):
                y=(self.mt[k]&0x80000000)|(self.mt[k+1]&0x7fffffff)
                self.mt[k]=u32(self.mt[k+M]^(y>>1)^(0x9908b0df if y&1 else 0))
            for k in range(N-M,N-1):
                y=(self.mt[k]&0x80000000)|(self.mt[k+1]&0x7fffffff)
                self.mt[k]=u32(self.mt[k+(M-N)]^(y>>1)^(0x9908b0df if y&1 else 0))
            y=(self.mt[N-1]&0x80000000)|(self.mt[0]&0x7fffffff)
            self.mt[N-1]=u32(self.mt[M-1]^(y>>1)^(0x9908b0df if y&1 else 0))
            self.idx=0
        y=self.mt[self.idx]; self.idx+=1
        y ^= y>>11; y ^= (y<<7)&0x9d2c5680; y ^= (y<<15)&0xefc60000; y ^= y>>18
        return u32(y)

def reverse_longs(x):
    return b''.join(x[i:i+8][::-1] for i in range(0,64,8))
def xor_rep(out, inp):
    out=bytearray(out)
    for i,b in enumerate(inp): out[i&63]^=b
    return bytes(out)
def xor_param(inp,p):
    q=struct.pack("<Q",p)
    return bytes(b^q[i&7] for i,b in enumerate(inp))
def crypt_stream(inp,key):
    mt=MT(key); out=bytearray(len(inp))
    c0,c1,c2,c3=[mt.gen() for _ in range(4)]
    words=len(inp)//4
    for i in range(words):
        c4=mt.gen()
        x=struct.unpack_from("<I",inp,i*4)[0]
        struct.pack_into("<I",out,i*4,u32(c4^c3^c2^c1^c0^x))
        c0=ror(c1,15); c1=rol(c2,11); c2=rol(c3,7); c3=ror(c4,13)
    rem=len(inp)&3
    if rem:
        off=words*4
        rest=int.from_bytes(inp[off:off+rem],"little") ^ mt.gen() ^ c3 ^ c2 ^ c1 ^ c0
        out[off:off+rem]=rest.to_bytes(4,"little")[:rem]
    return bytes(out)

def decrypt_save(path, outdir):
    raw=open(path,"rb").read()
    if len(raw)<528: raise ValueError("Archivo demasiado pequeño.")
    enc=raw[:320]
    header_key=xor_rep(enc[256:320],reverse_longs(PES21_KEY))
    enc_header=crypt_stream(enc,header_key)
    enc_header=enc_header[:256]+enc[256:320]
    rolling=xor_rep(enc_header[:64],enc_header[64:320])

    fh=crypt_stream(raw[320:528],xor_param(rolling,208))
    data_size,logo_size,desc_size,serial_len=struct.unpack_from("<IIII",fh,64)
    if data_size<=0 or data_size>len(raw):
        raise ValueError("No parece un save PES21/FL26 válido o la clave no coincide.")

    pos=528
    desc=crypt_stream(raw[pos:pos+desc_size],xor_param(rolling,0)); pos+=desc_size
    logo=crypt_stream(raw[pos:pos+logo_size],xor_param(rolling,1)); pos+=logo_size
    data=crypt_stream(raw[pos:pos+data_size],xor_param(rolling,2)); pos+=data_size
    serial=crypt_stream(raw[pos:pos+serial_len*2],xor_param(rolling,3))

    os.makedirs(outdir,exist_ok=True)
    open(os.path.join(outdir,"encryptHeader.dat"),"wb").write(enc_header)
    open(os.path.join(outdir,"header.dat"),"wb").write(fh)
    open(os.path.join(outdir,"description.dat"),"wb").write(desc)
    open(os.path.join(outdir,"logo.png"),"wb").write(logo)
    open(os.path.join(outdir,"data.dat"),"wb").write(data)
    open(os.path.join(outdir,"version.txt"),"wb").write(serial)

    filetype=fh[144:176].split(b"\0",1)[0].decode("utf-8","replace")
    gamever=fh[176:208].split(b"\0",1)[0].decode("utf-8","replace")
    description=desc.split(b"\0",1)[0].decode("utf-8","replace")

    report={
        "file":os.path.basename(path),"size":len(raw),"type":filetype,
        "game_version":gamever,"description":description,
        "data_size":data_size,"logo_size":logo_size,"description_size":desc_size,
        "serial_length":serial_len,"decrypted_directory":outdir
    }
    open(os.path.join(outdir,"report.json"),"w",encoding="utf-8").write(json.dumps(report,ensure_ascii=False,indent=2))
    return report

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PES Immersion Manager — Save Analyzer v0.2")
        self.geometry("820x600")
        self.configure(bg="#0c1117")
        self.path=None
        style=ttk.Style(self); style.theme_use("clam")
        style.configure("TButton",padding=8)
        style.configure("TLabel",background="#0c1117",foreground="#edf2f7")
        style.configure("Title.TLabel",font=("Segoe UI",18,"bold"))
        style.configure("Treeview",background="#121a22",foreground="#edf2f7",fieldbackground="#121a22")
        top=ttk.Frame(self); top.pack(fill="x",padx=22,pady=18)
        ttk.Label(top,text="⚽ PES IMMERSION MANAGER",style="Title.TLabel").pack(side="left")
        ttk.Button(top,text="Abrir BL / ML",command=self.open_file).pack(side="right")
        self.info=ttk.Label(self,text="Selecciona un archivo BL00000000 o ML00000000.",font=("Segoe UI",11))
        self.info.pack(anchor="w",padx=22,pady=(0,12))
        cols=("campo","valor")
        self.tree=ttk.Treeview(self,columns=cols,show="headings",height=14)
        self.tree.heading("campo",text="Campo"); self.tree.heading("valor",text="Valor")
        self.tree.column("campo",width=220); self.tree.column("valor",width=520)
        self.tree.pack(fill="both",expand=True,padx=22)
        bottom=ttk.Frame(self); bottom.pack(fill="x",padx=22,pady=15)
        ttk.Button(bottom,text="Extraer save descifrado",command=self.extract).pack(side="left")
        ttk.Button(bottom,text="Exportar informe",command=self.export_report).pack(side="left",padx=8)
        self.status=ttk.Label(bottom,text="Listo.")
        self.status.pack(side="right")

    def open_file(self):
        p=filedialog.askopenfilename(title="Seleccionar save",filetypes=[("PES Save","ML* BL*"),("Todos","*.*")])
        if not p:return
        self.path=p
        try:
            tmp=os.path.join(os.path.dirname(p),"_immersion_tmp")
            if os.path.exists(tmp): shutil.rmtree(tmp)
            r=decrypt_save(p,tmp)
            self.report=r
            for i in self.tree.get_children(): self.tree.delete(i)
            rows=[
                ("Archivo",r["file"]),("Tipo",r["type"]),("Versión",r["game_version"]),
                ("Descripción",r["description"]),("Tamaño",f'{r["size"]:,} bytes'),
                ("Datos internos",f'{r["data_size"]:,} bytes'),("Logo",f'{r["logo_size"]:,} bytes'),
                ("Descripción interna",f'{r["description_size"]:,} bytes'),("Serial",str(r["serial_length"]))
            ]
            for a,b in rows:self.tree.insert("", "end",values=(a,b))
            mode="Liga Master" if r["type"]=="ML" else "Ser una Leyenda" if r["type"]=="BL" else r["type"]
            self.info.config(text=f"Save detectado correctamente → {mode}")
            self.status.config(text="Descifrado OK")
        except Exception as e:
            messagebox.showerror("Error",str(e))

    def extract(self):
        if not self.path:return messagebox.showinfo("Aviso","Primero abre un save.")
        d=filedialog.askdirectory(title="Carpeta donde guardar el save descifrado")
        if not d:return
        out=os.path.join(d,os.path.basename(self.path)+"_decrypted")
        try:
            r=decrypt_save(self.path,out)
            messagebox.showinfo("Listo",f"Save descifrado correctamente.\n\n{out}\n\nTipo: {r['type']}\nVersión: {r['game_version']}")
        except Exception as e: messagebox.showerror("Error",str(e))

    def export_report(self):
        if not hasattr(self,"report"):return messagebox.showinfo("Aviso","Primero abre un save.")
        p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")])
        if p: open(p,"w",encoding="utf-8").write(json.dumps(self.report,ensure_ascii=False,indent=2))

if __name__=="__main__":
    App().mainloop()
