"""
Funções utilitárias compartilhadas entre módulos do conversor PDF para Markdown.
Responsável por logging estruturado em JSON Lines, hashing de arquivos e validações.
"""
import json
import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


class JSONFormatter(logging.Formatter):
    """
    Formatter customizado que serializa log records em JSON para análise automatizada.
    
    Cada linha de log contém timestamp ISO8601, nível de severidade, mensagem,
    módulo de origem e campos extras contextuais quando disponíveis.
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Formata LogRecord como string JSON.
        
        Args:
            record: LogRecord do Python logging
            
        Returns:
            String JSON com campos estruturados
        """
        dados_log = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'message': record.getMessage(),
            'module': record.module,
        }
        
        # Adicionar campos extras contextuais se presentes no record
        campos_extras = ['pdf_filename', 'duration_ms', 'error', 'removal_percentage', 
                         'pages_processed', 'char_count']
        for campo in campos_extras:
            if hasattr(record, campo):
                dados_log[campo] = getattr(record, campo)
        
        return json.dumps(dados_log, ensure_ascii=False)


def setup_logging(diretorio_logs: Path, nivel_log: str = "INFO") -> logging.Logger:
    """
    Configura logger que escreve em JSON Lines format para análise posterior.
    
    Cria dois handlers:
    - Arquivo .jsonl com formato JSON estruturado para parsing automatizado
    - Console com formato legível para desenvolvimento
    
    Args:
        diretorio_logs: Path do diretório onde logs serão salvos
        nivel_log: Nível de logging (DEBUG, INFO, WARNING, ERROR)
        
    Returns:
        Logger configurado pronto para uso
        
    Example:
        >>> logger = setup_logging(Path('./logs'), 'INFO')
        >>> logger.info("Processamento iniciado", extra={'pdf_filename': 'livro.pdf'})
    """
    diretorio_logs.mkdir(parents=True, exist_ok=True)
    
    # Nome do arquivo com timestamp para evitar sobrescrita
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    arquivo_log = diretorio_logs / f"conversion_{timestamp}.jsonl"
    
    logger = logging.getLogger("pdf_converter")
    logger.setLevel(getattr(logging, nivel_log.upper()))
    
    # Evitar duplicação de handlers em múltiplas chamadas
    if logger.handlers:
        logger.handlers.clear()
    
    # Handler para arquivo em JSON Lines (parsing automatizado)
    handler_arquivo = logging.FileHandler(arquivo_log, encoding='utf-8')
    handler_arquivo.setFormatter(JSONFormatter())
    logger.addHandler(handler_arquivo)
    
    # Handler para console em formato legível (desenvolvimento)
    handler_console = logging.StreamHandler()
    handler_console.setFormatter(logging.Formatter(
        '%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%H:%M:%S'
    ))
    logger.addHandler(handler_console)
    
    logger.debug(f"Logger inicializado. Arquivo: {arquivo_log}")
    
    return logger


def calcular_hash_arquivo(caminho_arquivo: Path) -> str:
    """
    Calcula SHA-256 de arquivo para rastreabilidade e detecção de duplicatas.
    
    Usa buffering de 4KB para suportar arquivos grandes sem carregar tudo
    em memória de uma vez.
    
    Args:
        caminho_arquivo: Path para o arquivo a ser hasheado
        
    Returns:
        String hexadecimal do hash SHA-256 (64 caracteres)
        
    Raises:
        FileNotFoundError: Se arquivo não existir
        PermissionError: Se não houver permissão de leitura
        
    Example:
        >>> hash_pdf = calcular_hash_arquivo(Path('livro.pdf'))
        >>> print(hash_pdf[:16])  # Primeiros 16 chars para brevidade
        'a1b2c3d4e5f6g7h8'
    """
    sha256_hash = hashlib.sha256()
    
    with open(caminho_arquivo, "rb") as arquivo:
        # Lê em blocos de 4KB para eficiência de memória
        for bloco_bytes in iter(lambda: arquivo.read(4096), b""):
            sha256_hash.update(bloco_bytes)
    
    return sha256_hash.hexdigest()


def validar_arquivo_pdf(caminho_arquivo: Path) -> bool:
    """
    Valida que arquivo é PDF legítimo usando magic bytes.
    
    Prioriza verificação de magic bytes (%PDF-) que é mais confiável
    com caminhos Unicode do que python-magic.
    
    Args:
        caminho_arquivo: Path para arquivo a ser validado
        
    Returns:
        True se arquivo é PDF válido, False caso contrário
    """
    # Verificação básica de existência
    if not caminho_arquivo.exists():
        return False
    
    if not caminho_arquivo.is_file():
        return False
    
    # Verificar extensão
    if caminho_arquivo.suffix.lower() != '.pdf':
        return False
    
    # Verificar magic bytes (mais confiável com Unicode)
    try:
        with open(caminho_arquivo, 'rb') as arquivo:
            header = arquivo.read(5)
            return header == b'%PDF-'
    except Exception:
        return False


def formatar_tamanho_arquivo(tamanho_bytes: int) -> str:
    """
    Formata tamanho de arquivo em formato legível (KB, MB, GB).
    
    Args:
        tamanho_bytes: Tamanho em bytes
        
    Returns:
        String formatada com unidade apropriada
        
    Example:
        >>> formatar_tamanho_arquivo(1536000)
        '1.46 MB'
    """
    for unidade in ['B', 'KB', 'MB', 'GB']:
        if tamanho_bytes < 1024.0:
            return f"{tamanho_bytes:.2f} {unidade}"
        tamanho_bytes /= 1024.0
    return f"{tamanho_bytes:.2f} TB"


def limpar_texto_para_nome_arquivo(texto: str, max_chars: int = 100) -> str:
    """
    Limpa texto para uso seguro como nome de arquivo.
    
    Remove caracteres inválidos para sistemas de arquivo Windows/Unix,
    substitui espaços por underscores e limita tamanho.
    
    Args:
        texto: Texto original a ser limpo
        max_chars: Limite máximo de caracteres (default: 100)
        
    Returns:
        String segura para uso como nome de arquivo
    """
    # Caracteres inválidos em Windows e Unix
    caracteres_invalidos = '<>:"/\\|?*\n\r\t'
    
    texto_limpo = texto
    for char in caracteres_invalidos:
        texto_limpo = texto_limpo.replace(char, '')
    
    # Substituir múltiplos espaços por underscore único
    import re
    texto_limpo = re.sub(r'\s+', '_', texto_limpo.strip())
    
    # Limitar tamanho
    if len(texto_limpo) > max_chars:
        texto_limpo = texto_limpo[:max_chars]
    
    return texto_limpo
