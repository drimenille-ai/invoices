#!/usr/bin/env python3
"""Gera o Manual do Comercial (HTML para impressão) a partir dos roteiros das trilhas.

Uso: python3 _gerar_pdf_comercial.py <pasta treinamento-imigracao> <saida.html>
O PDF é gerado depois, com o Chromium (Playwright), a partir do HTML.
"""
import html
import re
import sys
from pathlib import Path

import markdown

ROOT = Path(sys.argv[1])
SAIDA = Path(sys.argv[2])

TRILHAS = [
    (1, "Status de não-imigrante dentro dos EUA", "trilha-01-status-nao-imigrante"),
    (2, "Visto T e Visto U", "trilha-02-vistos-t-e-u"),
    (3, "VAWA e SIJS", "trilha-03-vawa-e-sijs"),
    (4, "Green card familiar, casamento e K-1", "trilha-04-green-card-familiar"),
    (5, "EB-1A e EB-2 NIW", "trilha-05-eb1a-e-eb2-niw"),
    (6, "EB-3, O-1, L-1 e E-2", "trilha-06-eb3-o1-l1-e2"),
    (7, "Cidadania, divórcio e traduções", "trilha-07-cidadania-divorcio-traducoes"),
    (8, "Fora do escopo do PM e referrals", "trilha-08-fora-do-escopo-e-referrals"),
]
CHAVE = ["extens", "mudança de status", "visto t", "visto u", "divórcio", "niw", "eb-1a", "eb-3"]
SEQ = ["1.1", "8.3", "8.1", "8.2", "1.2", "1.3", "2.1", "2.2", "2.3", "2.4", "5.1", "5.2", "6.1", "7.3"]
COM_ORDER = [("Critérios", "Triagem: quem pode"), ("Mapa", None), ("Checklist de triagem", None),
             ("Ficha de triagem", None), ("Comparativo", None), ("Tempo", None), ("Taxas", None),
             ("Riscos", "Riscos para comunicar ao cliente"), ("Para o Comercial", None), ("Glossário", None)]
TAGS = [
    (r"\[(CONFIRMADO[^\]]*)\]", "ok"), (r"\[(REGRA OFICIAL[^\]]*)\]", "pm"),
    (r"\[(PRÁTICA DE MERCADO[^\]]*)\]", "mk"), (r"\[(FONTE DIFERENTE DO PM[^\]]*)\]", "src"),
    (r"\[(LEVAR AO ADVOGADO[^\]]*)\]", "adv"), (r"\[(PREENCHER[^\]]*)\]", "fill"), (r"\[(CONFERIR[^\]]*)\]", "chk"),
]
DESPEDIDA = re.compile(r"obrigad|até a próxima|até o próximo|até já|bons estudos|nos vemos", re.I)


def sem_video(t):
    t = re.sub(r"\bvídeos\b", "módulos", t)
    t = re.sub(r"\bvídeo\b", "módulo", t)
    t = re.sub(r"\bVídeos\b", "Módulos", t)
    t = re.sub(r"\bVídeo\b", "Módulo", t)
    t = re.sub(r"\bassistir ao\b", "ler o", t)
    return t


def md(text):
    text = re.sub(r"^([^|\n].*)\n(\|)", r"\1\n\n\2", text, flags=re.M)
    text = re.sub(r"^(\s*)[-*] \[ \] ", r"\1- ☐ ", text, flags=re.M)
    text = re.sub(r"^(\s*)[-*] \[[xX]\] ", r"\1- ☑ ", text, flags=re.M)
    h = markdown.markdown(text, extensions=["tables", "sane_lists", "nl2br"])
    for pat, cls in TAGS:
        h = re.sub(pat, lambda m: f'<span class="tag {cls}">{m.group(1)}</span>', h)
    return h


def secoes(t):
    out = {}
    m = re.search(r"^## Objetivos do vídeo\s*$(.*?)^## ", t, flags=re.M | re.S)
    if m:
        out["__obj"] = m.group(1).strip()
    for p in re.split(r"^### ", t.split("## Material de apoio", 1)[-1], flags=re.M)[1:]:
        tit, _, corpo = p.partition("\n")
        out[tit.strip()] = corpo.strip()
    return out


def explicacao(t):
    rot = re.search(r"^## Roteiro.*?$(.*?)^## Material de apoio", t, flags=re.M | re.S)
    blocos = re.findall(r"^### \[[^\]]*\]\s*(.+?)\s*$\n(.*?)(?=^### |\Z)", rot.group(1) if rot else "", flags=re.M | re.S)
    out = []
    for tit, corpo in blocos:
        if tit.lower().startswith("abertura"):
            continue
        f = re.search(r"\*\*Fala:\*\*\s*(.*?)(?=\n\*\*Na tela|\Z)", corpo, flags=re.S)
        if not f:
            continue
        fala = f.group(1).strip().strip('"“”').strip()
        if tit.lower().startswith("encerramento"):
            tit = "Resumo"
            frases = re.split(r"(?<=[.!?])\s+", fala)
            fala = " ".join(x for x in frases if not DESPEDIDA.search(x))
        out.append((tit, fala))
    return out


def quiz(corpo):
    itens = re.split(r"^\s*\d+\.\s+", corpo, flags=re.M)[1:]
    qs, rs = [], []
    for it in itens:
        q, sep, r = it.partition("**Resposta:**")
        if not sep:
            q, sep, r = it.partition("**Gabarito:**")
        qs.append(q.strip())
        rs.append(r.strip() if sep else "(ver o módulo)")
    return qs, rs


# ---------- carregar ----------
modulos = []
for n, nome, pasta in TRILHAS:
    for f in sorted((ROOT / pasta).glob("video-*.md"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.stem)[:2]]):
        t = f.read_text()
        h1 = re.search(r"^# (.+)$", t, flags=re.M).group(1)
        mm = re.match(r"V[íi]deo\s+([\d.]+)\s*[—–-]\s*(.+)", h1)
        num, titulo = mm.group(1), mm.group(2)
        modulos.append({"trilha": n, "num": num, "titulo": titulo, "t": t,
                        "key": any(k in titulo.lower() for k in CHAVE), "id": "m" + num.replace(".", "-")})

# ---------- montar HTML ----------
partes, gabarito = [], []
for n, nome, _ in TRILHAS:
    ms = [m for m in modulos if m["trilha"] == n]
    partes.append(f'<section class="trilha" id="t{n}"><div class="tnum">Trilha {n}</div><h1>{html.escape(nome)}</h1>'
                  f'<ol class="tlist">' + "".join(f'<li><a href="#{m["id"]}">{m["num"]} · {html.escape(m["titulo"])}</a>'
                  f'{" <span class=keyb>processo-chave</span>" if m["key"] else ""}</li>' for m in ms) + "</ol></section>")
    for m in ms:
        sx = secoes(m["t"])
        h = [f'<section class="mod" id="{m["id"]}"><div class="mhead"><span class="mnum">Módulo {m["num"]}</span>'
             f'{"<span class=keyb>Processo-chave</span>" if m["key"] else ""}</div><h2>{html.escape(m["titulo"])}</h2>']
        if "__obj" in sx:
            h.append('<div class="obj"><h3>O que você vai aprender</h3>' + md(sem_video(sx["__obj"])) + "</div>")
        h.append('<h3 class="sec">Explicação</h3>')
        for tit, fala in explicacao(m["t"]):
            h.append(f"<h4>{html.escape(tit)}</h4>" + md(sem_video(fala)))
        usados = set()
        for chave, rotulo in COM_ORDER:
            for tit, corpo in sx.items():
                if tit.startswith(chave) and tit not in usados:
                    usados.add(tit)
                    h.append(f'<h3 class="sec">{html.escape(rotulo or tit)}</h3>' + md(sem_video(corpo)))
        qk = next((k for k in sx if k.startswith("Quiz")), None)
        if qk:
            qs, rs = quiz(sx[qk])
            h.append('<h3 class="sec">Exercícios</h3><ol class="quiz">' + "".join(f"<li>{md(sem_video(q))}</li>" for q in qs) +
                     f'</ol><p class="hint">Respostas no gabarito, no final do manual (Módulo {m["num"]}).</p>')
            gabarito.append(f'<h4>Módulo {m["num"]} · {html.escape(m["titulo"])}</h4><ol>' +
                            "".join(f"<li>{md(sem_video(r))}</li>" for r in rs) + "</ol>")
        h.append("</section>")
        partes.append("".join(h))

guia = (ROOT / "_guia-instrutores.md").read_text()
sec7 = re.search(r"^## 7\..*?$(.*?)^## 8\.", guia, flags=re.M | re.S).group(1)
sec7 = re.sub(r"^\[FONTE DIFERENTE.*?$\n|^Valores de referência.*?$\n|^\*\*Formulários sem valor.*$", "", sec7, flags=re.M)
ver = (ROOT / "verificacao-pm.md").read_text()
mud = re.search(r"^## 1\..*?$(.*?)^## 2\.", ver, flags=re.M | re.S).group(1)

seq_mods = [next(m for m in modulos if m["num"] == s) for s in SEQ] + [m for m in modulos if m["num"] not in SEQ]
sumario = "".join(f'<li><a href="#t{n}"><b>Trilha {n}</b> · {html.escape(nome)}</a><ul>' +
                  "".join(f'<li><a href="#{m["id"]}">{m["num"]} · {html.escape(m["titulo"])}</a></li>' for m in modulos if m["trilha"] == n) +
                  "</ul></li>" for n, nome, _ in TRILHAS)

CSS = """
@page{size:Letter;margin:16mm 15mm 18mm}
*{box-sizing:border-box}
body{font-family:Inter,"DejaVu Sans",Arial,sans-serif;font-size:10.2pt;line-height:1.5;color:#161514;margin:0}
h1,h2,h3,h4{font-family:"Inter Display",Inter,Arial,sans-serif;line-height:1.15;color:#111}
a{color:inherit;text-decoration:none}
.capa{height:245mm;display:flex;flex-direction:column;justify-content:space-between;page-break-after:always}
.capa .topo{border-top:10px solid #151413;padding-top:10mm;font-weight:800;letter-spacing:.02em}
.capa .topo b{color:#8a6200}
.capa .bloco{background:#f2b005;padding:14mm 12mm;margin:0}
.capa h1{font-size:40pt;margin:0 0 4mm;font-weight:900;letter-spacing:-.02em}
.capa p{font-size:13pt;margin:0;max-width:150mm}
.capa .rodape{font-size:9.5pt;color:#555}
.aviso{border-left:5px solid #f2b005;background:#f6f3ee;padding:3mm 5mm;margin:4mm 0;font-size:9.5pt}
.pag{page-break-before:always}
.trilha{page-break-before:always;padding-top:30mm}
.trilha .tnum{font-weight:800;color:#8a6200;font-size:12pt}
.trilha h1{font-size:30pt;margin:2mm 0 8mm;border-bottom:4px solid #151413;padding-bottom:4mm}
.tlist{font-size:12pt;line-height:1.9}
.mod{page-break-before:always}
.mhead{display:flex;gap:4mm;align-items:center;border-top:6px solid #151413;padding-top:3mm}
.mnum{font-weight:800;font-size:11pt}
.keyb{background:#f2b005;color:#151413;font-weight:700;font-size:8.5pt;padding:.5mm 2.5mm;border-radius:2mm}
.mod h2{font-size:21pt;margin:2mm 0 4mm}
.obj{background:#f6f3ee;padding:2mm 5mm;margin-bottom:3mm}
.obj h3{margin:2mm 0 1mm;font-size:11pt}
h3.sec{font-size:13.5pt;margin:6mm 0 2mm;padding-top:2mm;border-top:2px solid #151413}
h4{font-size:10.8pt;margin:4mm 0 1mm}
p{margin:1.5mm 0}
ul,ol{margin:1.5mm 0;padding-left:6mm}
li{margin:.8mm 0}
table{border-collapse:collapse;width:100%;font-size:8.8pt;margin:2mm 0;page-break-inside:auto}
tr{page-break-inside:avoid}
th,td{text-align:left;vertical-align:top;padding:1.5mm 2mm;border-bottom:.6pt solid #d9d3c9}
th{border-bottom:1.4pt solid #151413}
blockquote{margin:2mm 0;border-left:4px solid #f2b005;background:#f6f3ee;padding:1mm 4mm}
.tag{font-size:7.6pt;font-weight:700;padding:.2mm 1.4mm;border-radius:1mm;white-space:nowrap}
.tag.pm{color:#0b5c3b;background:#e3f4ea}.tag.ok{color:#0b5c3b;background:#e3f4ea;border:.5pt solid #0b5c3b;white-space:normal}
.tag.chk{color:#8a4b00;background:#fff1d6}.tag.src{color:#234e8c;background:#e6eefb;white-space:normal}
.tag.adv{color:#9b1c1c;background:#fde8e8}.tag.mk{color:#5b4a8a;background:#efeafb}
.tag.fill{color:#8a4b00;background:#fff1d6;border:.5pt dashed #8a4b00;white-space:normal}
.quiz li{margin:2mm 0}
.hint{font-size:9pt;color:#555;font-style:italic}
.sumario ul{list-style:none;padding-left:5mm;font-size:9.6pt}
.sumario>ul{padding-left:0}
.sumario>ul>li{margin:2.5mm 0;font-size:11pt}
.cols{columns:2;column-gap:10mm}
.reminder{background:#f2b005;padding:3mm 4mm;font-weight:600;margin:2mm 0}
"""

doc = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Manual do Comercial · Total Help</title><style>{CSS}</style></head><body>
<div class="capa"><div class="topo">TOTAL HELP <b>· Immigration Support</b></div>
<div class="bloco"><h1>Manual do Comercial</h1><p>Treinamento de processos imigratórios para a equipe comercial: o que é cada serviço, triagem do cliente, prazos, taxas, riscos e o que dizer.</p></div>
<div class="rodape">Versão 1 · 28/11/2026 · {len(modulos)} módulos em 8 trilhas · Uso interno. Não é aconselhamento jurídico.</div></div>

<section class="pag"><h1 style="font-size:24pt">Antes de começar</h1>
<div class="aviso"><strong>Versão 1, não verificada na fonte.</strong> O conteúdo foi escrito a partir do conhecimento sobre o USCIS Policy Manual (até meados de 2026), porque o site do USCIS bloqueou o acesso automatizado. Em 28/11/2026 foi feita uma verificação parcial com a página de atualizações do Policy Manual (atualizada até 08/05/2026). Pontos marcados <span class="tag chk">CONFERIR NO PM</span> ainda precisam ser validados. Material interno, que não é aconselhamento jurídico.</div>
<h3 class="sec">Código do Comercial</h3>
<ol><li><strong>Não prometer aprovação nem prazo.</strong> RFE, NOID e negativa existem, e prazo é estimativa.</li>
<li><strong>Taxa sempre com o lembrete.</strong> Os valores podem ser alterados sem aviso prévio; confirmar no site oficial antes de qualquer pagamento.</li>
<li><strong>Separar regra oficial de prática de mercado.</strong></li>
<li><strong>Usar "vou levar ao advogado".</strong> "Essa é uma decisão estratégica; vou levar ao advogado e retorno com a orientação."</li></ol>
<h3 class="sec">Como usar este manual</h3>
<p>Cada processo é um <strong>módulo</strong>, com a mesma estrutura: o que você vai aprender, a explicação, a triagem (quem pode), os caminhos possíveis, prazos, taxas, riscos para comunicar, a tabela "Diga / Não diga" e exercícios. As respostas dos exercícios estão no <a href="#gabarito"><strong>gabarito</strong></a>, no final. A tabela de taxas, os prazos e as mudanças recentes do Policy Manual estão nos <a href="#apendices"><strong>apêndices</strong></a>.</p>
<h3 class="sec">Como ler os rótulos</h3>
<ul><li><span class="tag pm">REGRA OFICIAL – PM</span> O que o USCIS Policy Manual estabelece.</li>
<li><span class="tag ok">CONFIRMADO NA PÁGINA DE ATUALIZAÇÕES DO PM</span> Confirmado na verificação parcial.</li>
<li><span class="tag mk">PRÁTICA DE MERCADO</span> Experiência operacional, que não é regra oficial.</li>
<li><span class="tag chk">CONFERIR NO PM</span> Ainda a validar na fonte.</li>
<li><span class="tag src">FONTE DIFERENTE DO PM</span> Taxas, prazos, SEVIS ou regra consular.</li>
<li><span class="tag adv">LEVAR AO ADVOGADO</span> O comercial não decide; escalar.</li>
<li><span class="tag fill">PREENCHER</span> Dado a consultar no site oficial.</li></ul>
<h3 class="sec">Ordem de estudo sugerida</h3>
<p>Comece pelos fundamentos e pelo código do comercial, depois a triagem e os encaminhamentos, e então os processos-chave.</p>
<ol class="cols">{"".join(f'<li><a href="#{m["id"]}">{m["num"]} · {html.escape(m["titulo"])}</a></li>' for m in seq_mods)}</ol></section>

<section class="pag sumario"><h1 style="font-size:24pt">Sumário</h1><ul>{sumario}
<li><a href="#apendices"><b>Apêndices</b> · Taxas, prazos e mudanças recentes</a></li><li><a href="#gabarito"><b>Gabarito</b> dos exercícios</a></li></ul></section>

{"".join(partes)}

<section class="pag" id="apendices"><h1 style="font-size:24pt">Apêndice A · Taxas de referência</h1>
<p class="reminder">⚠️ Os valores das taxas de imigração e da taxa SEVIS podem ser alterados sem aviso prévio. Antes de informar o cliente ou enviar qualquer pagamento, confirme o valor atual no site oficial do USCIS (Formulário G-1055 – Fee Schedule) e, no caso da SEVIS, no site oficial do SEVP/ICE.</p>
<p style="font-size:9pt">Fonte diferente do PM: tabela do USCIS em vigor desde 01/04/2024 (G-1055) e taxa SEVIS do ICE/SEVP. Valores não conferidos no site nesta versão.</p>
{md(sec7)}
<h1 style="font-size:20pt;margin-top:8mm">Apêndice B · Tempos de processamento</h1>
{md('''**Dados informados pela Dri** (consulta oficial em egov.uscis.gov, semana de 23 a 28/11/2026):

| Pedido | Tempo informado |
|---|---|
| I-539 – Extensão de turista (B-1/B-2) | ~9 meses em 80% dos casos |
| I-539 – Mudança de status (ex.: B-2 → F-1) | ~9 meses em 80% dos casos |
| EB-1A | ~29 meses |
| EB-2 NIW | ~30 meses |

EB-1A e EB-2 NIW: confirmar a qual formulário (I-140 ou I-485) e a qual centro de serviço o dado se refere. Demais pedidos: consultar egov.uscis.gov/processing-times no dia. **Prazo é estimativa, não promessa.** Um RFE alonga a contagem.''')}
</section>
<section class="pag"><h1 style="font-size:24pt">Apêndice C · Mudanças recentes no Policy Manual</h1>
<p>Resultado da verificação parcial de 28/11/2026, feita com a página de atualizações do Policy Manual (atualizada até 08/05/2026).</p>
{md(sem_video(mud))}</section>
<section class="pag" id="gabarito"><h1 style="font-size:24pt">Gabarito dos exercícios</h1>{"".join(gabarito)}</section>
</body></html>"""
SAIDA.write_text(doc)
print("modulos:", len(modulos), "| gabaritos:", len(gabarito), "| palavras aprox.:", len(re.sub(r"<[^>]+>", " ", doc).split()))
