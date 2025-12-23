# NEXT_ITERATION - Backlog Técnico Acionável

## Contexto Global do Projeto

Você está trabalhando no **Conversor PDF para Markdown v2.5.0**, sistema Python de conversão determinística de PDFs técnicos em markdown estruturado com suporte a chunking inteligente para sistemas RAG. O projeto atingiu maturidade de produção na Onda 2.5 através da implementação de:

- **API pública explícita** via `__init__.py` com lazy imports e versionamento sincronizado
- **Empacotamento formal PEP-621** através de `pyproject.toml` habilitando instalação via pip
- **Suite testes pytest** (15 testes validando imports, circular dependencies, consistência versões)
- **Roadmap evolutivo** documentando visão 2026-2027 em `ROADMAP.md`
- **Formatação consistente** via Black aplicada em toda codebase

A arquitetura modular segue princípios SOLID com pipeline linear: `PDF → Extractor → Cleaner → Converter → [Chunker | Merger] → Output`. Código localizado em `C:\DEV\CONVERSOR PDF PARA MARKDOWN\src\` seguindo convenção português brasileiro para nomenclatura, comentários e docstrings.

---

## Ordem Execução Recomendada

Embora as três frentes sejam apresentadas como iniciativas paralelas, existem dependências lógicas sugerindo sequenciamento **README → CI/CD → Docker** para maximizar valor incremental e minimizar retrabalho.

**README primeiro** pois documenta sistema para audiência externa multiplicando impacto de todas as demais melhorias ao tornar projeto acessível. Sem documentação clara, funcionalidades robustas permanecem subutilizadas por fricção onboarding excessiva. README bem escrito reduz support burden respondendo antecipadamente perguntas frequentes através de exemplos self-service, liberando capacidade técnica para desenvolvimento ao invés de explicações repetitivas.

**CI/CD segundo** estabelece automação validando qualidade de cada commit futuro incluindo mudanças no próprio Dockerfile. Pipeline automatizado detecta regressões introduzidas durante implementação Docker (exemplo: dependências adicionadas quebram testes existentes) antes de merge para branch principal, economizando ciclos debugging manual. Adicionalmente, badges CI/CD gerados após primeira execução bem-sucedida enriquecem README criado na frente anterior, criando sinergia entre entregas.

**Docker terceiro** pois image containerizada é útil primariamente após sistema estar maduro suficiente para deployment produção, estágio alcançado apenas após documentação robusta e testes automatizados. Containerização prematura de sistema mal documentado com testes frágeis desperdiça esforço empacotando fundação instável exigindo rebuilds frequentes conforme bugs são corrigidos. Ordem correta garante que quando Dockerfile for criado, encapsula implementação estável validada com alta confiança comportamento correto.

Esta sequência também respeita princípio "delivering value early and often" da metodologia ágil onde cada frente concluída fornece benefício tangível independente das seguintes, ao invés de exigir conclusão das três simultaneamente para realizar valor.

---

## FRENTE 1: Documentação README.md Abrangente

### Objetivo

Criar documentação completa estabelecendo ponto entrada único para onboarding novos usuários, colaboradores e consumidores API. README deve comunicar valor proposta claramente, reduzir fricção instalação primeiro uso, e direcionar aprofundamento através links documentação técnica complementar.

### Contexto Técnico

Sistema atualmente possui documentação fragmentada: `README.md` básico com instruções instalação mínimas, `ROADMAP.md` detalhando visão evolutiva, e artefato `relatorio_tecnico_completo.md` nos diretórios brain contendo análise arquitetural profunda. Novo README deve consolidar informações essenciais enquanto delega detalhes técnicos aprofundados para documentos especializados através de hyperlinks.

Target audience inclui três personas distintas com necessidades informação diferentes: desenvolvedores Python construindo sistemas RAG necessitando conversão PDFs técnicos rápida sem configuração complexa, arquitetos software avaliando ferramentas para adoção corporativa priorizando auditabilidade e independência vendor lock-in, e contribuidores potenciais interessados participar desenvolvimento necessitando clareza estrutura projeto e guidelines contribuição.

### Estrutura README Esperada

Documento deve seguir template consolidado em sete seções principais organizadas hierarquia lógica guiando leitura progressiva.

**Seção 1: Header com Badges** incluindo badge versão PyPI (placeholder se não publicado ainda), badge CI/CD status GitHub Actions (placeholder configurável futuramente), badge cobertura testes Codecov, badge licença MIT, e badge Python versions suportadas (3.9+). Badges fornecem snapshot visual status projeto credibilizando qualidade profissional.

**Seção 2: Descrição Concisa** (máximo três parágrafos) explicando problema que sistema resolve, approach técnico diferenciado (determinístico local vs cloud ML-based), e casos uso primários (preparação corpus RAG, conversão documentação legada, pipeline processamento batch PDFs). Incluir GIF animado ou screenshot demonstrando conversão exemplo se possível, pois visualização concreta aumenta compreensão significativamente comparado descrição textual abstrata.

**Seção 3: Quick Start** com snippet código cinco-dez linhas demonstrando instalação via pip e conversão básica arquivo único. Código deve ser copy-paste executável sem configuração adicional ilustrando path feliz sucesso imediato. Incluir expected output mostrando estrutura markdown gerado e metadados frontmatter YAML estabelecendo expectativas comportamento.

**Seção 4: Features Principais** listando capacidades destacadas em bullets concisos com links para documentação detalhada quando aplicável:

- Conversão PDF → Markdown preservando hierarquia seções
- Detecção automática headings, código Python, listas
- Limpeza estrutural removendo headers/footers persistentes
- Chunking semântico otimizado RAG (1500-2000 chars, overlap 10%)
- Junção múltiplos documentos markdown
- Execução 100% local sem dependências cloud
- Interface gráfica Tkinter + CLI argumentos

**Seção 5: Advanced Usage** com três subsections expandindo configuração customizada. Subsection "Chunking para RAG" mostrando habilitação via CLI flag `--enable-chunking`, configuração `config.yaml` ajustando `target_chunk_size` e `overlap_percentage`, e exemplo integração vector database usando SentenceTransformers gerando embeddings dos chunks. Subsection "Batch Processing" demonstrando processamento pasta múltiplos PDFs via GUI ou CLI glob patterns. Subsection "Customização Pipeline" explicando como injetar StructuralCleaner customizado com thresholds domínio-específicos.

**Seção 6: Architecture** com diagrama ASCII-art visualizando pipeline modular e parágrafo explicando separação responsabilidades cada camada. Incluir link para `relatorio_tecnico_completo.md` direcionando leitores interessados aprofundamento arquitetural. Mencionar aderência princípios SOLID e decisão arquitetural heurísticas determinísticas vs machine learning contextualizando trade-offs.

**Seção 7: Contributing** orientando contribuidores potenciais sobre setup desenvolvimento local (`pip install -e ".[dev]"`), execução testes (`pytest -v`), formatação código (`black src/ tests/`), e processo submissão pull requests. Referenciar `ROADMAP.md` para identificar áreas desenvolvimento prioritárias alinhando contribuições com visão evolutiva projeto.

### Constraints Críticos

README deve ser **máximo 400 linhas** evitando overwhelming leitores com informação excessiva. Priorize clareza concisão sobre completude exhaustiva delegando detalhes técnicos para documentos especializados. Todo código exemplo deve ser testado executável sem erros evitando frustração usuários copiando snippets não-funcionais. Manter tom técnico profissional mas acessível evitando jargão desnecessário ou assumptions knowledge implícito que alienam desenvolvedores júnior.

URLs placeholder para badges PyPI e Codecov devem usar formato padrão shields.io permitindo substituição fácil quando serviços forem configurados futuramente. Exemplo: `![PyPI](https://img.shields.io/pypi/v/pdf-to-markdown-converter)`.

### Validação Esperada

Após gerar README executar três validações técnicas e dois critérios qualitativos medindo experiência usuário.

**Validações Técnicas:**

1. Renderizar via `grip` ou visualizador markdown verificando formatação correta, links funcionais e badges renderizando apropriadamente
2. Executar snippets código exemplo em ambiente fresh Python virtual environment confirmando instruções instalação funcionam sem passos omitidos
3. Solicitar feedback desenvolvedor não-familiarizado projeto avaliando clareza compreensibilidade identificando gaps explicação

**Critérios Qualitativos:**

1. **SLA Onboarding**: Desenvolvedor fresh consegue executar conversão primeiro PDF em **menos de 10 minutos** após iniciar leitura Quick Start, incluindo tempo instalação dependencies e troubleshooting minor. Cronometrar com usuário real timing este fluxo identificando gargalos fricção.
2. **Autocontida**: README responde 80% perguntas básicas sem forçar consulta documentação externa ou código fonte. Validar através think-aloud protocol onde usuário verbaliza dúvidas surgindo durante leitura, refinando seções com maior densidade interrogações.

### Métricas de Sucesso

Estabelecer KPIs quantitativos medindo impacto README ao longo tempo através analytics GitHub e issue tracking:

- **Engajamento**: 80% visitantes repository navegam além seção Quick Start baseado GitHub traffic analytics, indicando conteúdo suficientemente compelling reter atenção
- **Redução Support Burden**: Diminuição 50% issues GitHub categorizadas "question" comparando 30 dias pré vs pós deploy novo README, demonstrando documentação respondendo antecipadamente dúvidas comuns
- **Contributor Retention**: Taxa bounce page README inferior 40% (analytics tempo permanência) validando clareza comunicação valor proposta
- **Self-Service Success**: 70% desenvolvedores executam primeira conversão sem consultar issues existentes ou solicitar help, medido través survey opcional pós-instalação

### Riscos e Mitigações

**Risco: Documentação obsoleta rapidamente** após refatorações código exigindo manutenção contínua sincronização manual tediosa propensa esquecimento. README com snippets código incorretos gera frustração usuários destruindo confiança projeto.

**Mitigação:** Implementar CI/CD checks validando snippets código exemplo ainda executam sem erros usando `pytest` com plugin `pytest-markdown` ou `doctest` embedded parsing code blocks do README. Testes extraem automaticamente snippets executam em ambiente isolado falhando build se exemplos quebrados forçando correção antes merge. Adicionalmente documentar em CONTRIBUTING.md responsabilidade autores pull requests atualizarem README se mudanças afetarem API pública.

**Risco: Overwhelming informação** tentando documentar exhaustivamente todas features edge cases resultando README 1000+ linhas que ninguém lê completamente, derrotando propósito onboarding rápido.

**Mitigação:** Aderir rigorosamente limite 400 linhas priorizando impiedosamente casos uso 80% comuns delegando documentação features avançadas para wiki separado ou docs/ diretório. Usar progressive disclosure estruturando seções hierarquicamente onde leitores navegam profundidade conforme necessidade ao invés de consumir linearmente tudo.

---

## FRENTE 2: GitHub Actions CI/CD Pipeline

### Objetivo

Implementar automação CI/CD executando validações qualidade código em cada push pull request prevenindo regressões merge para branch principal e estabelecendo gatekeeping objetivo reduzindo dependência code review manual detectar issues básicos.

### Contexto Técnico

Suite testes pytest existente fornece fundação execução automatizada mas atualmente requer invocação manual local desenvolvedor. GitHub Actions permite executar testes automaticamente em ambientes isolados cloud GitHub-hosted runners garantindo reprodutibilidade independent configuração máquina desenvolvedor.

Pipeline deve validar compatibilidade cross-version Python suportadas (3.9, 3.10, 3.11) através matrix builds detectando incompatibilidades introduzidas uso features language version-specific. Adicionalmente deve integrar ferramentas linting formatação type checking estabelecendo gates qualidade automáticos antes merge.

### Estrutura Workflow YAML

Criar arquivo `.github/workflows/ci.yml` definindo workflow CI triggered em events `push` e `pull_request` para todas branches. Workflow contém três jobs executados paralelo maximizando eficiência temporal: `test`, `lint`, `type-check`.

**Job `test`** executa matriz Python versions 3.9 3.10 3.11 em runner `ubuntu-latest`. Steps incluem checkout código via `actions/checkout@v4`, setup Python version via `actions/setup-python@v5` com caching pip dependencies, instalação projeto modo editable com dev dependencies via `pip install -e ".[dev]"`, execução suite testes via `pytest --cov --cov-report=xml`, e upload coverage report para Codecov via `codecov/codecov-action@v4` usando secret `CODECOV_TOKEN` configurado repository settings.

**Job `lint`** executa em single runner Python 3.11 checando formatação via `black --check .` retornando exit code non-zero se arquivos requerem reformatação, e executando Ruff linting via `ruff check .` reportando code smells violações style guide. Job falha se qualquer step retorna erro forçando correção antes merge.

**Job `type-check`** executa MyPy via `mypy src/ --ignore-missing-imports` validando type hints gradualmente. Configurado não-blocking inicialmente (allowed to fail) permitindo adoção incremental type safety sem paralisar desenvolvimento, mas reportando warnings visíveis encorajando melhorias progressivas.

### Configuração Secrets e Badges

Codecov requer token autenticação configurado GitHub repository secrets navegando Settings → Secrets and variables → Actions → New repository secret com nome `CODECOV_TOKEN` e value obtido criando conta Codecov.io vinculando repository GitHub. Após primeira execução workflow bem-sucedida, Codecov gera badge embeddable copiável da dashboard para inserção README.

GitHub Actions automaticamente fornece badge status workflow através URL pattern `https://github.com/USUARIO/REPO/actions/workflows/ci.yml/badge.svg` embeddable como `![CI](https://github.com/USUARIO/REPO/actions/workflows/ci.yml/badge.svg)`.

### Otimizações Performance

Matrix builds executam paralelamente mas cada job instala dependencies from scratch consumindo ~2-3 minutos por run. Otimizar através cache pip dependencies usando `actions/setup-python` com parameter `cache: 'pip'` armazenando packages instalados entre runs reduzindo installation overhead 80%. Adicionalmente configurar `pytest` com flag `--maxfail=3` abortando execução após três failures consecutivas economizando tempo CI quando suite inteira está quebrada.

### Constraints Críticos

Workflow deve completar em **menos de 5 minutos** para matriz completa mantendo feedback loop ágil. Jobs devem ter timeouts configurados (`timeout-minutes: 10`) prevenindo runs infinitos consumindo minutos CI gratuitos GitHub. Logs devem incluir output verbose suficiente debugar failures mas não overwhelming com informação desnecessária poluindo visualização.

Evitar dependências externas instáveis como APIs third-party ou downloads arquivos grandes network que causam failures intermitentes flaky tests reduzindo confiança sistema. Se testes requerem fixtures PDFs exemplo, incluir arquivos pequenos (<100KB) diretamente repository ao invés de fetch remote.

### Validação Esperada

Após criar workflow fazer push trigger execution verificando via GitHub Actions tab que jobs executam sem erros, matriz builds todas versions Python completam successfully, coverage report uploaded Codecov e badge atualiza refletindo percentage atual, e artificialmente introduzir regression failure simples confirmando workflow detecta reporta erro apropriadamente bloqueando merge.

### Métricas de Sucesso

Estabelecer KPIs quantitativos demonstrando aceleração feedback loop e eficácia gates qualidade:

- **Velocidade Detecção**: Tempo médio detecção regressões reduz de 2 dias (code review manual descobrindo bugs) para 5 minutos (automated checks bloqueando merge), medido comparando timestamps commit vs discovery bug issues históricos
- **Zero Escapes Produção**: Nenhum rollback produção causado bugs escapando testes automatizados durante período 90 dias pós-deployment, validando eficácia coverage adequado
- **Estabilidade Build**: Taxa sucesso builds CI superior 95% excluindo failures genuínos código, confirmando pipeline robusto sem flakiness sistemático
- **Eficiência Recursos**: Consumo médio minutos CI inferior 50% allowance GitHub free tier (1000min/mês) permitindo sustainable scaling suite testes sem custo adicional

### Riscos e Mitigações

**Risco: Testes flaky intermitentes** passando/falhando não-deterministicamente reduzindo confiança sistema causando alarm fatigue onde desenvolvedores ignoram falhas genuine assumindo "vai passar no retry".

**Mitigação:** Configurar retries automáticos máximo 2 tentativas para testes individual usando `pytest-rerunfailures` isolando falhas genuínas de intermittency. Testes falhando consistentemente após retries são genuine bugs exigindo atenção. Implementar quarantine testes problemáticos marcando com `@pytest.mark.flaky` executando separadamente da suite principal reportando mas não bloqueando merge enquanto são debugados. Monitorar metrics flakiness rate via dashboard Codecov identificando testes cronicamente instáveis para refatoração ou remoção.

**Risco: Matrix builds consumindo minutos CI** excessivamente em planos GitHub free tier (2000 min/mês) especialmente se suite testes crescer para >5min por version Python esgotando allowance rapidamente.

**Mitigação:** Otimizar agressivamente execução através caching pip dependencies reduzindo installation overhead 80%, configurar `pytest --maxfail=3` abortando após três failures economizando tempo quando suite inteira quebrada, e considerar executar matrix completa apenas em pull requests finais vs todos commits WIP usando conditional workflows based branch patterns.

**Risco: Secrets Codecov expostos** acidentalmente através logs verbose ou misconfigured permissions permitindo acesso não-autorizado dashboards privados.

**Mitigação:** Validar secrets nunca aparecem logs CI através `echo "***" | grep CODECOV_TOKEN` confirmando masking funciona, configurar Codecov tokens com scope mínimo necessário (upload only sem admin access), e rotacionar tokens periodicamente (a cada 90 dias) através automated reminders calendário equipe DevOps.

---

## FRENTE 3: Docker Alpine-Based Image

### Objetivo

Criar Docker image permitindo execução sistema isolada reprodutível sem poluir ambiente host Python packages system-wide, facilitando deployment ambientes servidor CI/CD e desenvolvimento distribuído onde desenvolvedores usam operating systems configurações diversas.

### Contexto Técnico

Sistema possui dependências nativas compiladas (PyMuPDF requer MuPDF C library) complicando instalação ambientes diversos. Docker abstrai essas complexidades empacotando todas dependencies runtime em container self-contained garantindo "funciona na minha máquina" traduz "funciona em qualquer máquina Docker-enabled".

Image Alpine Linux escolhida por tamanho minimal (~5MB base) comparado Ubuntu (~70MB) resultando final images significativamente menores mais rápidas pull deploy. Trade-off é Alpine usa musl libc ao invés de glibc exigindo compilação from source packages com extensions nativas, mitigado através Alpine package manager (apk) fornecendo muitos prebuilt packages comuns.

### Estrutura Dockerfile Multi-Stage

Implementar Dockerfile usando pattern multi-stage build separando compilation dependencies de runtime dependencies minimizando tamanho final image.

**Stage 1: Builder** baseado `python:3.11-alpine` instalando build tools via `apk add --no-cache gcc musl-dev libffi-dev` necessários compilar PyMuPDF. Copiar `pyproject.toml` e executar `pip install --no-cache-dir -e .` instalando dependencies aplicação. Stage builder descartado após compilation completando não contribuindo tamanho final image.

**Stage 2: Runtime** baseado `python:3.11-alpine` instalando apenas runtime dependencies via `apk add --no-cache libffi` sem gcc compiler toolchain. Copiar artifacts compilados do stage builder via `COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages`. Copiar código fonte aplicação via `COPY src/ /app/src/` e `COPY config.yaml /app/`. Configurar working directory `WORKDIR /app` e entrypoint `ENTRYPOINT ["python", "src/main.py"]` permitindo passar argumentos CLI ao executar container.

### Volume Mounts para I/O

Container deve expor volume mounts permitindo acesso filesystem host para input PDFs e output markdowns. Comando execução exemplo:

```bash
docker run -v /host/pdfs:/input -v /host/output:/output pdf-converter /input/documento.pdf --output-dir /output
```

Configurar `main.py` aceitar paths absolutos ou relativos adaptando behavior baseado se executando containerized através environment variable `DOCKER_ENV=true` setada Dockerfile.

### Otimizações Tamanho Image

Além multi-stage build aplicar três otimizações adicionais reduzindo tamanho final. Primeira compactar layers combinando comandos RUN sequenciais em single command usando `&&` evitando intermediate layers Docker. Segunda remover caches pip APK após instalações via `--no-cache-dir` e `--no-cache` flags. Terceira usar `.dockerignore` excluindo arquivos desnecessários como `tests/`, `.git/`, `__pycache__/` não requeridos runtime.

Target tamanho final image **inferior 150MB** compressed balanceando minimalismo com practicality incluindo dependencies necessárias.

### Constraints Críticos

Image deve funcionar ambientes **sem acesso internet** após initial pull assumindo dependencies pré-instaladas não fetch runtime. Dockerfile deve incluir healthcheck validando aplicação respondendo corretamente via `HEALTHCHECK CMD python -c "import src.extractor; print('OK')"` executando periodicamente verificando container healthy.

Security scanning via `docker scan` ou Trivy não deve reportar CVEs critical/high severity base image dependencies. Se vulnerabilities detectadas, avaliar se atualizações patches disponíveis ou se risks aceitáveis contexto uso interno não-exposto public internet.

### Validação Esperada

Build image via `docker build -t pdf-converter .` completando sem erros verificando size via `docker images` confirmando inferior 150MB. Executar container teste processando PDF exemplo via volume mount confirmando output gerado corretamente diretório host. Inspecionar layers via `docker history pdf-converter` identificando layers grandes otimizáveis. Testar em ambiente sem network access confirmando execução offline funciona.

### Métricas de Sucesso

Estabelecer KPIs quantitativos demonstrando valor isolamento reprodutível e redução friction onboarding:

- **Eliminação Environment Issues**: Redução 70% issues GitHub categorizadas "works on my machine" ou "environment setup" comparando 60 dias pré vs pós adoção containers, demonstrando valor isolamento
- **Aceleração Onboarding**: Tempo médio setup ambiente desenvolvimento novos contribuidores reduz de 45 minutos (instalação manual dependencies troubleshooting) para 5 minutos (`docker-compose up`), medido através timestamps PR first-time contributors
- **Aumento Contribuições**: Crescimento 40% desenvolvedores únicos contribuindo código após simplificação setup via Docker, medido analytics GitHub contributors
- **Portabilidade Cross-OS**: Validação execution idêntica Windows macOS Linux através testes automatizados executando mesma suite PDFs exemplo todas plataformas confirmando outputs bit-identical

### Riscos e Mitigações

**Risco: Image size crescimento descontrolado** ao longo tempo conforme dependencies adicionadas sem audit criterioso aumentando de 150MB para 500MB+ degradando pull times deployment speed.

**Mitigação:** Implementar automated size monitoring através CI check falhando build se image excede threshold estabelecido (exemplo 200MB) forçando revisão justificativa antes aceitar aumento. Executar `docker images` em workflow reportando size como metric rastreável ao longo tempo visualizando drift gradual. Periodicamente audit layers via `dive` tool identificando oportunidades compaction removendo caches desnecessários.

**Risco: Dependências Alpine incompatíveis** onde packages requerem glibc ao invés de musl causando runtime errors crípticos "Error loading shared library" não manifestos durante build apenas execution.

**Mitigação:** Testar image extensivamente após build executando conversão PDFs diversos tamanhos complexidades validando behavior idêntico execução local non-containerized. Consultar Alpine packages database verificando availability prebuilt packages antes assumir compilation from source funcionará. Se incompatibilidades insur montáveis descobertas, considerar fallback `python:3.11-slim` Debian-based aceitando tamanho maior (~200MB) em troca compatibilidade superior.

**Risco: Volume mounts permissions** em Windows onde ownership mismatch entre container Linux e host Windows causa write failures "Permission denied" salvando outputs.

**Mitigação:** Documentar explicitamente README seção Docker que em Windows requer Docker Desktop configurado para compartilhar drives apropriados através Settings → Resources → File Sharing. Incluir troubleshooting common error messages com soluções step-by-step evitando frustração usuários Windows que são maioria base usuários deste projeto conforme analytics uso.

---

## Princípios Execução Cross-Frentes

Todas três frentes devem aderir rigorosamente guidelines desenvolvimento estabelecidas: código comentários docstrings português brasileiro, formatação Black line-length 100, docstrings dissertativas explicando "por quê" decisões técnicas ao invés de "o quê" código faz, e aderência princípios SOLID evitando god objects preferindo composição sobre herança.

Artefatos gerados devem incluir validação executável sempre possível ao invés de apenas descrição textual. README snippets devem ser testados executando, workflow CI/CD deve ser triggered confirmando functionality, Dockerfile deve ser built executed verificando behavior. Esta prática "documentation as code" garante artifacts permanecem sincronizados com implementação real ao invés de degradar através drift temporal.

Documentação deve assumir leitor inteligente mas não-omnisciente explicitando assumptions context que autor considera óbvios mas podem não ser para audiência diversa. Links para recursos externos (PEP specifications, Docker best practices, pytest documentation) enriquecem learning experience permitindo aprofundamento self-service ao invés de forçar explicações inline exhaustivas.

---

## Estrutura Entrega Esperada

Ao completar cada frente, gerar walkthrough artifact documentando decisões implementação, trade-offs considerados, e próximos passos evolução. Walkthrough deve seguir formato narrativo dissertativo conectando escolhas técnicas a objetivos negócio evitando fragmentação excessiva bullets. Incluir screenshots GIFs demonstrando funcionalidade visual quando aplicável transformando documentação de referência manual em tutorial interativo.

Atualizar `task.md` marcando items concluídos adicionando novos tasks identificados durante implementação refletindo scope creep inevitável descoberto através execução prática. Manter `ROADMAP.md` atualizado bumping items de "Planejado" para "Concluído" conforme entregas materializarem estabelecendo histórico progresso auditável.

Se bloqueios críticos emergirem durante implementação (dependências incompatíveis, limitações técnicas não-antecipadas, ambiguidades especificação), documentar explicitamente via notify_user solicitando clarificação decisão estratégica ao invés de fazer assumptions silenciosas prosseguindo direção potencialmente incorreta. Este checkpointing proativo minimiza retrabalho maximizando alinhamento expectativas stakeholder vs implementação real.

---

## Checklist Execução Rápida

### Preparação Ambiente (5 min)

- [ ] `pip freeze > requirements-lock.txt` - snapshot dependencies
- [ ] `git status` - confirmar working directory clean  
- [ ] Verificar branch `main` ou `develop` apropriado

### Fornecimento Contexto Antigravity

- [ ] Mensagem tripartite: Estado atual (v2.5.0) + Objetivo (FRENTE 1) + Artefatos anexados
- [ ] Attach `NEXT_ITERATION.md` + `TESTING_STRATEGY.md`
- [ ] Instruir: "Execute FRENTE 1 completamente incluindo validações antes prosseguir"

### Execução FRENTE 1 com Gate Qualidade

- [ ] Monitorar progresso sem intervenção excessiva
- [ ] Após conclusão declarada, executar 5 validações:
  - [ ] Renderizar via `grip` - badges/links funcionais
  - [ ] Executar snippet Quick Start virtualenv fresh - SLA <10min
  - [ ] Feedback desenvolvedor não-familiarizado - think-aloud protocol
  - [ ] Confirmar `wc -l README.md` <400 linhas
  - [ ] Validar tone técnico-acessível sem jargon
- [ ] **Gate**: Autorizar FRENTE 2 apenas após validações passarem

### Documentação Pós-Execution  

- [ ] Solicitar walkthrough FRENTE 1 documentando decisões/trade-offs
- [ ] Consolidar em `IMPLEMENTATION_NOTES_v2.6.md`
- [ ] Atualizar `ROADMAP.md`: mover item para "Concluído 2025" + timestamp

### Preparação FRENTES 2-3

- [ ] Revisar specs CI/CD/Docker identificando dependencies FRENTE 1
- [ ] Ajustar especificações refletindo realidade implementada

**Repetir ciclo** para FRENTE 2 (CI/CD) e FRENTE 3 (Docker) mantendo gates qualidade incrementais.
