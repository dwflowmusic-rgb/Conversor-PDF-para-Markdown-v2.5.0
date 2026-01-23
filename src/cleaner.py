"""
Módulo responsável por limpeza estrutural de texto extraído de PDFs.

Remove noise recorrente como cabeçalhos, rodapés, capas e índices através de
análise estatística de frequência e heurísticas tipográficas.

Versão 1.5 - Correções:
- Whitelist para preservar padrões legítimos
- Normalização inteligente de whitespace
- Detecção melhorada de sentenças concatenadas
"""
import re
from typing import Dict, List, Set
from collections import Counter
import logging

logger = logging.getLogger("pdf_converter")


class StructuralCleaner:
    """
    Limpador estrutural que remove noise de PDFs através de frequency analysis.
    
    Implementa detectores para headers/footers, capas e normalização,
    com whitelist para preservar padrões legítimos que podem repetir.
    """
    
    # Pre-compiled regexes for optimization
    REGEX_SENTENCA_CONCATENADA = re.compile(r'([a-z])\.([A-Z])')
    REGEX_PALAVRA_CONCATENADA = re.compile(r'([a-z])([A-Z][a-z]{2,})')
    REGEX_NUMERO_LETRA = re.compile(r'(\d)([a-zA-Z])')
    REGEX_LETRA_NUMERO = re.compile(r'([a-zA-Z])(\d)')

    # Whitelist de padrões legítimos que NUNCA devem ser removidos
    WHITELIST_PATTERNS = [
        r'chapter\s+\d+',      # "Chapter 1", "Chapter 2"
        r'capítulo\s+\d+',     # "Capítulo 1"
        r'figure\s+\d+',       # "Figure 1.2"
        r'figura\s+\d+',       # "Figura 1"
        r'table\s+\d+',        # "Table 3"
        r'tabela\s+\d+',       # "Tabela 3"
        r'section\s+\d+',      # "Section 4.1"
        r'seção\s+\d+',        # "Seção 4"
        r'\d+\.\d+\.\d+',      # Números de seção "4.2.1"
        r'\d+\.\d+',           # Números de seção "4.2"
        r'step\s+\d+',         # "Step 1"
        r'passo\s+\d+',        # "Passo 1"
        r'example\s+\d+',      # "Example 1"
        r'exemplo\s+\d+',      # "Exemplo 1"
    ]
    
    def __init__(self, threshold_frequencia: float = 0.70, threshold_capa: int = 500):
        """
        Inicializa limpador com thresholds configuráveis.
        
        Args:
            threshold_frequencia: Porcentagem de páginas (0-1) para classificar como estrutural
            threshold_capa: Máximo de caracteres para página ser considerada capa
        """
        self.threshold_frequencia = threshold_frequencia
        self.threshold_capa = threshold_capa
    
    def limpar_paginas(self, dados_paginas: List[Dict]) -> List[Dict]:
        """
        Aplica pipeline de limpeza em todas as páginas.
        
        Pipeline:
        1. Detectar padrões estruturais recorrentes
        2. Identificar páginas de capa
        3. Aplicar limpeza e normalização
        
        Returns:
            Lista de páginas limpas com campos adicionais
        """
        total_paginas = len(dados_paginas)
        logger.info(f"Iniciando limpeza estrutural de {total_paginas} páginas")
        
        # Etapa 1: Detectar padrões estruturais
        padroes_estruturais = self._detectar_padroes_estruturais(dados_paginas)
        logger.debug(f"Detectados {len(padroes_estruturais)} padrões estruturais")

        # Compilar padrões para performance
        regexes_compilados = []
        for padrao in padroes_estruturais:
            padrao_escapado = re.escape(padrao)
            padrao_regex = padrao_escapado.replace('NUM', r'\d+')
            padrao_regex = padrao_regex.replace('SECTION', r'\d+\.\d+(\.\d+)?')

            try:
                regexes_compilados.append(re.compile(padrao_regex, flags=re.MULTILINE))
            except re.error:
                continue
        
        # Etapa 2: Identificar capas
        paginas_capa = self._detectar_paginas_capa(dados_paginas)
        logger.debug(f"Detectadas {len(paginas_capa)} páginas de capa")
        
        # Etapa 3: Aplicar limpeza
        paginas_limpas = []
        total_chars_removidos = 0
        total_chars_original = 0
        
        for pagina in dados_paginas:
            num_pagina = pagina['number']
            texto_original = pagina['text']
            total_chars_original += len(texto_original)
            
            if num_pagina in paginas_capa:
                paginas_limpas.append({
                    **pagina,
                    'cleaned_text': '',
                    'is_cover': True,
                    'chars_removed': len(texto_original)
                })
                total_chars_removidos += len(texto_original)
                continue
            
            # Remover padrões estruturais
            texto_limpo = self._remover_padroes(texto_original, regexes_compilados)
            
            # Normalizar espaçamento
            texto_limpo = self._normalizar_espacamento(texto_limpo)
            
            chars_removidos = len(texto_original) - len(texto_limpo)
            total_chars_removidos += chars_removidos
            
            paginas_limpas.append({
                **pagina,
                'cleaned_text': texto_limpo,
                'is_cover': False,
                'chars_removed': chars_removidos
            })
        
        # Métricas
        percentual_remocao = 0.0
        if total_chars_original > 0:
            percentual_remocao = (total_chars_removidos / total_chars_original) * 100
        
        logger.info(
            f"Limpeza concluída: removidos {percentual_remocao:.1f}% dos caracteres",
            extra={'removal_percentage': percentual_remocao}
        )
        
        if percentual_remocao > 30:
            logger.warning(
                f"Alta taxa de remoção ({percentual_remocao:.1f}%) pode indicar over-deletion."
            )
        
        return paginas_limpas
    
    def _detectar_padroes_estruturais(self, dados_paginas: List[Dict]) -> Set[str]:
        """
        Detecta strings estruturais recorrentes mas preserva conteúdo legítimo.
        
        Usa whitelist para evitar remover padrões como "Chapter 1", "Figure 2".
        """
        total_paginas = len(dados_paginas)
        contagem_threshold = int(total_paginas * self.threshold_frequencia)
        
        linhas_header = []
        linhas_footer = []
        
        for pagina in dados_paginas:
            linhas = pagina['text'].split('\n')
            linhas_header.extend(linhas[:3])
            linhas_footer.extend(linhas[-2:])
        
        def normalizar_numeros(texto: str) -> str:
            """Substitui números isolados por placeholder NUM."""
            normalized = re.sub(r'\b\d+\b', 'NUM', texto)
            # Preservar padrões de seção
            normalized = re.sub(r'NUM\.NUM(\.NUM)?', 'SECTION', normalized)
            return normalized
        
        contador_header = Counter(
            normalizar_numeros(linha.strip())
            for linha in linhas_header
            if linha.strip()
        )
        contador_footer = Counter(
            normalizar_numeros(linha.strip())
            for linha in linhas_footer
            if linha.strip()
        )
        
        padroes_estruturais = set()
        
        for padrao, contagem in contador_header.items():
            if contagem >= contagem_threshold and len(padrao) > 5:
                # Verificar whitelist
                if not self._esta_na_whitelist(padrao):
                    padroes_estruturais.add(padrao)
        
        for padrao, contagem in contador_footer.items():
            if contagem >= contagem_threshold and len(padrao) > 5:
                if not self._esta_na_whitelist(padrao):
                    padroes_estruturais.add(padrao)
        
        return padroes_estruturais
    
    def _esta_na_whitelist(self, padrao: str) -> bool:
        """Verifica se padrão está na whitelist de padrões legítimos."""
        padrao_lower = padrao.lower()
        for wp in self.WHITELIST_PATTERNS:
            if re.search(wp, padrao_lower):
                return True
        return False
    
    def _detectar_paginas_capa(self, dados_paginas: List[Dict]) -> Set[int]:
        """Detecta páginas de capa por densidade + keywords."""
        keywords_capa = [
            'editora', 'isbn', 'copyright', '©', 'direitos reservados',
            'todos os direitos', 'reservados ao', 'proibida a reprodução',
            'ficha catalográfica', 'catalogação', 'impresso no brasil',
            'printed in brazil', 'all rights reserved', 'publisher',
            'first published', 'acknowledgments', 'table of contents'
        ]
        
        paginas_capa = set()
        
        for pagina in dados_paginas[:7]:  # Verificar primeiras 7 páginas
            texto_lower = pagina['text'].lower()
            contagem_chars = pagina['char_count']
            
            tem_keywords = any(kw in texto_lower for kw in keywords_capa)
            densidade_muito_baixa = contagem_chars < 200
            
            if (contagem_chars < self.threshold_capa and tem_keywords) or densidade_muito_baixa:
                paginas_capa.add(pagina['number'])
        
        return paginas_capa
    
    def _remover_padroes(self, texto: str, padroes_compilados: List[re.Pattern]) -> str:
        """Remove padrões estruturais do texto usando regexes pré-compilados."""
        for padrao_regex in padroes_compilados:
            texto = padrao_regex.sub('', texto)
        
        return texto
    
    def _normalizar_espacamento(self, texto: str) -> str:
        """
        Normaliza espaçamento preservando estrutura de parágrafos.
        
        Correções:
        - Tabs → espaços
        - Sentenças concatenadas separadas
        - Múltiplas linhas vazias → single blank line
        """
        # Converter tabs
        texto = texto.replace('\t', '    ')
        
        # Separar sentenças concatenadas (padrão lowercase.Uppercase)
        texto = self.REGEX_SENTENCA_CONCATENADA.sub(r'\1. \2', texto)
        
        # Separar palavras concatenadas (padrão lowercaseUppercase)
        texto = self.REGEX_PALAVRA_CONCATENADA.sub(r'\1 \2', texto)
        
        # Corrigir números colados em palavras
        texto = self.REGEX_NUMERO_LETRA.sub(r'\1 \2', texto)
        texto = self.REGEX_LETRA_NUMERO.sub(r'\1 \2', texto)
        
        # Processar linhas
        linhas = [linha.rstrip() for linha in texto.split('\n')]
        
        # Reduzir linhas vazias
        linhas_normalizadas = []
        linha_anterior_vazia = False
        
        for linha in linhas:
            if linha == '' or linha.isspace():
                if not linha_anterior_vazia:
                    linhas_normalizadas.append('')
                linha_anterior_vazia = True
            else:
                linhas_normalizadas.append(linha)
                linha_anterior_vazia = False
        
        # Remover linhas vazias início/fim
        while linhas_normalizadas and linhas_normalizadas[0] == '':
            linhas_normalizadas.pop(0)
        while linhas_normalizadas and linhas_normalizadas[-1] == '':
            linhas_normalizadas.pop()
        
        return '\n'.join(linhas_normalizadas)
