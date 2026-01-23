"""
Módulo de chunking inteligente para sistemas RAG.

Segmenta markdown monolítico em chunks de 1500-2000 caracteres
respeitando hierarquia de seções, preservando blocos de código,
e aplicando overlap semântico entre chunks adjacentes.

Versão 2.0 - Onda 2
"""
import re
import json
import time
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass, field, asdict
from datetime import datetime
from collections import Counter
import yaml
import shutil

logger = logging.getLogger("pdf_converter")


@dataclass
class ChunkMetadata:
    """Metadados estruturados de um chunk individual."""
    chunk_id: str
    book_title: str
    author: str
    book_hash: str
    page_range: Tuple[int, int]
    section_hierarchy: List[str]
    char_count: int
    word_count: int
    has_code: bool
    topics: List[str]
    processed_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + 'Z')
    chunk_version: str = "2.0"


@dataclass
class Chunk:
    """Representa um chunk com conteúdo e metadados."""
    content: str
    metadata: ChunkMetadata
    heading: str = ""
    has_overlap: bool = False


class IntelligentChunker:
    """
    Chunker inteligente que segmenta markdown em chunks otimizados para RAG.
    
    Pipeline de 5 estágios:
    1. Parse frontmatter YAML
    2. Identificar blocos de código protegidos
    3. Segmentar por hierarquia (seções → parágrafos → sentenças)
    4. Aplicar overlap semântico 10%
    5. Enriquecer com metadados estruturados
    """
    
    # Stopwords para extração de topics
    STOPWORDS = {
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'dare',
        'ought', 'used', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by',
        'from', 'as', 'into', 'through', 'during', 'before', 'after', 'above',
        'below', 'between', 'under', 'again', 'further', 'then', 'once',
        'here', 'there', 'when', 'where', 'why', 'how', 'all', 'each', 'few',
        'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only',
        'own', 'same', 'so', 'than', 'too', 'very', 'just', 'and', 'but',
        'if', 'or', 'because', 'until', 'while', 'this', 'that', 'these',
        'those', 'what', 'which', 'who', 'whom', 'its', 'it', 'he', 'she',
        'they', 'them', 'his', 'her', 'their', 'our', 'your', 'we', 'you',
        'also', 'about', 'using', 'use', 'used', 'como', 'para', 'que', 'uma'
    }
    
    def __init__(self, config: Dict = None):
        """
        Inicializa chunker com configurações.
        
        Args:
            config: Dicionário de configuração com parâmetros de chunking
        """
        config = config or {}
        chunking_config = config.get('chunking', {})
        
        self.target_chunk_size = chunking_config.get('target_chunk_size', 1800)
        self.min_chunk_size = chunking_config.get('min_chunk_size', 1000)
        self.max_chunk_size = chunking_config.get('max_chunk_size', 2500)
        self.overlap_percentage = chunking_config.get('overlap_percentage', 0.10)
        self.preserve_code_blocks = chunking_config.get('preserve_code_blocks', True)
        self.extract_topics = chunking_config.get('extract_topics', True)
        self.generate_index = chunking_config.get('generate_index', True)
        
        # Compilar regexes
        self._code_block_pattern = re.compile(r'```[\w]*\n.*?```', re.DOTALL)
        self._page_marker_pattern = re.compile(r'<!--\s*PAGE\s+(\d+)\s*-->')
        self._heading_pattern = re.compile(r'^(#{2,3})\s+(.+)$', re.MULTILINE)
        self._sentence_end_pattern = re.compile(r'([.!?])\s+(?=[A-Z])')
        self._overlap_removal_pattern = re.compile(r'<!-- OVERLAP_START -->.*?<!-- OVERLAP_END -->\n*', re.DOTALL)
        self._sentence_split_pattern = re.compile(r'(?<=[.!?])\s+')
    
    def chunk_markdown_file(
        self, 
        markdown_path: Path, 
        output_dir: Path
    ) -> Dict:
        """
        Processa arquivo markdown gerando chunks estruturados.
        
        Args:
            markdown_path: Caminho para arquivo .md
            output_dir: Diretório base de output
            
        Returns:
            Dicionário de estatísticas de processamento
        """
        start_time = time.time()
        warnings = []
        
        logger.info(f"Iniciando chunking de {markdown_path.name}")
        
        # Carregar conteúdo
        content = markdown_path.read_text(encoding='utf-8')
        
        # Estágio 1: Extrair frontmatter
        frontmatter_str, body = self._extract_frontmatter(content)
        book_metadata = self._parse_frontmatter(frontmatter_str)
        
        logger.info(f"Frontmatter extraído: {book_metadata.get('title', 'Unknown')}")
        
        # Estágio 2: Identificar blocos de código protegidos
        code_blocks = self._identify_code_blocks(body)
        logger.debug(f"Identificados {len(code_blocks)} blocos de código")
        
        # Estágio 3: Segmentar por hierarquia
        sections = self._parse_sections(body)
        logger.info(f"Parseadas {len(sections)} seções")
        
        chunks = self._segment_into_chunks(sections, code_blocks, warnings)
        logger.info(f"Gerados {len(chunks)} chunks preliminares")
        
        # Estágio 4: Aplicar overlap
        chunks_with_overlap = self._apply_overlap(chunks)
        
        # Estágio 5: Enriquecer com metadados
        enriched_chunks = self._enrich_with_metadata(chunks_with_overlap, book_metadata)
        
        # Persistir
        stats = self._persist_chunks(enriched_chunks, book_metadata, output_dir, markdown_path)
        
        # Validar
        validation = self._validate_chunks(enriched_chunks, body)
        
        # Compilar estatísticas
        processing_time = time.time() - start_time
        
        final_stats = {
            'total_chunks': len(enriched_chunks),
            'processing_time_seconds': round(processing_time, 2),
            'size_distribution': self._calculate_size_distribution(enriched_chunks),
            'average_chunk_size': sum(c.metadata.char_count for c in enriched_chunks) // max(len(enriched_chunks), 1),
            'overlap_stats': self._calculate_overlap_stats(enriched_chunks),
            'validation': validation,
            'warnings': warnings,
            'output_dir': str(stats['output_dir'])
        }
        
        logger.info(f"Chunking concluído: {len(enriched_chunks)} chunks em {processing_time:.2f}s")
        
        return final_stats
    
    # ========== ESTÁGIO 1: FRONTMATTER ==========
    
    def _extract_frontmatter(self, content: str) -> Tuple[str, str]:
        """
        Separa frontmatter YAML do corpo markdown.
        
        Returns:
            Tupla (frontmatter_str, body_str)
        """
        if not content.startswith('---'):
            return '', content
        
        # Encontrar segundo delimitador
        second_delimiter = content.find('---', 3)
        if second_delimiter == -1:
            return '', content
        
        frontmatter = content[3:second_delimiter].strip()
        body = content[second_delimiter + 3:].strip()
        
        return frontmatter, body
    
    def _parse_frontmatter(self, frontmatter_str: str) -> Dict:
        """Parse YAML frontmatter em dicionário."""
        if not frontmatter_str:
            return {
                'title': 'Unknown',
                'author': 'Unknown',
                'book_hash': '',
                'total_pages': 0
            }
        
        try:
            data = yaml.safe_load(frontmatter_str)
            return data if isinstance(data, dict) else {}
        except yaml.YAMLError:
            logger.warning("Falha ao parsear frontmatter YAML")
            return {'title': 'Unknown', 'author': 'Unknown'}
    
    # ========== ESTÁGIO 2: CODE BLOCKS ==========
    
    def _identify_code_blocks(self, body: str) -> List[Tuple[int, int]]:
        """
        Identifica posições de blocos de código protegidos.
        
        Returns:
            Lista de tuplas (start_pos, end_pos)
        """
        blocks = []
        for match in self._code_block_pattern.finditer(body):
            blocks.append((match.start(), match.end()))
        return blocks
    
    def _is_inside_code_block(self, position: int, code_blocks: List[Tuple[int, int]]) -> bool:
        """Verifica se posição está dentro de bloco de código."""
        for start, end in code_blocks:
            if start <= position <= end:
                return True
        return False
    
    # ========== ESTÁGIO 3: SEGMENTAÇÃO ==========
    
    def _parse_sections(self, body: str) -> List[Dict]:
        """
        Parseia corpo em seções delimitadas por headings.
        
        Returns:
            Lista de dicts com heading, content, page_start, page_end
        """
        sections = []
        lines = body.split('\n')
        
        current_section = {
            'heading': 'Introduction',
            'level': 2,
            'content_lines': [],
            'page_start': 1,
            'page_end': 1
        }
        
        for line in lines:
            # Verificar se é heading
            heading_match = self._heading_pattern.match(line)
            
            if heading_match:
                # Salvar seção anterior se tiver conteúdo
                if current_section['content_lines']:
                    current_section['content'] = '\n'.join(current_section['content_lines'])
                    sections.append(current_section)
                
                # Iniciar nova seção
                level = len(heading_match.group(1))
                heading_text = heading_match.group(2).strip()
                
                current_section = {
                    'heading': heading_text,
                    'level': level,
                    'content_lines': [line],
                    'page_start': current_section['page_end'],
                    'page_end': current_section['page_end']
                }
            else:
                current_section['content_lines'].append(line)
                
                # Atualizar page_end se encontrar marcador
                page_match = self._page_marker_pattern.search(line)
                if page_match:
                    page_num = int(page_match.group(1))
                    if current_section['page_start'] == 1:
                        current_section['page_start'] = page_num
                    current_section['page_end'] = page_num
        
        # Adicionar última seção
        if current_section['content_lines']:
            current_section['content'] = '\n'.join(current_section['content_lines'])
            sections.append(current_section)
        
        return sections
    
    def _segment_into_chunks(
        self, 
        sections: List[Dict], 
        code_blocks: List[Tuple[int, int]],
        warnings: List[str]
    ) -> List[Chunk]:
        """
        Segmenta seções em chunks respeitando limites de tamanho.
        """
        chunks = []
        
        for section in sections:
            content = section.get('content', '')
            
            if len(content) <= self.max_chunk_size:
                # Seção cabe em um chunk
                chunk = Chunk(
                    content=content,
                    metadata=None,  # Será preenchido depois
                    heading=section['heading']
                )
                chunks.append(chunk)
            else:
                # Subdividir seção grande
                sub_chunks = self._split_large_section(section, warnings)
                chunks.extend(sub_chunks)
        
        # Fundir chunks pequenos
        chunks = self._merge_small_chunks(chunks)
        
        return chunks
    
    def _split_large_section(self, section: Dict, warnings: List[str]) -> List[Chunk]:
        """
        Subdivide seção grande em múltiplos chunks.
        """
        content = section.get('content', '')
        heading = section['heading']
        chunks = []
        
        # Separar em parágrafos
        paragraphs = re.split(r'\n\n+', content)
        
        current_buffer = []
        current_size = 0
        first_chunk = True
        
        for para in paragraphs:
            para_size = len(para)
            
            # Verificar se parágrafo individual excede max
            if para_size > self.max_chunk_size:
                # Finalizar buffer atual
                if current_buffer:
                    chunk_content = '\n\n'.join(current_buffer)
                    chunks.append(Chunk(
                        content=chunk_content,
                        metadata=None,
                        heading=heading if first_chunk else f"{heading} (cont.)"
                    ))
                    current_buffer = []
                    current_size = 0
                    first_chunk = False
                
                # Verificar se contém código
                if '```' in para:
                    # Permitir exceder - código não pode ser quebrado
                    chunks.append(Chunk(
                        content=para,
                        metadata=None,
                        heading=heading if first_chunk else f"{heading} (cont.)"
                    ))
                    warnings.append(f"Chunk com código excedeu max_size: {para_size} chars")
                    first_chunk = False
                else:
                    # Subdividir parágrafo em sentenças
                    sentence_chunks = self._split_by_sentences(para, heading, first_chunk)
                    chunks.extend(sentence_chunks)
                    first_chunk = False
                continue
            
            # Verificar se adicionar excede target
            if current_size + para_size > self.target_chunk_size and current_buffer:
                # Finalizar chunk atual
                chunk_content = '\n\n'.join(current_buffer)
                chunks.append(Chunk(
                    content=chunk_content,
                    metadata=None,
                    heading=heading if first_chunk else f"{heading} (cont.)"
                ))
                current_buffer = []
                current_size = 0
                first_chunk = False
            
            current_buffer.append(para)
            current_size += para_size + 2  # +2 para \n\n
        
        # Finalizar buffer restante
        if current_buffer:
            chunk_content = '\n\n'.join(current_buffer)
            chunks.append(Chunk(
                content=chunk_content,
                metadata=None,
                heading=heading if first_chunk else f"{heading} (cont.)"
            ))
        
        return chunks
    
    def _split_by_sentences(self, paragraph: str, heading: str, is_first: bool) -> List[Chunk]:
        """Subdivide parágrafo longo em chunks por sentença."""
        chunks = []
        sentences = self._sentence_end_pattern.split(paragraph)
        
        # Reconstruir sentenças (split remove pontuação)
        reconstructed = []
        for i in range(0, len(sentences) - 1, 2):
            if i + 1 < len(sentences):
                reconstructed.append(sentences[i] + sentences[i + 1])
            else:
                reconstructed.append(sentences[i])
        if len(sentences) % 2 == 1:
            reconstructed.append(sentences[-1])
        
        current_buffer = []
        current_size = 0
        
        for sentence in reconstructed:
            sent_size = len(sentence)
            
            if current_size + sent_size > self.target_chunk_size and current_buffer:
                chunk_content = ' '.join(current_buffer)
                chunks.append(Chunk(
                    content=chunk_content,
                    metadata=None,
                    heading=heading if is_first and not chunks else f"{heading} (cont.)"
                ))
                current_buffer = []
                current_size = 0
            
            current_buffer.append(sentence.strip())
            current_size += sent_size + 1
        
        if current_buffer:
            chunk_content = ' '.join(current_buffer)
            chunks.append(Chunk(
                content=chunk_content,
                metadata=None,
                heading=heading if is_first and not chunks else f"{heading} (cont.)"
            ))
        
        return chunks
    
    def _merge_small_chunks(self, chunks: List[Chunk]) -> List[Chunk]:
        """Funde chunks muito pequenos com adjacentes."""
        if not chunks:
            return chunks
        
        merged = []
        buffer_chunk = None
        
        for chunk in chunks:
            chunk_size = len(chunk.content)
            
            if chunk_size < self.min_chunk_size:
                if buffer_chunk:
                    # Fundir com buffer
                    buffer_chunk.content += '\n\n' + chunk.content
                else:
                    buffer_chunk = chunk
            else:
                if buffer_chunk:
                    # Verificar se pode fundir com chunk atual
                    combined_size = len(buffer_chunk.content) + len(chunk.content)
                    if combined_size <= self.max_chunk_size:
                        chunk.content = buffer_chunk.content + '\n\n' + chunk.content
                    else:
                        merged.append(buffer_chunk)
                    buffer_chunk = None
                merged.append(chunk)
        
        if buffer_chunk:
            if merged:
                # Tentar fundir com último
                combined_size = len(merged[-1].content) + len(buffer_chunk.content)
                if combined_size <= self.max_chunk_size:
                    merged[-1].content += '\n\n' + buffer_chunk.content
                else:
                    merged.append(buffer_chunk)
            else:
                merged.append(buffer_chunk)
        
        return merged
    
    # ========== ESTÁGIO 4: OVERLAP ==========
    
    def _apply_overlap(self, chunks: List[Chunk]) -> List[Chunk]:
        """
        Aplica overlap semântico entre chunks adjacentes.
        """
        if len(chunks) < 2:
            return chunks
        
        overlap_chars = int(self.target_chunk_size * self.overlap_percentage)
        
        for i in range(1, len(chunks)):
            current = chunks[i]
            previous = chunks[i - 1]
            
            # Não aplicar overlap entre seções diferentes
            prev_base_heading = previous.heading.replace(' (cont.)', '')
            curr_base_heading = current.heading.replace(' (cont.)', '')
            
            if prev_base_heading != curr_base_heading:
                continue
            
            # Extrair últimas sentenças do chunk anterior
            overlap_text = self._extract_overlap_sentences(previous.content, overlap_chars)
            
            if overlap_text:
                current.content = f"<!-- OVERLAP_START -->\n{overlap_text}\n<!-- OVERLAP_END -->\n\n{current.content}"
                current.has_overlap = True
        
        return chunks
    
    def _extract_overlap_sentences(self, content: str, target_chars: int) -> str:
        """Extrai últimas N sentenças para overlap."""
        # Remover overlap existente se houver
        content = self._overlap_removal_pattern.sub('', content)
        
        # Dividir em sentenças
        sentences = self._sentence_split_pattern.split(content)
        
        if not sentences:
            return ''
        
        # Pegar sentenças do final até atingir target
        overlap_sentences = []
        total = 0
        
        for sent in reversed(sentences):
            if total >= target_chars:
                break
            overlap_sentences.insert(0, sent)
            total += len(sent) + 1
        
        # Mínimo 1, máximo 5 sentenças
        overlap_sentences = overlap_sentences[:5]
        
        return ' '.join(overlap_sentences) if overlap_sentences else ''
    
    # ========== ESTÁGIO 5: METADADOS ==========
    
    def _enrich_with_metadata(self, chunks: List[Chunk], book_metadata: Dict) -> List[Chunk]:
        """Enriquece chunks com metadados estruturados."""
        section_stack = []
        
        for idx, chunk in enumerate(chunks):
            chunk_id = f"chunk-{idx + 1:03d}"
            
            # Atualizar stack de seções
            heading = chunk.heading.replace(' (cont.)', '')
            if heading and heading not in [s for s in section_stack]:
                # Limpar stack se for novo heading principal
                if not chunk.heading.endswith('(cont.)'):
                    section_stack = [heading]
                elif heading not in section_stack:
                    section_stack.append(heading)
            
            # Extrair page_range
            page_range = self._extract_page_range(chunk.content)
            
            # Extrair topics
            topics = self._extract_topics(chunk.content) if self.extract_topics else []
            
            # Verificar código
            has_code = '```' in chunk.content
            
            # Calcular word count
            clean_content = re.sub(r'<!--.*?-->', '', chunk.content)
            word_count = len(clean_content.split())
            
            # Criar metadata
            chunk.metadata = ChunkMetadata(
                chunk_id=chunk_id,
                book_title=book_metadata.get('title', 'Unknown'),
                author=book_metadata.get('author', 'Unknown'),
                book_hash=book_metadata.get('pdf_hash', ''),
                page_range=page_range,
                section_hierarchy=list(section_stack),
                char_count=len(chunk.content),
                word_count=word_count,
                has_code=has_code,
                topics=topics
            )
        
        return chunks
    
    def _extract_page_range(self, content: str) -> Tuple[int, int]:
        """Extrai range de páginas dos marcadores."""
        pages = [int(m.group(1)) for m in self._page_marker_pattern.finditer(content)]
        
        if pages:
            return (min(pages), max(pages))
        return (1, 1)
    
    def _extract_topics(self, content: str) -> List[str]:
        """Extrai palavras-chave por frequência."""
        # Limpar markdown e HTML
        clean = re.sub(r'```.*?```', '', content, flags=re.DOTALL)
        clean = re.sub(r'<!--.*?-->', '', clean)
        clean = re.sub(r'[#*_`\[\]()]', ' ', clean)
        clean = re.sub(r'https?://\S+', '', clean)
        
        # Tokenizar
        words = re.findall(r'\b[a-zA-Z][a-zA-Z0-9_-]{2,}\b', clean)
        
        # Filtrar stopwords e contar
        counter = Counter()
        for word in words:
            lower = word.lower()
            if lower not in self.STOPWORDS and len(lower) >= 3:
                # Boost para palavras capitalizadas
                boost = 1.5 if word[0].isupper() else 1.0
                counter[lower] += boost
        
        # Top 8 topics
        return [word for word, _ in counter.most_common(8)]
    
    # ========== PERSISTÊNCIA ==========
    
    def _persist_chunks(
        self, 
        chunks: List[Chunk], 
        book_metadata: Dict, 
        output_dir: Path,
        original_path: Path
    ) -> Dict:
        """Persiste chunks em estrutura de diretórios."""
        # Gerar slug
        title = book_metadata.get('title', 'unknown')
        slug = self._generate_slug(title)
        
        # Criar diretórios
        book_dir = output_dir / slug
        chunks_dir = book_dir / 'chunks'
        chunks_dir.mkdir(parents=True, exist_ok=True)
        
        # Salvar metadata.yaml agregado
        self._save_aggregated_metadata(book_dir, book_metadata, chunks)
        
        # Copiar full_text.md original
        shutil.copy2(original_path, book_dir / 'full_text.md')
        
        # Salvar chunks individuais
        index_data = {'chunks': [], 'generated_at': datetime.utcnow().isoformat() + 'Z'}
        
        for chunk in chunks:
            # Gerar frontmatter
            frontmatter = self._generate_chunk_frontmatter(chunk.metadata)
            
            # Montar arquivo
            file_content = f"---\n{frontmatter}---\n\n{chunk.content}"
            
            # Salvar
            chunk_file = chunks_dir / f"{chunk.metadata.chunk_id}.md"
            chunk_file.write_text(file_content, encoding='utf-8')
            
            # Adicionar ao index
            index_entry = {
                'chunk_id': chunk.metadata.chunk_id,
                'file': f"{chunk.metadata.chunk_id}.md",
                'page_range': list(chunk.metadata.page_range),
                'section_hierarchy': chunk.metadata.section_hierarchy,
                'char_count': chunk.metadata.char_count,
                'word_count': chunk.metadata.word_count,
                'has_code': chunk.metadata.has_code,
                'topics': chunk.metadata.topics
            }
            index_data['chunks'].append(index_entry)
        
        # Salvar index.json
        if self.generate_index:
            index_file = chunks_dir / 'index.json'
            with open(index_file, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Chunks salvos em {chunks_dir}")
        
        return {'output_dir': str(book_dir), 'chunks_count': len(chunks)}
    
    def _generate_slug(self, title: str) -> str:
        """Gera slug a partir do título."""
        slug = title.lower()
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        slug = re.sub(r'\s+', '-', slug)
        slug = re.sub(r'-+', '-', slug)
        return slug[:50].strip('-')
    
    def _save_aggregated_metadata(self, book_dir: Path, book_metadata: Dict, chunks: List[Chunk]):
        """Salva metadata.yaml agregado."""
        char_counts = [c.metadata.char_count for c in chunks]
        
        metadata = {
            'book_title': book_metadata.get('title', 'Unknown'),
            'author': book_metadata.get('author', 'Unknown'),
            'book_hash': book_metadata.get('pdf_hash', ''),
            'total_pages': book_metadata.get('total_pages', 0),
            'total_chunks': len(chunks),
            'chunk_stats': {
                'mean': sum(char_counts) // len(char_counts) if char_counts else 0,
                'min': min(char_counts) if char_counts else 0,
                'max': max(char_counts) if char_counts else 0
            },
            'generated_at': datetime.utcnow().isoformat() + 'Z',
            'chunker_version': '2.0'
        }
        
        meta_file = book_dir / 'metadata.yaml'
        with open(meta_file, 'w', encoding='utf-8') as f:
            yaml.dump(metadata, f, allow_unicode=True, default_flow_style=False)
    
    def _generate_chunk_frontmatter(self, metadata: ChunkMetadata) -> str:
        """Gera frontmatter YAML para chunk."""
        data = {
            'title': f"{metadata.book_title} - {metadata.chunk_id.replace('-', ' ').title()}",
            'chunk_id': metadata.chunk_id,
            'book_title': metadata.book_title,
            'author': metadata.author,
            'book_hash': metadata.book_hash,
            'page_range': list(metadata.page_range),
            'section_hierarchy': metadata.section_hierarchy,
            'char_count': metadata.char_count,
            'word_count': metadata.word_count,
            'has_code': metadata.has_code,
            'topics': metadata.topics,
            'processed_at': metadata.processed_at,
            'chunk_version': metadata.chunk_version
        }
        
        return yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False)
    
    # ========== VALIDAÇÃO ==========
    
    def _validate_chunks(self, chunks: List[Chunk], original_body: str) -> Dict:
        """Valida qualidade dos chunks gerados."""
        # Remover overlaps para comparação
        reconstructed = []
        for chunk in chunks:
            content = re.sub(
                r'<!-- OVERLAP_START -->.*?<!-- OVERLAP_END -->\n*', 
                '', 
                chunk.content, 
                flags=re.DOTALL
            )
            reconstructed.append(content)
        
        reconstructed_text = '\n\n'.join(reconstructed)
        
        # Calcular similaridade
        original_chars = set(original_body)
        reconstructed_chars = set(reconstructed_text)
        
        # Métrica simples de cobertura
        coverage = len(reconstructed_chars & original_chars) / max(len(original_chars), 1)
        
        # Distribuição de tamanhos
        sizes = [c.metadata.char_count for c in chunks]
        in_target = sum(1 for s in sizes if self.min_chunk_size <= s <= self.max_chunk_size)
        target_percentage = in_target / max(len(sizes), 1) * 100
        
        return {
            'coverage_ratio': round(coverage, 4),
            'target_range_percentage': round(target_percentage, 1),
            'total_original_chars': len(original_body),
            'total_reconstructed_chars': len(reconstructed_text)
        }
    
    def _calculate_size_distribution(self, chunks: List[Chunk]) -> Dict:
        """Calcula histograma de tamanhos."""
        bins = {'<1000': 0, '1000-1500': 0, '1500-2000': 0, '2000-2500': 0, '>2500': 0}
        
        for chunk in chunks:
            size = chunk.metadata.char_count
            if size < 1000:
                bins['<1000'] += 1
            elif size < 1500:
                bins['1000-1500'] += 1
            elif size < 2000:
                bins['1500-2000'] += 1
            elif size <= 2500:
                bins['2000-2500'] += 1
            else:
                bins['>2500'] += 1
        
        return bins
    
    def _calculate_overlap_stats(self, chunks: List[Chunk]) -> Dict:
        """Calcula estatísticas de overlap."""
        chunks_with_overlap = sum(1 for c in chunks if c.has_overlap)
        
        overlap_sizes = []
        for chunk in chunks:
            match = re.search(r'<!-- OVERLAP_START -->\n(.*?)\n<!-- OVERLAP_END -->', chunk.content, re.DOTALL)
            if match:
                overlap_sizes.append(len(match.group(1)))
        
        return {
            'chunks_with_overlap': chunks_with_overlap,
            'average_overlap_chars': sum(overlap_sizes) // max(len(overlap_sizes), 1) if overlap_sizes else 0
        }
