# App Reforma Tributária da Orteconte Contabilidade

Site estático publicado pelo GitHub Pages (branch `main`, raiz) em https://ramalhoo08.github.io/reforma-saude/ e instalado na tela de início do iPhone. O repositório é público: nunca coloque dados de clientes aqui.

## Como funciona
- `index.html`: o app inteiro (HTML, CSS e JavaScript puros).
- `tools/radar.py`: o robô de notícias, sem IA. Roda no GitHub Actions todos os dias, de hora em hora (o GitHub atrasa cada execução em horas), e grava `noticias.json` (o que o app mostra) e `acervo.json` (a memória dele) na branch `radar`. Fonte nova: confira antes o robots.txt dela e, depois de publicar, o `falhas.json` da branch `radar` (alguns sites recusam o GitHub).
- Atualizar (botão, puxar a tela ou voltar ao app depois de 10 min) não recarrega a página: `atualizar()` busca os dados e `redesenha()` troca o conteúdo sem perder a posição de leitura nem o que está sendo digitado. Só recarrega quando saiu versão nova do app, pela hora da publicação que o GitHub Pages põe em todos os arquivos.
- `circular.js`: monta o PDF da Circular MED no próprio aparelho (jsPDF e a letra Poppins vêm de CDN, com versão fixa e hash). O rascunho fica só no `localStorage` do aparelho.
- `data/painel.json` (o que vale hoje), `data/dossie.json` (guia por tema) e `data/boletins.json` (novidades revisadas): só mudam quando a Orteconte pede uma revisão, que segue `ROTINA.md`. Limites em `tools/validar.py`.
- **Nenhum agente de IA roda sozinho**, a pedido da Orteconte (26/12/2026). Não religue a rotina na nuvem nem crie outra sem novo pedido.

## Identidade visual: Orteconte Contabilidade
- Cores oficiais nos tokens do começo de `index.html`: principal `#1F6EA9`, títulos e faixa `#17557F`, auxiliar `#0F6E8C`, superfície `#EAF4FB`, cinzas e âmbar. Não crie cor fora dos tokens.
- Âmbar é só para atenção: "Em discussão", "Previsto" e prazo.
- `logo-orteconte.png` é o símbolo oficial: não redesenhe nem deforme; mínimo de 32 px de altura; branco apenas sobre a faixa azul.
- Só tema claro. Títulos em Poppins (a letra das circulares da casa) e texto na letra do sistema.
- Texto pequeno nunca em `#6B7B8C` nem `#598BC8` (contraste insuficiente).
- O ícone (porcentagem com a cruz da saúde no lugar do primeiro círculo) foi redesenhado a pedido em 27/12/2026: não troque sem novo pedido. O desenho é `icon.svg`; ao mudar, gere de novo os três PNG (sem transparência) e aumente o `?v=` em `index.html` e `manifest.webmanifest`.

## Telas enxutas (pedido de 27/12/2026)
- À vista ficam só etiqueta, data e título; o resto abre ao tocar (`dobra()`). Toda seção diz em uma linha o que é (`secao()`).
- Etiqueta colorida é notícia analisada pela Orteconte. Sem etiqueta, veio direto da fonte.
- Os grupos do guia (`ASSUNTOS`) e os textos do cartão de siglas e etiquetas (`SITUACOES` e `SIGLAS`) ficam no começo do script de `index.html`.

## Movimento e vidro (pedido de 27/12/2026: como no iPhone)
- O que o dedo move usa `mola()`; as demais transições usam a curva `--curva`. Toda animação pode ser interrompida e respeita "Reduzir movimento".
- Alto da tela no iPhone: desde o iOS 26, e com mais força no 27, o sistema cobre o topo do app instalado com uma névoa que vai até uns 43 pt abaixo da barra de status. Para ela não aparecer, `.topo` fica grudado, opaco e de ponta a ponta, a etiqueta `status-bar-style` nunca é `black-translucent` e o `background-color` do `body` é o azul do topo (quem pinta o fundo claro é a imagem). A etiqueta fica gravada no ícone: nos instalados antes de 27/12/2026 a névoa continua lá, azul sobre azul, e por isso `--alto` desce a marca. Isso só aparece no app instalado pelo Safari, nunca no navegador do computador.
- Vidro só no que flutua: barra de baixo, botão de atualizar, gota do puxão e aviso. O texto da barra precisa de contraste de 4,5:1 até por cima da faixa azul.

## Antes de publicar
`python tools/test_radar.py`, `python tools/validar.py` (depois de uma revisão de conteúdo) e `python tools/test_app.py` (telas e gestos; pede `pip install playwright` e usa o Edge). Para ver localmente: `python -m http.server 8765`. Confira em 375, 768 e 1280 px, e gere um PDF na aba Circular.
