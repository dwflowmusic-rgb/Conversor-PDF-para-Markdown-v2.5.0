# Estratégia de Testes - Conversor PDF para Markdown

## Filosofia Fundamental

A estratégia de testes deste projeto adere ao **Testing Pyramid** priorizando testes rápidos, isolados e determinísticos que fornecem feedback subsegundo durante desenvolvimento iterativo. Esta arquitetura balanceia rigor qualidade com pragmatismo operacional, reconhecendo que testes lentos ou frágeis degradam produtividade ao invés de aumentá-la através de alarm fatigue e feedback loops demorados.

A distribuição target é **70% unit tests, 25% integration tests, 5% end-to-end tests**, justificada através análise custo-benefício onde unit tests executam em milissegundos fornecendo ciclos feedback centenas vezes por dia enquanto e2e tests requerem segundos-minutos setup fixtures complexas executáveis apenas dezenas vezes daily sem degradar experience desenvolvimento.

---

## Pyramid de Testes

### Camada 1: Unit Tests (70% da Suite)

**Propósito**: Validar comportamento isolado funções individuais e métodos classes sem dependências externas reais (filesystem, network, databases).

**Características**:

- Execução **< 100ms** por teste individual
- **Zero side effects** - não modificam estado global ou filesystem
- **Determinísticos** - mesmos inputs sempre produzem mesmos outputs
- **Isolados** - falha em test A não afeta execução test B

**Escopo Cobertura**:

- Lógica negócio pura em `markdown_converter.py` (heurísticas detecção headings, normalização whitespace)
- Algoritmos segmentação em `chunker.py` (cálculo tamanho chunks, aplicação overlap)
- Parsers frontmatter e configuração em utils
- Validações input e edge cases (PDFs vazios, strings malformadas, encodings exóticos)

**Exemplo Estrutura**:

```python
def test_detectar_heading_title_case_valido():
    """Valida que linha isolada Title Case é detectada como heading."""
    converter = MarkdownConverter()
    linha = "Introduction To Machine Learning"
    assert converter._e_provavel_heading(linha) == True

def test_detectar_heading_minusculas_rejeita():
    """Valida que linha lowercase não é detectada como heading."""
    converter = MarkdownConverter()
    linha = "this is regular paragraph text"
    assert converter._e_provavel_heading(linha) == False
```

### Camada 2: Integration Tests (25% da Suite)

**Propósito**: Validar interação entre múltiplos componentes do pipeline garantindo integração correta interfaces contratos API.

**Características**:

- Execução **< 2s** por teste usando PDFs sintéticos pequenos (1-3 páginas)
- **Mocking seletivo** - filesystem mockado mas lógica conversão real
- **Fixtures reutilizáveis** - PDFs exemplo compartilhados via `conftest.py`

**Escopo Cobertura**:

- Pipeline completo Extractor → Cleaner → Converter validando outputs intermediários
- Integração Chunker com MarkdownConverter garantindo frontmatter preservado
- Merger concatenando múltiplos markdowns validando separadores corretos

**Exemplo Estrutura**:

```python
@pytest.fixture
def pdf_exemplo_simples(tmp_path):
    """Cria PDF sintético 2 páginas para testes."""
    # Implementação usando reportlab gerando PDF programaticamente
    return caminho_pdf

def test_pipeline_completo_gera_markdown_valido(pdf_exemplo_simples):
    """Valida pipeline end-to-end produz markdown bem-formado."""
    extractor = PDFExtractor()
    cleaner = StructuralCleaner()
    converter = MarkdownConverter()
    
    dados = extractor.extrair_texto_do_arquivo(pdf_exemplo_simples)
    limpo = cleaner.limpar_estrutura(dados['pages'])
    markdown = converter.converter_para_markdown(limpo, dados['metadata'], "abc123")
    
    assert "---\n" in markdown  # Frontmatter presente
    assert "# " in markdown  # Heading detectado
```

### Camada 3: End-to-End Tests (5% da Suite)

**Propósito**: Validar fluxos usuário completos incluindo GUI, CLI e persistência filesystem garantindo experience integrada funcional.

**Características**:

- Execução **< 10s** por teste processando PDFs reais pequenos
- **Sem mocking** - testa sistema inteiro incluindo I/O real
- **Marcados `@pytest.mark.slow`** - executados separadamente CI otimizando feedback loop

**Escopo Cobertura**:

- CLI processando PDF real gerando markdown output filesystem
- GUI batch conversion pasta múltiplos PDFs validando todos outputs criados
- Chunking end-to-end gerando estrutura diretórios com index.json válido

---

## Conventions e Padrões

### Naming Convention

Seguir template `test_<funcao>_<cenario>_<resultado_esperado>` maximizando legibilidade autodocumentando intenção teste:

```python
# ✅ BOM - específico autodocumentado
def test_limpar_headers_frequencia_alta_remove_linhas():
    """Valida que linhas aparecendo >70% páginas são removidas."""
    ...

# ❌ RUIM - genérico não-descritivo
def test_cleaner():
    ...
```

### Fixtures Reutilizáveis

Centralizar fixtures compartilhados em `tests/conftest.py` evitando duplicação:

```python
# tests/conftest.py
@pytest.fixture
def config_padrao():
    """Retorna configuração default sistema para testes."""
    return {
        'target_chunk_size': 1800,
        'overlap_percentage': 0.10,
        'max_chunk_size': 2500
    }

@pytest.fixture
def mock_pdf_metadata():
    """Retorna metadados PDF mockados estrutura esperada."""
    return {
        'title': 'Documento Teste',
        'author': 'Test Author',
        'pages': 10
    }
```

### Mocking Strategy

Usar `pytest-mock` para isolar system-under-test de dependencies externas instáveis:

```python
def test_extractor_lida_com_pdf_corrompido(mocker):
    """Valida que PDFs corrompidos geram erro informativo."""
    mock_pypdf = mocker.patch('pypdf.PdfReader')
    mock_pypdf.side_effect = pypdf.errors.PdfReadError("Corrupted")
    
    extractor = PDFExtractor()
    
    with pytest.raises(ValueError, match="PDF corrompido"):
        extractor.extrair_texto_do_arquivo(Path("dummy.pdf"))
```

**Princípios Mocking**:

- **Mock apenas boundaries** (filesystem, network, bibliotecas third-party instáveis)
- **Nunca mock código próprio** - indica design problem requerendo refatoração
- **Use fixtures ao invés de mocks** quando possível - mais legível e reutilizável

### Parametrização para Edge Cases

Usar `@pytest.mark.parametrize` testando múltiplos cenários single test eliminating duplicação:

```python
@pytest.mark.parametrize("input_text,esperado", [
    ("", []),  # Vazio
    ("  \n  ", []),  # Apenas whitespace
    ("Normal text", ["Normal text"]),  # Caso comum
    ("Line1\n\n\n\nLine2", ["Line1", "Line2"]),  # Múltiplas newlines
])
def test_split_paragrafos_diversos_inputs(input_text, esperado):
    """Valida split parágrafos handle edge cases whitespace."""
    converter = MarkdownConverter()
    resultado = converter._split_paragrafos(input_text)
    assert resultado == esperado
```

---

## Execução e Organização

### Estrutura Diretórios

```
tests/
├── conftest.py              # Fixtures globais
├── test_imports.py          # Validação API pública
├── test_version_consistency.py
├── unit/
│   ├── test_extractor.py    # Unit tests PDFExtractor
│   ├── test_cleaner.py
│   ├── test_converter.py
│   └── test_chunker.py
├── integration/
│   ├── test_pipeline.py     # Integration tests completos
│   └── test_merger.py
└── e2e/
    ├── test_cli.py          # End-to-end CLI
    └── test_gui.py          # End-to-end GUI (manual)
```

### Comandos Execução Seletiva

```bash
# Executar apenas unit tests (feedback rápido desenvolvimento)
pytest tests/unit/ -v

# Executar testes excluindo slow (padrão CI)
pytest -m "not slow" -v

# Executar com cobertura
pytest --cov=src --cov-report=html

# Executar suite completa incluindo e2e
pytest tests/ -v
```

### Markers Customizados

Declarados em `pyproject.toml`:

```toml
[tool.pytest.ini_options]
markers = [
    "unit: Testes unitários rápidos isolados",
    "integration: Testes integração componentes",
    "slow: Testes >1s incluindo e2e",
]
```

---

## Guidelines Contribuidores

### Ao Adicionar Nova Funcionalidade

1. **Escrever tests primeiro** (TDD) definindo comportamento esperado antes implementação
2. **Priorizar unit tests** - 3-5 tests unitários cobrindo happy path + edge cases
3. **Adicionar integration test** se funcionalidade interage múltiplos componentes
4. **E2E opcional** - apenas se funcionalidade exposta via CLI/GUI diretamente

### Ao Refatorar Código Existente

1. **Executar suite antes refatoração** estabelecendo baseline passing
2. **Refatorar incrementalmente** executando testes após cada mudança
3. **Adaptar tests apenas se contrato API mudou** - testes quebrando após refactoring internal indica over-specification necessitando simplificação

### Red Flags Qualidade Testes

- **Testes >100 linhas** - indica test fazendo demais, quebrar em subtests
- **Duplicação lógica setup** - extrair para fixture reutilizável
- **Sleeps ou waits** - indica race condition, redesenhar para determinismo
- **Assertions genéricos** (`assert resultado != None`) - ser específico sobre expectativa

---

## Evolução Estratégia

Esta estratégia deve evoluir conforme projeto amadurece:

**Curto Prazo (v2.6)**: Atingir 80% cobertura código crítico (converter, chunker, merger) através unit tests adicionais.

**Médio Prazo (v3.0)**: Implementar property-based testing usando `hypothesis` gerando inputs aleatórios validando invariantes sistema.

**Longo Prazo (v4.0)**: Mutation testing via `mutmut` verificando qualidade assertions detectando bugs introduzidos artificialmente.
