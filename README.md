# Simulados NCA-GENL · Loop Future Academy

Simulados para a certificação **NVIDIA-Certified Associate: Generative AI LLMs (NCA-GENL)**.
O aluno escreve o nome, faz um simulado cronometrado e vê a nota, a nota por domínio e cada pergunta
com a resposta certa, a explicação e o link oficial para investigar. O formador vê quem fez o quê e que
perguntas cada aluno errou.

- **Alunos:** https://loop-simulados.fly.dev
- **Formador:** https://loop-simulados.fly.dev/formador (pede o token na primeira visita; também aceita `?token=...`)

## O que há

| Exame | Perguntas | Tempo | Para quê |
|---|---|---|---|
| Simulado 7 a 12 | 50 | 60 min | Banco v2 (refeitos a 30 nov, depois da retirada por profundidade, ver abaixo). Fixos e disjuntos. Todos os alunos fazem as mesmas perguntas, por isso dá para comparar. |
| Simulado 13 a 18 | 50 | 60 min | Só com o lote de 4 dez (300 perguntas que ninguém viu, ver abaixo). Fixos e disjuntos entre si e dos 7–12. |
| Simulado aleatório | 50 | 60 min | Sorteado das perguntas ativas com a distribuição do exame, para repetir. |
| Simulado aleatório · só perguntas novas | até 50 | 72 s/pergunta | Como o aleatório, mas só com perguntas que nunca saíram a este nome, em nenhuma tentativa. Um domínio sem perguntas novas suficientes dá as que tem. Conta para o "Pronto" do formador. |
| Treino por domínio | 20 | 24 min | Atacar um domínio fraco (só banco v2). |
| As que erraste | até 50 | 72 s/pergunta | As perguntas que o aluno (pelo nome) errou da última vez que as viu, em qualquer simulado. Acertar tira-a da lista. |
| Simulados antigos: 1 a 6 e Lacunas | 50 | 60 min | Banco v1, retirado a 30 nov porque a turma já o tinha decorado. Continuam a abrir, numa secção à parte, e todas as tentativas antigas continuam revisáveis. Lacunas: | Temático (25 nov): os temas onde a turma mais falhou (GPU, stack NVIDIA, "select two"). 27 perguntas novas (`data/bank/lacunas-1.json`) + 23 do banco que ninguém tinha visto. Marcado `"themed": true` em `mocks.json`: não segue os pesos do exame, e o `mocks` não lhe toca. |

Cada simulado segue os pesos oficiais: Core ML & AI 15 · Software Development 12 · Experimentation 11 ·
Data Analysis 7 · Trustworthy AI 5. Cerca de 22% das perguntas são "select two", como no exame real (os
candidatos estimam ~25%). A correção é tudo-ou-nada: uma "select two" só conta com as duas opções certas.

**Passar do tempo.** Aos 0:00 o exame não fecha. O browser congela as respostas que o aluno tem nesse momento
(`POST /api/attempts/{id}/time-up`, guardadas em `in_time_answers`), avisa-o e deixa-o continuar com o cronómetro
a contar `+m:ss`. A nota conta só essas respostas: tudo o que é respondido ou mudado depois conta como errado. A revisão
diz, pergunta a pergunta, se a resposta fora do tempo estava certa, e "As que erraste" usa as respostas finais (uma
pergunta acertada fora do tempo sai da lista). Se a chamada aos 0:00 falhar, o submit leva a cópia do browser.
Tentativas antigas (sem `in_time_answers`) contam exatamente como antes.

A NVIDIA não publica a nota mínima (circula ~70%, sem confirmação). Por isso a meta da turma é **80% em
dois simulados seguidos** antes de marcar o exame. A página "Alunos" do formador marca quem já lá chegou.

## O banco de perguntas

### v1 e v2: nada se apaga

A 30 nov 2026 a turma já tinha visto 312 das 327 perguntas, a maioria 6 a 9 vezes: as notas mediam memória.
Por isso há duas versões do banco, nos mesmos ficheiros:

- **v1** (ids `xxx-001` a `xxx-200`, ficheiros `core-1.json` … `lacunas-1.json`): **retirada, não apagada.** Nunca
  entra num exame novo (aleatório, treinos, simulados 7–12), mas continua carregada para sempre: as revisões
  antigas, a página do formador, o CSV e "As que erraste" dependem dela. Os Simulados 1–6 e Lacunas continuam a abrir.
- **v2** (ids a partir de `xxx-201`, ficheiros `v2-*.json`): perguntas novas que testam os mesmos conceitos por outro
  ângulo, por isso decorar a v1 não ajuda. `bank_tools.py similar` bloqueia as que se parecem com uma da v1.

A fronteira é `V2_FIRST_ID` em `app/bank.py`. Para retirar a v2 um dia, faz-se o mesmo: um banco v3 com ids novos.

### Retirada por profundidade (30 nov 2026)

Os relatos de quem fez o exame (e as amostras de bancos públicos) dizem que o NCA-GENL pergunta "que ferramenta, e
porquê" sobre a stack NVIDIA e a inferência, não detalhes internos. A v2 ia mais fundo: ~20% das perguntas eram sobre
inferência e stack NVIDIA, com cálculos de KV cache, SmoothQuant, NVFP4, Medusa, chunked prefill, FSDP, configs do
Triton e comandos de produtos. Isso estava a fazer a turma estudar o que não sai.

- **47 perguntas retiradas** com o campo `"retired"` (o motivo), lista em `docs/retire-deep-2026-11-30.json`: 42 de
  Software Development e 5 de RAPIDS de nicho. Como a v1, nunca se apagam: ficam para as revisões antigas, mas não
  entram em exames novos nem em "As que erraste" (`is_active` em `app/bank.py`).
- **98 perguntas novas** (`v2-sw-b`, `v2-core-c`, `v2-exp-b`, `v2-da-b`) no que os candidatos dizem que sai e a v2
  tinha pouco: NLP clássico (stemming/lematização, TF-IDF, n-grams, NER/POS, word2vec/GloVe/fastText), spaCy, NumPy,
  Keras, scikit-learn, Hugging Face, GLUE/SuperGLUE, W&B, RLHF e anotação, gráficos e estatística, e a stack NVIDIA ao
  nível "que ferramenta para quê". Mesmas regras da v2: chave revista uma a uma, viés de comprimento corrigido
  (a certa é a mais longa em 5 de 80 singles; em nenhuma "select two" as duas certas são as duas mais longas),
  `similar` sem parecenças com a v1 a não ser com resposta diferente, fontes testadas.
- Os Simulados 7–12 foram refeitos (ninguém os tinha começado). O `mocks` agora escolhe ao acaso, com semente, quando
  um domínio tem mais perguntas do que os simulados precisam, para nenhum tópico ficar de fora só pela ordem alfabética.
- Replay das 57 tentativas da cópia de segurança com o código antigo e o novo: notas, respostas e "late" iguais.
O estado do banco antes da v2 está no tag git `bank-v1`.

### Lote de 4 dez 2026: 300 perguntas ao nível do exame

300 perguntas novas (`v2-core-d`, `v2-sw-c`, `v2-exp-c`, `v2-da-c`, `v2-tai-b`; ids `core-317`…, `sw-319`…, `exp-281`…,
`da-255`…, `tai-231`…), nos pesos do exame (90/72/66/42/30), com os Simulados 13–18 feitos só com elas.

- **Profundidade.** Os relatos de quem passou (DolbyUUU, Wellstsai ago 2026, fórum NVIDIA) dizem perguntas concetuais e
  de cenário, sem código. Por isso: nenhuma pergunta depende de saber o nome exato de uma função, argumento, string de
  API ou flag; a stack NVIDIA fica em "que ferramenta, e porquê"; contas só as simples (bytes por parâmetro, F1, win rate).
- **Ângulo novo.** A v1 já tinha quase todas as definições básicas, por isso o lote pergunta os mesmos conceitos como
  cenário, diagnóstico ou contraste. `similar` marca 7: 5 com resposta diferente da v1, e sw-358/sw-360 são falsos
  positivos ("About 16 GB" vs "About 94 GB" só partilham "about").
- **Temas que faltavam**, tirados da checklist do Wellstsai e dos objetivos oficiais: Base Command, DGX Cloud, Container
  Toolkit, Riva, Dynamo, layer norm, GELU, SVM, VAE, CBOW, LSTM, SteerLM, HHH, alignment tax, equal opportunity,
  regra dos 4/5, OWASP (output handling, system prompt leakage), NIST Govern e riscos 600-1.
- Viés de comprimento corrigido (a certa é a mais longa em 36 de 249 singles, 14%), 17% "select two", 507 URLs a dar 200.
- `bank_tools.py mocks-new <ficheiros>` faz os 6 simulados seguintes só com esses ficheiros e não toca nos outros.

**Opções baralhadas em cada tentativa.** Cada tentativa guarda a sua ordem das opções (`option_orders`), e as respostas
ficam sempre guardadas como índices da ordem do banco. "É a C" deixa de funcionar, e as tentativas antigas (sem ordem
guardada) mostram-se exatamente como antes.

**"Já vistas".** A página do formador mostra, por tentativa, a % de perguntas que o aluno já tinha respondido antes.
"Pronto" só conta simulados com até 20% de perguntas já vistas.

1025 perguntas originais em `data/bank/*.json`: 327 da v1 (retirada, ver abaixo) e 698 da v2, das quais 651 ativas alimentam os exames novos. A v1 foi escrita a partir dos objetivos oficiais e das leituras
recomendadas na página da certificação (nov. 2026). Não são perguntas do exame real: essas não se podem
publicar, e os sites de "dumps" violam as regras da NVIDIA.

Cada pergunta tem:

```json
{"id": "sw-020", "domain": "sw", "topic": "TensorRT-LLM", "type": "single",
 "question": "...", "options": ["...", "...", "...", "..."], "answer": [2],
 "explanation": "porquê a certa é certa e as outras não",
 "source": {"title": "TensorRT-LLM, Paged Attention, IFB and Request Scheduling", "url": "https://..."}}
```

Cada `topic` pertence a um dos 8 temas da ficha de estudo dos simulados (`TEMAS` em `app/bank.py`). A revisão mostra a nota por tema e o tema de cada pergunta. Um tópico novo sem tema faz o arranque falhar, de propósito.

**Onde estudar.** Cada pergunta tem um campo `study` com os materiais do curso onde é ensinada (labs e fichas; os nomes estão em `MATERIAIS` em `app/bank.py`), e a revisão mostra-os por baixo da explicação. O mapa inicial (26 nov) vem da auditoria pergunta a pergunta em `loop-ai-academy/AI Track/2026-week2/planning/simulados-vs-labs-coverage.tsv`, mais os Labs 12–17 e as fichas Tema 1–7 feitos depois. **Perguntas novas:** escrever o `study` à mão; sem ele, a pergunta herda o default do tópico (`TOPIC_STUDY`), e o `check` lista-as. Um tópico sem default, ou um material que não existe, faz o arranque falhar.

`type` é `single` (4 opções, 1 certa) ou `multi` (5 opções, 2 certas, e o enunciado diz "(Select two.)").

### Como foi verificado

**v2 (30 nov 2026):** escrita por domínio com as mesmas regras da v1 (passos 1–6 abaixo), mais duas verificações:
`similar` (nenhuma pergunta v2 parecida com uma v1) e uma **resolução às cegas**: um revisor independente respondeu às
300 sem ver a chave e concordou em 300/300; as 2 que assinalou como ambíguas ou desatualizadas (tai-219, sw-205)
foram reescritas. Os pesos do exame foram confirmados na página oficial a 30 nov 2026 (30/24/22/14/10, sem mudanças).
A v1 foi re-auditada no mesmo dia (`docs/v1-audit-2026-11-30.md`): nenhuma chave errada, 15 correções de texto e fontes
(ex.: Triton passou a chamar-se Dynamo-Triton em março de 2025).

**v1 (22 nov 2026):**

1. **Cobertura:** os temas seguem os objetivos dos 5 domínios e a pesquisa de cobertura em
   `loop-ai-academy/AI Track/2026-week2/planning/exam-coverage-research.md`. Há mais peso nos temas que os
   candidatos dizem aparecer muito: stack NVIDIA (NIM, Triton, TensorRT-LLM, NeMo), LoRA/PEFT,
   quantização, métricas.
2. **Factos NVIDIA confirmados nos docs oficiais**, por exemplo: as portas e funcionalidades do Triton, as
   funcionalidades do TensorRT-LLM, os 5 tipos de rails do NeMo Guardrails, os 4 princípios de
   Trustworthy AI da NVIDIA, as 4 funções do NIST AI RMF, o fallback do cudf.pandas e o aviso multi-GPU
   do Dask cuDF.
3. **Respostas e distratores revistos um a um** contra a definição standard (não contra os labs). Os
   distratores que um especialista podia defender foram reescritos.
4. **Viés de comprimento corrigido.** No primeiro rascunho, a resposta certa era a mais longa em 81% das
   perguntas, uma pista que ensina o truque errado. Agora fica em ~35% (o acaso dá 25%), e nas "select two"
   as duas certas são as duas mais longas em só 4 de 66.
5. **Posições baralhadas** com semente por id, para a resposta certa não ter posição preferida.
6. **Fontes testadas:** todos os URLs respondem, e os 52 papers citados confirmam-se pelo título no arXiv
   ou na ACL.

### Acrescentar perguntas

1. Escreve a pergunta num ficheiro de `data/bank/` do domínio certo (ou num ficheiro novo, como
   `data/bank/sw-3.json`), com um `id` novo e único, por exemplo `sw-073`. Podes pôr a resposta certa
   em qualquer posição: o passo 3 baralha.
2. `python3 tools/bank_tools.py check`: valida o esquema e mostra se a certa ficou a mais longa.
3. `python3 tools/bank_tools.py shuffle`: baralha **só as perguntas novas** e marca-as com `"shuffled": true`.
   As que já estão no ar nunca mudam de ordem, porque as tentativas guardam as respostas por posição.
4. `python3 tools/bank_tools.py links`, depois `git commit`, `git push` e `fly deploy --ha=false`.

As perguntas novas entram logo no simulado aleatório e nos treinos por domínio. Os Simulados 1–6
ficam como estão. Só corras `mocks` para os refazer antes de a turma os começar, porque mudam a
composição de cada um e deixa de dar para comparar alunos.

Para corrigir uma pergunta, mantém o `id` e a ordem das opções (as respostas guardadas são posições).
**Nunca apagues uma pergunta do JSON**: a revisão de quem a respondeu perdia-a. Para a tirar dos exames novos,
retira o banco inteiro com uma versão nova (ver acima). A auditoria de 30 nov à v1 está em `docs/v1-audit-2026-11-30.md`.

### Manutenção

```bash
python3 tools/bank_tools.py check     # esquema, contagens, viés de comprimento, posições
python3 tools/bank_tools.py links     # testa todos os URLs das fontes
python3 tools/bank_tools.py shuffle   # baralha as opções das perguntas novas
python3 tools/bank_tools.py mocks     # refaz os Simulados 7-12 (v2); os 1-6 e Lacunas nunca mudam
python3 tools/bank_tools.py similar   # perguntas v2 parecidas com uma da v1
python3 tools/bank_tools.py apply fix.json   # aplica correções por id: {"sw-020": {"explanation": "..."}}
```

## Correr localmente

```bash
uv venv && uv pip install -r requirements-dev.txt
SIM_ADMIN_TOKEN=teste .venv/bin/uvicorn app.main:app --reload    # http://127.0.0.1:8000
.venv/bin/python -m pytest -q
```

## Cópias de segurança

Nenhuma tentativa se perde:

- "apagar" no formador **esconde** a tentativa (`deleted_at`); a linha fica na base de dados.
- `GET /api/admin/backup.db?token=...` descarrega uma cópia consistente da base inteira (também deixa uma cópia em `/data`).
  Guardar em `backups/` (ignorado pelo git: tem nomes de alunos). Fazer antes de cada deploy.
- `fly volumes snapshots create vol_r7yk0pd6ggndwogr` tira um snapshot do volume (a Fly também faz um por dia).

## Deploy (Fly.io)

App `loop-simulados`, região `cdg`, SQLite no volume `simulados_data` (`/data/simulados.db`).

```bash
fly deploy
fly secrets set SIM_ADMIN_TOKEN=...      # token da página do formador
```

## Arquitetura

FastAPI (`app/main.py`) + SQLite + HTML/JS sem build (`static/`). As respostas certas nunca vão para o
browser durante o exame: só chegam na revisão, depois de submeter. As respostas em curso ficam no
`localStorage`, por isso recarregar a página não perde nada. O cronómetro usa a hora do servidor; aos 0:00
congela as respostas para a nota e deixa o aluno continuar (ver "Passar do tempo").

O histórico do Dia 2 (versão brownfield que a turma construiu) está nos ramos `checkpoint`, `grupo*` e `G3-*`.
