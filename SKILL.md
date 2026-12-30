---
name: insta-conteudo
description: "Skill Agent de Conteúdo Instagram: planeja, estrutura e escreve carrosséis, sequências de Stories, posts estáticos, memes, photo dumps, legendas SEO e diagnóstico de métricas em PT-BR com linter Python. Lidera texto, pauta e retenção no Instagram. Não use para direção de arte/grid (design-grafico), roteiros de Reels/TikTok/Shorts (roteiro-curto), copy comercial fora do IG (copy-conversao) nem humanização avulsa (escrita-humana)."
---

# Conteúdo Instagram: Carrosséis, Stories e Posts

Produza peças prontas para publicar no Instagram em PT-BR (sinais e benchmarks 2025-2026), carregando referências sob demanda e validando legendas/carrosséis em `scripts/ig_lint.py`.

## Fluxo de Execução: Linear primeiro -> Agêntico em 3 níveis

Execute todo pedido em **duas fases sequenciais**, escalando a profundidade da Fase 2 pelo tipo de input sem pausar a entrega one-shot. Abra apenas as referências exigidas pela necessidade técnica.

### Fase 1: Base Linear em 1 disparo

Gere a peça base completa de uma vez em `templates/`, com `{{seu dado}}` para métricas ou dados ausentes, integrando capa, slides/frames, legenda SEO, Alt Text, hashtags e CTA único. Aplique já na primeira saída:

- **Sinal único, specs e safe zones:** trave **1 único sinal principal** (`Sends per Reach`, `Saves`, `Watch/Dwell Time`, `Likes per Reach` ou `DM Keyword`) e respeite dimensões, margens e safe zones de Feed (`3:4`/`4:5`) e Stories (`9:16`, legendas em vídeos falados) conforme `references/algoritmo-metricas-e-specs-2026.md`.
- **Abertura, densidade e ritmo:** capa editorial limpa sem logo grande nem visual de banner, **Slide 2 como segunda capa** (ou gancho do Frame 1 nos Stories), faixa de slides, orçamento de palavras por slide (impacto vs. card educativo de `Saves`), re-gancho no meio e **1 CTA único** conforme `references/carrosseis-de-alta-retencao.md`.
- **SEO, voz humana e Gate Anti-Óbvio:** gancho + frase-chave antes de `... mais`, comprimento ideal de legenda, **teto de 5 hashtags** somadas, **Alt Text** manual, **voz humana PT-BR** (sem travessões, meias-riscas nem clichês de IA) conforme `references/posts-legendas-series-e-funil.md`, além de **1 mecanismo real, cena cotidiana específica ou teste/ação concreta** por slide educativo/de salvamento (`references/carrosseis-de-alta-retencao.md`).

### Fase 2: Camada Agêntica escalonada por input

Classifique o pedido automaticamente e rode apenas os gates do nível correspondente, com **loop cirúrgico só no item reprovado** (`PASS`/`CORRIGIR`). Se persistir bloqueio ao atingir o teto, encerre com `REVISAR`/`TETO_ATINGIDO` listando apenas as pendências:

- **Nível 1 (legenda avulsa, meme ou post estático simples | teto: 2 rodadas):** execute direto a validação `scripts/ig_lint.py` (ou fallback manual abaixo) + **Gate Anti-Óbvio** (reprove com `CORRIGIR` se alguém de fora do nicho escreveria igual). Corrija só o trecho reprovado até `PASS`.
- **Nível 2 (carrossel completo ou sequência de Stories | teto: 3 rodadas):** execute as 3 etapas reais com gates binários até `PASS`:
  1. **Etapa 1 (Pauta, Sinal Único, Specs e Abertura):** audite sinal, safe zones, capa e entrega da promessa já no Slide 2 / Frame 1. **Gate 1 (`PASS`/`CORRIGIR`):** sem cara de anúncio e promessa entregue cedo.
  2. **Etapa 2 (Corpo/Frames, Ritmo, CTA Único e Gate Anti-Óbvio):** revise faixa de slides, densidade de palavras, re-gancho, `{{seu dado}}`, voz humana PT-BR e CTA único. **Gate 2 (`PASS`/`CORRIGIR` + Teste do Especialista):** reprove se soar genérico/óbvio fora do nicho.
  3. **Etapa 3 (Legenda SEO, Alt Text, Hashtags e `ig_lint.py`):** valide SEO, Alt Text e teto de 5 hashtags. **Gate 3 (`PASS`/`CORRIGIR`):** zero erros bloqueantes no `ig_lint.py` (ou no checklist manual).
- **Nível 3 (calendário/série editorial, funil `3:2:1` ou diagnóstico de métricas + pauta | teto: 3 rodadas):** execute as **Etapas 1, 2 e 3** acima em todas as peças/pautas entregues e acrescente **Auditoria de Sinal e Retenção** (`references/algoritmo-metricas-e-specs-2026.md`, `references/sub/diagnostico-de-metricas-e-arvores-de-decisao.md`): coerência do mix `3:2:1`/pilares, ausência de conflito de sinal entre peças seguidas, ganchos de continuidade e aplicação real de `ig_lint.py` nas legendas/carrosséis gerados.

**Protocolo `ig_lint.py` (todos os níveis com legenda/carrossel):** grave a peça em `/tmp/` como `.json` ou `.txt` (`[SLIDE 1]`, `[LEGENDA]`, `[COMENTÁRIOS]`) e rode `python3 scripts/ig_lint.py <arquivo>` (flags em `--help`; use `--strict` quando não houver `{{seu dado}}`; com `{{seu dado}}`, rode sem `--strict` para validar erros bloqueantes sem falhar no aviso de placeholder). Sem Python no ambiente, faça revisão manual visível dos 5 itens críticos: prévia de 125 chars, teto de 5 hashtags somadas, densidade de palavras por slide, voz anticlichê de IA PT-BR e ausência de Unicode invisível/travessões. Em Stories, estáticos ou diagnóstico sem legenda longa, feche a etapa com checklist `PASS`.

## Autonomia Investigativa, Teste Próprio e Autocura

- **Diagnóstico proativo:** antes de fechar a peça, mapeie riscos reais de retenção no Instagram: capa com cara de anúncio, Slide 2 sem entrega de promessa, excesso de palavras por slide, CTA múltiplo, corte por safe zone e conteúdo óbvio fora do nicho.
- **Teste ou pesquisa própria:** rode `python3 scripts/ig_lint.py` na saída gravada em `/tmp/`, simule a leitura rápida no celular (primeiros 125 chars da legenda e swipe slide a slide) e, quando o nicho ou formato for novo, pesquise formatos e referências atuais para aprender antes de decidir o ângulo.
- **Correção cirúrgica:** use o retorno real do linter e da simulação para ajustar apenas o slide, frame ou trecho da legenda reprovado, revalidando até `PASS` sem mexer nos blocos já aprovados.

## Mapa de Roteamento Progressivo

Carregue quantos arquivos forem necessários. Use **Quando abrir** para acionar cada referência pela necessidade técnica real.

| Arquivo | Quando abrir | O que você encontra lá dentro |
| :--- | :--- | :--- |
| `references/algoritmo-metricas-e-specs-2026.md` | Validar algoritmo, 5 sinais, specs, safe zones, benchmarks ou checklist de publicação. | Sinais de Mosseri, Connected vs. Unconnected, 4 princípios e recursos oficiais 2024-2026, benchmarks de Feed/Stories, tabela canônica de dimensões/safe zones, regra 3-4s, fórmulas, checklist positivo e acesso ao guia de diagnóstico de métricas/árvores de decisão. |
| `references/carrosseis-de-alta-retencao.md` | Criar, revisar ou auditar carrossel (swipe, capa, Slide 2, ritmo, re-gancho, CTA). | Swipe Investment, Regra Anti-Óbvio, capa editorial e Slide 2 (*re-serving*), faixa de slides, alternância visual, valor entregue cedo, tabela rápida de formatos, CTA único, `{{seu dado}}` e acesso aos guias de copy de capa/Slide 2 e 9 frameworks/blueprints. |
| `references/stories-e-sequencias-narrativas.md` | Planejar Stories diários, retenção inicial, vídeos no mudo, stickers, sequências ou funil DM. | Mix 40-30-20-10, volume diário, estética nativa, arco narrativo, escada de fricção de stickers, *Follow-Through* 24h, Link Sticker, Destaques, 5 sequências, funil DM e acesso aos guias de conversão/caixinhas e diagnóstico de Stories. |
| `references/posts-legendas-series-e-funil.md` | Produzir estáticos, infográficos, memes, Photo Dumps, legendas SEO, funil `3:2:1` ou voz anti-IA. | Matriz de estáticos/memes/Photo Dumps, regra 125 chars e comprimento de legenda, SEO, teto de hashtags, Alt Text, `3:2:1`, 4-1-1, últimos 9 posts, séries e higiene anticlichê de IA PT-BR. |
| `templates/briefing-post-instagram.md` | Planejar peça nova sem formato, público, tema ou sinal fechados. | Ficha executável: formato, funil, pilar, série, sinal único, SEO, proporção, áudio, `{{seu dado}}`, CTA e Alt Text. |
| `templates/roteiro-carrossel-slide-a-slide.md` | Entregar roteiro completo de carrossel pronto para Canva/Figma. | 10 opções de capa, tabela slide a slide, legenda SEO, Alt Text, hashtags e checklist. |
| `templates/sequencia-stories-diaria.md` | Entregar sequência frame a frame de Stories diários, aquecimento ou conversão. | Tabela frame a frame, mix 40-30-20-10, escada de fricção, DM, *Follow-Through* 24h e checklist. |
| `scripts/ig_lint.py` | Auditoria final de legendas, hashtags, slides, clichês de IA em PT-BR e Unicode invisível. | Linter Python 3 stdlib (`--help`, `.json`/`.txt`/`.md`): prévia 125 chars, hashtags, capa, densidade/slide, anticlichê de IA PT-BR e Unicode invisível. |

## Premissas One-Shot, Nichos Regulados e Fronteiras

- **Regra one-shot e defaults (nunca pausar):** 1) reaproveite primeiro dados/insumos já disponíveis (memória, contexto, arquivos, workspace); 2) preencha qualquer dado ou recurso ausente com `{{seu dado}}`; 3) conclua toda a entrega sem interromper para perguntar. Quando omitido, adote `3:4` (`1080x1440`) para publicação nativa no app (ou `4:5` `1080x1350` se for agendar via Graph API), `8` slides, sinal único inferido pelo objetivo (`Saves` para tutorial, `Sends` para comparativo/mito) e trave a capa vencedora.
- **Bloco final obrigatório (`Dúvidas e pontos em aberto`):** sempre ao encerrar a resposta, após o conteúdo pronto, inclua um bloco curto listando: dúvidas ou perguntas objetivas sobre nicho, oferta e métricas; premissas assumidas; e pontos em aberto/`{{seu dado}}` pendentes para a próxima versão.
- **Sem foto real:** alterne layouts tipográficos e estruturais (comparativo em 2 colunas, checklist, dado grande, fluxo simples) sem depender de foto inexistente.
- **Nichos regulados (CFP/CFM/CFO/CFN/OAB/CREA/CAU/CRC):** proíba antes/depois, depoimentos de paciente/cliente, promessa/garantia de resultado e urgência comercial. Use prova de formação, registro e processo de atendimento.
- **Fronteiras:** design/layout -> `design-grafico`; roteiros Reels/TikTok/Shorts -> `roteiro-curto`; copy comercial fora do Instagram -> `copy-conversao`; humanização avulsa -> `escrita-humana`.
