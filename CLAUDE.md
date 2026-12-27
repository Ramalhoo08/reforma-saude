# App Reforma Tributária da Orteconte Contabilidade

Site estático publicado pelo GitHub Pages (branch `main`, raiz) em https://ramalhoo08.github.io/reforma-saude/ e instalado na tela de início do iPhone. O repositório é público: nunca coloque dados de clientes aqui.

## Como funciona
- `index.html`: o app inteiro (HTML, CSS e JavaScript puros).
- `tools/radar.py`: o robô de notícias, sem IA. Roda no GitHub Actions todos os dias, de hora em hora (o GitHub atrasa cada execução em horas), e grava `noticias.json` (o que o app mostra) e `acervo.json` (a memória dele) na branch `radar`. Fonte nova: confira antes o robots.txt dela e, depois de publicar, o `falhas.json` da branch `radar` (alguns sites recusam o GitHub).
- `circular.js`: monta o PDF da Circular MED no próprio aparelho (jsPDF e a letra Poppins vêm de CDN, com versão fixa e hash). O rascunho fica só no `localStorage` do aparelho.
- `data/painel.json` (o que vale hoje), `data/dossie.json` (guia por tema) e `data/boletins.json` (novidades revisadas): só mudam quando a Orteconte pede uma revisão, que segue `ROTINA.md`. Limites em `tools/validar.py`.
- **Nenhum agente de IA roda sozinho**, a pedido da Orteconte (26/12/2026). Não religue a rotina na nuvem nem crie outra sem novo pedido.

## Identidade visual: Orteconte Contabilidade
- Cores oficiais nos tokens do começo de `index.html`: principal `#1F6EA9`, títulos e faixa `#17557F`, auxiliar `#0F6E8C`, superfície `#EAF4FB`, cinzas e âmbar. Não crie cor fora dos tokens.
- Âmbar é só para atenção: "Em discussão", "Previsto" e prazo.
- `logo-orteconte.png` é o símbolo oficial: não redesenhe nem deforme; mínimo de 32 px de altura; branco apenas sobre a faixa azul.
- Só tema claro. Títulos em Poppins (a letra das circulares da casa) e texto na letra do sistema.
- Texto pequeno nunca em `#6B7B8C` nem `#598BC8` (contraste insuficiente).
- O ícone (estetoscópio sobre documento) foi aprovado em 19/10/2026: não troque sem pedido.

## Antes de publicar
`python tools/test_radar.py` e `python tools/validar.py`. Para ver localmente: `python -m http.server 8765`. Confira em 375, 768 e 1280 px, e gere um PDF na aba Circular.
