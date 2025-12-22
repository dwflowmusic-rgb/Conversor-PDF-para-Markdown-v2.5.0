"""
Interface gráfica Tkinter para o Conversor PDF para Markdown.
Versão corrigida com todos os botões funcionais.
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple, Dict
import sys
import traceback

# Adicionar diretório src ao path para imports
sys.path.insert(0, str(Path(__file__).parent))

from extractor import PDFExtractor
from cleaner import StructuralCleaner
from markdown_converter import MarkdownConverter
from chunker import IntelligentChunker
from utils import calcular_hash_arquivo, validar_arquivo_pdf

# Tentar importar YAML
try:
    import yaml
    YAML_DISPONIVEL = True
except ImportError:
    YAML_DISPONIVEL = False


class PDFConverterGUI(tk.Tk):
    """Interface gráfica principal do Conversor PDF para Markdown."""
    
    # Cores do tema
    COR_FUNDO = "#ece9d8"
    COR_BOTAO = "#f0f0f0"
    COR_BOTAO_ATIVO = "#30e87a"
    COR_INFO = "#2d7a2d"
    COR_WARNING = "#ff8c00"
    COR_ERROR = "#d32f2f"
    
    def __init__(self):
        super().__init__()
        
        # Configuração da janela
        self.title("PDF to Markdown Converter")
        self.geometry("900x700")
        self.minsize(800, 600)
        self.configure(bg=self.COR_FUNDO)
        
        # Estado interno
        self.selected_file: Optional[Path] = None
        self.selected_directory: Optional[Path] = None
        self.output_directory: Path = Path(__file__).parent.parent / "output"
        self.is_processing: bool = False
        self.cancel_event = threading.Event()
        self.processing_thread: Optional[threading.Thread] = None
        self.start_time: Optional[float] = None
        self.enable_chunking: bool = False  # Flag para chunking RAG
        
        # Fila para logs thread-safe
        self.log_queue: queue.Queue = queue.Queue()
        
        # Construir interface
        self._criar_interface()
        
        # Bindings de teclado
        self.bind('<Control-q>', lambda e: self._ao_fechar())
        self.bind('<Control-l>', lambda e: self._limpar_log())
        self.bind('<Control-o>', lambda e: self._selecionar_arquivo())
        self.bind('<Escape>', lambda e: self._cancelar_processamento())
        
        # Handler de fechamento
        self.protocol("WM_DELETE_WINDOW", self._ao_fechar)
        
        # Iniciar processamento da fila de logs
        self._processar_fila_logs()
        
        # Mensagem inicial
        self._append_log("Sistema iniciado com sucesso.", "INFO")
        self._append_log("Aguardando seleção de arquivo ou pasta...", "INFO")
        self._append_log(f"Pasta de destino padrão: {self.output_directory}", "INFO")
    
    def _criar_interface(self) -> None:
        """Cria todos os widgets da interface."""
        
        # Container principal
        container = tk.Frame(self, bg=self.COR_FUNDO, padx=15, pady=15)
        container.pack(fill=tk.BOTH, expand=True)
        
        # ========== SEÇÃO 1: BOTÕES DE SELEÇÃO ==========
        frame_selecao = tk.LabelFrame(
            container, text="Seleção de Arquivos", 
            bg=self.COR_FUNDO, font=('Segoe UI', 9, 'bold'),
            padx=10, pady=10
        )
        frame_selecao.pack(fill=tk.X, pady=(0, 10))
        
        # Frame para botões
        frame_botoes = tk.Frame(frame_selecao, bg=self.COR_FUNDO)
        frame_botoes.pack(fill=tk.X)
        
        # Botão Selecionar Arquivo PDF
        self.btn_arquivo = tk.Button(
            frame_botoes,
            text="📄 Selecionar Arquivo PDF",
            font=('Segoe UI', 9),
            bg=self.COR_BOTAO,
            activebackground='#e0e0e0',
            relief=tk.RAISED,
            borderwidth=2,
            padx=10,
            pady=5,
            cursor='hand2',
            command=self._selecionar_arquivo
        )
        self.btn_arquivo.pack(side=tk.LEFT, padx=(0, 5))
        
        # Botão Selecionar Pasta de Origem
        self.btn_pasta_origem = tk.Button(
            frame_botoes,
            text="📁 Selecionar Pasta (Batch)",
            font=('Segoe UI', 9),
            bg=self.COR_BOTAO,
            activebackground='#e0e0e0',
            relief=tk.RAISED,
            borderwidth=2,
            padx=10,
            pady=5,
            cursor='hand2',
            command=self._selecionar_pasta_origem
        )
        self.btn_pasta_origem.pack(side=tk.LEFT, padx=(0, 5))
        
        # Botão Selecionar Pasta de Destino
        self.btn_pasta_destino = tk.Button(
            frame_botoes,
            text="📂 Pasta de Destino",
            font=('Segoe UI', 9),
            bg=self.COR_BOTAO,
            activebackground='#e0e0e0',
            relief=tk.RAISED,
            borderwidth=2,
            padx=10,
            pady=5,
            cursor='hand2',
            command=self._selecionar_pasta_destino
        )
        self.btn_pasta_destino.pack(side=tk.LEFT, padx=(0, 5))
        
        # Botão Limpar Seleção
        self.btn_limpar_selecao = tk.Button(
            frame_botoes,
            text="🗑️ Limpar Seleção",
            font=('Segoe UI', 9),
            bg=self.COR_BOTAO,
            activebackground='#e0e0e0',
            relief=tk.RAISED,
            borderwidth=2,
            padx=10,
            pady=5,
            cursor='hand2',
            command=self._limpar_selecao
        )
        self.btn_limpar_selecao.pack(side=tk.LEFT, padx=(0, 10))
        
        # Checkbox para Chunking RAG
        self.chunking_var = tk.BooleanVar(value=False)
        self.chk_chunking = tk.Checkbutton(
            frame_botoes,
            text="📦 Gerar Chunks para RAG",
            variable=self.chunking_var,
            bg=self.COR_FUNDO,
            font=('Segoe UI', 9),
            activebackground=self.COR_FUNDO,
            command=self._toggle_chunking
        )
        self.chk_chunking.pack(side=tk.LEFT)
        
        # ========== SEÇÃO 2: LABELS DE STATUS ==========
        frame_status = tk.Frame(frame_selecao, bg=self.COR_FUNDO)
        frame_status.pack(fill=tk.X, pady=(10, 0))
        
        # Label Arquivo Selecionado
        frame_arq = tk.Frame(frame_status, bg=self.COR_FUNDO)
        frame_arq.pack(fill=tk.X, pady=2)
        tk.Label(frame_arq, text="Arquivo:", bg=self.COR_FUNDO, font=('Segoe UI', 9, 'bold'), width=12, anchor='e').pack(side=tk.LEFT)
        self.label_arquivo = tk.Label(
            frame_arq, text="nenhum selecionado", bg='white', fg='#888888',
            font=('Segoe UI', 9), relief=tk.SUNKEN, borderwidth=1, anchor='w', padx=5
        )
        self.label_arquivo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        
        # Label Pasta de Origem
        frame_pasta_o = tk.Frame(frame_status, bg=self.COR_FUNDO)
        frame_pasta_o.pack(fill=tk.X, pady=2)
        tk.Label(frame_pasta_o, text="Pasta Origem:", bg=self.COR_FUNDO, font=('Segoe UI', 9, 'bold'), width=12, anchor='e').pack(side=tk.LEFT)
        self.label_pasta_origem = tk.Label(
            frame_pasta_o, text="nenhuma selecionada", bg='white', fg='#888888',
            font=('Segoe UI', 9), relief=tk.SUNKEN, borderwidth=1, anchor='w', padx=5
        )
        self.label_pasta_origem.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        
        # Label Pasta de Destino
        frame_pasta_d = tk.Frame(frame_status, bg=self.COR_FUNDO)
        frame_pasta_d.pack(fill=tk.X, pady=2)
        tk.Label(frame_pasta_d, text="Pasta Destino:", bg=self.COR_FUNDO, font=('Segoe UI', 9, 'bold'), width=12, anchor='e').pack(side=tk.LEFT)
        self.label_pasta_destino = tk.Label(
            frame_pasta_d, text=str(self.output_directory), bg='white', fg='black',
            font=('Segoe UI', 9), relief=tk.SUNKEN, borderwidth=1, anchor='w', padx=5
        )
        self.label_pasta_destino.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        
        # ========== SEÇÃO 3: BARRA DE PROGRESSO ==========
        frame_progresso = tk.LabelFrame(
            container, text="Progresso",
            bg=self.COR_FUNDO, font=('Segoe UI', 9, 'bold'),
            padx=10, pady=10
        )
        frame_progresso.pack(fill=tk.X, pady=(0, 10))
        
        # Labels de status
        frame_prog_labels = tk.Frame(frame_progresso, bg=self.COR_FUNDO)
        frame_prog_labels.pack(fill=tk.X)
        
        self.label_status = tk.Label(
            frame_prog_labels, text="Processados 0 de 0 arquivos",
            bg=self.COR_FUNDO, font=('Segoe UI', 9)
        )
        self.label_status.pack(side=tk.LEFT)
        
        self.label_eta = tk.Label(
            frame_prog_labels, text="ETA: --:--",
            bg=self.COR_FUNDO, font=('Consolas', 9)
        )
        self.label_eta.pack(side=tk.RIGHT)
        
        # Barra de progresso
        self.progress_var = tk.IntVar(value=0)
        self.progress_bar = ttk.Progressbar(
            frame_progresso,
            variable=self.progress_var,
            maximum=100,
            mode='determinate'
        )
        self.progress_bar.pack(fill=tk.X, pady=(5, 0))
        
        # ========== SEÇÃO 4: ÁREA DE LOG ==========
        frame_log = tk.LabelFrame(
            container, text="Log de Processamento",
            bg=self.COR_FUNDO, font=('Segoe UI', 9, 'bold'),
            padx=10, pady=10
        )
        frame_log.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Widget Text para log com scrollbar
        frame_texto = tk.Frame(frame_log, bg=self.COR_FUNDO)
        frame_texto.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(frame_texto)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.texto_log = tk.Text(
            frame_texto,
            font=('Consolas', 9),
            bg='white',
            fg='black',
            relief=tk.SUNKEN,
            borderwidth=1,
            wrap=tk.WORD,
            yscrollcommand=scrollbar.set,
            state=tk.NORMAL
        )
        self.texto_log.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.texto_log.yview)
        
        # Configurar tags de cores
        self.texto_log.tag_config('INFO', foreground=self.COR_INFO)
        self.texto_log.tag_config('WARNING', foreground=self.COR_WARNING)
        self.texto_log.tag_config('ERROR', foreground=self.COR_ERROR)
        
        # Bloquear edição manual
        self.texto_log.bind('<Key>', lambda e: 'break')
        
        # ========== SEÇÃO 5: BOTÕES DE AÇÃO ==========
        frame_acoes = tk.Frame(container, bg=self.COR_FUNDO)
        frame_acoes.pack(fill=tk.X)
        
        # Botão Limpar Log
        self.btn_limpar_log = tk.Button(
            frame_acoes,
            text="🧹 Limpar Log",
            font=('Segoe UI', 9),
            bg=self.COR_BOTAO,
            activebackground='#e0e0e0',
            relief=tk.RAISED,
            borderwidth=2,
            padx=15,
            pady=8,
            cursor='hand2',
            command=self._limpar_log
        )
        self.btn_limpar_log.pack(side=tk.LEFT)
        
        # Frame para botões da direita
        frame_direita = tk.Frame(frame_acoes, bg=self.COR_FUNDO)
        frame_direita.pack(side=tk.RIGHT)
        
        # Botão Cancelar
        self.btn_cancelar = tk.Button(
            frame_direita,
            text="❌ Cancelar",
            font=('Segoe UI', 9),
            bg=self.COR_BOTAO,
            activebackground='#e0e0e0',
            disabledforeground='#aaaaaa',
            relief=tk.RAISED,
            borderwidth=2,
            padx=15,
            pady=8,
            state=tk.DISABLED,
            cursor='hand2',
            command=self._cancelar_processamento
        )
        self.btn_cancelar.pack(side=tk.LEFT, padx=(0, 10))
        
        # Botão Iniciar Processamento
        self.btn_iniciar = tk.Button(
            frame_direita,
            text="▶️ INICIAR PROCESSAMENTO",
            font=('Segoe UI', 10, 'bold'),
            bg=self.COR_BOTAO,
            activebackground='#28c96a',
            disabledforeground='#aaaaaa',
            relief=tk.RAISED,
            borderwidth=2,
            padx=20,
            pady=8,
            state=tk.DISABLED,
            cursor='hand2',
            command=self._iniciar_processamento
        )
        self.btn_iniciar.pack(side=tk.LEFT)
    
    # ========== HANDLERS DE SELEÇÃO ==========
    
    def _selecionar_arquivo(self) -> None:
        """Abre diálogo para seleção de arquivo PDF único."""
        caminho = filedialog.askopenfilename(
            title="Selecionar Arquivo PDF",
            filetypes=[("Arquivos PDF", "*.pdf"), ("Todos os arquivos", "*.*")]
        )
        
        if caminho:
            self.selected_file = Path(caminho)
            self.selected_directory = None  # Limpa seleção de pasta
            
            # Atualizar labels
            self.label_arquivo.config(text=str(self.selected_file), fg='black')
            self.label_pasta_origem.config(text="nenhuma selecionada", fg='#888888')
            
            self._append_log(f"Arquivo selecionado: {self.selected_file.name}", "INFO")
            self._atualizar_botao_iniciar()
    
    def _selecionar_pasta_origem(self) -> None:
        """Abre diálogo para seleção de pasta para processamento batch."""
        caminho = filedialog.askdirectory(title="Selecionar Pasta com PDFs")
        
        if caminho:
            self.selected_directory = Path(caminho)
            self.selected_file = None  # Limpa seleção de arquivo
            
            # Contar PDFs
            pdfs = list(self.selected_directory.glob("*.pdf"))
            
            # Atualizar labels
            self.label_pasta_origem.config(
                text=f"{self.selected_directory} ({len(pdfs)} PDFs)", 
                fg='black'
            )
            self.label_arquivo.config(text="nenhum selecionado", fg='#888888')
            
            self._append_log(f"Pasta selecionada: {len(pdfs)} PDFs encontrados", "INFO")
            self._atualizar_botao_iniciar()
    
    def _selecionar_pasta_destino(self) -> None:
        """Abre diálogo para seleção da pasta de destino."""
        caminho = filedialog.askdirectory(title="Selecionar Pasta de Destino")
        
        if caminho:
            self.output_directory = Path(caminho)
            self.label_pasta_destino.config(text=str(self.output_directory), fg='black')
            self._append_log(f"Pasta de destino: {self.output_directory}", "INFO")
    
    def _limpar_selecao(self) -> None:
        """Limpa todas as seleções de arquivo/pasta."""
        self.selected_file = None
        self.selected_directory = None
        
        self.label_arquivo.config(text="nenhum selecionado", fg='#888888')
        self.label_pasta_origem.config(text="nenhuma selecionada", fg='#888888')
        
        self._atualizar_botao_iniciar()
        self._append_log("Seleção limpa.", "INFO")
    
    def _atualizar_botao_iniciar(self) -> None:
        """Habilita/desabilita botão Iniciar baseado na seleção."""
        tem_selecao = self.selected_file is not None or self.selected_directory is not None
        
        if tem_selecao and not self.is_processing:
            self.btn_iniciar.config(state=tk.NORMAL, bg=self.COR_BOTAO_ATIVO)
            self._append_log("Pronto para iniciar processamento.", "INFO")
        else:
            self.btn_iniciar.config(state=tk.DISABLED, bg=self.COR_BOTAO)
    
    def _toggle_chunking(self) -> None:
        """Atualiza flag de chunking quando checkbox é clicado."""
        self.enable_chunking = self.chunking_var.get()
        status = "habilitado" if self.enable_chunking else "desabilitado"
        self._append_log(f"Chunking para RAG: {status}", "INFO")
    
    # ========== HANDLERS DE AÇÃO ==========
    
    def _limpar_log(self) -> None:
        """Limpa área de log."""
        self.texto_log.config(state=tk.NORMAL)
        self.texto_log.delete('1.0', tk.END)
        self._append_log("Log limpo.", "INFO")
    
    def _cancelar_processamento(self) -> None:
        """Sinaliza cancelamento ao worker thread."""
        if self.is_processing:
            self.cancel_event.set()
            self._append_log("Cancelamento solicitado...", "WARNING")
            self.btn_cancelar.config(state=tk.DISABLED)
    
    def _iniciar_processamento(self) -> None:
        """Inicia processamento em thread separada."""
        # Validar seleção
        if not self.selected_file and not self.selected_directory:
            messagebox.showerror("Erro", "Selecione um arquivo PDF ou pasta primeiro!")
            return
        
        # Validar arquivo existe
        if self.selected_file and not self.selected_file.exists():
            messagebox.showerror("Erro", f"Arquivo não encontrado:\n{self.selected_file}")
            return
        
        if self.selected_directory and not self.selected_directory.exists():
            messagebox.showerror("Erro", f"Pasta não encontrada:\n{self.selected_directory}")
            return
        
        # Preparar estado
        self.is_processing = True
        self.cancel_event.clear()
        self.start_time = time.time()
        
        # Atualizar UI
        self.btn_iniciar.config(state=tk.DISABLED, bg=self.COR_BOTAO)
        self.btn_cancelar.config(state=tk.NORMAL)
        self.btn_arquivo.config(state=tk.DISABLED)
        self.btn_pasta_origem.config(state=tk.DISABLED)
        self.btn_pasta_destino.config(state=tk.DISABLED)
        self.btn_limpar_selecao.config(state=tk.DISABLED)
        self.progress_var.set(0)
        
        self._append_log("=" * 50, "INFO")
        self._append_log("INICIANDO PROCESSAMENTO...", "INFO")
        
        # Iniciar worker thread
        self.processing_thread = threading.Thread(
            target=self._worker_processamento,
            daemon=True
        )
        self.processing_thread.start()
    
    def _worker_processamento(self) -> None:
        """Worker thread que executa pipeline de conversão."""
        estatisticas = {
            'total': 0,
            'sucesso': 0,
            'falha': 0,
            'tempo_inicio': time.time()
        }
        
        try:
            # Carregar configuração
            config = self._carregar_config()
            
            # Determinar lista de arquivos
            if self.selected_file:
                arquivos = [self.selected_file]
            elif self.selected_directory:
                arquivos = list(self.selected_directory.glob("*.pdf"))
            else:
                arquivos = []
            
            estatisticas['total'] = len(arquivos)
            
            if not arquivos:
                self._log_thread_safe("Nenhum arquivo PDF encontrado.", "WARNING")
                return
            
            self._log_thread_safe(f"Processando {len(arquivos)} arquivo(s)...", "INFO")
            
            # Instanciar módulos backend
            extrator = PDFExtractor(threshold_ocr=config.get('ocr_trigger_threshold', 100))
            limpador = StructuralCleaner(
                threshold_frequencia=config.get('header_footer_frequency_threshold', 0.70),
                threshold_capa=config.get('cover_char_threshold', 500)
            )
            conversor = MarkdownConverter()
            
            # Criar pasta de destino
            self.output_directory.mkdir(parents=True, exist_ok=True)
            
            # Processar cada arquivo
            for i, arquivo in enumerate(arquivos):
                # Verificar cancelamento
                if self.cancel_event.is_set():
                    self._log_thread_safe(f"Cancelado após {i} arquivo(s).", "WARNING")
                    break
                
                try:
                    self._log_thread_safe(f"[{i+1}/{len(arquivos)}] {arquivo.name}...", "INFO")
                    
                    # 1. Calcular hash
                    hash_pdf = calcular_hash_arquivo(arquivo)
                    
                    # 2. Extrair texto
                    resultado = extrator.extrair_texto_do_arquivo(arquivo)
                    
                    # 3. Limpar
                    paginas_limpas = limpador.limpar_paginas(resultado['pages'])
                    
                    # 4. Converter
                    markdown = conversor.converter_para_markdown(
                        paginas_limpas,
                        resultado['metadata'],
                        hash_pdf
                    )
                    
                    # 5. Salvar
                    output_path = self.output_directory / f"{arquivo.stem}.md"
                    with open(output_path, 'w', encoding='utf-8') as f:
                        f.write(markdown)
                    
                    estatisticas['sucesso'] += 1
                    self._log_thread_safe(f"✓ Salvo: {output_path.name}", "INFO")
                    
                    # 6. Chunking opcional para RAG
                    if self.enable_chunking:
                        self._log_thread_safe("Gerando chunks para RAG...", "INFO")
                        try:
                            config = self._carregar_config()
                            chunker = IntelligentChunker(config)
                            chunk_stats = chunker.chunk_markdown_file(output_path, self.output_directory)
                            
                            self._log_thread_safe(
                                f"📦 Chunks: {chunk_stats['total_chunks']} | "
                                f"Média: {chunk_stats['average_chunk_size']} chars | "
                                f"Dir: {Path(chunk_stats['output_dir']).name}",
                                "INFO"
                            )
                            estatisticas['chunks'] = estatisticas.get('chunks', 0) + chunk_stats['total_chunks']
                        except Exception as ce:
                            self._log_thread_safe(f"⚠️ Erro no chunking: {ce}", "WARNING")
                    
                except Exception as e:
                    estatisticas['falha'] += 1
                    self._log_thread_safe(f"✗ Erro: {e}", "ERROR")
                    traceback.print_exc()
                
                # Atualizar progresso
                self._atualizar_progresso_thread_safe(i + 1, len(arquivos))
            
        except Exception as e:
            self._log_thread_safe(f"ERRO FATAL: {e}", "ERROR")
            traceback.print_exc()
        
        finally:
            estatisticas['tempo_total'] = time.time() - estatisticas['tempo_inicio']
            self.after(0, lambda: self._processamento_concluido(estatisticas))
    
    def _log_thread_safe(self, mensagem: str, nivel: str) -> None:
        """Adiciona mensagem ao log de forma thread-safe."""
        self.log_queue.put((mensagem, nivel))
    
    def _atualizar_progresso_thread_safe(self, atual: int, total: int) -> None:
        """Atualiza progresso de forma thread-safe."""
        def atualizar():
            if total > 0:
                pct = int((atual / total) * 100)
                self.progress_var.set(pct)
                self.label_status.config(text=f"Processados {atual} de {total} arquivos")
                
                # ETA
                if atual >= 1 and self.start_time:
                    elapsed = time.time() - self.start_time
                    avg = elapsed / atual
                    remaining = (total - atual) * avg
                    mins = int(remaining // 60)
                    secs = int(remaining % 60)
                    self.label_eta.config(text=f"ETA: {mins:02d}:{secs:02d}")
        
        self.after(0, atualizar)
    
    def _processar_fila_logs(self) -> None:
        """Processa fila de logs periodicamente."""
        while not self.log_queue.empty():
            try:
                mensagem, nivel = self.log_queue.get_nowait()
                self._append_log(mensagem, nivel)
            except queue.Empty:
                break
        
        self.after(100, self._processar_fila_logs)
    
    def _append_log(self, mensagem: str, nivel: str) -> None:
        """Adiciona mensagem ao log com colorização."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        linha = f"[{timestamp}] [{nivel}] {mensagem}\n"
        
        self.texto_log.config(state=tk.NORMAL)
        self.texto_log.insert(tk.END, linha, nivel)
        self.texto_log.see(tk.END)
        self.texto_log.config(state=tk.NORMAL)
    
    def _processamento_concluido(self, estatisticas: Dict) -> None:
        """Chamado quando processamento termina."""
        self.is_processing = False
        
        # Restaurar botões
        self.btn_arquivo.config(state=tk.NORMAL)
        self.btn_pasta_origem.config(state=tk.NORMAL)
        self.btn_pasta_destino.config(state=tk.NORMAL)
        self.btn_limpar_selecao.config(state=tk.NORMAL)
        self.btn_cancelar.config(state=tk.DISABLED)
        self._atualizar_botao_iniciar()
        
        # Log
        tempo = estatisticas.get('tempo_total', 0)
        sucesso = estatisticas.get('sucesso', 0)
        falha = estatisticas.get('falha', 0)
        total = estatisticas.get('total', 0)
        
        self._append_log("=" * 50, "INFO")
        self._append_log(f"CONCLUÍDO: {sucesso}/{total} sucesso, {falha} falhas em {tempo:.1f}s", "INFO")
        
        # Dialog
        if falha == 0 and sucesso > 0:
            messagebox.showinfo(
                "Sucesso!",
                f"✓ {sucesso} arquivo(s) convertido(s)!\n\n"
                f"Tempo: {tempo:.1f}s\n"
                f"Destino: {self.output_directory}"
            )
        elif sucesso > 0:
            messagebox.showwarning(
                "Concluído com Erros",
                f"Sucesso: {sucesso}\nFalhas: {falha}\n\n"
                f"Verifique o log para detalhes."
            )
        else:
            messagebox.showerror(
                "Falha",
                f"Nenhum arquivo foi convertido.\n\n"
                f"Verifique o log para detalhes."
            )
    
    def _carregar_config(self) -> Dict:
        """Carrega configuração do config.yaml."""
        config_path = Path(__file__).parent.parent / 'config.yaml'
        
        if config_path.exists() and YAML_DISPONIVEL:
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
            except Exception:
                pass
        
        return {
            'header_footer_frequency_threshold': 0.70,
            'cover_char_threshold': 500,
            'ocr_trigger_threshold': 100,
        }
    
    def _ao_fechar(self) -> None:
        """Handler de fechamento."""
        if self.is_processing:
            if not messagebox.askyesno("Sair?", "Processamento em andamento. Sair mesmo assim?"):
                return
            self.cancel_event.set()
        self.destroy()


def main():
    """Função principal."""
    app = PDFConverterGUI()
    app.mainloop()


if __name__ == '__main__':
    main()
