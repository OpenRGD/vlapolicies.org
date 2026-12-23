"""Static, self-contained view for synthetic examples or a private local episode."""
import json

TEMPLATE = r'''<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>SO-101 · Lettura di una traiettoria</title>
<style>
:root{--ink:#122f35;--dim:#51676b;--green:#00675c;--orange:#b74523;--line:#c9d4cd;--bg:#f4f4ed;--paper:#fffefa;--mono:ui-monospace,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.48 Arial,sans-serif;font-variant-numeric:tabular-nums}
main,header,footer{width:min(1080px,93%);margin:auto}header,.row,.series,.segments,footer{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px}
header,footer{padding:18px 0;border-bottom:1px solid var(--ink)}footer{margin-top:24px;border-top:1px solid var(--ink);border-bottom:0}
.brand{font-size:19px;letter-spacing:-.7px;font-weight:bold}.brand:before{content:"";display:inline-block;width:6px;box-shadow:9px -5px var(--green),18px 2px var(--orange);height:14px;background:var(--green);transform:skew(-12deg);margin-right:28px}
small,.eyebrow,.badge,.number{font:600 11px/1.5 var(--mono);letter-spacing:1.04px;text-transform:uppercase}
.badge{background:#ffead6;color:#803710;border:1px solid #e8bc91;padding:5px 9px;border-radius:4px}
h1,h2,.big{font:normal clamp(38px,5vw,58px)/1.07 Georgia,serif;letter-spacing:-.04em;margin:8px 0 0;text-wrap:balance}
h2{font-size:29px;margin:0 0 12px}.lead{display:grid;grid-template-columns:1.24fr 1fr;gap:6%;margin:30px 0 26px;align-items:center}.lead p{margin:0;font-size:17px}
p{margin:8px 0}.eyebrow,.state{color:var(--green)}.action{color:var(--orange)}.muted,footer,details{font-size:14px;color:var(--dim)}
.panel{border:1px solid var(--line);border-radius:8px;background:var(--paper);overflow:hidden}.bar{background:#10373c;padding:14px 20px;display:flex;gap:8px;flex-wrap:wrap}
button{color:var(--ink);background:transparent;font:600 14px/1.4 Arial,sans-serif;padding:7px 12px;border:1px solid #aebeb6;border-radius:5px;cursor:pointer}
button[aria-pressed=true]{background:var(--green);border-color:var(--green);color:white}.bar button{font:600 13px/1.4 var(--mono);color:#e0ede7;border:1px solid #527476;flex:1}
.bar button[aria-pressed=true]{color:#10373c;background:#d6f1dc}button:hover{border-color:var(--orange)}:focus-visible{outline:3px solid #ef9142;outline-offset:3px}
.pad{padding:16px 22px}.segments{gap:5px;justify-content:start}.segments button{font-size:13px}.series{justify-content:start;gap:16px;font-weight:bold;font-size:14px}
.legend{display:inline-block;width:21px;border-top:3px solid;vertical-align:middle;margin-right:6px}.action .legend{border-top-style:dashed}
#plot{width:100%;height:265px;display:block;margin:10px 0 0;cursor:crosshair;touch-action:pan-y}#frame{accent-color:var(--green);width:100%;margin:5px 0 8px;cursor:pointer}
.note{border-top:1px solid #cddcd1;padding:13px 22px;background:#e6f0e9;font-size:15px}.note strong{color:var(--green)}
.stats{display:grid;grid-template-columns:repeat(4,1fr);margin:18px 0 28px}.stats div{padding:2px 18px;border-left:1px solid #afbfba}.stats div:first-child{border:0;padding-left:0}.big{font-size:34px;display:block;margin:4px 0}.stats small{letter-spacing:.55px}
.duo{display:grid;grid-template-columns:1.1fr 1fr;gap:18px}.duo>div{min-width:0}.duo .pad{padding:21px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:right;border-bottom:1px solid #dfe5e0;padding:6px 3px;overflow-wrap:anywhere}th:first-child,td:first-child{text-align:left}th{font-size:13px}tr:last-child td{border:0}
#lags{table-layout:fixed;margin:14px 0}#lags :is(td,th){text-align:center}.hint{font-size:15px;margin-top:12px}
details{border-top:1px solid var(--line);margin-top:20px;padding:14px 0}summary{cursor:pointer;font-weight:bold;color:var(--ink)}code{overflow-wrap:anywhere}
@media(max-width:820px){.duo,.lead{grid-template-columns:1fr;gap:13px}.stats{grid-template-columns:1fr 1fr;gap:15px}.stats div:nth-child(odd){padding-left:0;border-left:0}.lead{margin-top:17px}.bar{padding:10px}.pad,.duo .pad,.note{padding:14px}.series{font-size:13px;gap:9px}#plot{height:215px}.muted{font-size:13px}button{padding:6px 8px}#lags td{font-size:12px;padding:4px 1px}.stats small{font-size:10px}.big{font-size:29px}}
@media print{body{background:white}header,footer,main{width:100%}.panel,.duo{break-inside:avoid}button[aria-pressed=false],input,.segments{display:none}.bar button[aria-pressed=true]{color:var(--ink)}.pad{padding:10px}.lead{margin:15px 0}*{print-color-adjust:exact}}
</style></head>
<body><header><span class="brand">VLA Policies</span><small>SO-101 &nbsp; / &nbsp; 01F.2</small><span class="badge" id="badge"></span></header>
<main><section class="lead"><div><div class="eyebrow">448 campioni · 30 Hz nominali · 14,9 s</div><h1 id="title"></h1></div><p id="lede"></p></section>
<section class="panel"><div class="bar" id="joints" role="group" aria-label="Serie per giunto"></div>
<div class="pad">
<div class="row"><div id="modes" class="segments" role="group" aria-label="Grandezza"></div><button id="zoom" aria-pressed="false">Dettaglio ±24</button>
<div class="series"><span class="state"><span class="legend"></span>Stato <span id="sx"></span></span><span class="action"><span class="legend"></span>Azione <span id="ax"></span></span></div></div>
<svg id="plot" role="img" aria-label="Serie con scala verticale indipendente per stato e azione"></svg>
<input type="range" min="0" max="447" value="74" id="frame" aria-label="Indice del campione">
<div class="row"><b id="readout"></b><span id="axis" class="muted"></span></div></div>
<div class="note" id="finding"></div></section>
<section class="stats" id="stats"></section>
<section class="duo"><div class="panel pad">
<h2 id="selected"></h2><table><thead><tr><th>Per serie</th><th class="state">Stato</th><th class="action">Azione</th></tr></thead><tbody id="metrics"></tbody></table>
<p class="muted">Ogni colonna usa la propria scala. Le velocità e le accelerazioni sono differenze calcolate a 30 Hz nominali. Le unità fisiche restano da verificare.</p></div>
<div class="panel pad"><h2>Come cambiano insieme?</h2>
<p class="muted">Quante volte, su 447 intervalli, le due serie salgono, scendono o restano uguali?</p>
<table><thead><tr><th>Azione ↓ &nbsp; Stato →</th><th>Scende</th><th>Uguale</th><th>Sale</th></tr></thead><tbody id="signs"></tbody></table>
<p class="hint" id="signhint"></p>
<h2 style="margin-top:22px">Spostando l’indice</h2>
<table id="lags"><thead><tr><th>−2</th><th>−1</th><th>0</th><th>+1</th><th>+2</th></tr></thead><tbody></tbody></table>
<p class="muted">Correlazione degli incrementi su 443 coppie per spostamento. A +1 si confronta l’incremento dell’azione con quello dello stato al campione successivo. Questi valori da soli non misurano il ritardo fisico.</p>
<p class="muted">Il trattino indica un valore non definito. Ogni intervallo appartiene allo stesso episodio.</p></div></section>
<details><summary>Metodo, limiti e provenienza</summary>
<p>Per la forma portiamo separatamente ogni serie nell’intervallo da 0 a 1. Lo scarto medio è la media delle 448 distanze assolute tra le due forme. Tale confronto elimina le differenze di ampiezza e origine. Una serie costante rende lo scarto indefinito.</p>
<p>La distanza percorsa somma le variazioni assolute. Un’inversione è un cambio di segno fra incrementi consecutivi diversi da zero dopo aver escluso gli zeri. Il 95° percentile usa il rango superiore e include gli zeri. I picchi possono dipendere dalla discretizzazione o dal rumore. Un valore ripetuto documenta solo l’uguaglianza dei campioni.</p>
<p>La velocità al campione i vale 30 volte la differenza dal campione precedente. Per l’accelerazione calcoliamo le differenze delle velocità nello stesso modo. Il primo valore di velocità e i primi due di accelerazione mancano per costruzione.</p>
<p id="source"></p></details>
</main><footer><span>SO-101 · Analisi descrittiva senza accesso al robot</span><span>Zero prove di policy · Scelta sospesa</span></footer>
<script type="application/json" id="data">__PAYLOAD__</script>
<script>
'use strict';
const $=id=>document.getElementById(id), d=JSON.parse($('data').textContent), report=d.report,
local=report.scope==='LOCAL_DESCRIPTIVE_ONLY', names=Object.keys(report.joints);
let joint=0,mode=0,zoom=false;
const fmt=(x,n=4)=>x==null?'—':(Math.abs(x)>0&&(Math.abs(x)<0.0001||Math.abs(x)>=1e6)?x.toExponential(2).replace('.',','):x.toLocaleString('it-IT',{maximumFractionDigits:n}));
$('badge').textContent=local?'Privato · Solo file locali':'Esempi sintetici · 23/12/2026';
$('title').textContent=local?'Le traiettorie dell’episodio':'Stessa distanza, passo diverso';
$('lede').textContent=local?'Esplora i sei giunti. In alto vedi i valori registrati al campione selezionato. Il grafico usa una scala per serie per confrontare le forme. Questo quaderno contiene le serie locali e va tenuto in privato.':'Una curva continua campionata e una serie aggiornata ogni quattro campioni percorrono entrambe tre unità. Confronta gli intervalli senza variazione e i picchi di velocità nei sei esempi.';
$('source').textContent=local?'Lettura della cache locale. Nessuna prova della provenienza originaria, della sincronizzazione, dell’azione applicata o della frequenza fisica. Impronta privata dei tre file alla lettura '+d.ref:'Ogni giunto illustra una trasformazione matematica indipendente di un profilo quintico sintetico. Le etichette servono a mostrare l’ordine dei canali. Non sono state usate osservazioni del laboratorio.';
const stories=['Lo stato si aggiorna ogni quattro campioni. Cerca le variazioni a gradino con il dettaglio della velocità.','Lo stato è stato ritardato artificialmente di un campione. La correlazione è quasi perfetta anche a spostamento zero.','Lo stato è arrotondato a multipli di 1/24. Le ripetizioni derivano dalla costruzione numerica.','Lo stato segue il profilo invertito. Il segno degli incrementi è opposto anche se la distanza è la stessa.','Lo stato vale due volte l’azione più dieci. Le forme normalizzate coincidono anche con scale diverse.','Entrambe le serie sono costanti. La correlazione e lo scarto di forma sono indefiniti.'];
function buttons(id,labels,choose){labels.forEach((v,i)=>{let b=document.createElement('button');b.textContent=v;b.onclick=()=>{choose(i);refresh()};$(id).append(b)})}
buttons('joints',names,i=>joint=i);buttons('modes',['Profilo','Velocità','Accelerazione'],i=>mode=i);
$('zoom').onclick=()=>{zoom=!zoom;refresh()};
function mark(id,on){Array.from($(id).children).forEach((b,i)=>b.setAttribute('aria-pressed',String(i===on)))}
function row(name,xs){return '<tr><td>'+name+'</td>'+xs.map(x=>'<td>'+fmt(x)+'</td>').join('')+'</tr>'}
function refresh(){
mark('joints',joint);mark('modes',mode);$('zoom').setAttribute('aria-pressed',String(zoom));
let j=report.joints[names[joint]],s=j.state,a=j.action,p=j.pair,m=p.sign_table;
$('selected').textContent=names[joint];
$('metrics').innerHTML=[['Minimo','lo'],['Massimo','hi'],['Escursione','span'],['Distanza percorsa','travel'],['Variazione netta','net'],['Passi in salita','up'],['Passi uguali','flat'],['Passi in discesa','down'],['Serie uguale più lunga¹','flat_run_frames'],['Inversioni','turns'],['Passo minimo non nullo','min_step'],['Velocità assoluta P95','v95'],['Velocità assoluta max','vmax'],['Accelerazione assoluta P95','a95'],['Accelerazione assoluta max','amax'],['Accelerazione RMS','a_rms']].map(([label,key])=>row(label,[s[key],a[key]])).join('')+'<tr><td colspan="3" class="muted">¹ Numero di campioni consecutivi.</td></tr>';
$('stats').innerHTML=[['Stato invariato',s.flat+' / 447'],['Azione invariata',a.flat+' / 447'],['Scarto di forma',p.shape_mae==null?'—':fmt(100*p.shape_mae,2)+'%'],['Inversioni stato',s.turns]].map(([k,v])=>'<div><small>'+k+'</small><span class="big">'+v+'</span></div>').join('');
$('signs').innerHTML=m.map((r,i)=>row(['Scende','Uguale','Sale'][i],r)).join('');
$('signhint').textContent='Le due serie variano nello stesso verso in '+(m[0][0]+m[2][2])+' intervalli e in verso opposto in '+(m[0][2]+m[2][0])+'.';
document.querySelector('#lags tbody').innerHTML='<tr>'+p.delta_r.map(x=>'<td>'+fmt(x,4)+'</td>').join('')+'</tr>';
$('finding').textContent=!local?stories[joint]:(s.peak_step_end==null?'Lo stato resta uguale per tutti i campioni.':'Il passo più ampio dello stato finisce al campione '+s.peak_step_end+'. ')+(a.peak_step_end==null?' L’azione resta uguale per tutto l’episodio.':' Il passo più ampio dell’azione finisce al campione '+a.peak_step_end+'.');
draw()}
function series(rows){let x=rows.map(r=>r[joint]);for(let j=0;j<mode;j++)x=x.map((v,i)=>i>j?30*(v-x[i-1]):null);return x}
function normalized(x){let z=x.slice(mode),min=Math.min(...z),max=Math.max(...z),mag=Math.max(Math.abs(min),Math.abs(max));return x.map(v=>v==null?null:mode?(mag?0.5+v/(2*mag):0.5):(max===min?0.5:(v-min)/(max-min)))}
let domain;
function draw(){
let f=Number($('frame').value), x=series(d.state),u=series(d.action);
let start=zoom?Math.max(0,Math.min(f-24,399)):0,end=zoom?start+48:447;
let svg=$('plot'),w=Math.max(180,svg.clientWidth),h=svg.clientHeight,l=32,r=w-17,b=h-30,t=10;
let X=i=>l+(r-l)*(i-start)/(end-start),Y=y=>b-y*(b-t);domain=[start,end,l,r];
let g='';
for(let k=0;k<=4;k++){let y=Y(k/4),i=Math.round(start+(end-start)*k/4),z=X(i);
g+='<path d="M'+l+' '+y+'H'+r+'M'+z+' '+t+'V'+b+'" fill="none" stroke="#dce4df"/><text x="'+z+'" y="'+(b+19)+'" font-size="12" text-anchor="middle" fill="#51676b">'+i+'</text>';
if(k%2===0)g+='<text x="'+(l-6)+'" y="'+(y+4)+'" font-size="11" text-anchor="end" fill="#51676b">'+fmt(mode?k/2-1:k/4)+'</text>'}
for(let [z,c,dash] of [[x,'#00675c',''],[u,'#b74523','6 4']]){
let q=normalized(z),points=[];for(let i=Math.max(start,mode);i<=end;i++)points.push(X(i).toFixed(2)+','+Y(q[i]).toFixed(2));
g+='<polyline stroke="'+c+'" stroke-width="2.2" stroke-linejoin="round" stroke-dasharray="'+dash+'" fill="none" points="'+points.join(' ')+'"/>';
if(q[f]!=null)g+='<circle cx="'+X(f)+'" cy="'+Y(q[f])+'" r="4" fill="'+c+'" stroke="white"/>'}
svg.innerHTML=g+'<path d="M'+X(f)+' '+t+'V'+b+'" stroke="#2c424a" stroke-dasharray="3 3"/>';
$('sx').textContent=fmt(x[f],5);$('ax').textContent=fmt(u[f],5);
$('readout').textContent='Campione '+f+' · '+fmt(f/30,3)+' s nominali';
$('axis').textContent=mode?'Ogni serie è divisa per il proprio picco assoluto.':'Scala da 0 a 1 per serie. Le costanti sono centrate.'}
$('plot').onclick=e=>{let [start,end,l,r]=domain;$('frame').value=Math.max(start,Math.min(end,Math.round(start+(e.clientX-$('plot').getBoundingClientRect().left-l)/(r-l)*(end-start))));draw()};
$('frame').oninput=draw;window.addEventListener('resize',draw);refresh();
</script></body></html>
'''


def render(result, state, action, local_ref=None):
    if (result["scope"] == "LOCAL_DESCRIPTIVE_ONLY") != bool(local_ref):
        raise ValueError("report_scope_mismatch")
    payload = json.dumps({"report": result, "state": state, "action": action, "ref": local_ref},
                         separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return TEMPLATE.replace("__PAYLOAD__", payload.replace("<", r"\u003c"))
