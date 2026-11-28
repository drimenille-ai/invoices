#!/usr/bin/env python3
"""Gera o portal HTML do treinamento a partir dos arquivos Markdown das trilhas."""
import html
import json
import re
import sys
from pathlib import Path

import markdown

ROOT = Path(sys.argv[1])          # .../treinamento-imigracao
OUT = ROOT / "portal"
OUT.mkdir(exist_ok=True)
(OUT / "v").mkdir(exist_ok=True)
(OUT / "t").mkdir(exist_ok=True)

TRILHAS = {
    1: ("Status de não-imigrante dentro dos EUA", "trilha-01-status-nao-imigrante"),
    2: ("Visto T e Visto U", "trilha-02-vistos-t-e-u"),
    3: ("VAWA e SIJS", "trilha-03-vawa-e-sijs"),
    4: ("Green card familiar, casamento e K-1", "trilha-04-green-card-familiar"),
    5: ("EB-1A e EB-2 NIW", "trilha-05-eb1a-e-eb2-niw"),
    6: ("EB-3, O-1, L-1 e E-2", "trilha-06-eb3-o1-l1-e2"),
    7: ("Cidadania, divórcio e traduções", "trilha-07-cidadania-divorcio-traducoes"),
    8: ("Fora do escopo do PM e referrals", "trilha-08-fora-do-escopo-e-referrals"),
}
# Processos que a Dri indicou como os mais trabalhados (palavras-chave no título)
CHAVE = ["extens", "mudança de status", "visto t", "visto u", "divórcio", "niw", "eb-1a", "eb-3"]

TAGS = [
    (r"\[(CONFIRMADO[^\]]*)\]", "ok"),
    (r"\[(REGRA OFICIAL[^\]]*)\]", "pm"),
    (r"\[(PRÁTICA DE MERCADO[^\]]*)\]", "mk"),
    (r"\[(FONTE DIFERENTE DO PM[^\]]*)\]", "src"),
    (r"\[(LEVAR AO ADVOGADO[^\]]*)\]", "adv"),
    (r"\[(PREENCHER[^\]]*)\]", "fill"),
    (r"\[(CONFERIR[^\]]*)\]", "chk"),
]

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800'
         '&family=Barlow:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">')

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#121110);--ink:light-dark(#151413,#f2eee7);--mute:light-dark(#5d5850,#b4ada2);--line:light-dark(#e3ded5,#2f2c28);--soft:light-dark(#f6f3ee,#1b1917);--gold:#f2b005;--gold-ink:light-dark(#8a6200,#f6c64a);--black:light-dark(#151413,#f2eee7);--pm:light-dark(#0b5c3b,#6fd3a2);--pmb:light-dark(#e3f4ea,#12291e);--chk:light-dark(#8a4b00,#ffc074);--chkb:light-dark(#fff1d6,#2e2210);--src:light-dark(#234e8c,#9cc2ff);--srcb:light-dark(#e6eefb,#16233a);--adv:light-dark(#9b1c1c,#ff9b9b);--advb:light-dark(#fde8e8,#351616);--mk:light-dark(#5b4a8a,#c6b6ff);--mkb:light-dark(#efeafb,#231d38)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.6 Barlow,"Segoe UI",Arial,sans-serif;overflow-x:clip}
a{color:inherit}
.band{padding-block:clamp(24px,4vw,56px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
.wrap{max-width:1240px;margin:0 auto}
.disp{font-family:"Barlow Condensed","Arial Narrow",Arial,sans-serif;font-weight:800;letter-spacing:-.01em;line-height:1.02}
.scroll{overflow-x:auto;margin:1em 0}
table{border-collapse:collapse;width:100%;font-size:15px}
th,td{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--line)}
th{font-weight:700;border-bottom:2px solid var(--ink)}
.tag{display:inline-block;font-size:12.5px;font-weight:700;line-height:1.3;padding:1px 7px;border-radius:4px;white-space:nowrap;vertical-align:1px}
.tag.pm{color:var(--pm);background:var(--pmb)}
.tag.ok{color:var(--pm);background:var(--pmb);border:1px solid currentColor;white-space:normal}
.tag.chk{color:var(--chk);background:var(--chkb)}
.tag.src{color:var(--src);background:var(--srcb);white-space:normal}
.tag.adv{color:var(--adv);background:var(--advb)}
.tag.mk{color:var(--mk);background:var(--mkb)}
.tag.fill{color:var(--chk);background:var(--chkb);white-space:normal;border:1px dashed currentColor}
.notice{border-left:6px solid var(--gold);background:var(--soft);padding:12px 16px;margin:0 0 1.2em;font-size:15px}
.topbar{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;justify-content:space-between;border-top:8px solid var(--black)}
.brand{font-family:"Barlow Condensed",Arial,sans-serif;font-weight:800;font-size:20px;letter-spacing:.02em}
.brand b{color:var(--gold-ink)}
@media(max-width:600px){table{font-size:13px}th,td{padding:6px 5px}}
"""

INDEX_CSS = """
/* VOICE everyday: aprendizado interno de equipe, firme e organizado
   IDEA um mapa de linhas de metrô: cada trilha é uma linha, cada vídeo uma estação
   PICTURE o mapa das 8 trilhas ocupando a largura, estações clicáveis, processos-chave em dourado
   COLOUR branco, tinta preta, dourado da marca Total Help, cinzas quentes
   TYPE Barlow Condensed 800 + Barlow
   LAYOUT laptop: título e números no topo, mapa largo embaixo; celular: título, números, linhas empilhadas */
.hero{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:24px 48px;align-items:end;padding-top:28px}
.hero h1{font-size:clamp(38px,5.4vw,60px);margin:0 0 10px}
.hero p{margin:0;max-width:62ch;color:var(--mute);font-size:17px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(7.5em,1fr));gap:12px}
.stat{border-top:3px solid var(--black);padding-top:6px}
.stat .n{font-family:"Barlow Condensed",Arial,sans-serif;font-weight:800;font-size:clamp(34px,4vw,46px);line-height:1}
.stat .l{font-size:14px;color:var(--mute)}
.stat.gold{border-color:var(--gold)}
.map{margin-top:28px;border-top:2px solid var(--black)}
.line{display:grid;grid-template-columns:minmax(0,240px) minmax(0,1fr);gap:8px 28px;padding:16px 0;border-bottom:1px solid var(--line);align-items:center}
.lname{display:flex;gap:12px;align-items:center;text-decoration:none}
.lnum{flex:none;width:44px;height:44px;border-radius:50%;background:var(--black);color:var(--bg);display:grid;place-items:center;font-family:"Barlow Condensed",Arial,sans-serif;font-weight:800;font-size:24px}
.ltxt{font-weight:700;line-height:1.2}
.ltxt small{display:block;font-weight:500;color:var(--mute);font-size:13.5px}
.stations{position:relative;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:10px}
.stations::before{content:"";position:absolute;left:10px;right:10px;top:10px;height:6px;border-radius:3px;background:var(--black)}
.st{position:relative;text-decoration:none;display:block;padding-top:30px;font-size:14px;line-height:1.25}
.st::before{content:"";position:absolute;left:0;top:0;width:26px;height:26px;border-radius:50%;background:var(--bg);border:5px solid var(--black)}
.st.key::before{background:var(--gold);border-color:var(--black)}
.st b{display:block;font-family:"Barlow Condensed",Arial,sans-serif;font-size:17px}
.st span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.st em{font-style:normal;color:var(--mute);font-size:13px}
.st:hover span,.st:focus-visible span{text-decoration:underline}
.pubcards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-top:22px}
.pubcard{display:flex;flex-direction:column;gap:6px;text-decoration:none;border:2px solid var(--black);padding:16px 18px;background:var(--bg)}
.pubcard:first-child{background:var(--gold);color:#151413;border-color:var(--gold)}
.pubcard strong{font-size:clamp(28px,3.2vw,36px)}
.pubcard .pk{font-size:13px;font-weight:700}
.pubcard em{font-style:normal;font-weight:700;margin-top:auto}
.pubcard:hover em{text-decoration:underline}
@media(max-width:720px){.pubcards{grid-template-columns:minmax(0,1fr)}}
.legend{display:flex;flex-wrap:wrap;gap:6px 20px;margin-top:14px;font-size:14px;color:var(--mute)}
.legend i{display:inline-block;width:14px;height:14px;border-radius:50%;border:3px solid var(--black);vertical-align:-2px;margin-right:6px}
.legend i.k{background:var(--gold)}
.goldband{background:var(--gold);color:#151413}
.goldband h2,.cols h2,.ref h2{font-size:clamp(28px,3.4vw,38px);margin:0 0 12px}
.cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px 48px}
.cols ul{margin:0;padding-left:1.1em}
.cols li{margin:.3em 0}
.taglist{display:grid;grid-template-columns:repeat(auto-fit,minmax(16em,1fr));gap:10px 28px;margin:0;padding:0;list-style:none}
.taglist li{font-size:15px}
.ref{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:24px 48px}
.reminder{background:var(--gold);color:#151413;padding:12px 16px;font-weight:600;margin:0 0 12px}
footer{color:var(--mute);font-size:14px;border-top:1px solid var(--line)}
@media(max-width:860px){.hero,.ref{grid-template-columns:minmax(0,1fr)}}
@media(max-width:720px){.line{grid-template-columns:minmax(0,1fr)}.stations{grid-auto-flow:row;grid-auto-columns:auto;gap:4px;padding-left:4px}.stations::before{left:15px;right:auto;top:8px;bottom:8px;width:6px;height:auto}.st{padding:4px 0 4px 40px;min-height:34px}.st::before{top:4px;left:2px}.st span{-webkit-line-clamp:3}.cols{grid-template-columns:minmax(0,1fr)}}
"""

VIDEO_CSS = """
.vhead{border-bottom:2px solid var(--black);padding-bottom:18px}
.crumbs{font-size:14px;color:var(--mute);display:flex;flex-wrap:wrap;gap:4px 14px}
.vhead h1{font-size:clamp(32px,4.6vw,52px);margin:10px 0 12px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{border:1px solid var(--line);border-radius:999px;padding:3px 12px;font-size:14px;background:var(--soft)}
.chip.k{background:var(--gold);color:#151413;border-color:var(--gold);font-weight:700}
.doc{max-width:820px;margin:0 auto}
.doc h1{display:none}
.doc h2{font-family:"Barlow Condensed",Arial,sans-serif;font-weight:800;font-size:32px;line-height:1.1;margin:1.6em 0 .4em;padding-top:.5em;border-top:3px solid var(--black)}
.doc h3{font-size:19px;margin:1.4em 0 .3em}
.doc blockquote{margin:1em 0;border-left:6px solid var(--gold);background:var(--soft);padding:10px 16px}
.doc blockquote p{margin:.3em 0}
.doc p.fala{border-left:4px solid var(--gold);padding:2px 0 2px 16px;font-size:17px}
.doc p.tela{background:var(--soft);border:1px solid var(--line);border-radius:6px;padding:10px 14px;font-size:15px}
.doc code{font-size:.9em;background:var(--soft);padding:1px 4px;border-radius:3px}
.doc pre{background:var(--soft);padding:12px;border-radius:6px;overflow-x:auto}
.doc li{margin:.25em 0}
.doc details{border:1px solid var(--line);border-radius:6px;padding:8px 14px;margin:1em 0}
.pager{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;max-width:820px;margin:32px auto 0}
.pager a{display:block;border:2px solid var(--black);padding:12px 14px;text-decoration:none;font-weight:600}
.pager a small{display:block;color:var(--mute);font-weight:500}
.pager a.next{text-align:right;grid-column:2}
@media(max-width:600px){.pager{grid-template-columns:minmax(0,1fr)}.pager a.next{grid-column:1}}
"""


def tagify(h):
    for pat, cls in TAGS:
        h = re.sub(pat, lambda m: f'<span class="tag {cls}">{m.group(1)}</span>', h)
    return h


def md_to_html(text):
    text = re.sub(r"^([^|\n].*)\n(\|)", r"\1\n\n\2", text, flags=re.M)
    text = re.sub(r"^(\s*)[-*] \[ \] ", r"\1- ☐ ", text, flags=re.M)
    text = re.sub(r"^(\s*)[-*] \[[xX]\] ", r"\1- ☑ ", text, flags=re.M)
    h = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "nl2br"])
    h = re.sub(r"<table>", '<div class="scroll"><table>', h)
    h = re.sub(r"</table>", "</table></div>", h)
    h = re.sub(r"<p><strong>Fala:</strong>", '<p class="fala"><strong>Fala:</strong>', h)
    h = re.sub(r"<p><strong>Na tela:</strong>", '<p class="tela"><strong>Na tela:</strong>', h)
    return tagify(h)


def narration_words(text):
    m = re.search(r"^## Roteiro.*?$(.*?)^## ", text, flags=re.M | re.S)
    block = m.group(1) if m else text
    falas = re.findall(r"\*\*Fala:\*\*(.*?)(?=\n\*\*Na tela|\n###|\Z)", block, flags=re.S)
    return sum(len(f.split()) for f in falas)


def is_key(title):
    t = title.lower()
    return any(k in t for k in CHAVE)


def page(title, body, extra_css, head_extra=""):
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            f'<title>{html.escape(title)}</title>{FONTS}<style>{CSS}{extra_css}</style>{head_extra}</head>'
            f'<body>{body}</body></html>')


videos, tracks = [], {}
for n, (nome, pasta) in TRILHAS.items():
    d = ROOT / pasta
    if not d.exists():
        print("FALTANDO:", pasta)
        continue
    readme = d / "README.md"
    tracks[n] = {"nome": nome, "pasta": pasta, "readme": readme.read_text() if readme.exists() else ""}
    files = sorted(d.glob("video-*.md"), key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r"[.\-]", p.stem.split("-", 1)[1])][:2])
    for f in files:
        t = f.read_text()
        h1 = re.search(r"^# (.+)$", t, flags=re.M)
        full = h1.group(1).strip() if h1 else f.stem
        mnum = re.match(r"V[íi]deo\s+([\d.]+)\s*[—–-]\s*(.+)", full)
        num, titulo = (mnum.group(1), mnum.group(2)) if mnum else (f.stem, full)
        dur = re.search(r"Dura[çc][ãa]o estimada:\**\s*~?\s*(\d+)", t)
        base = re.search(r"Base no Policy Manual:\**\s*(.+)", t)
        w = narration_words(t)
        videos.append({"trilha": n, "num": num, "titulo": titulo, "md": t, "src": f,
                       "dur": int(dur.group(1)) if dur else round(w / 130),
                       "words": w, "base": base.group(1).strip() if base else "",
                       "key": is_key(titulo), "slug": f.stem,
                       "conferir": len(re.findall(r"\[CONFERIR", t)) + len(re.findall(r"^- \[ \]", t.split("Pontos a conferir")[-1], flags=re.M)) * 0,
                       "preencher": len(re.findall(r"\[PREENCHER", t))})

# ---------- páginas de vídeo ----------
for i, v in enumerate(videos):
    prev_v = videos[i - 1] if i > 0 else None
    next_v = videos[i + 1] if i + 1 < len(videos) else None
    tn = tracks[v["trilha"]]["nome"]
    chips = [f'<span class="chip">{v["dur"]} min</span>',
             f'<span class="chip">~{v["words"]} palavras de narração</span>',
             '<span class="chip">Comercial · Prep Work &amp; Case</span>']
    if v["key"]:
        chips.insert(0, '<span class="chip k">Processo-chave</span>')
    pager = ""
    if prev_v:
        pager += f'<a href="{prev_v["slug"]}.html"><small>← Anterior · {prev_v["num"]}</small>{html.escape(prev_v["titulo"])}</a>'
    if next_v:
        pager += f'<a class="next" href="{next_v["slug"]}.html"><small>Próximo · {next_v["num"]} →</small>{html.escape(next_v["titulo"])}</a>'
    body = f'''
<div class="band topbar"><span class="brand">TOTAL HELP <b>· Treinamento interno</b></span><a href="../index.html">← Mapa do treinamento</a></div>
<header class="band" style="padding-top:8px"><div class="wrap vhead">
<div class="crumbs"><a href="../t/trilha-{v["trilha"]}.html">Trilha {v["trilha"]} · {html.escape(tn)}</a><a href="../com/{v["slug"]}.html">Ficha Comercial →</a><a href="../case/{v["slug"]}.html">Ficha Prep Work &amp; Case →</a></div>
<h1 class="disp">{v["num"]} · {html.escape(v["titulo"])}</h1>
<div class="chips">{"".join(chips)}</div></div></header>
<main class="band" style="padding-top:0"><article class="doc">{md_to_html(v["md"])}</article>
<nav class="pager">{pager}</nav></main>
<footer class="band"><div class="wrap">Material interno da Total Help Immigration Support. Não é aconselhamento jurídico. Versão 1, a conferir no USCIS Policy Manual antes da gravação.</div></footer>'''
    (OUT / "v" / f'{v["slug"]}.html').write_text(page(f'{v["num"]} {v["titulo"]}', body, VIDEO_CSS))

# ---------- páginas de trilha ----------
for n, tr in tracks.items():
    vs = [v for v in videos if v["trilha"] == n]
    lista = "".join(f'<li><a href="../v/{v["slug"]}.html"><b>{v["num"]}</b> {html.escape(v["titulo"])}</a> · {v["dur"]} min</li>' for v in vs)
    body = f'''
<div class="band topbar"><span class="brand">TOTAL HELP <b>· Treinamento interno</b></span><a href="../index.html">← Mapa do treinamento</a></div>
<header class="band" style="padding-top:8px"><div class="wrap vhead"><h1 class="disp">Trilha {n} · {html.escape(tr["nome"])}</h1>
<div class="chips"><span class="chip">{len(vs)} vídeos</span><span class="chip">{sum(v["dur"] for v in vs)} min no total</span></div></div></header>
<main class="band" style="padding-top:0"><article class="doc"><h2>Vídeos</h2><ol style="list-style:none;padding:0">{lista}</ol>{md_to_html(tr["readme"])}</article></main>'''
    (OUT / "t" / f"trilha-{n}.html").write_text(page(f"Trilha {n} {tr['nome']}", body, VIDEO_CSS))

# ---------- dados para o índice ----------
summary = {
    "videos": len(videos),
    "minutos": sum(v["dur"] for v in videos),
    "conferir": sum(v["conferir"] for v in videos),
    "preencher": sum(v["preencher"] for v in videos),
    "lista": [{k: v[k] for k in ("trilha", "num", "titulo", "dur", "words", "key", "slug")} for v in videos],
}
(OUT / "_resumo.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
print(json.dumps({k: summary[k] for k in ("videos", "minutos", "conferir", "preencher")}))
for v in videos:
    flag = "" if 10 <= v["dur"] <= 15 else "  <-- DURAÇÃO FORA DE 10-15"
    wflag = "" if 1200 <= v["words"] <= 2000 else "  <-- PALAVRAS"
    print(f'{v["num"]:>5} {v["dur"]:>3}min {v["words"]:>5}w key={int(v["key"])} {v["titulo"][:60]}{flag}{wflag}')


# ---------- separação por público ----------
COM_ORDER = ["Critérios", "Mapa", "Checklist de triagem", "Ficha de triagem", "Comparativo", "Tempo", "Taxas",
             "Riscos", "Para o Comercial", "Glossário", "Quiz"]
CASE_ORDER = ["Critérios", "Mapa", "Checklist de documentos", "Checklist de triagem", "Ficha de triagem",
              "Para Prep Work", "Taxas", "Tempo", "Riscos", "Glossário", "Quiz"]
PUB = {
  "com": {"nome": "Comercial", "arq": "guia-comercial.md", "ordem": COM_ORDER,
          "desc": "O que é cada processo, triagem do cliente, caminhos possíveis, prazos, taxas, riscos para comunicar e o que dizer (e não dizer).",
          "seq": ["1.1", "8.3", "8.1", "8.2", "1.2", "1.3", "2.1", "2.2", "2.3", "2.4", "5.1", "5.2", "6.1", "7.3"]},
  "case": {"nome": "Prep Work & Case", "arq": "guia-prep-work-case.md", "ordem": CASE_ORDER,
           "desc": "Critérios a provar, checklist de documentos, pontos de atenção na montagem, taxas e forma de pagamento, prazos e causas de RFE.",
           "seq": ["1.1", "7.4", "1.2", "1.3", "2.1", "2.2", "2.3", "2.4", "5.1", "5.2", "6.1", "7.3"]},
}
AVISO_FICHA = ("> ⚠️ Material interno, versão 1. Conteúdo do USCIS Policy Manual ainda **não conferido na fonte**, "
               "com verificação parcial em 28/11/2026. Itens [CONFERIR NO PM] devem ser validados antes do uso. Não é aconselhamento jurídico.")

def secoes(md):
    out = {}
    m = re.search(r"^## Objetivos do vídeo\s*$(.*?)^## ", md, flags=re.M | re.S)
    if m: out["__obj"] = m.group(1).strip()
    apoio = md.split("## Material de apoio", 1)[-1]
    partes = re.split(r"^### ", apoio, flags=re.M)[1:]
    for p_ in partes:
        tit, _, corpo = p_.partition("\n")
        out[tit.strip()] = corpo.strip()
    return out

def ficha_md(v, pub):
    sx = secoes(v["md"]); usados = set(); blocos = []
    for chave in PUB[pub]["ordem"]:
        for tit, corpo in sx.items():
            if tit.startswith(chave) and tit not in usados:
                if pub == "com" and tit.startswith("Checklist de documentos"): continue
                usados.add(tit); blocos.append(f"### {tit}\n\n{corpo}")
    obj = sx.get("__obj", "")
    head = f"## {v['num']} · {v['titulo']}\n\n**Vídeo:** {v['num']} ({v['dur']} min)\n\n"
    if obj: head += "**O que você vai aprender:**\n\n" + obj + "\n\n"
    return head + "\n\n".join(blocos)

def ordem_pub(pub):
    seq = PUB[pub]["seq"]; nums = [v["num"] for v in videos]
    return [next(v for v in videos if v["num"] == n) for n in seq if n in nums] + \
           [v for v in videos if v["num"] not in seq]

(ROOT / "por-publico").mkdir(exist_ok=True)
for pub, cfg in PUB.items():
    (OUT / pub).mkdir(exist_ok=True)
    vs = ordem_pub(pub)
    # documento consolidado (markdown)
    doc = [f"# Guia de consulta: {cfg['nome']}\n", AVISO_FICHA, "",
           f"{cfg['desc']}\n",
           "Cada processo tem um vídeo no treinamento. Assista ao vídeo e use este guia no dia a dia. "
           "A ordem abaixo começa pelos fundamentos e pelos processos-chave.\n",
           "## Ordem de estudo\n"]
    doc += [f"{i}. **{v['num']}** {v['titulo']} ({v['dur']} min)" for i, v in enumerate(vs, 1)]
    doc.append("")
    for v in vs:
        doc.append(ficha_md(v, pub)); doc.append("\n---\n")
    (ROOT / "por-publico" / cfg["arq"]).write_text("\n".join(doc))
    # páginas do portal
    for i, v in enumerate(vs):
        prev_v = vs[i - 1] if i > 0 else None; next_v = vs[i + 1] if i + 1 < len(vs) else None
        pager = ""
        if prev_v: pager += f'<a href="{prev_v["slug"]}.html"><small>← Anterior · {prev_v["num"]}</small>{html.escape(prev_v["titulo"])}</a>'
        if next_v: pager += f'<a class="next" href="{next_v["slug"]}.html"><small>Próximo · {next_v["num"]} →</small>{html.escape(next_v["titulo"])}</a>'
        corpo = ficha_md(v, pub).split("\n", 1)[1]
        body = f'''
<div class="band topbar"><span class="brand">TOTAL HELP <b>· {cfg["nome"]}</b></span><a href="../{pub}.html">← Trilha {cfg["nome"]}</a></div>
<header class="band" style="padding-top:8px"><div class="wrap vhead">
<div class="crumbs"><a href="../{pub}.html">Guia {cfg["nome"]}</a><a href="../v/{v["slug"]}.html">Abrir o vídeo completo (roteiro) →</a></div>
<h1 class="disp">{v["num"]} · {html.escape(v["titulo"])}</h1>
<div class="chips"><span class="chip k">{cfg["nome"]}</span><span class="chip">Vídeo de {v["dur"]} min</span></div></div></header>
<main class="band" style="padding-top:0"><article class="doc">{md_to_html(AVISO_FICHA + chr(10) + chr(10) + corpo)}</article>
<nav class="pager">{pager}</nav></main>'''
        (OUT / pub / f'{v["slug"]}.html').write_text(page(f'{cfg["nome"]} {v["num"]}', body, VIDEO_CSS))
    lista = "".join(f'<li><a href="{pub}/{v["slug"]}.html"><b>{v["num"]}</b> {html.escape(v["titulo"])}</a> · {v["dur"]} min'
                    f'{" · <strong>processo-chave</strong>" if v["key"] else ""}</li>' for v in vs)
    body = f'''
<div class="band topbar"><span class="brand">TOTAL HELP <b>· Treinamento interno</b></span><a href="index.html">← Mapa do treinamento</a></div>
<header class="band" style="padding-top:8px"><div class="wrap vhead"><h1 class="disp">Trilha {cfg["nome"]}</h1>
<p style="max-width:70ch;color:var(--mute);margin:0 0 12px">{cfg["desc"]}</p>
<div class="chips"><span class="chip">{len(vs)} processos</span><span class="chip">Vídeos: os mesmos do mapa</span></div></div></header>
<main class="band" style="padding-top:0"><article class="doc">{md_to_html(AVISO_FICHA)}
<h2>Ordem de estudo</h2><p>Assista ao vídeo de cada processo e use a ficha {cfg["nome"]} no dia a dia. A ordem começa pelos fundamentos e pelos processos-chave.</p>
<ol>{lista}</ol></article></main>'''
    (OUT / f"{pub}.html").write_text(page(f"Trilha {cfg['nome']}", body, VIDEO_CSS))

CARDS = ('<div class="pubcards">' + "".join(
    f'<a class="pubcard" href="{pub}.html"><span class="pk">Trilha por público</span><strong class="disp">{cfg["nome"]}</strong>'
    f'<span>{cfg["desc"]}</span><em>Abrir a trilha →</em></a>' for pub, cfg in PUB.items()) + "</div>")
print("publicos ok")

# ---------- índice (página principal do artifact) ----------
guia = (ROOT / "_guia-instrutores.md").read_text()
sec7 = re.search(r"^## 7\..*?$(.*?)^## 8\.", guia, flags=re.M | re.S).group(1)
sec8 = re.search(r"^## 8\..*?$(.*?)^## 9\.", guia, flags=re.M | re.S).group(1)
sec7 = re.sub(r"^\[FONTE DIFERENTE.*?$\n", "", sec7, flags=re.M)
sec7 = re.sub(r"^> ⚠️ \*\*Lembrete obrigatório:\*\*.*?$\n", "", sec7, flags=re.M)
sec7 = re.sub(r"^Valores de referência.*?$\n", "", sec7, flags=re.M)
sec7 = re.sub(r"^\*\*Formulários sem valor.*$", "Formulários sem valor nesta tabela (I-601, I-601A, I-212, I-290B, N-336, N-600 etc.): consultar o G-1055. Nos vídeos, eles aparecem como [PREENCHER].", sec7, flags=re.M)
sec8 = """[FONTE DIFERENTE DO PM: USCIS Processing Times – egov.uscis.gov/processing-times]

**Dados informados pela Dri** (consulta oficial na semana de 23 a 28/11/2026):

| Pedido | Tempo informado |
|---|---|
| I-539 – Extensão de turista (B-1/B-2) | ~9 meses em 80% dos casos |
| I-539 – Mudança de status (ex.: B-2 → F-1) | ~9 meses em 80% dos casos |
| EB-1A | ~29 meses |
| EB-2 NIW | ~30 meses |

EB-1A e EB-2 NIW: confirmar a qual formulário (I-140 ou I-485) e a qual centro de serviço o dado se refere.

**Demais pedidos:** consultar egov.uscis.gov/processing-times e registrar formulário, categoria, centro de serviço, data da consulta e percentil (80% dos casos). Nos vídeos, esses pontos estão marcados [PREENCHER].

**Premium, prazo de decisão do USCIS** [CONFERIR]: I-140 para EB-1A, EB-2 sem NIW e EB-3: 15 dias úteis · I-140 para EB-2 NIW e EB-1C: 45 dias úteis · I-129 para O-1, L-1 e E: 15 dias úteis · I-539 para F/J/M: 30 dias. O premium acelera só aquele formulário, e não o I-485 nem a fila do Visa Bulletin.

**Prazo é estimativa, não promessa.** Um RFE alonga a contagem."""

rows = []
for n, tr in tracks.items():
    vs = [v for v in videos if v["trilha"] == n]
    sts = "".join(
        f'<a class="st{" key" if v["key"] else ""}" href="v/{v["slug"]}.html"><b>{v["num"]}</b>'
        f'<span>{html.escape(v["titulo"])}</span><em>{v["dur"]} min</em></a>' for v in vs)
    rows.append(f'<div class="line"><a class="lname" href="t/trilha-{n}.html"><span class="lnum">{n}</span>'
                f'<span class="ltxt">{html.escape(tr["nome"])}<small>Instrutor(a) da Trilha {n} · {len(vs)} vídeos</small></span></a>'
                f'<div class="stations">{sts}</div></div>')

horas = summary["minutos"] / 60
index = f'''<title>Treinamento Total Help</title>
<meta name="claude:viewport-fit-sides" content="cover">
{FONTS}
<style>{CSS}{INDEX_CSS}</style>
<div class="band topbar"><span class="brand">TOTAL HELP <b>· Immigration Support</b></span><span style="color:var(--mute);font-size:14px">Uso interno · Comercial e Prep Work &amp; Case</span></div>
<section class="band" style="padding-top:0"><div class="wrap">
<div class="hero">
<div><h1 class="disp">Treinamento de processos imigratórios</h1>
<p>Roteiros de vídeo de 10 a 15 minutos, com elegibilidade, checklist de documentos, prazos, taxas e riscos de cada serviço da Total Help. Cada estação do mapa abre um vídeo.</p></div>
<div class="stats">
<div class="stat"><div class="n">8</div><div class="l">trilhas, uma por instrutor(a)</div></div>
<div class="stat"><div class="n">{summary["videos"]}</div><div class="l">vídeos</div></div>
<div class="stat"><div class="n">~{horas:.1f}h</div><div class="l">de conteúdo gravado</div></div>
<div class="stat gold"><div class="n">{summary["conferir"]}</div><div class="l">marcações [CONFERIR] a validar no PM antes de gravar</div></div>
</div></div>
<p class="notice" style="margin-top:22px"><strong>Versão 1, não verificada na fonte.</strong> O site do USCIS bloqueou o acesso automatizado. Por isso o conteúdo foi escrito a partir do conhecimento sobre o USCIS Policy Manual (até meados de 2026). Cada ponto marcado <span class="tag chk">CONFERIR NO PM</span> precisa ser validado no Policy Manual antes da gravação. Uma <a href="verificacao.html"><strong>verificação parcial</strong></a> foi feita em 28/11/2026 com a página de atualizações do Policy Manual (atualizada até 08/05/2026): os itens confirmados aparecem com o rótulo <span class="tag ok">CONFIRMADO NA PÁGINA DE ATUALIZAÇÕES DO PM</span>. Material interno, que não é aconselhamento jurídico.</p>
{CARDS}
<div class="map">{"".join(rows)}</div>
<div class="legend"><span><i class="k"></i>Processo-chave (os mais trabalhados pela Total Help)</span><span><i></i>Demais serviços</span></div>
</div></section>

<section class="band goldband"><div class="wrap cols">
<div><h2 class="disp">Para o Comercial</h2><ul>
<li>Assista primeiro ao vídeo 1.1 (fundamentos) e ao 8.3 (código do comercial).</li>
<li>Use as tabelas “Diga / Não diga” de cada vídeo nas ligações.</li>
<li>Prazo é estimativa, nunca promessa. Taxa sempre vem com o lembrete de que pode mudar sem aviso.</li>
<li>Diante de dúvida estratégica, a resposta é: “vou levar ao advogado e retorno”.</li></ul></div>
<div><h2 class="disp">Para Prep Work &amp; Case</h2><ul>
<li>Monte o pacote pelo checklist de documentos de cada vídeo.</li>
<li>Os blocos “Pontos de atenção na montagem” trazem as causas comuns de RFE.</li>
<li>Traduções seguem o vídeo 7.4. Taxas e prazos são confirmados no dia do envio.</li>
<li>Situações marcadas <span class="tag adv">LEVAR AO ADVOGADO</span> param o pacote até haver orientação.</li></ul></div>
</div></section>

<section class="band"><div class="wrap">
<h2 class="disp" style="font-size:clamp(28px,3.4vw,38px);margin:0 0 12px">Como ler os rótulos</h2>
<ul class="taglist">
<li><span class="tag pm">REGRA OFICIAL – PM</span> O que o USCIS Policy Manual estabelece.</li>
<li><span class="tag mk">PRÁTICA DE MERCADO</span> Experiência operacional, que não é regra oficial.</li>
<li><span class="tag chk">CONFERIR NO PM</span> Validar na fonte antes de gravar.</li>
<li><span class="tag src">FONTE DIFERENTE DO PM</span> Taxas, prazos, SEVIS ou regra consular.</li>
<li><span class="tag adv">LEVAR AO ADVOGADO</span> Comercial e prep work não decidem; escalar.</li>
<li><span class="tag ok">CONFIRMADO NA PÁGINA DE ATUALIZAÇÕES DO PM</span> Confirmado no PDF de atualizações do PM.</li>
<li><span class="tag fill">PREENCHER</span> Dado a consultar no site oficial e completar.</li>
</ul></div></section>

<section class="band" style="background:var(--soft)"><div class="wrap ref">
<div><h2 class="disp">Taxas de referência</h2>
<p class="reminder">⚠️ Os valores das taxas de imigração e da taxa SEVIS podem ser alterados sem aviso prévio. Antes de informar o cliente ou enviar qualquer pagamento, confirme o valor atual no site oficial do USCIS (Formulário G-1055 – Fee Schedule) e, no caso da SEVIS, no site oficial do SEVP/ICE.<br>Desde 28/10/2025, o USCIS só aceita pagamento eletrônico (cartão ou débito em conta pelo G-1650). Pagamento em papel só com isenção (G-1651).</p>
<p style="font-size:14px;color:var(--mute);margin:0">Fonte diferente do PM: tabela do USCIS em vigor desde 01/04/2024 (G-1055) e taxa SEVIS do ICE/SEVP. Valores não conferidos no site nesta versão.</p>
{md_to_html(sec7)}</div>
<div><h2 class="disp">Tempos de processamento</h2>{md_to_html(sec8)}</div>
</div></section>

<footer class="band"><div class="wrap">Total Help Immigration Support · material de treinamento interno · versão 1, de novembro de 2026. Fonte de conteúdo: USCIS Policy Manual, ainda não conferido na fonte. Não é aconselhamento jurídico.</div></footer>
'''
(OUT / "index.html").write_text(index)
print("index ok")

# ---------- página de verificação ----------
ver = (ROOT / "verificacao-pm.md").read_text()
body = f'''
<div class="band topbar"><span class="brand">TOTAL HELP <b>· Treinamento interno</b></span><a href="index.html">← Mapa do treinamento</a></div>
<main class="band"><article class="doc" style="max-width:1100px">{md_to_html(ver).replace("<h1>","<h1 style='display:block' class='disp'>")}</article></main>'''
(OUT / "verificacao.html").write_text(page("Verificação no Policy Manual", body, VIDEO_CSS))
print("verificacao ok")
