#!/usr/bin/env bash
# Browser checks for specs/plain-answers that Vitest cannot make: clicks, keys,
# focus, layout and network (E1, E2, E4, E9, E12).
#   bash tests/browser/plain-answers.sh [base url] [evidence file]
# Needs agent-browser and a built site being served, e.g. `npx vite preview`.
set -uo pipefail
BASE="${1:-http://localhost:4173}"; OUT="${2:-/dev/stdout}"
DIR="$(mktemp -d)"
ab() { agent-browser --session "pa-$$-$G" "$@" 2>&1; }
go() { ab set viewport "$1" "$2" >/dev/null; ab open "$BASE$3" >/dev/null; ab wait 900 >/dev/null; }
# js <code>: runs an async body in the page; it returns "ok" or says what is wrong.
js() { ab eval "(async()=>{const w=(n=200)=>new Promise(r=>setTimeout(r,n));const q=s=>document.querySelector(s);const all=s=>[...document.querySelectorAll(s)];const bad=[];const is=(c,m)=>{if(!c)bad.push(m)};$1;return bad.length?'FAIL '+bad.join('; '):'ok'})()" | grep -vE 'AGENT_BROWSER|^\s*$' | tr -d '"'; }
check() { local r; r="$(js "$2" | tr '\n' ' ' | sed 's/ *$//')"; case "$r" in ok|FAIL*) ;; *) r="FAIL no answer ($r)";; esac; echo "- $r: $1" >> "$DIR/$G"; }
# group <name> <function>: its own browser, so the groups can run side by side.
group() { G="$1"; "$2"; ab close >/dev/null; }

key() { ab press "$1" >/dev/null; ab wait 250 >/dev/null; }

front() {
go 1280 800 /
check "E1 search box on the first screen, 1280x800" 'is(q("input[type=search]").getBoundingClientRect().bottom<800,"below the fold")'
go 375 812 /
check "E1 search box on the first screen, 375x812" 'is(q("input[type=search]").getBoundingClientRect().bottom<812,"below the fold")'

}
links() {
for h in sit-children assessment checklist; do
  go 1280 800 "/#$h"; ab wait 700 >/dev/null
  check "E2 /#$h lands on /for-organisations at the right part" "is(location.pathname==='/for-organisations'&&location.hash==='#$h','at '+location.href);const e=document.getElementById('$h');is(e&&!e.hidden,'not shown');const t=e.getBoundingClientRect().top;is(t>-80&&t<600,'top at '+Math.round(t))"
done
# The front page is already open, so the browser only changes the address: nothing reloads.
for h in sit-children assessment checklist; do
  go 1280 800 /
  js "location.hash='$h'" >/dev/null; ab wait 1200 >/dev/null
  check "E2 /#$h opened from the front page itself also lands there" "is(location.pathname==='/for-organisations'&&location.hash==='#$h','at '+location.href);const e=document.getElementById('$h');is(e&&!e.hidden,'not shown');const t=e?e.getBoundingClientRect().top:-1e4;is(t>-80&&t<600,'top at '+Math.round(t))"
done
go 1280 800 "/#when"
check "E2 /#when stays on the front page" 'is(location.pathname==="/","moved to "+location.pathname)'

}
wide() {
go 375 812 /questions/personal-data-breach; ab set viewport 1280 800 >/dev/null; ab wait 400 >/dev/null
check "E4 the passages are open on a wide screen, even after a resize" 'is(q("details").open,"folded");is(q("#law-S34").checkVisibility(),"hidden")'
check "E4 labels look like labels" 'const s=getComputedStyle(q(".law-cite"));is(s.fontSize==="14px","font "+s.fontSize);is(s.backgroundColor==="rgb(233, 238, 247)","background "+s.backgroundColor)'
go 1280 800 /questions/personal-data-breach
check "E4 desktop: click shows the passage beside, phrase marked" 'const c=all(".law-cite")[6];c.click();await w();is(c.getAttribute("aria-expanded")==="true","not expanded");is(q(".law-panel-h").textContent===c.textContent,"wrong passage");const m=q("#law-panel mark");is(m&&m.textContent.startsWith("a description of the breach"),"wrong words");const p=q("#law-panel").getBoundingClientRect(),r=m.getBoundingClientRect();is(p.left>c.getBoundingClientRect().right,"not beside");is(r.top>=p.top&&r.top<p.bottom,"mark not in view")'
key Escape
check "E4 desktop: Escape closes and returns focus" 'const c=all(".law-cite")[6];is(document.activeElement===c,"focus lost");is(c.getAttribute("aria-expanded")==="false","still open")'
js 'all(".law-cite")[2].focus()' >/dev/null; key Enter
check "E4 desktop: Enter opens" 'is(all(".law-cite")[2].getAttribute("aria-expanded")==="true","not expanded")'
js 'all(".law-cite")[10].focus()' >/dev/null; key Space
check "E4 desktop: Space opens, page does not jump" 'const c=all(".law-cite")[10];is(c.getAttribute("aria-expanded")==="true","not expanded");const t=c.getBoundingClientRect().top;is(t>=0&&t<innerHeight,"label off screen")'
check "E4 desktop: Close returns focus" 'q(".law-panel-close").click();await w();is(document.activeElement===all(".law-cite")[10],"focus lost")'

}
phone() {
go 375 812 /questions/personal-data-breach
check "E4 phone: passage opens under its own sentence, then toggles shut" 'is(!q("details").open,"passages not folded");const c=all(".law-cite")[8];c.click();await w();const p=q("#law-panel");is(p&&p.closest("li")===c.closest("li"),"not under the sentence");is(p.getBoundingClientRect().top>c.getBoundingClientRect().top,"not below");c.click();await w();is(!q("#law-panel"),"did not shut")'
check "E4 phone: Read all opens the whole passage; Back returns" 'const c=all(".law-cite")[8];c.click();await w();q("#law-panel a").click();await w(2500);is(q("details").open,"folded");const t=q("#law-R7-1").getBoundingClientRect().top;is(t>-5&&t<300,"passage at "+Math.round(t));q("#law-R7-1 .passage-links a:last-child").click();await w(300);is(document.activeElement===c,"did not return")'
go 375 812 "/questions/personal-data-breach#law-S34"
check "E4 phone: a link straight to a passage shows it" 'is(q("details").open,"folded")'

}
searching() {
go 1280 800 /
check "E9 empty and unmatched searches say what to do" 'const b=q(".home-search button"),r=()=>q(".home-results").innerText;b.click();await w();is(/Type a question/.test(r()),"empty: "+r());const i=q("input[type=search]");const set=v=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(i,v);i.dispatchEvent(new Event("input",{bubbles:true}))};set("zzqx");await w(50);b.click();await w(500);is(/Nothing matches/.test(r()),"unmatched: "+r())'
check "E9 markup shows as text; nothing typed leaves the page or its address" 'const i=q("input[type=search]"),b=q(".home-search button");const set=v=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(i,v);i.dispatchEvent(new Event("input",{bubbles:true}))};const u=location.href;set("<img src=x onerror=window.pwned=1> secretword breach");await w(50);b.click();await w(500);is(!window.pwned&&!q(".home-results img"),"markup ran");is(q(".home-results").innerText.includes("<img src=x"),"not shown as text");is(location.href===u,"address changed");is(!performance.getEntriesByType("resource").some(e=>/secretword/i.test(e.name)),"typed words requested");is(!JSON.stringify([{...localStorage},{...sessionStorage},document.cookie]).includes("secretword"),"typed words stored")'

}
consent() {
go 1280 800 /questions/take-back-consent
check "E10 desktop: each label opens its own words, marked and in view" 'const c=all(".law-cite");is(c.length>30,"labels "+c.length);for(const x of c){x.click();await w(60);const h=q(".law-panel-h").textContent,m=q("#law-panel mark");is(h===x.textContent,x.textContent+" opened "+h);if(!m){bad.push(x.textContent+" marks nothing");continue}const p=q("#law-panel").getBoundingClientRect(),r=m.getBoundingClientRect();is(r.top>=p.top-1&&r.top<p.bottom,x.textContent+" mark out of view")}'
js 'const c=all(".law-cite").find(x=>x.textContent==="Section 6(7)");c.focus()' >/dev/null; key Enter
check "E10 desktop: Section 6(7) opens from the keyboard at the Consent Manager words" 'is(/through a Consent Manager$/.test(q("#law-panel mark")?.textContent||""),"marked: "+q("#law-panel mark")?.textContent)'
key Escape
check "E10 desktop: Escape closes and returns focus" 'is(document.activeElement.textContent==="Section 6(7)","focus on "+document.activeElement.textContent)'
go 375 812 /questions/take-back-consent
check "E10 phone: Section 7(a) opens under its sentence, and Read all shows it" 'const c=all(".law-cite").find(x=>x.textContent==="Section 7(a)");c.click();await w();const p=q("#law-panel");is(p,"no panel");is(p&&p.getBoundingClientRect().top>c.getBoundingClientRect().top,"not below");q("#law-panel a").click();await w(2500);const t=q("#law-S7").getBoundingClientRect().top;is(t>-5&&t<300,"passage at "+Math.round(t))'
go 320 700 /questions/take-back-consent
check "E10 320 wide: nothing scrolls sideways" 'is(document.documentElement.scrollWidth<=320,"page is "+document.documentElement.scrollWidth)'
go 1280 800 /
check "E5 the front page question opens the consent answer" 'const a=all(".home-questions a").find(x=>/take back my consent/.test(x.textContent));is(a&&a.pathname==="/questions/take-back-consent","link "+(a&&a.pathname));a&&a.click();await w(800);is(/^Can I take back/.test(q("h1").textContent),"h1 "+q("h1").textContent)'

}
seeing() {
go 1280 800 /questions/see-my-data
check "E10 desktop: each label opens its own words, marked and in view" 'const c=all(".law-cite");is(c.length>30,"labels "+c.length);for(const x of c){x.click();await w(60);const h=q(".law-panel-h").textContent,m=q("#law-panel mark");is(h===x.textContent,x.textContent+" opened "+h);if(!m){bad.push(x.textContent+" marks nothing");continue}const p=q("#law-panel").getBoundingClientRect(),r=m.getBoundingClientRect();is(r.top>=p.top-1&&r.top<p.bottom,x.textContent+" mark out of view")}'
js 'const c=all(".law-cite").find(x=>x.textContent==="Section 11(2)");c.focus()' >/dev/null; key Enter
check "E10 desktop: Section 11(2) opens from the keyboard at the investigation words" 'is(/^Nothing contained in clause/.test(q("#law-panel mark")?.textContent||""),"marked: "+q("#law-panel mark")?.textContent)'
key Escape
check "E10 desktop: Escape closes and returns focus" 'is(document.activeElement.textContent==="Section 11(2)","focus on "+document.activeElement.textContent)'
go 375 812 /questions/see-my-data
check "AC5 phone: a quote that switches the law off shows its not, and its limit" 'const s={"Section 11(2)":/^Nothing contained/,"Section 17(1)":/shall not apply where—$/,"Section 3(c)":/^not apply to/,"Section 17(1)(f)":/financial institution, subject to/,"Section 17(2)(a)":/^The provisions of this Act shall not apply/};for(const [n,r] of Object.entries(s)){const l=all(".law-cite").filter(x=>x.textContent===n);is(l.length,"no "+n);for(const c of l){c.click();await w();is(r.test(q("#law-panel mark")?.textContent||""),n+" shows "+q("#law-panel mark")?.textContent);c.click();await w(60)}}'
check "E10 phone: Rule 23(2) opens under its sentence, and Read all shows it" 'const c=all(".law-cite").find(x=>x.textContent==="Rule 23(2)");c.click();await w();const p=q("#law-panel");is(p,"no panel");is(p&&p.getBoundingClientRect().top>c.getBoundingClientRect().top,"not below");q("#law-panel a").click();await w(2500);const t=q("#law-R23-2").getBoundingClientRect().top;is(t>-5&&t<300,"passage at "+Math.round(t))'
go 320 700 /questions/see-my-data
check "E10 320 wide: nothing scrolls sideways" 'is(document.documentElement.scrollWidth<=320,"page is "+document.documentElement.scrollWidth)'
go 1280 800 /
check "E5 the front page question opens the answer on seeing your data" 'const a=all(".home-questions a").find(x=>/see the data a company has/.test(x.textContent));is(a&&a.pathname==="/questions/see-my-data","link "+(a&&a.pathname));a&&a.click();await w(800);is(/^Can I see the data/.test(q("h1").textContent),"h1 "+q("h1").textContent)'

}
complaining() {
go 1280 800 /questions/complain
check "E10 desktop: each label opens its own words, marked and in view" 'const c=all(".law-cite");is(c.length>50,"labels "+c.length);for(const x of c){x.click();await w(60);const h=q(".law-panel-h").textContent,m=q("#law-panel mark");is(h===x.textContent,x.textContent+" opened "+h);if(!m){bad.push(x.textContent+" marks nothing");continue}const p=q("#law-panel").getBoundingClientRect(),r=m.getBoundingClientRect();is(r.top>=p.top-1&&r.top<p.bottom,x.textContent+" mark out of view")}'
js 'const c=all(".law-cite").find(x=>x.textContent==="Section 28(12)");c.focus()' >/dev/null; key Enter
check "E10 desktop: Section 28(12) opens from the keyboard at the false-complaint words" 'is(/false or frivolous/.test(q("#law-panel mark")?.textContent||""),"marked: "+q("#law-panel mark")?.textContent)'
key Escape
check "E10 desktop: Escape closes and returns focus" 'is(document.activeElement.textContent==="Section 28(12)","focus on "+document.activeElement.textContent)'
check "E11 the Board website is a link to its complaints page" 'const a=all(".answer-out");is(a.length===1&&a[0].href==="https://dpbi.gov.in/how-to-register-a-complaint/"&&a[0].textContent==="dpbi.gov.in","link "+a[0]?.href);is(getComputedStyle(a[0]).textDecorationLine.includes("underline"),"not underlined")'
go 375 812 /questions/complain
check "M1 phone: the State bodies quote says the Act shall not apply" 'const c=all(".law-cite").find(x=>x.textContent==="Section 17(2)(a)");is(c,"no label");c.click();await w();const m=q("#law-panel mark");is(m&&/^The provisions of this Act shall not apply/.test(m.textContent),"quote starts "+(m&&m.textContent.slice(0,40)));c.click();await w()'
check "E10 phone: Rule 19(9) opens under its sentence, and Read all shows it" 'const c=all(".law-cite").find(x=>x.textContent==="Rule 19(9)");c.click();await w();const p=q("#law-panel");is(p,"no panel");is(p&&p.getBoundingClientRect().top>c.getBoundingClientRect().top,"not below");q("#law-panel a").click();await w(2500);const t=q("#law-R19-9").getBoundingClientRect().top;is(t>-5&&t<300,"passage at "+Math.round(t))'
go 320 700 /questions/complain
check "E10 320 wide: nothing scrolls sideways" 'is(document.documentElement.scrollWidth<=320,"page is "+document.documentElement.scrollWidth)'
go 1280 800 /
check "E5 the front page question opens the complaints answer" 'const a=all(".home-questions a").find(x=>/Where do I complain/.test(x.textContent));is(a&&a.pathname==="/questions/complain","link "+(a&&a.pathname));a&&a.click();await w(800);is(/^Where do I complain about/.test(q("h1").textContent),"h1 "+q("h1").textContent)'

}
deletion() {
go 1280 800 /questions/delete-my-data
check "E9 desktop: each label opens its own words, marked and in view" 'const c=all(".law-cite");is(c.length>25,"labels "+c.length);for(const x of c){x.click();await w(60);const h=q(".law-panel-h").textContent,m=q("#law-panel mark");is(h===x.textContent,x.textContent+" opened "+h);if(!m){bad.push(x.textContent+" marks nothing");continue}const p=q("#law-panel").getBoundingClientRect(),r=m.getBoundingClientRect();is(r.top>=p.top-1&&r.top<p.bottom,x.textContent+" mark out of view")}'
js 'const c=all(".law-cite").find(x=>x.textContent==="Section 7(f)");c.focus()' >/dev/null; key Enter
check "E9 desktop: Section 7(f) opens from the keyboard at the medical emergency words" 'is(/^for responding to a medical emergency/.test(q("#law-panel mark")?.textContent||""),"marked: "+q("#law-panel mark")?.textContent)'
key Escape
check "E9 desktop: Escape closes and returns focus" 'is(document.activeElement.textContent==="Section 7(f)","focus on "+document.activeElement.textContent)'
go 375 812 /questions/delete-my-data
check "E9 phone: the Seventh Schedule opens under its sentence, and Read all shows it" 'const c=all(".law-cite").find(x=>x.textContent==="Seventh Schedule");c.click();await w();const p=q("#law-panel");is(p,"no panel");is(p&&p.getBoundingClientRect().top>c.getBoundingClientRect().top,"not below");q("#law-panel a").click();await w(2500);const t=q("#law-SCH-SEVENTH").getBoundingClientRect().top;is(t>-5&&t<300,"passage at "+Math.round(t))'
go 1280 800 /
check "E5 the front page question opens the deletion answer" 'const a=all(".home-questions a").find(x=>/delete my data/.test(x.textContent));is(a&&a.pathname==="/questions/delete-my-data","link "+(a&&a.pathname));a&&a.click();await w(800);is(/^Can I ask a company/.test(q("h1").textContent),"h1 "+q("h1").textContent)'

}
LAYOUT='is(document.documentElement.scrollWidth<=innerWidth,"scrolls sideways by "+(document.documentElement.scrollWidth-innerWidth));const small=all("a,button,input,summary").filter(e=>e.checkVisibility()).filter(e=>{const r=e.getBoundingClientRect();if(!r.width||e.closest("[hidden]")||e.matches(".skip-link,.law-cite"))return false;const p=e.parentElement;const inline=e.tagName==="A"&&p&&/^(P|SPAN|LI|DD)$/.test(p.tagName)&&getComputedStyle(e).display==="inline"&&p.innerText.trim()!==e.innerText.trim();return !inline&&r.height<43.5});is(!small.length,"under 44px: "+[...new Set(small.map(e=>(e.innerText||e.type).slice(0,24)))].slice(0,8).join(" | "));is(all("h1").length===1,"h1 count");all("a,button").filter(e=>e.checkVisibility()).forEach(e=>is((e.innerText||e.getAttribute("aria-label")||"").trim(),"unnamed control"))'
# The page as a reader sees it months after the build, and with a clock set in the past.
clock() {
  local js; js="$(mktemp)"
  echo "const R=Date,skew=new R('$DAY').getTime()-R.now();Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+skew)}static now(){return R.now()+skew}};" > "$js"
  ab --init-script "$js" open "$BASE/questions/personal-data-breach" >/dev/null; ab wait 1200 >/dev/null
  check "E7 on a clock at $DAY the page says: $SAYS, and does not say: $NOT" "const t=q('.answer-state').innerText;is(t.includes('$SAYS')&&!t.includes('$NOT'),t.slice(0,160))"
}
layout() {
  for v in "375 812" "768 1024" "1280 800" "640 400"; do
    go $v "$P"; check "E12 layout $P at ${v/ /x}$([ "$v" = "640 400" ] && echo ' (1280 at 200% zoom)')" "$LAYOUT"
  done
}

GROUPS_RUN="1-front 2-links 3-wide 4-phone 5-search 5a-later 6-home 7-answer 8-orgs 9-delete 9b-delete-layout 9c-consent 9d-consent-layout 9e-see 9f-see-layout 9g-complain 9h-complain-layout"
group 1-front front & group 2-links links & group 3-wide wide & group 4-phone phone & group 5-search searching & group 9-delete deletion & group 9c-consent consent & group 9e-see seeing & group 9g-complain complaining &
DAY=2027-06-01T06:00:00Z SAYS="have been in force since 13 May 2027" NOT="not in force yet" group 5a-later clock &
# A past clock falls back to the build day, so the page never names 2020. Holds for builds before 13 May 2027.
if [ "$(date +%Y%m%d)" -lt 20270513 ]; then
  GROUPS_RUN="$GROUPS_RUN 5b-past"
  DAY=2020-01-01T06:00:00Z SAYS="they are not in force yet" NOT="2020" group 5b-past clock &
fi
wait
P=/ group 6-home layout & P=/questions/personal-data-breach group 7-answer layout & P=/for-organisations group 8-orgs layout & P=/questions/delete-my-data group 9b-delete-layout layout & P=/questions/take-back-consent group 9d-consent-layout layout & P=/questions/see-my-data group 9f-see-layout layout & P=/questions/complain group 9h-complain-layout layout &
wait
TMP="$DIR/all"; cat "$DIR"/[0-9]*-* > "$TMP"
# Every group must have reported: a missing one is a failure, not a pass.
for g in $GROUPS_RUN; do [ -s "$DIR/$g" ] || echo "- FAIL no results: group $g" >> "$TMP"; done

{ echo "# Browser checks: plain answers"; echo; echo "Base: $BASE · $(date '+%Y-%m-%d %H:%M')"; echo; cat "$TMP"; } > "$OUT"
[ "$OUT" = /dev/stdout ] || cat "$TMP"
! grep -q "^- FAIL" "$TMP"
