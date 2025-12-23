# Prompt CDX - Versionamento Git Profissional

## Objetivo da Tarefa

Você precisa executar versionamento Git profissional do projeto Conversor PDF para Markdown marcando conclusão formal da Onda 2.5 e preparação documentação Onda 3.0. Esta tarefa envolve staging arquivos relevantes, criação commit estruturado seguindo Conventional Commits, criação tag semântica v2.5.0, e push completo para repositório GitHub público branch main.

## Contexto do Projeto

O projeto Conversor PDF para Markdown alcançou maturidade produção através da Onda 2.5 implementando API pública explícita, empacotamento PEP-621, suite testes pytest com 15 casos 100% passing, roadmap evolutivo documentado, e formatação Black consistente. Agora foram criados dois artefatos críticos preparando Onda 3.0: NEXT_ITERATION.md (29KB) contendo backlog técnico acionável com três frentes evolutivas (README, CI/CD, Docker) incluindo métricas sucesso quantitativas e análise riscos, e TESTING_STRATEGY.md (10KB) estabelecendo filosofia testes através testing pyramid 70/25/5 com guidelines contribuidores.

O repositório Git já está inicializado e configurado com remote GitHub apontando para repositório público. Branch principal é `main`. Você possui permissões completas para commit e push.

## Especificação Técnica da Execução

Execute as seguintes operações sequencialmente validando sucesso cada step antes prosseguir:

**Primeiro**, navegue para diretório raiz projeto localizado em `C:\DEV\CONVERSOR PDF PARA MARKDOWN` usando comando cd apropriado. Confirme chegada diretório correto executando `pwd` ou equivalente Windows verificando output corresponde path esperado.

**Segundo**, execute `git status` capturando estado atual working directory identificando arquivos untracked ou modified. Os arquivos críticos que devem aparecer são NEXT_ITERATION.md e TESTING_STRATEGY.md como untracked caso sejam novos, ou modified caso já existissem versões anteriores. Se outros arquivos aparecerem modified não relacionados documentação Onda 3.0, liste-os para revisão humana antes prosseguir evitando commit acidental código work-in-progress.

**Terceiro**, stage os arquivos documentação executando `git add NEXT_ITERATION.md TESTING_STRATEGY.md` adicionando-os explicitamente ao staging area. Valide staging bem-sucedido através `git status` confirmando arquivos aparecem na seção "Changes to be committed" coloridos verde. Se arquivos não aparecerem staged, investigue se paths estão corretos ou se arquivos existem no filesystem esperado.

**Quarto**, crie commit estruturado seguindo convenção Conventional Commits usando prefixo `docs:` indicando mudanças documentação. A mensagem commit deve seguir formato multi-linha com subject line conciso (máximo 72 caracteres) seguido de corpo detalhado explicando contexto motivação e escopo mudanças. Execute comando:

```bash
git commit -m "docs: adiciona especificações técnicas Onda 3.0 enterprise-grade

Implementa documentação governança consolidada preparando execução autônoma
três frentes evolutivas próximas através de ferramentas agentic.

Artefatos Adicionados:

- NEXT_ITERATION.md (29KB): Backlog técnico acionável estruturando Onda 3.0
  * FRENTE 1: README.md abrangente (badges, Quick Start, métricas engajamento)
  * FRENTE 2: GitHub Actions CI/CD (matriz Python 3.9-3.11, Codecov, <5min)
  * FRENTE 3: Docker Alpine multi-stage (<150MB, volume mounts, healthcheck)
  * Ordem execução recomendada: README → CI/CD → Docker
  * Métricas sucesso quantitativas: engajamento 80%, detecção 2d→5m, issues -70%
  * Análise riscos/mitigações: docs obsoletas, testes flaky, image bloat
  * Checklist execução rápida: 5 fases workflow operacional

- TESTING_STRATEGY.md (10KB): Filosofia testes enterprise consolidada
  * Testing Pyramid: 70% unit (<100ms), 25% integration (<2s), 5% e2e (<10s)
  * Naming conventions: test_<funcao>_<cenario>_<resultado>
  * Mocking strategy: boundaries only, nunca código próprio
  * Fixtures reutilizáveis via conftest.py
  * Guidelines contribuidores: TDD, red flags qualidade
  * Evolução: property-based testing (v3.0), mutation testing (v4.0)

Justificativa Técnica:

Estes artefatos estabelecem governança projeto comparable frameworks enterprise
como Django/Flask através documentação consolidada reduzindo friction onboarding,
estabelecendo expectations qualidade consistentes, e preservando knowledge
institucional resiliente contra turnover equipe.

Especificações totalizando ~8500 palavras fornecem contexto completo necessário
execução autônoma ferramentas agentic (Antigravity/Cursor) minimizando iterations
correção através clarity antecipando ambiguidades implementação.

Breaking Changes: Nenhuma
Relacionado: Preparação Onda 3.0 - Maturidade Enterprise"
```

**Quinto**, após commit bem-sucedido, crie tag semântica anotada marcando conclusão formal Onda 2.5 usando comando:

```bash
git tag -a v2.5.0 -m "Release v2.5.0 - Maturidade Produção (Onda 2.5 Concluída)

Marcos Implementados:
✅ API pública explícita via __init__.py com lazy imports e versionamento sincronizado
✅ Empacotamento formal PEP-621 através pyproject.toml habilitando pip install
✅ Suite testes pytest: 15 casos validando imports, circular deps, version consistency  
✅ Roadmap evolutivo documentando visão estratégica 2026-2027 em ROADMAP.md
✅ Formatação Black consistente aplicada toda codebase (14 arquivos)
✅ Documentação governança Onda 3.0 preparando próxima iteração

Arquitetura:
Pipeline modular SOLID: PDF → Extractor → Cleaner → Converter → [Chunker|Merger] → Output
Código português brasileiro, docstrings dissertativas, princípios Clean Code

Métricas Qualidade:
- 100% testes passing (pytest -v)
- Zero circular dependencies detectadas  
- Versionamento consistente __init__.py ↔ pyproject.toml

Próxima Milestone: Onda 3.0 - README + CI/CD + Docker
Data Release: 2025-12-23"
```

Valide tag criada executando `git tag -l -n20 v2.5.0` confirmando mensagem completa aparece corretamente formatada.

**Sexto**, execute push para GitHub enviando commits e tags simultaneamente usando flag `--follow-tags` que envia automaticamente todas tags anotadas associadas aos commits sendo pushed:

```bash
git push origin main --follow-tags
```

Este comando único substitui necessidade de dois pushes separados (`git push origin main` + `git push origin v2.5.0`) economizando operação e garantindo atomicidade onde commits e tags são enviados juntos. GitHub automaticamente criará release page para tag anotada permitindo visualização changelog através interface web.

**Sétimo**, valide push bem-sucedido confirmando que:

- Comando `git push origin main --follow-tags` retornou sucesso sem erros autenticação ou rejected pushes
- Output confirmou envio tanto commits quanto tags
- Acesso GitHub web interface mostrando último commit com mensagem "docs: adiciona especificações técnicas Onda 3.0" visível
- Tag v2.5.0 aparece em releases page com mensagem anotada completa

## Constraints e Considerações Críticas

**Autenticação GitHub:** Se comandos push falharem com erro autenticação, você precisará configurar credenciais através GitHub Personal Access Token (classic) com scopes `repo` habilitado, ou configurar SSH keys se preferir. Não tente multiple push attempts sem resolver autenticação pois pode trigger rate limiting GitHub.

**Conflitos Merge:** Se `git push origin main` rejeitar devido remote conter commits não presentes localmente, execute `git pull --rebase origin main` primeiro resolvendo conflitos se houver, então re-execute push. Não force push (`git push -f`) sem aprovação explícita humana pois pode sobrescrever trabalho colaboradores.

**Tamanho Arquivos:** NEXT_ITERATION.md (29KB) e TESTING_STRATEGY.md (10KB) estão bem abaixo limite 100MB GitHub portanto não requerem Git LFS. Se por algum motivo arquivos excederem 50MB, notifique humano antes prosseguir.

**Encoding Arquivos:** Garanta arquivos markdown usam UTF-8 encoding evitando corrupção caracteres especiais português brasileiro durante commit. Se detectar problemas encoding, converta usando ferramenta apropriada antes staging.

## Validação Sucesso e Entrega

Após completar todas operações, forneça relatório consolidado incluindo:

1. **Output `git log --oneline -5`** mostrando últimos 5 commits confirmando novo commit aparece topo
2. **Output `git tag -l -n1`** listando todas tags confirmando v2.5.0 presente  
3. **URL GitHub commit** formato `https://github.com/USUARIO/REPO/commit/HASH` permitindo acesso direto web interface
4. **URL GitHub release** formato `https://github.com/USUARIO/REPO/releases/tag/v2.5.0` mostrando tag publicada

Se qualquer step falhar, documente erro exacto recebido, step onde ocorreu, e hipótese causa raiz antes notificar humano para troubleshooting. Não prossiga steps subsequentes se anterior falhou pois pode causar estado inconsistente repositório.

## Princípios Execução

Execute comandos Git de forma **atômica e determinística** validando sucesso cada operação antes prosseguir. Se encontrar estado inesperado (exemplo: arquivos modified não-antecipados, merge conflicts), pause execução e notifique humano ao invés de fazer assumptions silenciosas prosseguindo. Documentação commit deve ser **precisa e completa** refletindo fielmente mudanças implementadas sem exageros marketing ou minimização importância. Tags semânticas seguem **Semantic Versioning** onde v2.5.0 indica minor version bump preparando breaking changes futuras v3.0.0 quando Docker multi-stage build modificar interface deployment.
