#  1)imports/config, 2)banco, 3)helpers, 4)MENUS, 5)FRAMES/CONTEÚDO, 6)TABELA/EDIÇÃO, 7)NAVEGAÇÃO & RUN

# -------------------------
# 1) IMPORTS E CONFIGURAÇÕES
# -------------------------
import customtkinter as ctk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import re

# Aparência do CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Tamanho da janela
WIN_W, WIN_H = 1365, 768

# Arquivo do banco
DB_FILE = "agendamentos.db"

# Horários fixos e cor de destaque (constantes)
HORARIOS_FIXOS = ["08:00", "09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00", "17:00"]
DESTAQUE_AZUL = "#3a7bd5"

# -------------------------
# 2) BANCO DE DADOS 
# -------------------------
# Conecta ou cria o arquivo SQLite, no caso minha tabela.
con = sqlite3.connect(DB_FILE)
cur = con.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS agendamentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    telefone TEXT,
    email TEXT,
    pet TEXT,
    idade TEXT,
    raca TEXT,
    peso TEXT,
    servico TEXT,
    data TEXT,
    hora TEXT,
    obs TEXT
)
""")
con.commit()

# -------------------------
# 3) FUNÇÕES AUXILIARES
# -------------------------
# Estas funções encapsulam validações e busca de horários para manter o restante do código limpo.

def validar_email(email):
    """Valida formato básico de e-mail. Aceita campo vazio (opcional)."""
    if not email:
        return True
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def data_valida(data_str):
    """Verifica se string representa data válida no formato DD/MM/AAAA."""
    try:
        datetime.strptime(data_str, "%d/%m/%Y")
        return True
    except:
        return False

def primeira_hora_disponivel(data_str):
    """Retorna a primeira hora disponível para a data ou string vazia se não houver/ inválida."""
    if not data_valida(data_str):
        return ""
    cur.execute("SELECT hora FROM agendamentos WHERE data = ?", (data_str,))
    ocupados = set(r[0] for r in cur.fetchall())
    for h in HORARIOS_FIXOS:
        if h not in ocupados:
            return h
    return ""

def horarios_disponiveis_para(data_str):
    """Retorna lista de horários disponíveis para uma dada data (ou lista vazia se inválida)."""
    if not data_valida(data_str):
        return []
    cur.execute("SELECT hora FROM agendamentos WHERE data = ?", (data_str,))
    ocupados = set(r[0] for r in cur.fetchall())
    return [h for h in HORARIOS_FIXOS if h not in ocupados]

def existe_duplicidade(pet, data, hora, ignore_id=None):
    """
    Verifica se já existe agendamento para o mesmo pet/data/hora.
    Se ignore_id for passado, ignora esse id (útil em edição).
    """
    if ignore_id is None:
        cur.execute("SELECT id FROM agendamentos WHERE pet=? AND data=? AND hora=?", (pet, data, hora))
    else:
        cur.execute("SELECT id FROM agendamentos WHERE pet=? AND data=? AND hora=? AND id!=?",
                    (pet, data, hora, ignore_id))
    return cur.fetchone() is not None

# -------------------------
# 4) MENUS E HEADER 
# -------------------------
# Aqui estão os métodos que constroem e controlam o menu lateral animado e o cabeçalho.

class PetLinkApp(ctk.CTk):
    def __init__(self):
        # inicialização da janela principal e estilo da Treeview
        super().__init__()
        self.title("PetLink")
        self.geometry(f"{WIN_W}x{WIN_H}")
        self.resizable(False, False)

        # Configuração visual da Treeview (cores, altura das linhas)
        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure("Treeview",
                             background="#1e1e1e",
                             fieldbackground="#1e1e1e",
                             foreground="white",
                             rowheight=26)
        self.style.map("Treeview", background=[("selected", DESTAQUE_AZUL)], foreground=[("selected", "white")])

        # Layout grid
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Chamada para construir as partes da interface (menu/header vem primeiro)
        self._build_header()
        self._build_left_menu()
        self._build_container_frames()

    # ----- Header -----
    def _build_header(self):
        """Constrói cabeçalho com título e efeito hover."""
        header = ctk.CTkFrame(self, height=64, corner_radius=0)
        header.grid(row=0, column=0, columnspan=2, sticky="nsew")
        header.grid_columnconfigure(0, weight=1)
        title = ctk.CTkLabel(header, text="PetLink", font=("Arial", 18, "bold"))
        title.grid(row=0, column=0, pady=12)
        title.bind("<Enter>", lambda e: title.configure(text_color=DESTAQUE_AZUL))
        title.bind("<Leave>", lambda e: title.configure(text_color="white"))

    # ----- Left menu (animado) -----
    def _build_left_menu(self):
        """Constrói barra lateral com botões e animação de expandir/recolher."""
        self.menu_frame = ctk.CTkFrame(self, width=40, corner_radius=0, fg_color="#111111")
        self.menu_frame.grid(row=1, column=0, sticky="ns")
        self.menu_frame.grid_propagate(False)

        # larguras para animação
        self.menu_expanded_width = 80
        self.menu_collapsed_width = 40
        self.menu_current_width = self.menu_collapsed_width

        # botões (apenas ícone)
        self.btn_home = ctk.CTkButton(self.menu_frame, text="🏠", width=36, height=36, command=self.show_home,
                                      fg_color="transparent", hover_color="#1a1a1a")
        self.btn_new = ctk.CTkButton(self.menu_frame, text="✚", width=36, height=36, command=self.show_agendamento,
                                     fg_color="transparent", hover_color="#1a1a1a")
        self.btn_search = ctk.CTkButton(self.menu_frame, text="🔎", width=36, height=36, command=self.show_consulta,
                                        fg_color="transparent", hover_color="#1a1a1a")

        # posicionamento absoluto (place) para manter layout igual ao original
        self.btn_home.place(x=2, y=20)
        self.btn_new.place(x=2, y=76)
        self.btn_search.place(x=2, y=132)

        self.active_icon = None
        self._set_active_icon(self.btn_home)

        # binds para animar o menu ao passar o mouse
        self.menu_frame.bind("<Enter>", self._on_menu_enter)
        self.menu_frame.bind("<Leave>", self._on_menu_leave)
        for b in (self.btn_home, self.btn_new, self.btn_search):
            b.bind("<Enter>", self._on_menu_enter)
            b.bind("<Leave>", self._on_menu_leave)

    def _on_menu_enter(self, event=None):
        """Inicia animação de expandir menu ao entrar com o mouse."""
        self._animate_menu(expand=True)

    def _on_menu_leave(self, event=None):
        """Agenda verificação para recolher o menu após o mouse sair."""
        self.after(150, lambda: self._maybe_collapse())

    def _maybe_collapse(self):
        """Verifica se o mouse realmente saiu do menu antes de recolher."""
        x, y = self.winfo_pointerxy()
        widget = self.winfo_containing(x, y)
        if widget is None or not str(widget).startswith(str(self.menu_frame)):
            self._animate_menu(expand=False)

    def _animate_menu(self, expand=True):
        """Anima o redimensionamento do menu lateral (incremental)."""
        target = self.menu_expanded_width if expand else self.menu_collapsed_width
        step = 8 if expand else -8

        def step_fn():
            nonlocal step, target
            self.menu_current_width += step
            if (step > 0 and self.menu_current_width >= target) or (step < 0 and self.menu_current_width <= target):
                self.menu_current_width = target
                self.menu_frame.configure(width=self.menu_current_width)
                return
            self.menu_frame.configure(width=self.menu_current_width)
            self.after(10, step_fn)

        step_fn()

    def _set_active_icon(self, btn):
        """Define visualmente qual ícone do menu está ativo (destacado)."""
        for b in (self.btn_home, self.btn_new, self.btn_search):
            b.configure(fg_color="transparent", text_color="white")
        btn.configure(fg_color="transparent", text_color=DESTAQUE_AZUL)
        self.active_icon = btn

# -------------------------
# 5) FRAMES E CONTEÚDO PRINCIPAL (HOME, AGENDAMENTO, CONSULTA)
# -------------------------
# Construção dos frames que compõem a interface principal (conteúdo central).

    def _build_container_frames(self):
        """Cria container e três frames (home, agendamento, consulta) e monta conteúdos."""
        self.container = ctk.CTkFrame(self, fg_color="#141414")
        self.container.grid(row=1, column=1, sticky="nsew", padx=(6,12), pady=(6,12))

        self.frame_home = ctk.CTkFrame(self.container, fg_color="#1a1a1a")
        self.frame_agendamento = ctk.CTkFrame(self.container, fg_color="#1a1a1a")
        self.frame_consulta = ctk.CTkFrame(self.container, fg_color="#1a1a1a")

        for f in (self.frame_home, self.frame_agendamento, self.frame_consulta):
            f.place(relx=0, rely=0, relwidth=1, relheight=1)

        # monta conteúdo interno dos frames
        self._build_home()
        self._build_agendamento()
        self._build_consulta()

        # mostra tela inicial
        self.show_home()

    # ----- Home -----
    def _build_home(self):
        """Conteúdo simples de boas-vindas (home)."""
        for w in self.frame_home.winfo_children():
            w.destroy()
        lbl = ctk.CTkLabel(self.frame_home, text="Bem-vindo ao PetLink", font=("Arial", 20, "bold"))
        lbl.place(relx=0.5, rely=0.25, anchor="center")
        sub = ctk.CTkLabel(self.frame_home, text="← Use o menu lateral", font=("Arial", 12))
        sub.place(relx=0.5, rely=0.32, anchor="center")

    # ----- Agendamento -----
    def _build_agendamento(self):
        """Formulário de cadastro de agendamento (campos, validação e botão)."""
        for w in self.frame_agendamento.winfo_children():
            w.destroy()
        frm = ctk.CTkFrame(self.frame_agendamento, corner_radius=8)
        frm.place(relx=0.02, rely=0.03, relwidth=0.96, relheight=0.42)

        # entradas (mesma organização e posicionamento do seu código original)
        self.e_nome = ctk.CTkEntry(frm, placeholder_text="Nome do Cliente", width=280)
        self.e_tel = ctk.CTkEntry(frm, placeholder_text="Telefone", width=200)
        self.e_email = ctk.CTkEntry(frm, placeholder_text="E-mail", width=220)
        self.e_pet = ctk.CTkEntry(frm, placeholder_text="Nome do Pet", width=220)
        self.e_idade = ctk.CTkEntry(frm, placeholder_text="Idade", width=120)
        self.e_raca = ctk.CTkEntry(frm, placeholder_text="Raça", width=160)
        self.e_peso = ctk.CTkEntry(frm, placeholder_text="Peso", width=120)

        self.e_servico = ctk.CTkComboBox(frm, values=[
            "Banho Simples (R$25,00)",
            "Banho + Tosa (R$45,00)",
            "Tosa Higiênica (R$20,00)",
            "Banho Completo + Hidratação (R$35,00)",
            "Tosa Completa (R$40,00)"], width=260)
        self.e_data = ctk.CTkEntry(frm, placeholder_text="DD/MM/AAAA", width=160, validate="key")
        self.e_hora = ctk.CTkComboBox(frm, values=[], width=160, state="readonly")
        self.t_obs = ctk.CTkTextbox(frm, width=400, height=80)

        # posicionamento (mantido idêntico)
        self.e_nome.place(x=16, y=12)
        self.e_tel.place(x=320, y=12)
        self.e_email.place(x=560, y=12)
        self.e_pet.place(x=16, y=56)
        self.e_idade.place(x=320, y=56)
        self.e_raca.place(x=420, y=56)
        self.e_peso.place(x=560, y=56)
        self.e_servico.place(x=16, y=100)
        self.e_data.place(x=320, y=100)
        self.e_hora.place(x=480, y=100)
        self.t_obs.place(x=16, y=150)

        # binds para atualizar horas quando data muda
        self.e_data.bind("<FocusOut>", lambda e: self._on_date_change())
        self.e_data.bind("<KeyRelease>", lambda e: self._on_date_change())

        # botão adicionar
        self.btn_add = ctk.CTkButton(frm, text="➕ Adicionar Agendamento", command=self._add_agendamento, width=220)
        self.btn_add.place(x=16, y=250)
        self.btn_add.bind("<Enter>", lambda e: self.btn_add.configure(fg_color=DESTAQUE_AZUL))
        self.btn_add.bind("<Leave>", lambda e: self.btn_add.configure(fg_color=None))

    def _on_date_change(self):
        """Atualiza combobox de horas com opções disponíveis e define sugestão automática."""
        d = self.e_data.get().strip()
        if data_valida(d):
            horarios_disponiveis = horarios_disponiveis_para(d)
            self.e_hora.configure(values=horarios_disponiveis)
            sugestao = primeira_hora_disponivel(d)
            if sugestao:
                self.e_hora.set(sugestao)
            else:
                self.e_hora.set("")
        else:
            self.e_hora.configure(values=[])
            self.e_hora.set("")

    def _add_agendamento(self):
        """Coleta dados do formulário, valida, insere no DB e limpa campos."""
        nome = self.e_nome.get().strip()
        telefone = self.e_tel.get().strip()
        email = self.e_email.get().strip()
        pet = self.e_pet.get().strip()
        idade = self.e_idade.get().strip()
        raca = self.e_raca.get().strip()
        peso = self.e_peso.get().strip()
        servico = self.e_servico.get().strip()
        data = self.e_data.get().strip()
        hora = self.e_hora.get().strip()
        obs = self.t_obs.get("1.0", "end").strip()

        # validações básicas (mesmos avisos do seu código original)
        if not nome or not pet or not servico or not data or not hora:
            messagebox.showerror("Erro", "Preencha os campos obrigatórios: Nome, Pet, Serviço, Data e Hora.")
            return
        if not data_valida(data):
            messagebox.showerror("Erro", "Data inválida. Use DD/MM/AAAA.")
            return
        if not validar_email(email):
            messagebox.showerror("Erro", "Email inválido.")
            return
        if existe_duplicidade(pet, data, hora):
            messagebox.showwarning("Duplicidade", "Já existe agendamento para esse pet nessa data/horário.")
            return

        # inserção segura no banco
        cur.execute("""
            INSERT INTO agendamentos (nome, telefone, email, pet, idade, raca, peso, servico, data, hora, obs)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (nome, telefone, email, pet, idade, raca, peso, servico, data, hora, obs))
        con.commit()
        messagebox.showinfo("Sucesso", "Agendamento adicionado.")

        # limpa campos após inserção
        self.e_nome.delete(0, "end")
        self.e_tel.delete(0, "end")
        self.e_email.delete(0, "end")
        self.e_pet.delete(0, "end")
        self.e_idade.delete(0, "end")
        self.e_raca.delete(0, "end")
        self.e_peso.delete(0, "end")
        self.e_servico.set("")
        self.e_data.delete(0, "end")
        self.e_hora.set("")
        self.e_hora.configure(values=[])
        self.t_obs.delete("1.0", "end")
        if self.frame_consulta.winfo_ismapped():
            self.load_table()

    # ----- Consulta (tabela) -----
    def _build_consulta(self):
        """Constrói a tela de consulta com barra de busca, filtro e Treeview."""
        for w in self.frame_consulta.winfo_children():
            w.destroy()
        top_frame = ctk.CTkFrame(self.frame_consulta)
        top_frame.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.08)

        lbl_search = ctk.CTkLabel(top_frame, text="Buscar:")
        lbl_search.place(x=6, y=12)
        self.search_entry = ctk.CTkEntry(top_frame, placeholder_text="Digite nome, pet ou serviço...", width=420)
        self.search_entry.place(x=70, y=10)
        self.search_entry.bind("<KeyRelease>", lambda e: self.load_table())

        self.combo_filter = ctk.CTkComboBox(top_frame, values=["Todos", "Hoje", "Semana"], width=160)
        self.combo_filter.set("Todos")
        self.combo_filter.place(x=510, y=10)
        self.combo_filter.bind("<<ComboboxSelected>>", lambda e: self.load_table())

        table_frame = ctk.CTkFrame(self.frame_consulta)
        table_frame.place(relx=0.02, rely=0.12, relwidth=0.96, relheight=0.84)

        self.columns = ["Nome", "Telefone", "Email", "Pet", "Idade", "Raça", "Peso", "Serviço", "Data", "Hora", "Observações"]
        self.tree = ttk.Treeview(table_frame, columns=self.columns, show="headings", selectmode="browse")
        for c in self.columns:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=110, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self._on_tree_double_click)
        self.load_table()

# -------------------------
# 6) TABELA, EDIÇÃO INLINE E ATUALIZAÇÃO DO BANCO
# -------------------------
# Funções responsáveis por carregar dados, permitir edição inline e persistir mudanças no DB.

    def load_table(self):
        """Carrega (ou recarrega) todas as linhas na Treeview aplicando filtro de busca."""
        for i in self.tree.get_children():
            self.tree.delete(i)
        filtro = self.search_entry.get().strip().lower()
        cur.execute("SELECT * FROM agendamentos ORDER BY data, hora")
        for row in cur.fetchall():
            if filtro and not any(filtro in str(r).lower() for r in row):
                continue
            self.tree.insert("", "end", iid=row[0], values=row[1:])

    def _on_tree_double_click(self, event):
        """
        Detecta duplo clique em célula e cria um widget (Entry ou Combobox) sobre a célula
        para permitir edição inline — quando confirmado, salva na Treeview e no DB.
        """
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return
        row_id = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        col_index = int(col.replace("#", "")) - 1
        if not row_id:
            return
        x, y, width, height = self.tree.bbox(row_id, col)
        value = self.tree.set(row_id, self.tree["columns"][col_index])

        # se coluna Hora -> usar combobox com horários fixos (impede texto livre)
        if self.tree["columns"][col_index] == "Hora":
            combo = ctk.CTkComboBox(self.tree, values=HORARIOS_FIXOS, width=width)
            combo.set(value)
            combo.place(x=x, y=y)
            combo.focus_set()

            def save_edit(event=None):
                new_val = combo.get()
                combo.destroy()
                self.tree.set(row_id, "Hora", new_val)
                self._update_row_in_db(row_id)

            combo.bind("<Return>", save_edit)
            combo.bind("<<ComboboxSelected>>", save_edit)
            combo.bind("<FocusOut>", lambda e: combo.destroy())
        else:
            entry = ctk.CTkEntry(self.tree, width=width)
            entry.insert(0, value)
            entry.place(x=x, y=y)
            entry.focus_set()

            def save_edit(event=None):
                new_val = entry.get().strip()
                entry.destroy()
                self.tree.set(row_id, self.tree["columns"][col_index], new_val)
                self._update_row_in_db(row_id)

            entry.bind("<Return>", save_edit)
            entry.bind("<FocusOut>", lambda e: entry.destroy())

    def _update_row_in_db(self, row_id):
        """Pega valores da linha na Treeview, valida duplicidade e atualiza o banco."""
        vals_after = self.tree.item(row_id)["values"]
        n_nome, n_telefone, n_email, n_pet, n_idade, n_raca, n_peso, n_servico, n_data, n_hora, n_obs = vals_after
        record_id = int(row_id)

        # consulta versão antiga (mantive caso queira comparar/usar)
        cur.execute("SELECT pet, data, hora FROM agendamentos WHERE id=?", (record_id,))
        old_pet, old_data, old_hora = cur.fetchone()

        # verifica duplicidade ignorando o próprio registro
        if existe_duplicidade(n_pet, n_data, n_hora, ignore_id=record_id):
            messagebox.showwarning("Duplicidade", "Outro agendamento já existe para este pet/data/hora. Edição revertida.")
            self.load_table()
            return

        # atualização no banco (prepared statement)
        cur.execute("""UPDATE agendamentos SET
                       nome=?, telefone=?, email=?, pet=?, idade=?, raca=?, peso=?, servico=?, data=?, hora=?, obs=?
                       WHERE id=?""",
                    (n_nome, n_telefone, n_email, n_pet, n_idade, n_raca, n_peso, n_servico, n_data, n_hora, n_obs, record_id))
        con.commit()

# -------------------------
# 7) NAVEGAÇÃO E EXECUÇÃO
# -------------------------
# Métodos simples para alternar entre telas e iniciar o app.

    def show_home(self):
        """Exibe o frame Home e destaca o ícone correspondente."""
        self._set_active_icon(self.btn_home)
        self.frame_home.lift()

    def show_agendamento(self):
        """Exibe o frame de Agendamento e destaca o ícone correspondente."""
        self._set_active_icon(self.btn_new)
        self.frame_agendamento.lift()

    def show_consulta(self):
        """Exibe o frame de Consulta, destaca ícone e recarrega a tabela."""
        self._set_active_icon(self.btn_search)
        self.frame_consulta.lift()
        self.load_table()

# Execução principal (cria app e inicia loop)
if __name__ == "__main__":
    app = PetLinkApp()
    app.mainloop()
