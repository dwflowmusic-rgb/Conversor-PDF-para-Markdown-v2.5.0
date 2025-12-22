"""
Módulo responsável por converter texto limpo em markdown estruturado.

Detecta hierarquia de seções via heurísticas tipográficas avançadas,
identifica e delimita blocos de código, e gera frontmatter YAML.

Versão 1.5 - Correções de qualidade:
- Detecção multi-estágio de headings
- Code fences automáticos para Python
- Normalização inteligente de whitespace
"""
import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import yaml
import logging

logger = logging.getLogger("pdf_converter")


class MarkdownConverter:
    """
    Conversor de texto limpo para markdown estruturado com metadados.
    
    Implementa heurísticas tipográficas avançadas para detectar headings,
    blocos de código e estrutura de parágrafos sem usar ML/LLM.
    """
    
    # Keywords Python para detecção de código
    PYTHON_KEYWORDS = [
        'def ', 'class ', 'import ', 'from ', 'if ', 'elif ', 'else:',
        'for ', 'while ', 'try:', 'except ', 'finally:', 'with ',
        'return ', 'yield ', 'raise ', 'assert ', 'pass', 'break', 'continue',
        'lambda ', 'async ', 'await ', 'global ', 'nonlocal '
    ]
    
    # Palavras menores que não capitalizam em títulos
    PALAVRAS_MENORES = {
        'de', 'da', 'do', 'das', 'dos', 'e', 'em', 'a', 'o', 'as', 'os',
        'para', 'por', 'com', 'sem', 'sob', 'sobre', 'the', 'a', 'an',
        'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with'
    }
    
    def converter_para_markdown(
        self, 
        paginas_limpas: List[Dict], 
        metadados: Dict, 
        hash_pdf: str
    ) -> str:
        """
        Converte páginas limpas em documento markdown único com frontmatter.
        
        Pipeline de conversão (ordem crítica):
        1. Gerar frontmatter YAML
        2. Consolidar texto de páginas
        3. Separar headings inline (Chapter X:, Section Y)
        4. Detectar e delimitar blocos de código
        5. Formatar hierarquia de headings
        6. Formatar listas
        7. Normalização final de whitespace
        
        Args:
            paginas_limpas: Lista de páginas do StructuralCleaner
            metadados: Dicionário de metadados do PDF
            hash_pdf: SHA-256 do arquivo PDF
            
        Returns:
            String markdown completo com frontmatter YAML
        """
        logger.info("Iniciando conversão para markdown v1.6")
        
        # 1. Gerar frontmatter
        frontmatter = self._gerar_frontmatter(metadados, hash_pdf, paginas_limpas)
        
        # 2. Consolidar páginas
        texto_consolidado = self._consolidar_paginas(paginas_limpas)
        
        # 3. Separar headings inline (NOVO - v1.6)
        texto_com_headings_separados = self._separar_headings_inline(texto_consolidado)
        
        # 4. Detectar e delimitar blocos de código
        texto_com_codigo = self._detectar_e_delimitar_codigo(texto_com_headings_separados)
        
        # 5. Formatar hierarquia de headings
        corpo_markdown = self._formatar_hierarquia(texto_com_codigo)
        
        # 6. Formatar listas
        corpo_markdown = self._formatar_listas(corpo_markdown)
        
        # 7. Normalização final
        corpo_markdown = self._normalizar_whitespace_final(corpo_markdown)
        
        # Combinar
        markdown_final = f"---\n{frontmatter}---\n\n{corpo_markdown}"
        
        logger.info("Conversão para markdown concluída")
        return markdown_final
    
    def _gerar_frontmatter(
        self, 
        metadados: Dict, 
        hash_pdf: str, 
        paginas: List[Dict]
    ) -> str:
        """Gera frontmatter YAML com metadados e estatísticas."""
        paginas_nao_capa = [p for p in paginas if not p.get('is_cover', False)]
        total_chars = sum(len(p.get('cleaned_text', '')) for p in paginas_nao_capa)
        paginas_com_ocr = sum(1 for p in paginas if p.get('needs_ocr', False))
        
        dados_frontmatter = {
            'title': metadados.get('title', 'Desconhecido'),
            'author': metadados.get('author'),
            'subject': metadados.get('subject'),
            'total_pages': metadados.get('total_pages'),
            'pages_processed': len(paginas_nao_capa),
            'pages_needing_ocr': paginas_com_ocr,
            'total_chars': total_chars,
            'pdf_hash': hash_pdf,
            'processed_at': datetime.utcnow().isoformat() + 'Z',
            'converter_version': '1.6.0',
            'domain': 'technical-books',
            'language': 'auto'
        }
        
        dados_frontmatter = {k: v for k, v in dados_frontmatter.items() if v is not None}
        return yaml.dump(dados_frontmatter, allow_unicode=True, sort_keys=False, default_flow_style=False)
    
    def _consolidar_paginas(self, paginas: List[Dict]) -> str:
        """Consolida texto de páginas não-capa com marcadores."""
        partes = []
        
        for pagina in paginas:
            if pagina.get('is_cover', False):
                continue
            
            texto = pagina.get('cleaned_text', '')
            if texto.strip():
                marcador = f"\n\n<!-- PAGE {pagina['number']} -->\n\n"
                partes.append(marcador + texto)
        
        return '\n\n'.join(partes)
    
    # ========== SEPARAÇÃO DE HEADINGS INLINE (v1.6) ==========
    
    def _separar_headings_inline(self, texto: str) -> str:
        """
        Detecta e separa headings que estão concatenados com texto.
        
        Padrões detectados:
        - "texto.Chapter X: Título" → "texto.\n\n## Chapter X: Título\n\n"
        - "texto.Section X.Y: Título" → "texto.\n\n### Section X.Y: Título\n\n"
        - "textoIntroduction" → "texto\n\n## Introduction\n\n"
        - "textoPart X:" → "texto\n\n## Part X\n\n"
        
        Returns:
            Texto com headings em linhas separadas
        """
        resultado = texto
        
        # Padrão 1: "Chapter X: Título" ou "Chapter X Título"
        # Captura: texto antes + Chapter + número + : ou espaço + título
        resultado = re.sub(
            r'([.!?])\s*(Chapter\s+\d+)\s*[:\s]\s*([A-Z][^.!?\n]{5,60})',
            r'\1\n\n## \2: \3\n\n',
            resultado,
            flags=re.IGNORECASE
        )
        
        # Padrão 2: Capítulo colado sem pontuação antes
        resultado = re.sub(
            r'([a-z]{3,})(Chapter\s+\d+)\s*[:\s]\s*([A-Z][^.!?\n]{5,60})',
            r'\1\n\n## \2: \3\n\n',
            resultado,
            flags=re.IGNORECASE
        )
        
        # Padrão 3: "Part X: Título"
        resultado = re.sub(
            r'([.!?])\s*(Part\s+[IVX\d]+)\s*[:\s]\s*([A-Z][^.!?\n]{5,60})',
            r'\1\n\n## \2: \3\n\n',
            resultado,
            flags=re.IGNORECASE
        )
        
        # Padrão 4: "Section X.Y: Título" ou "Section X.Y Título"
        resultado = re.sub(
            r'([.!?])\s*(Section\s+[\d.]+)\s*[:\s]\s*([A-Z][^.!?\n]{3,60})',
            r'\1\n\n### \2: \3\n\n',
            resultado,
            flags=re.IGNORECASE
        )
        
        # Padrão 5: Palavras-chave de seção típicas coladas
        # Introduction, Summary, Conclusion, Overview, Background
        secoes_comuns = [
            'Introduction', 'Summary', 'Conclusion', 'Overview', 
            'Background', 'Prerequisites', 'Objectives', 'Requirements',
            'Architecture', 'Implementation', 'Configuration', 'Installation',
            'Getting Started', 'Quick Start', 'Next Steps', 'Best Practices',
            'Key Takeaways', 'Key Concepts', 'Core Concepts', 'Fundamentals'
        ]
        
        for secao in secoes_comuns:
            # Detectar quando está colado após palavra
            pattern = rf'([a-z])({re.escape(secao)})\b'
            resultado = re.sub(pattern, rf'\1\n\n### \2\n\n', resultado)
        
        # Padrão 6: Numeração de seções "X.Y.Z Título"
        # Ex: "4.2.1 Building the Agent"
        resultado = re.sub(
            r'([.!?])\s*(\d+\.\d+(?:\.\d+)?)\s+([A-Z][^.!?\n]{5,60})',
            r'\1\n\n### \2 \3\n\n',
            resultado
        )
        
        # Padrão 7: Títulos em Title Case após ponto final
        # Detecta "texto. Título Em Title Case" com 3-8 palavras capitalizadas
        def separar_title_case(match):
            antes = match.group(1)
            titulo = match.group(2)
            # Verificar se parece Title Case (maioria das palavras capitalizadas)
            palavras = titulo.split()
            if len(palavras) >= 3 and len(palavras) <= 10:
                caps = sum(1 for p in palavras if p and p[0].isupper())
                if caps / len(palavras) >= 0.7:
                    return f"{antes}\n\n### {titulo}\n\n"
            return match.group(0)
        
        resultado = re.sub(
            r'([.!?])\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){2,7})\s*\n',
            separar_title_case,
            resultado
        )
        
        # Limpar múltiplas quebras de linha excessivas
        resultado = re.sub(r'\n{4,}', '\n\n\n', resultado)
        
        return resultado
    
    def _detectar_e_delimitar_codigo(self, texto: str) -> str:
        """
        Detecta blocos de código Python e envolve em fences.
        
        Identifica código por:
        - Keywords Python no início da linha
        - Indentação significativa (4+ espaços)
        - Sintaxe característica (def, class, import, etc)
        """
        linhas = texto.split('\n')
        resultado = []
        
        em_bloco_codigo = False
        buffer_codigo = []
        
        for i, linha in enumerate(linhas):
            stripped = linha.strip()
            
            # Preservar linhas vazias e marcadores
            if not stripped or stripped.startswith('<!--'):
                if em_bloco_codigo and buffer_codigo:
                    # Linha vazia dentro de código - pode continuar ou terminar
                    if self._proximas_linhas_sao_codigo(linhas, i + 1, 2):
                        buffer_codigo.append(linha)
                    else:
                        # Finalizar bloco
                        resultado.append('```python')
                        resultado.extend(buffer_codigo)
                        resultado.append('```')
                        buffer_codigo = []
                        em_bloco_codigo = False
                        resultado.append(linha)
                else:
                    resultado.append(linha)
                continue
            
            # Verificar se é código
            eh_codigo = self._eh_linha_codigo(linha)
            
            if eh_codigo:
                if not em_bloco_codigo:
                    em_bloco_codigo = True
                buffer_codigo.append(linha)
            else:
                # Não é código
                if em_bloco_codigo and buffer_codigo:
                    # Finalizar bloco anterior
                    resultado.append('```python')
                    resultado.extend(buffer_codigo)
                    resultado.append('```')
                    buffer_codigo = []
                    em_bloco_codigo = False
                resultado.append(linha)
        
        # Finalizar bloco pendente
        if buffer_codigo:
            resultado.append('```python')
            resultado.extend(buffer_codigo)
            resultado.append('```')
        
        return '\n'.join(resultado)
    
    def _eh_linha_codigo(self, linha: str) -> bool:
        """Determina se linha é provavelmente código Python."""
        stripped = linha.strip()
        
        if not stripped or stripped.startswith('<!--'):
            return False
        
        # Keywords Python definitivos
        if any(stripped.startswith(kw) for kw in self.PYTHON_KEYWORDS):
            return True
        
        # Decoradores Python (@property, @staticmethod, etc)
        if stripped.startswith('@') and not stripped.startswith('@['):
            return True
        
        # Indentação significativa (4+ espaços)
        leading_spaces = len(linha) - len(linha.lstrip())
        if leading_spaces >= 4 and stripped:
            # Verificar se parece código (não é parágrafo indentado)
            if any(c in stripped for c in ['=', '(', ')', '[', ']', '{', '}', ':', '#']):
                return True
        
        # Comentários Python
        if stripped.startswith('#') and not stripped.startswith('##'):
            return True
        
        # Chamadas de função com parênteses
        if re.search(r'\w+\([^)]*\)\s*$', stripped):
            return True
        
        # Atribuições com operadores Python
        if re.search(r'\w+\s*[+\-*/]=\s*', stripped):
            return True
        
        # F-strings
        if re.search(r'f["\']', stripped):
            return True
        
        return False
    
    def _proximas_linhas_sao_codigo(self, linhas: List[str], inicio: int, quantidade: int) -> bool:
        """Verifica se próximas N linhas não-vazias são código."""
        encontradas = 0
        for i in range(inicio, min(inicio + quantidade + 3, len(linhas))):
            if linhas[i].strip():
                if self._eh_linha_codigo(linhas[i]):
                    encontradas += 1
                else:
                    return False
                if encontradas >= quantidade:
                    return True
        return encontradas > 0
    
    # ========== DETECÇÃO DE HEADINGS ==========
    
    def _formatar_hierarquia(self, texto: str) -> str:
        """
        Detecta e formata hierarquia de seções com heurísticas avançadas.
        
        Heurísticas multi-estágio:
        1. Underline com ===== ou -----
        2. Title Case isolado (linha vazia antes/depois)
        3. TODAS MAIÚSCULAS isolado
        4. Padrão "TITLE: ..." convertido para heading
        5. Linhas terminando em ':' como subseções
        """
        linhas = texto.split('\n')
        resultado = []
        
        i = 0
        while i < len(linhas):
            linha = linhas[i]
            stripped = linha.strip()
            
            # Preservar marcadores e code fences
            if stripped.startswith('<!--') or stripped.startswith('```'):
                resultado.append(linha)
                i += 1
                continue
            
            # Preservar linhas vazias
            if not stripped:
                resultado.append(linha)
                i += 1
                continue
            
            # Detectar nível de heading
            nivel, titulo_limpo, pular_linhas = self._detectar_heading(linhas, i)
            
            if nivel:
                resultado.append(f"{'#' * nivel} {titulo_limpo}")
                i += pular_linhas
            else:
                resultado.append(linha)
                i += 1
        
        return '\n'.join(resultado)
    
    def _detectar_heading(self, linhas: List[str], idx: int) -> Tuple[Optional[int], str, int]:
        """
        Detecta se linha é heading e retorna (nível, título limpo, linhas a pular).
        
        Returns:
            Tupla (nível 2-4 ou None, título formatado, quantidade de linhas consumidas)
        """
        current = linhas[idx].strip()
        prev_line = linhas[idx-1].strip() if idx > 0 else ''
        next_line = linhas[idx+1].strip() if idx+1 < len(linhas) else ''
        
        # Ignorar linhas muito longas ou muito curtas
        if not current or len(current) > 100 or len(current) < 3:
            return None, '', 1
        
        # Ignorar se parece código ou já é heading
        if current.startswith('```'):
            return None, '', 1
        if current.startswith('#') and current[1:2] in (' ', '#'):
            return None, '', 1
        
        # ========== PADRÕES EXPLÍCITOS (alta confiança) ==========
        
        # Padrão A: "Chapter X: Título" ou "Chapter X. Título"
        chapter_match = re.match(
            r'^Chapter\s+(\d+)[\.:]\s*(.+)$', 
            current, 
            re.IGNORECASE
        )
        if chapter_match:
            num, titulo = chapter_match.groups()
            return 2, f"Chapter {num}: {titulo}", 1
        
        # Padrão B: "Chapter X Título" (sem dois pontos)
        chapter_match2 = re.match(
            r'^Chapter\s+(\d+)\s+([A-Z].+)$', 
            current, 
            re.IGNORECASE
        )
        if chapter_match2:
            num, titulo = chapter_match2.groups()
            return 2, f"Chapter {num}: {titulo}", 1
        
        # Padrão C: "Part X: Título"
        part_match = re.match(
            r'^Part\s+([IVX\d]+)[\.:]\s*(.+)$', 
            current, 
            re.IGNORECASE
        )
        if part_match:
            num, titulo = part_match.groups()
            return 2, f"Part {num}: {titulo}", 1
        
        # Padrão D: "Section X.Y: Título" ou apenas "X.Y Título"
        section_match = re.match(
            r'^(?:Section\s+)?(\d+\.\d+(?:\.\d+)?)[:\s]\s*([A-Z].+)$', 
            current
        )
        if section_match:
            num, titulo = section_match.groups()
            return 3, f"{num} {titulo}", 1
        
        # Padrão E: Appendix
        appendix_match = re.match(
            r'^Appendix\s+([A-Z\d]+)[\.:]\s*(.+)$', 
            current, 
            re.IGNORECASE
        )
        if appendix_match:
            letra, titulo = appendix_match.groups()
            return 2, f"Appendix {letra}: {titulo}", 1
        
        # ========== PADRÕES HEURÍSTICOS ==========
        
        # Heurística 1: Underline com ===== ou -----
        if next_line and len(next_line) >= 3:
            if set(next_line) == {'='} or (set(next_line) == {'-'} and len(next_line) >= 3):
                nivel = 2 if '=' in next_line else 3
                titulo = self._formatar_titulo(current)
                return nivel, titulo, 2
        
        # Heurística 2: Padrão "TITLE: texto"
        if current.upper().startswith('TITLE'):
            titulo = re.sub(r'^TITLE\s*:?\s*', '', current, flags=re.IGNORECASE)
            if titulo:
                return 3, self._formatar_titulo(titulo), 1
        
        # Heurística 3: TODAS MAIÚSCULAS isolado
        if self._eh_titulo_maiusculas(current, linhas, idx):
            return 2, self._formatar_titulo(current), 1
        
        # Heurística 4: Title Case com isolamento
        word_count = len(current.split())
        if 3 <= word_count <= 10:
            is_title_case = self._eh_title_case(current)
            is_isolated = not prev_line or prev_line.startswith('<!--')
            
            if is_title_case and is_isolated:
                if current.lower().startswith('chapter'):
                    return 2, current, 1
                return 3, current, 1
        
        # Heurística 5: Seções comuns isoladas
        secoes = ['Introduction', 'Summary', 'Conclusion', 'Overview', 
                  'Prerequisites', 'Getting Started', 'Next Steps',
                  'Key Concepts', 'Best Practices']
        for secao in secoes:
            if current.lower() == secao.lower() or current.startswith(secao + ':'):
                return 3, current.rstrip(':'), 1
        
        return None, '', 1
    
    def _eh_titulo_maiusculas(self, linha: str, todas_linhas: List[str], indice: int) -> bool:
        """Verifica se linha é título em maiúsculas isolado."""
        if not linha.isupper():
            return False
        
        if len(linha) <= 5:
            return False
        
        # Ignorar se contém caracteres de código
        if any(c in linha for c in ['=', '(', ')', '[', ']', '{', '}', ':']):
            return False
        
        # Verificar isolamento
        if indice + 1 < len(todas_linhas):
            proxima = todas_linhas[indice + 1].strip()
            if proxima and not proxima.startswith('<!--') and not proxima.startswith('```'):
                return False
        
        return True
    
    def _eh_title_case(self, texto: str) -> bool:
        """Verifica se texto está em Title Case (>70% palavras capitalizadas)."""
        palavras = texto.split()
        if not palavras:
            return False
        
        capitalizadas = sum(1 for p in palavras if p and p[0].isupper())
        return (capitalizadas / len(palavras)) >= 0.7
    
    def _formatar_titulo(self, titulo: str) -> str:
        """Converte título para Title Case legível."""
        if titulo.isupper():
            palavras = titulo.lower().split()
        else:
            palavras = titulo.split()
        
        resultado = []
        for i, palavra in enumerate(palavras):
            if i == 0 or palavra.lower() not in self.PALAVRAS_MENORES:
                resultado.append(palavra.capitalize() if palavra.isupper() or palavra.islower() else palavra)
            else:
                resultado.append(palavra.lower())
        
        return ' '.join(resultado)
    
    # ========== FORMATAÇÃO DE LISTAS ==========
    
    def _formatar_listas(self, texto: str) -> str:
        """Detecta e formata listas numeradas e bullets."""
        linhas = texto.split('\n')
        resultado = []
        
        em_code_block = False
        
        for linha in linhas:
            stripped = linha.strip()
            
            # Rastrear code blocks para não modificar código
            if stripped.startswith('```'):
                em_code_block = not em_code_block
                resultado.append(linha)
                continue
            
            if em_code_block:
                resultado.append(linha)
                continue
            
            # Lista numerada
            match_num = re.match(r'^(\d+)[.\)]\s+(.+)$', stripped)
            if match_num:
                num, conteudo = match_num.groups()
                resultado.append(f"{num}. {conteudo}")
                continue
            
            # Bullet
            match_bullet = re.match(r'^[•\-\*]\s+(.+)$', stripped)
            if match_bullet:
                conteudo = match_bullet.group(1)
                resultado.append(f"- {conteudo}")
                continue
            
            resultado.append(linha)
        
        return '\n'.join(resultado)
    
    # ========== NORMALIZAÇÃO FINAL ==========
    
    def _normalizar_whitespace_final(self, texto: str) -> str:
        """
        Normalização final preservando estrutura markdown.
        
        - Corrige sentenças concatenadas (lowercase.Uppercase)
        - Garante espaçamento ao redor de headings
        - Limita linhas vazias consecutivas a 2
        """
        # Separar sentenças concatenadas
        texto = re.sub(r'([a-z])\.([A-Z])', r'\1. \2', texto)
        texto = re.sub(r'([a-z0-9])([A-Z][a-z]{2,})', r'\1 \2', texto)
        
        # Garantir linha vazia antes de headings
        texto = re.sub(r'([^\n])\n(#{2,4} )', r'\1\n\n\2', texto)
        
        # Garantir linha vazia após headings
        texto = re.sub(r'(#{2,4} .+)\n([^\n#])', r'\1\n\n\2', texto)
        
        # Garantir espaçamento ao redor de code fences
        texto = re.sub(r'([^\n])\n```', r'\1\n\n```', texto)
        texto = re.sub(r'```\n([^\n])', r'```\n\n\1', texto)
        
        # Limitar linhas vazias consecutivas
        texto = re.sub(r'\n{4,}', '\n\n\n', texto)
        
        return texto.strip()
