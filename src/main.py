"""
Script principal de linha de comando para conversão de PDF para markdown.

Orquestra pipeline completa: extração → limpeza → conversão → persistência.
Suporta configuração via arquivo YAML e fornece logging estruturado.
"""
import sys
import argparse
from pathlib import Path
import time
import yaml
import logging

# Adicionar diretório src ao path para imports
sys.path.insert(0, str(Path(__file__).parent))

from extractor import PDFExtractor
from cleaner import StructuralCleaner
from markdown_converter import MarkdownConverter
from chunker import IntelligentChunker
from utils import setup_logging, calcular_hash_arquivo, validar_arquivo_pdf


def carregar_config(caminho_config: Path = None) -> dict:
    """
    Carrega configurações do arquivo YAML ou retorna defaults.
    
    Args:
        caminho_config: Path opcional para arquivo de configuração.
                       Se None, busca 'config.yaml' no diretório do projeto.
        
    Returns:
        Dicionário com configurações carregadas ou valores default
    """
    # Determinar path do config baseado no diretório do script
    if caminho_config is None:
        diretorio_projeto = Path(__file__).parent.parent
        caminho_config = diretorio_projeto / 'config.yaml'
    
    if caminho_config.exists():
        with open(caminho_config, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    # Defaults se arquivo não existir
    return {
        'header_footer_frequency_threshold': 0.70,
        'cover_char_threshold': 500,
        'ocr_trigger_threshold': 100,
        'output_directory': './output',
        'logs_directory': './logs',
        'log_level': 'INFO'
    }


def processar_pdf_unico(
    caminho_pdf: Path, 
    config: dict, 
    logger: logging.Logger,
    enable_chunking: bool = False
) -> bool:
    """
    Processa um único PDF aplicando pipeline completa.
    
    Pipeline:
    1. Validação inicial do arquivo
    2. Cálculo de hash SHA-256 para rastreabilidade
    3. Extração de texto e metadados via pypdf
    4. Limpeza estrutural via frequency analysis
    5. Conversão para markdown com frontmatter YAML
    6. Persistência do resultado em arquivo .md
    
    Args:
        caminho_pdf: Path para arquivo PDF a ser processado
        config: Dicionário de configuração com thresholds
        logger: Logger configurado para registro de operações
        
    Returns:
        True se processamento bem-sucedido, False caso contrário
    """
    try:
        tempo_inicio = time.time()
        
        logger.info("=" * 80)
        logger.info(f"Processando: {caminho_pdf.name}")
        logger.info("=" * 80)
        
        # Etapa 0: Validação inicial
        if not validar_arquivo_pdf(caminho_pdf):
            logger.error(f"Arquivo não é PDF válido: {caminho_pdf}")
            return False
        
        # Etapa 1: Calcular hash do arquivo original para rastreabilidade
        logger.info("Calculando hash SHA-256 do PDF original...")
        hash_pdf = calcular_hash_arquivo(caminho_pdf)
        logger.debug(f"Hash: {hash_pdf[:16]}...")
        
        # Etapa 2: Extração de texto e metadados
        extrator = PDFExtractor(threshold_ocr=config['ocr_trigger_threshold'])
        resultado_extracao = extrator.extrair_texto_do_arquivo(caminho_pdf)
        
        # Alertar sobre páginas que precisam de OCR
        paginas_ocr = sum(1 for p in resultado_extracao['pages'] if p['needs_ocr'])
        if paginas_ocr > 0:
            logger.warning(
                f"{paginas_ocr} páginas necessitam OCR "
                "(não implementado nesta versão, páginas serão processadas como texto vazio)"
            )
        
        # Etapa 3: Limpeza estrutural
        limpador = StructuralCleaner(
            threshold_frequencia=config['header_footer_frequency_threshold'],
            threshold_capa=config['cover_char_threshold']
        )
        paginas_limpas = limpador.limpar_paginas(resultado_extracao['pages'])
        
        # Etapa 4: Conversão para markdown
        conversor = MarkdownConverter()
        conteudo_markdown = conversor.converter_para_markdown(
            paginas_limpas,
            resultado_extracao['metadata'],
            hash_pdf
        )
        
        # Etapa 5: Persistência do resultado
        diretorio_output = Path(config['output_directory'])
        # Resolver path relativo ao diretório do projeto
        if not diretorio_output.is_absolute():
            diretorio_projeto = Path(__file__).parent.parent
            diretorio_output = diretorio_projeto / diretorio_output
        
        diretorio_output.mkdir(parents=True, exist_ok=True)
        
        # Nome do arquivo markdown baseado no nome do PDF
        nome_arquivo_md = caminho_pdf.stem + '.md'
        caminho_output = diretorio_output / nome_arquivo_md
        
        with open(caminho_output, 'w', encoding='utf-8') as f:
            f.write(conteudo_markdown)
        
        tempo_total = time.time() - tempo_inicio
        
        logger.info(f"✓ Processamento concluído em {tempo_total:.1f}s")
        logger.info(f"  Markdown salvo em: {caminho_output}")
        logger.info(f"  Tamanho: {len(conteudo_markdown):,} caracteres")
        
        # Etapa 6 (opcional): Chunking para RAG
        if enable_chunking:
            logger.info("")
            logger.info("Iniciando chunking para RAG...")
            chunker = IntelligentChunker(config)
            stats = chunker.chunk_markdown_file(caminho_output, diretorio_output)
            
            logger.info(f"✓ Chunking concluído:")
            logger.info(f"  Total de chunks: {stats['total_chunks']}")
            logger.info(f"  Tamanho médio: {stats['average_chunk_size']} chars")
            logger.info(f"  Tempo: {stats['processing_time_seconds']}s")
            logger.info(f"  Diretório: {stats['output_dir']}")
        
        logger.info("")
        return True
        
    except PermissionError as e:
        logger.error(f"✗ PDF protegido por senha: {caminho_pdf.name}")
        logger.error(f"  Detalhes: {e}")
        return False
    except Exception as e:
        logger.error(
            f"✗ Falha no processamento de {caminho_pdf.name}: {type(e).__name__}: {e}",
            exc_info=True
        )
        return False


def main():
    """
    Função principal CLI.
    
    Suporta dois modos de operação:
    - CLI (padrão): Processa PDF via linha de comando
    - GUI (--gui): Inicia interface gráfica Tkinter
    
    Retorna exit code 0 para sucesso, 1 para falha.
    """
    parser = argparse.ArgumentParser(
        description='Conversor de PDF para Markdown estruturado',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  %(prog)s arquivo.pdf
  %(prog)s livros/clean-code.pdf --config custom_config.yaml
  %(prog)s --gui
  %(prog)s --version

Output:
  O markdown gerado será salvo em ./output/<nome_do_pdf>.md
  Logs estruturados são salvos em ./logs/conversion_<timestamp>.jsonl
        """
    )
    
    parser.add_argument(
        'pdf_path',
        type=Path,
        nargs='?',  # Opcional para permitir --version ou --gui sem arquivo
        help='Caminho para arquivo PDF a ser convertido'
    )
    
    parser.add_argument(
        '--config',
        type=Path,
        default=None,
        help='Caminho para arquivo de configuração YAML (default: config.yaml)'
    )
    
    parser.add_argument(
        '--gui',
        action='store_true',
        help='Iniciar interface gráfica ao invés de CLI'
    )
    
    parser.add_argument(
        '--enable-chunking',
        action='store_true',
        help='Gerar chunks otimizados para RAG após conversão'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='PDF to Markdown Converter v2.0.0 (Onda 2 - Chunking)'
    )
    
    args = parser.parse_args()
    
    # Modo GUI
    if args.gui:
        from gui import PDFConverterGUI
        app = PDFConverterGUI()
        app.mainloop()
        sys.exit(0)
    
    # Se não forneceu PDF no modo CLI, mostrar ajuda
    if args.pdf_path is None:
        parser.print_help()
        sys.exit(0)
    
    # Carregar configuração
    config = carregar_config(args.config)
    
    # Determinar diretório base do projeto
    diretorio_projeto = Path(__file__).parent.parent
    
    # Setup logging
    diretorio_logs = Path(config['logs_directory'])
    if not diretorio_logs.is_absolute():
        diretorio_logs = diretorio_projeto / diretorio_logs
    
    logger = setup_logging(diretorio_logs, config['log_level'])
    
    logger.info("=" * 80)
    logger.info("PDF to Markdown Converter - Onda 1 MVP")
    logger.info("=" * 80)
    if args.config:
        logger.info(f"Configuração: {args.config}")
    else:
        logger.info(f"Configuração: defaults + config.yaml se existir")
    
    # Resolver path do PDF (pode ser relativo)
    caminho_pdf = args.pdf_path
    if not caminho_pdf.is_absolute():
        caminho_pdf = Path.cwd() / caminho_pdf
    
    # Validar que arquivo existe
    if not caminho_pdf.exists():
        logger.error(f"Arquivo não encontrado: {caminho_pdf}")
        sys.exit(1)
    
    # Processar arquivo
    enable_chunking = args.enable_chunking or config.get('chunking', {}).get('enabled', False)
    sucesso = processar_pdf_unico(caminho_pdf, config, logger, enable_chunking)
    
    # Exit code para integração com scripts
    sys.exit(0 if sucesso else 1)


if __name__ == '__main__':
    main()

