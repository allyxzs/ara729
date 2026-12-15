"""Planta baixa da casa-infra: cômodos coloridos pela pior severidade,
clique inspeciona os achados daquele cômodo."""

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 729 Auditor de Infra — planta baixa</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:Georgia,'Times New Roman',serif;
background:#e8dfc8;color:#2e2a1e;min-height:100vh;
background-image:linear-gradient(#00000010 1px,transparent 1px),linear-gradient(90deg,#00000010 1px,transparent 1px);
background-size:28px 28px}
.folha{max-width:1020px;margin:0 auto;padding:26px 18px 42px}
h1{font-size:30px;margin:0}h1 small{display:block;font-size:15px;color:#6b6248;font-style:italic;margin-top:4px}
.selo{display:inline-block;border:3px double #8a2e22;color:#8a2e22;border-radius:6px;
padding:6px 14px;font-weight:bold;transform:rotate(-3deg);margin-top:14px;background:#f6ecd2aa}
.planta{display:grid;grid-template-columns:repeat(3,1fr);gap:0;margin-top:20px;
border:8px solid #2e2a1e;background:#f8f2de;box-shadow:0 16px 30px #0004}
@media(max-width:760px){.planta{grid-template-columns:repeat(2,1fr)}}
.comodo{border:3px solid #2e2a1e;min-height:158px;padding:14px;cursor:pointer;position:relative;
text-align:left;font:inherit;color:inherit;width:100%}
.comodo::after{content:"";position:absolute;right:10px;bottom:10px;width:44px;height:44px;
border-right:3px solid #2e2a1e;border-bottom:3px solid #2e2a1e;border-radius:0 0 44px 0;opacity:.45}
.comodo h3{margin:0;font-size:17px;letter-spacing:1px;text-transform:uppercase}
.comodo .n{font-size:34px;font-weight:bold;margin:8px 0 2px}
.comodo .d{font-size:13.5px;color:#57503a}
.ok{background:#dce8cf}.baixa{background:#f2e4b8}.media{background:#f5cf9a}
.alta{background:#f0b49a}.critica{background:#e58f7d}
.inspecao{background:#fffdf4;border:2px solid #2e2a1e;padding:18px 20px;margin-top:20px;
white-space:pre-wrap;font-size:15px;line-height:1.6;box-shadow:6px 6px 0 #2e2a1e33}
textarea{width:100%;min-height:120px;font-family:ui-monospace,monospace;font-size:12.5px;
background:#fffdf4;border:2px solid #2e2a1e;padding:10px;color:#2e2a1e}
button.acao{margin-top:10px;padding:11px 22px;font:inherit;font-size:16px;cursor:pointer;
background:#2e2a1e;color:#f6ecd2;border:none}
footer{color:#6b6248;font-size:13px;text-align:center;margin-top:24px}
</style></head><body><div class="folha">
<h1>ARA 729 · Auditor de Infra<small>planta baixa — inspeção cômodo a cômodo do seu Terraform e docker-compose</small></h1>
<div class="selo" id="selo">inspecionando…</div>
<div class="planta" id="planta"></div>
<div class="inspecao" id="inspecao">Carregando a demo…</div>
<section style="margin-top:22px"><h2 style="font-size:18px">Inspecionar outra planta</h2>
<textarea id="iac" placeholder='resource "aws_s3_bucket" "x" { acl = "public-read" }  — ou cole um docker-compose.yml'></textarea>
<button class="acao" id="auditar">Inspecionar</button></section>
<footer>Local e privado · 127.0.0.1:7290 · segredos sempre mascarados · nada sai desta máquina</footer>
</div>
<script>
const $=id=>document.getElementById(id);
const COMODOS=['Rede','Dados','Identidade','Computação','Segredos','Governança'];
const ORDEM={critica:4,alta:3,media:2,baixa:1};
let atual=null;
function mostrar(r){
  atual=r;
  const sev=r.por_severidade;
  $('selo').textContent='PONTUAÇÃO '+r.pontuacao+'/100 · '+r.total_achados+' achados · '+r.recursos+' recursos';
  $('planta').innerHTML=COMODOS.map(comodo=>{
    const achados=r.achados.filter(a=>a.comodo===comodo);
    const pior=achados.reduce((p,a)=>Math.max(p,ORDEM[a.severidade]||0),0);
    const classe=['ok','baixa','media','alta','critica'][pior];
    const rotulo=achados.length?achados.length+' achado(s)':'sem achados';
    return '<button class="comodo '+classe+'" data-comodo="'+comodo+'"><h3>'+comodo+'</h3>'+
      '<div class="n">'+achados.length+'</div><div class="d">'+rotulo+' — clique para inspecionar</div></button>';
  }).join('');
  document.querySelectorAll('.comodo').forEach(b=>b.addEventListener('click',()=>{
    const achados=r.achados.filter(a=>a.comodo===b.dataset.comodo);
    $('inspecao').textContent=achados.length?achados.map(a=>
      '['+a.severidade.toUpperCase()+'] '+a.recurso+' (linha '+a.linha+') — '+a.mensagem+
      '\\n  evidência: '+a.evidencia+'\\n  correção: '+a.correcao).join('\\n\\n')
      :'Cômodo '+b.dataset.comodo+': nenhum achado. Pode fechar a porta.';
  }));
  $('inspecao').textContent='Crítica '+sev.critica+' · alta '+sev.alta+' · média '+sev.media+
    ' · baixa '+sev.baixa+'. Clique num cômodo da planta para ver os achados.';
}
$('auditar').addEventListener('click',async()=>{
  const resp=await fetch('/api/auditar',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({texto:$('iac').value,nome:'colado.tf'})});
  const dados=await resp.json();
  if(!resp.ok){$('inspecao').textContent='Erro: '+(dados.erro||resp.status);return;}
  mostrar(dados);
});
fetch('/api/demo').then(r=>r.json()).then(mostrar);
</script></body></html>
"""
