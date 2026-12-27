// Circular MED em PDF, montada no próprio aparelho, no layout das circulares da Orteconte.
// As medidas são as do modelo original, em que a página tem 1200 px de largura: px() e pt() convertem.
const px = n => n * 0.175, pt = n => n * 0.4961;
const AZUL = "#2C5F9A", AZUL_CLARO = "#4A7FBF", BORDA = "#DCE5EF", TEXTO = "#1E2A36";

// Versões fixas e conferidas pelo hash: se o arquivo mudar no servidor, o navegador recusa
const JSPDF = ["https://cdnjs.cloudflare.com/ajax/libs/jspdf/4.2.1/jspdf.umd.min.js", "sha384-qovJwSBbRDPP5cEjCp8S0UP66wrvnjaa60XMOGzTNanrThcrGfXfnZkvgY8N1KT3"];
const LETRAS = {
  300: "sha384-JNzI5keKzkt4rrQAxrcBFDmgYA4Q1yfRVgEjIJE7DhTuhajvzVhJWCizbgEbvXgX",
  400: "sha384-UYmaJln8rxv1PVabO73cA5xvvKFvVblyvbcCVu/5VMRWDGO+ZYTD5hIB7GghNDZv",
  600: "sha384-zW2G+9FMXYSubnwWUEVJDIHE2Y9VThiB7HJCRTB2Nk+lxEN/gOYkX9FskpB7sEoX",
  700: "sha384-NuxSs301otozKemumzIdZX2wgrxYiD2HpRZYlM2zuLHSRwjaqrc9yDu1IYaE5vnI"
};

const biblioteca = () => window.jspdf ? Promise.resolve() : new Promise((ok, erro) => {
  const s = document.createElement("script");
  [s.src, s.integrity] = JSPDF; s.crossOrigin = "anonymous"; s.onload = ok;
  s.onerror = () => { s.remove(); erro(new Error("biblioteca do PDF")) };
  document.head.append(s);
});
async function letra([peso, integrity]) {
  const r = await fetch(`https://cdn.jsdelivr.net/fontsource/fonts/poppins@5.2.7/latin-${peso}-normal.ttf`, { integrity });
  if (!r.ok) throw new Error("letra " + peso);
  return ["p" + peso, btoa(String.fromCharCode(...new Uint8Array(await r.arrayBuffer())))];
}
async function faixa() { // degradê, logo em branco e contorno da etiqueta
  const c = document.createElement("canvas"), g = c.getContext("2d"), logo = new Image();
  logo.src = "logo-orteconte.png"; await logo.decode();
  const l = 100 * logo.naturalWidth / logo.naturalHeight, b = document.createElement("canvas"), gb = b.getContext("2d");
  b.width = l; b.height = 100;
  gb.drawImage(logo, 0, 0, l, 100); gb.globalCompositeOperation = "source-in"; gb.fillStyle = "#FFF"; gb.fillRect(0, 0, l, 100);
  c.width = 2400; c.height = 452;
  const cor = g.createLinearGradient(0, 14, 2400, 438);
  cor.addColorStop(0, "#2C5F9A"); cor.addColorStop(.55, "#3F78B8"); cor.addColorStop(1, "#5A8FCC");
  g.fillStyle = cor; g.fillRect(0, 0, 2400, 452); g.drawImage(b, 1200 - l / 2, 32);
  if (g.roundRect) { g.beginPath(); g.roundRect(1980, 46, 354, 66, 33); g.fillStyle = "rgb(255 255 255 / .14)"; g.fill(); g.lineWidth = 4; g.strokeStyle = "rgb(255 255 255 / .45)"; g.stroke() }
  return c.toDataURL("image/jpeg", .95);
}

// A letra do PDF só tem os caracteres do português: o resto (emoji, símbolos raros) sai
const limpa = t => String(t ?? "").replace(/[\u2010\u2011\u2212]/g, "-").replace(/[\u00A0\u2000-\u200A\u202F\t]/g, " ").replace(/\r/g, "")
  .replace(/[^\n\x20-\x7E\u00A1-\u00AC\u00AE-\u00FF\u2013\u2014\u2018-\u201E\u2022\u2026\u20AC\u2122]/g, "").replace(/ {2,}/g, " ").trim();
const br = iso => iso.split("-").reverse().join("/");

/** itens: [{titulo, etiqueta, mudou, impacto, acao, prazo, fontes: [{nome, url}]}]; agenda: [{data, eventos: []}]. Devolve { arquivo, paginas }. */
export async function montarCircular({ numero, data, para, resumo, itens, agenda, atencao }) {
  const [fundo, letras] = await Promise.all([faixa(), Promise.all(Object.entries(LETRAS).map(letra)), biblioteca()]);
  const doc = new window.jspdf.jsPDF({ unit: "mm", format: "a4", compress: true });
  for (const [nome, b64] of letras) { doc.addFileToVFS(nome + ".ttf", b64); doc.addFont(nome + ".ttf", nome, "normal") }
  doc.setProperties({ title: `Circular MED nº ${numero}`, subject: "Reforma Tributária", author: "Orteconte Contabilidade" });
  doc.setLanguage("pt-BR"); doc.setLineWidth(px(1));

  const M = px(56), L = 210 - 2 * M, FIM = 297 - 16, LINHA = px(23.25), T = pt(15.5);
  let y = 0, secoes = 0;
  const pagina = () => { doc.addPage(); y = 12 };
  const cabe = h => { if (y + h > FIM) pagina() };

  // Uma linha de texto centrada na altura h a partir de y0
  function linha(texto, x, y0, h, letra, tam, cor, { align, charSpace = 0 } = {}) {
    doc.setFont(letra).setFontSize(tam).setTextColor(cor);
    if (align === "center") x -= (doc.getTextWidth(texto) + charSpace * (texto.length - 1)) / 2; // a biblioteca erra a conta do espaço entre as letras
    doc.text(texto, x, y0 + h / 2 + tam * .3528 * .35, { charSpace });
  }
  // Quebra trechos [texto, letra] em linhas de [texto, letra, x]: permite negrito no meio da frase
  function quebra(trechos, largura) {
    const linhas = [[]]; let x = 0;
    const nova = () => { linhas.push([]); x = 0 };
    const poe = (p, letra) => { const l = linhas[linhas.length - 1], u = l[l.length - 1]; if (u && u[1] === letra) u[0] += p; else l.push([p, letra, x]); x += doc.getTextWidth(p) };
    for (const [texto, letra] of trechos) {
      doc.setFont(letra).setFontSize(T);
      for (let p of texto.split(/(\n| +)/)) {
        if (p === "\n") { nova(); continue }
        if (!p || (!x && !p.trim())) continue;
        if (x && p.trim() && x + doc.getTextWidth(p) > largura) nova();
        while (doc.getTextWidth(p) > largura) { // endereço comprido: quebra no meio
          let n = p.length; while (doc.getTextWidth(p.slice(0, n)) > largura) n--;
          poe(p.slice(0, n), letra); nova(); p = p.slice(n);
        }
        poe(p, letra);
      }
    }
    return linhas;
  }
  const escreve = (linhas, x, y0) => linhas.forEach((l, i) => l.forEach(([t, letra, dx]) => linha(t, x + dx, y0 + i * LINHA, LINHA, letra, T, TEXTO)));

  function secao(titulo, seguinte) { // seguinte: altura mínima que precisa ficar junto do título
    cabe(px(56) + seguinte);
    if (y > 12) y += px(16);
    doc.setFillColor(AZUL).roundedRect(M, y, px(32), px(32), px(6), px(6), "F");
    linha(String(++secoes), M + px(16), y, px(32), "p700", pt(16), "#FFFFFF", { align: "center" });
    linha(titulo, M + px(44), y, px(32), "p700", pt(21), AZUL);
    y += px(40);
  }
  // Célula: { trechos, etiqueta }. A primeira coluna tem fundo; a linha nunca se parte entre páginas
  function tabela(colunas, linhas) {
    const topo = () => {
      doc.setFillColor(AZUL).rect(M, y, L, px(36), "F");
      let x = M; for (const [nome, l] of colunas) { linha(nome, x + px(12), y, px(36), "p700", pt(13.5), "#FFFFFF", { charSpace: px(1.2) }); x += l }
      y += px(36);
    };
    const prontas = linhas.map(celulas => {
      const c = celulas.map((cel, i) => ({ ...cel, linhas: quebra(cel.trechos, colunas[i][1] - px(24)) }));
      return { c, h: Math.max(...c.map(k => k.linhas.length * LINHA + (k.etiqueta ? px(26) : 0))) + px(16) };
    });
    return { altura: px(36) + prontas[0].h, desenha() {
      topo();
      for (const { c, h } of prontas) {
        if (y + h > FIM) { pagina(); topo() }
        doc.setFillColor("#F5F8FC").rect(M, y, colunas[0][1], h, "F");
        doc.setDrawColor(BORDA).rect(M, y, L, h);
        let x = M + px(12);
        c.forEach((k, i) => {
          escreve(k.linhas, x, y + px(8));
          if (k.etiqueta) {
            const ey = y + px(12) + k.linhas.length * LINHA; doc.setFont("p700").setFontSize(pt(11));
            const l = doc.getTextWidth(k.etiqueta) + px(k.etiqueta.length + 13);
            doc.setFillColor("#FDF4E0").setDrawColor("#F5D9A0").roundedRect(x, ey, l, px(19), px(4), px(4), "FD");
            linha(k.etiqueta, x + px(7), ey, px(19), "p700", pt(11), "#9A5B00", { charSpace: px(1) });
          }
          x += colunas[i][1];
        });
        y += h;
      }
    } };
  }

  // Cabeçalho e quadro de dados
  doc.addImage(fundo, "JPEG", 0, 0, 210, px(226));
  const meio = { align: "center" };
  linha("CIRCULAR MED", px(1078.5), px(23), px(33), "p700", pt(12.5), "#FFFFFF", { ...meio, charSpace: px(2.5) });
  linha("ORTECONTE CONTABILIDADE", 105, px(68), px(19.5), "p600", pt(13), "#FFFFFF", { ...meio, charSpace: px(4) });
  linha("Reforma Tributária", 105, px(95.5), px(60), "p700", pt(40), "#FFFFFF", meio);
  linha(`Boletim nº ${numero}: novidades para os clientes de serviços médicos`, 105, px(157.5), px(28.5), "p300", pt(19), "#FFFFFF", meio);
  y = px(214);
  doc.setFillColor("#FFFFFF").setDrawColor(BORDA).roundedRect(M, y, L, px(68), px(14), px(14), "FD");
  [["DATA", br(data)], ["EDIÇÃO", "Nº " + numero], ["DESTINATÁRIOS", limpa(para)]].forEach(([nome, valor], i) => {
    const x = M + L * i / 3.4;
    if (i) doc.line(x, y, x, y + px(68));
    linha(nome, x + px(22), y + px(12), px(18.75), "p700", pt(12.5), AZUL_CLARO, { charSpace: px(1.5) });
    doc.setFont("p400").setFontSize(T); // texto comprido diminui para caber: nada é cortado
    linha(valor, x + px(22), y + px(30.75), px(23.25), "p400", T * Math.min(1, (L / 3.4 * (i === 2 ? 1.4 : 1) - px(44)) / doc.getTextWidth(valor)), TEXTO);
  });
  y += px(70);

  const texto = quebra([[limpa(resumo), "p400"]], L);
  secao("RESUMO DO DIA", Math.min(texto.length, 4) * LINHA);
  for (const l of texto) { cabe(LINHA); escreve([l], M, y); y += LINHA }

  const assuntos = tabela([["ASSUNTO", L * .21], ["O QUE MUDOU E IMPACTO", L * .51], ["O QUE FAZER", L * .28]], itens.map(i => [
    { trechos: [[limpa(i.titulo), "p600"]], etiqueta: limpa(i.etiqueta).toUpperCase() },
    { trechos: [[limpa(i.mudou), "p400"], ...(limpa(i.impacto) ? [["\n", "p400"], ["Impacto:", "p700"], [" " + limpa(i.impacto), "p400"]] : [])] },
    { trechos: [[limpa(i.acao) || "Para conhecimento.", "p400"], ...(i.prazo ? [["\n", "p400"], ["Prazo:", "p700"], [" " + br(i.prazo), "p400"]] : [])] }
  ]));
  secao("O QUE MUDOU?", assuntos.altura); assuntos.desenha();

  const fontes = [...new Map(itens.flatMap(i => i.fontes).map(f => [f.url, f])).values()];
  if (fontes.length) {
    const blocos = fontes.map(f => ({ url: f.url, linhas: quebra([[`${limpa(f.nome)}: ${f.url}`, "p400"]], L - px(56)) }));
    const h = blocos.reduce((s, b) => s + b.linhas.length * LINHA + px(4), px(24));
    secao("FONTES", h < FIM - 12 - px(56) ? h : px(60));
    if (y + h <= FIM) doc.setDrawColor(BORDA).roundedRect(M, y, L, h, px(12), px(12));
    y += px(14);
    for (const b of blocos) {
      const hb = b.linhas.length * LINHA; cabe(hb);
      doc.setFillColor(AZUL_CLARO).circle(M + px(22.5), y + LINHA / 2, px(4.5), "F");
      escreve(b.linhas, M + px(38), y); doc.link(M + px(38), y, L - px(56), hb, { url: b.url });
      y += hb + px(4);
    }
    y += px(10);
  }
  if (agenda.length) {
    const prazos = tabela([["DATA", L * .21], ["EVENTO", L * .79]], agenda.map(a => [{ trechos: [[br(a.data), "p600"]] }, { trechos: [[a.eventos.map(limpa).join("\n"), "p400"]] }]));
    secao("PRÓXIMOS PRAZOS", prazos.altura); prazos.desenha();
  }

  const nota = quebra([["Atenção:", "p700"], [" " + limpa(atencao), "p400"]], L - px(40)), hn = nota.length * LINHA + px(20);
  cabe(hn + px(14)); y += px(14);
  doc.setFillColor(AZUL_CLARO).roundedRect(M, y, px(20), hn, px(8), px(8), "F");
  doc.setFillColor("#EEF4FC").roundedRect(M + px(8), y, L - px(8), hn, px(6), px(6), "F");
  escreve(nota, M + px(24), y + px(10));

  const paginas = doc.getNumberOfPages();
  for (let i = 1; i <= paginas; i++) {
    doc.setPage(i);
    linha(`Circular MED · Página ${i} de ${paginas} · Documento interno de uso exclusivo · Orteconte Contabilidade`, 105, 286, 4, "p400", 5.6, "#3A4A5A", meio);
  }
  return { paginas, arquivo: new File([doc.output("blob")], `Circular MED ${String(numero).replace(/[^\w.-]/g, "-")} - ${data}.pdf`, { type: "application/pdf" }) };
}
