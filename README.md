# PDF to Markdown Converter v2.0

Ferramenta para conversão determinística de PDFs técnicos em markdown estruturado, com chunking inteligente para sistemas RAG.

## Instalação

```powershell
cd "c:\DEV\CONVERSOR PDF PARA MARKDOWN"
pip install -r requirements.txt
```

## Modos de Uso

### Interface Gráfica (Recomendado)

```powershell
python src/main.py --gui
# ou duplo-clique em "Iniciar Conversor.bat"
```

### Linha de Comando

```powershell
# Conversão simples
python src/main.py arquivo.pdf

# Conversão + Chunking para RAG
python src/main.py arquivo.pdf --enable-chunking
```

## Chunking Inteligente para RAG

Transforma markdown monolítico em chunks de 1500-2000 chars otimizados para busca vetorial.

### Quando Usar

- Preparar corpus para embeddings vetoriais
- Indexar em Pinecone, Weaviate, Chroma
- Sistemas de Q&A com contexto de documento

### Habilitando

**CLI:**

```powershell
python src/main.py livro.pdf --enable-chunking
```

**GUI:** Marcar checkbox "📦 Gerar Chunks para RAG"

### Estrutura Gerada

```
output/nome-do-livro/
├── metadata.yaml     # Metadados agregados
├── full_text.md      # Backup do markdown
└── chunks/
    ├── index.json    # Índice com metadados
    ├── chunk-001.md
    └── chunk-NNN.md
```

### Exemplo de Uso com Vector DB

```python
from pathlib import Path
import json
from sentence_transformers import SentenceTransformer

# Carregar índice
with open('output/livro/chunks/index.json') as f:
    index = json.load(f)

# Modelo de embedding
model = SentenceTransformer('all-MiniLM-L6-v2')

# Gerar embeddings
for chunk in index['chunks']:
    content = Path(f"output/livro/chunks/{chunk['file']}").read_text()
    body = content.split('---\n', 2)[2]  # Remover frontmatter
    embedding = model.encode(body)
    
    # Inserir no vector DB
    # vector_db.upsert(id=chunk['chunk_id'], vector=embedding, metadata=chunk)
```

## Configuração

Edite `config.yaml`:

| Parâmetro | Default | Descrição |
|-----------|---------|-----------|
| `target_chunk_size` | 1800 | Tamanho ideal de chunk |
| `overlap_percentage` | 0.10 | 10% redundância entre chunks |
| `max_chunk_size` | 2500 | Limite absoluto |

## Arquitetura

```
PDF → Extractor → Cleaner → MarkdownConverter → Chunker → Chunks
```

## Atalhos GUI

| Atalho | Ação |
|--------|------|
| `Ctrl+O` | Abrir arquivo |
| `Ctrl+L` | Limpar log |
| `Escape` | Cancelar |

## Limitações

- OCR não implementado
- Tabelas não estruturadas

## Roadmap

- **✅ Onda 1**: Conversão PDF-to-Markdown
- **✅ Onda 2**: Chunking para RAG
- **🎯 Onda 2.5**: Validação heurística
- **🚀 Onda 3**: Validação com IA
- **📊 Onda 4**: Protótipo RAG completo
