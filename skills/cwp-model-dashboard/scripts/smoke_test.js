// Usage: npm i jsdom && node smoke_test.js <artifact.html>
const { JSDOM } = require("jsdom"); const fs = require("fs");
let html = fs.readFileSync(process.argv[2],"utf8").replace(/<script src="https:[^"]*"[^>]*><\/script>/, "");
const dom = new JSDOM(html, { runScripts:"outside-only", pretendToBeVisual:true });
const w = dom.window; w.Chart = class { constructor(){} destroy(){} };
if (w.HTMLDialogElement) w.HTMLDialogElement.prototype.showModal = function(){ this.open = true; };
const store={}; Object.defineProperty(w,"localStorage",{value:{getItem:k=>store[k]??null,setItem:(k,v)=>store[k]=String(v),removeItem:k=>delete store[k]}});
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
w.eval(script + `
;(function(){
  const out = ["models=" + state.models.length];
  for (const tb of ["alloc","holdings","perf","whatif","rebal","flags"]) {
    route={view:"model",modelId:state.models[0].id,tab:tb};
    try { render(); out.push("tab "+tb+" OK"); } catch(e){ out.push("tab "+tb+" FAIL: "+e.message); }
  }
  for (const vv of ["overview","assum"]) {
    route={view:vv,modelId:null,tab:"alloc"};
    try { render(); out.push("view "+vv+" OK"); } catch(e){ out.push("view "+vv+" FAIL: "+e.message); }
  }
  window.__OUT = out.join("\\n");
})();`);
console.log(w.__OUT);
if (/FAIL/.test(w.__OUT)) process.exit(1);
