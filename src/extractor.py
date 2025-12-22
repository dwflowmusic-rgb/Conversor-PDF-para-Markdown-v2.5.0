"""
Módulo responsável por extrair texto e metadados de arquivos PDF.

Detecta automaticamente se páginas necessitam OCR baseado em densidade de texto.
Não aplica nenhuma limpeza ou formatação, apenas extração bruta preservando
informação por página para processamento posterior.
"""
import time
from pathlib import Path
from typing import Dict, List, Optional
import logging

import pypdf

logger = logging.getLogger("pdf_converter")


class PDFExtractor:
    """
    Extrator de texto de PDFs nativos com detecção de necessidade de OCR.
    
    Preserva informação de página e metadados do documento original.
    Cada página extraída contém contagem de caracteres para validação
    de qualidade e decisão sobre necessidade de OCR.
    
    Attributes:
        threshold_ocr: Mínimo de caracteres por página para considerar texto válido.
                       Páginas com menos caracteres são marcadas para OCR futuro.
    
    Example:
        >>> extrator = PDFExtractor(threshold_ocr=100)
        >>> resultado = extrator.extrair_texto_do_arquivo(Path('livro.pdf'))
        >>> print(f"Total de páginas: {resultado['metadata']['total_pages']}")
    """
    
    def __init__(self, threshold_ocr: int = 100):
        """
        Inicializa extrator com threshold de OCR configurável.
        
        Args:
            threshold_ocr: Mínimo de caracteres por página para considerar texto válido.
                          Páginas com menos caracteres são marcadas para OCR futuro.
        """
        self.threshold_ocr = threshold_ocr
    
    def extrair_texto_do_arquivo(self, caminho_pdf: Path) -> Dict:
        """
        Extrai texto de todas as páginas do PDF preservando estrutura por página.
        
        Processa sequencialmente cada página, extraindo texto e calculando
        métricas de densidade para decisão sobre necessidade de OCR.
        
        Args:
            caminho_pdf: Path para arquivo PDF a ser processado
            
        Returns:
            Dicionário contendo:
                - pages: Lista de dicionários com {number, text, needs_ocr, char_count}
                - metadata: Dicionário com title, author, total_pages, etc
                - extraction_time_ms: Tempo gasto em extração em milissegundos
                
        Raises:
            pypdf.errors.PdfReadError: Se PDF estiver corrompido ou inválido
            FileNotFoundError: Se arquivo não existir
            PermissionError: Se arquivo estiver protegido por senha sem senha fornecida
            
        Example:
            >>> extrator = PDFExtractor()
            >>> resultado = extrator.extrair_texto_do_arquivo(Path('documento.pdf'))
            >>> for pagina in resultado['pages']:
            ...     if pagina['needs_ocr']:
            ...         print(f"Página {pagina['number']} precisa de OCR")
        """
        tempo_inicio = time.time()
        
        logger.info(
            f"Iniciando extração de {caminho_pdf.name}",
            extra={'pdf_filename': caminho_pdf.name}
        )
        
        try:
            reader = pypdf.PdfReader(str(caminho_pdf))
            total_paginas = len(reader.pages)
            
            # Verificar se PDF está criptografado
            if reader.is_encrypted:
                logger.warning(
                    f"PDF criptografado detectado: {caminho_pdf.name}. "
                    "Tentando descriptografar com senha vazia..."
                )
                try:
                    reader.decrypt('')
                except Exception:
                    raise PermissionError(
                        f"PDF {caminho_pdf.name} está protegido por senha. "
                        "Forneça a senha ou use versão desprotegida."
                    )
            
            # Extrair metadados do PDF
            metadados = self._extrair_metadados(reader, caminho_pdf)
            
            # Processar cada página sequencialmente
            paginas = []
            paginas_com_ocr_necessario = 0
            
            for num_pagina in range(total_paginas):
                pagina = reader.pages[num_pagina]
                
                try:
                    texto = pagina.extract_text() or ''
                except Exception as erro:
                    logger.warning(
                        f"Erro ao extrair página {num_pagina + 1}: {erro}. "
                        "Marcando como vazia."
                    )
                    texto = ''
                
                contagem_chars = len(texto.strip())
                necessita_ocr = contagem_chars < self.threshold_ocr
                
                if necessita_ocr:
                    paginas_com_ocr_necessario += 1
                
                paginas.append({
                    'number': num_pagina + 1,  # 1-indexed para usuário
                    'text': texto,
                    'char_count': contagem_chars,
                    'needs_ocr': necessita_ocr
                })
                
                # Log progresso a cada 10 páginas para documentos grandes
                if (num_pagina + 1) % 10 == 0:
                    logger.debug(f"Processadas {num_pagina + 1}/{total_paginas} páginas")
            
            tempo_extracao = (time.time() - tempo_inicio) * 1000  # ms
            
            logger.info(
                f"Extração concluída: {total_paginas} páginas em {tempo_extracao:.0f}ms",
                extra={
                    'pdf_filename': caminho_pdf.name,
                    'duration_ms': int(tempo_extracao),
                    'pages_processed': total_paginas
                }
            )
            
            # Alertar sobre páginas que precisam de OCR
            if paginas_com_ocr_necessario > 0:
                percentual_ocr = (paginas_com_ocr_necessario / total_paginas) * 100
                logger.warning(
                    f"{paginas_com_ocr_necessario} páginas ({percentual_ocr:.1f}%) "
                    f"têm menos de {self.threshold_ocr} caracteres e podem precisar de OCR"
                )
            
            return {
                'pages': paginas,
                'metadata': metadados,
                'extraction_time_ms': int(tempo_extracao)
            }
            
        except pypdf.errors.PdfReadError as erro:
            logger.error(
                f"PDF corrompido ou inválido: {caminho_pdf.name}",
                extra={'pdf_filename': caminho_pdf.name, 'error': str(erro)}
            )
            raise
        except PermissionError:
            raise
        except Exception as erro:
            logger.error(
                f"Erro inesperado na extração: {caminho_pdf.name} - {type(erro).__name__}: {erro}",
                extra={'pdf_filename': caminho_pdf.name, 'error': str(erro)}
            )
            raise
    
    def _extrair_metadados(self, reader: pypdf.PdfReader, caminho_pdf: Path) -> Dict:
        """
        Extrai metadados disponíveis do PDF usando API do pypdf.
        
        Retorna dicionário com campos disponíveis. Campos ausentes no PDF
        são preenchidos com None, exceto título que usa nome do arquivo como fallback.
        
        Args:
            reader: PdfReader já inicializado
            caminho_pdf: Path original do arquivo para fallback de título
            
        Returns:
            Dicionário com metadados extraídos ou defaults
        """
        meta = reader.metadata or {}
        
        # Extrai título, usando nome do arquivo como fallback se não disponível
        titulo = None
        if meta.get('/Title'):
            titulo = str(meta.get('/Title'))
        else:
            titulo = caminho_pdf.stem  # Nome do arquivo sem extensão
        
        # Função auxiliar para extrair campo com tratamento seguro
        def extrair_campo(chave: str) -> Optional[str]:
            valor = meta.get(chave)
            if valor:
                return str(valor)
            return None
        
        return {
            'title': titulo,
            'author': extrair_campo('/Author'),
            'subject': extrair_campo('/Subject'),
            'creator': extrair_campo('/Creator'),
            'producer': extrair_campo('/Producer'),
            'creation_date': extrair_campo('/CreationDate'),
            'modification_date': extrair_campo('/ModDate'),
            'total_pages': len(reader.pages)
        }
