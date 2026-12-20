"use strict";
const $ = id => document.getElementById(id);
const stages = [["lexical","Scanner"],["syntax","Parser"],["semantic","Semantics"],["tac","3AC generation"],["optimization","Optimization"]];
const views = ["Tokens","Symbols","Derivation","Parse tree","Diagnostics","3AC","Optimization","CFG"];
let result = null, active = "Tokens", filename = "editor.c", examples = [], cfg = "";
const el = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
};
function setStages(status={}) {
  $("stages").replaceChildren();
  stages.forEach(([key,name],i)=>{
    const state = status[key] || "NOT RUN";
    const item=el("div",undefined,"stage "+state.toLowerCase().replace(" ","-"));
    item.append(el("div",String(i+1),"stage-index"));
    const content=el("div");content.append(el("strong",name),el("small",state));item.append(content);$("stages").append(item);
  });
}
function sourceInfo() {
  const s=$("source").value;
  $("source-info").textContent=s.split("\n").length+" lines · "+s.length+" characters";
  $("filename").textContent=filename;
}
function invalidate() {
  result=null; $("overall").textContent="Ready";$("overall").className="badge neutral";
  $("run-summary").textContent="Source changed. Analyze to refresh results.";
  $("download").disabled=true;setStages();renderView();sourceInfo();
}
function setSource(source,name) {
  $("source").value=source;filename=name;invalidate();
}
function table(headers,rows) {
  const wrap=el("div",undefined,"table-wrap"), tbl=el("table"), head=el("thead"), tr=el("tr");
  headers.forEach(x=>tr.append(el("th",x)));
  head.append(tr);tbl.append(head);const body=el("tbody");
  rows.forEach(row=>{const r=el("tr");row.forEach(v=>r.append(el("td",String(v))));body.append(r);});
  tbl.append(body);wrap.append(tbl);return wrap;
}
function heading(text,hint) {
  const frag=document.createDocumentFragment();frag.append(el("h3",text));if(hint)frag.append(el("p",hint,"hint"));return frag;
}
function pre(text) {return el("pre",text || "No instructions.","mono");}
function empty(text) {return el("div",text,"empty");}
function renderView() {
  const area=$("view");area.replaceChildren();
  document.querySelectorAll("#tabs button").forEach(b=>b.setAttribute("aria-selected",String(b.textContent===active)));
  if(active==="CFG"){area.append(heading("Formal context-free grammar","Exact production rules used by the parser."),pre(cfg||"Loading grammar…"));return;}
  if(!result){area.append(empty("Analyze the source program to see phase results."));return;}
  const r=result;
  if(active==="Tokens"){
    area.append(heading("Token stream",r.tokens.length+" tokens, including end-of-file."),table(["Type","Lexeme","Line","Column"],r.tokens.map(t=>[t.type,t.lexeme,t.line,t.column])));
  } else if(active==="Symbols"){
    area.append(heading("Scanner identifier inventory","Identifiers and their first position, before declaration analysis."),table(["Name","First line","Column","Occurrences"],r.identifiers.map(t=>[t.name,t.first_line,t.first_column,t.occurrences])));
    area.append(heading("Scoped declaration symbol table","Populated by semantic analysis; includes unique storage names."),r.symbols.length?table(["Name","Type","Scope","Storage","Position"],r.symbols.map(t=>[t.name,t.declared_type,t.scope,t.storage,t.line+":"+t.column])):empty("No declaration symbols available."));
  } else if(active==="Derivation"){
    area.append(heading("Left-most derivation",r.derivation.length? (r.derivation.length-1)+" actual grammar expansions. Terminal token classes correspond to the scanner stream.":"The parser did not run."));
    r.derivation.forEach(t=>{
      const card=el("div",undefined,"trace");card.append(el("strong",String(t.step).padStart(3,"0")+" · "+t.production),el("p",t.form));area.append(card);
    });
  } else if(active==="Parse tree"){
    area.append(heading("Concrete parse tree","Indentation reflects parent–child relationships."),r.tree?pre(r.tree):empty("A parse tree is available after successful parsing."));
  } else if(active==="Diagnostics"){
    ["lexical","syntax","semantic"].forEach(p=>{
      const section=el("section",undefined,"section");
      section.append(heading(p[0].toUpperCase()+p.slice(1)+" diagnostics",r.status[p]));
      if(!r[p].length)section.append(el("p",r.status[p]==="PASS"?"No errors.":"Phase not executed or no diagnostics available.","hint"));
      r[p].forEach(d=>{const box=el("div",undefined,"diag");box.append(el("strong",d.category+" · "+d.line+":"+d.column),el("p",d.subject+" — "+d.message));section.append(box);});
      area.append(section);
    });
  } else if(active==="3AC"){
    area.append(heading("Three-address code",r.status.tac==="PASS"?"Original intermediate representation; scoped variable names, temporaries and labels.":"Generation blocked by a previous phase."),r.status.tac==="PASS"?pre(r.tac.join("\n")):empty("No intermediate code available."));
  } else if(active==="Optimization"){
    area.append(heading("Before / after 3AC","Constant propagation and constant folding within basic blocks."));
    if(r.status.optimization!=="PASS"){area.append(empty("Optimization blocked by a previous phase."));return;}
    const columns=el("div",undefined,"two-code");
    [["Original",r.tac],["Optimized",r.optimized]].forEach(([title,code])=>{const col=el("div");col.append(el("h3",title),pre(code.join("\n")));columns.append(col);});
    area.append(columns,heading("Transformation log",r.optimizations.length+" applied transformations"),table(["IR #","Technique","Before","After"],r.optimizations.map(t=>[t.instruction,t.technique,t.before,t.after])));
  }
}
function activate(name) {active=name;renderView();}
for(const name of views){const b=el("button",name);b.setAttribute("role","tab");b.addEventListener("click",()=>activate(name));$("tabs").append(b);}
async function run(){
  const source=$("source").value, name=filename;
  $("run").disabled=true;$("overall").textContent="Analyzing";$("run-summary").textContent="Running compiler phases…";
  try {
    const res=await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({source,filename:name})});
    const data=await res.json();
    if(!res.ok)throw Error(data.error || "Analysis failed.");
    if(source!==$("source").value || name!==filename){invalidate();return;}
    result=data;setStages(data.status);
    const count=data.lexical.length+data.syntax.length+data.semantic.length;
    $("overall").textContent=data.accepted?"Accepted":"Rejected";
    $("overall").className="badge "+(data.accepted?"pass":"fail");
    $("run-summary").textContent=data.accepted?data.tokens.length+" tokens · "+data.symbols.length+" declarations · "+data.optimizations.length+" transformations":count+" diagnostic"+(count===1?"":"s")+" · downstream phases blocked";
    $("download").disabled=false;activate(data.accepted?"Tokens":"Diagnostics");
  } catch(e) {result=null;setStages();renderView();$("overall").textContent="Error";$("overall").className="badge fail";$("run-summary").textContent=e.message;$("download").disabled=true;}
  finally{$("run").disabled=false;}
}
$("source").addEventListener("input",invalidate);
$("run").addEventListener("click",run);
$("clear").addEventListener("click",()=>setSource("","editor.c"));
$("file").addEventListener("change",async()=>{const f=$("file").files[0];if(!f)return;try{if(f.size>200000)throw Error("Choose a source file under 200 KB.");setSource(await f.text(),f.name);}catch(e){$("run-summary").textContent=e.message;}finally{$("file").value="";}});
$("examples").addEventListener("change",()=>{const c=examples.find(x=>x.id===$("examples").value);if(c)setSource(c.source,c.name);$("examples").value="";});
$("grammar").addEventListener("click",()=>activate("CFG"));
$("download").addEventListener("click",()=>{
 if(!result)return;const blob=new Blob([JSON.stringify(result,null,2)],{type:"application/json"});const url=URL.createObjectURL(blob);const a=el("a");a.href=url;a.download="compiler-results.json";a.click();URL.revokeObjectURL(url);
});
document.addEventListener("keydown",event=>{if((event.ctrlKey||event.metaKey)&&event.key==="Enter"){event.preventDefault();if(!$("run").disabled)run();}});
async function init(){
 setStages();sourceInfo();activate("Tokens");
 try{const response=await fetch("/api/examples");examples=await response.json();examples.forEach(c=>{const o=el("option",c.id+" · "+c.name+" ("+c.phase+")");o.value=c.id;$("examples").append(o);});const grammar=await fetch("/api/grammar");cfg=(await grammar.json()).grammar;if(active==="CFG")renderView();}
 catch(e){$("run-summary").textContent="Could not load examples or grammar: "+e.message;}
}
init();
