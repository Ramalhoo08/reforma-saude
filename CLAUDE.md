# App Reforma Tributária da Orteconte Contabilidade

Site estático publicado pelo GitHub Pages (branch `main`, raiz) em https://ramalhoo08.github.io/reforma-saude/ e instalado na tela de início do iPhone. O repositório é público: nunca coloque dados de clientes aqui.

## Como funciona
- `index.html`: o app inteiro (HTML, CSS e JavaScript puros, sem dependências).
- `data/painel.json` (o que vale hoje), `data/dossie.json` (guia por tema) e `data/boletins.json` (novidades). Regras de conteúdo em `ROTINA.md`; limites em `tools/validar.py`.
- Uma rotina do Claude na nuvem segue `ROTINA.md` e publica direto na `main`.
- `tools/radar.py` roda no GitHub Actions e grava manchetes na branch `radar`. O app lê `manchetes.json` dessa branch.

## Identidade visual: Orteconte Contabilidade
- Cores oficiais nos tokens do começo de `index.html`: principal `#1F6EA9`, títulos e faixa `#17557F`, auxiliar `#0F6E8C`, superfície `#EAF4FB`, cinzas e âmbar. Não crie cor fora dos tokens.
- Âmbar é só para atenção: "Em discussão", "Previsto" e prazo.
- `logo-orteconte.png` é o símbolo oficial: não redesenhe nem deforme; mínimo de 32 px de altura; branco apenas sobre a faixa azul.
- Só tema claro. Títulos em Poppins (a letra das circulares da casa) e texto na letra do sistema.
- Texto pequeno nunca em `#6B7B8C` nem `#598BC8` (contraste insuficiente).
- O ícone (estetoscópio sobre documento) foi aprovado em 19/10/2026: não troque sem pedido.

## Antes de publicar
`python tools/test_radar.py` e `python tools/validar.py`. Para ver localmente: `python -m http.server 8765`. Confira em 375, 768 e 1280 px.
