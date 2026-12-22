"""The 3D map page: trying a quest out (accept it, hunt, talk, go somewhere, reward) and riding as any transformation.
Nothing of it is written anywhere. Written for this project."""

QUEST_JS = r"""
/* ---- a quest on trial ---- */
let quest=null,questList=null,questFor=-1,rides=null;
async function loadQuests(t){questFor=S.map;try{questList=await(await fetch('quests/'+encodeURIComponent(t||''))).json()}catch(e){questList=[]}side();panel()}
async function takeQuest(id){const r=await fetch('quest/'+id);if(!r.ok)return;const q=await r.json();quest={...q,have:q.goals.map(()=>0),over:false};if(!walk)setWalk(true);if(!play&&q.goals.some(g=>g.monster))await setPlay(true);side();panel();toast(q.name||q.task);cv.focus()}
function questStep(i,n){if(!quest||quest.over)return;const g=quest.goals[i],was=quest.have[i];quest.have[i]=Math.min(g.amount,was+n);if(quest.have[i]===was)return;if(quest.goals.every((g,k)=>quest.have[k]>=g.amount)){quest.over=true;toast(W.qdone)}else toast(g.text+'  '+quest.have[i]+' / '+g.amount);side();panel()}
function questKill(v){if(quest&&!quest.over)quest.goals.forEach((g,i)=>{if((g.monster===v||g.any)&&!g.npc)questStep(i,g.item?(Math.random()<.6?1:0):1)})}
function questTalk(v){if(quest&&!quest.over)quest.goals.forEach((g,i)=>{if(g.npc===v)questStep(i,g.amount)})}
function questGo(){if(quest&&!quest.over&&walk)quest.goals.forEach((g,i)=>{if(g.map===S.map&&(g.x<0||Math.hypot(g.x/2-walk.x,g.y/2-walk.z)<3))questStep(i,g.amount)})}
function questBox(s){el('h2',s,{textContent:W.quest});if(quest){const b=el('div',s,{className:'quest'});el('b',b,{textContent:(quest.name||'')+'  #'+quest.id});if(quest.task)el('p',b,{textContent:quest.task});
quest.goals.forEach((g,i)=>{const r=el('div',b,{className:'r'}),ok=quest.have[i]>=g.amount;el('span',r,{textContent:(ok?'✓ ':'○ ')+g.text+(g.amount>1?'  '+quest.have[i]+' / '+g.amount:'')});if(!ok)el('button',r,{textContent:W.qskip,title:W.qskiphint,onclick:()=>questStep(i,g.amount)})});
if(quest.over){el('p',b,{textContent:W.qreward+': '+(quest.prizes.join('  ·  ')||'—')});for(const[n,t]of quest.next)el('button',b,{className:'l',textContent:W.qnext+': '+(t||'#'+n),onclick:()=>takeQuest(n)})}el('button',b,{textContent:W.qdrop,onclick:()=>{quest=null;side();panel()}});return}
if(questFor!==S.map){const r=el('div',s,{className:'r'});el('button',r,{textContent:W.qshow,onclick:()=>loadQuests('')});return}
const f=el('input',s,{type:'search',placeholder:W.qfind,ariaLabel:W.qfind,onchange:e=>loadQuests(e.target.value)});f.style.width='100%';if(!questList.length)el('div',s,{id:'info',textContent:W.qnone});const l=el('div',s,{className:'found'});for(const[n,t,lv]of questList)el('button',l,{textContent:(lv?W.level+' '+lv+'  ':'')+(t||'#'+n),title:'#'+n,onclick:()=>takeQuest(n)})}
/* ---- riding: specialist cards, mounts and every other shape of a player ---- */
async function loadRides(){try{rides=await(await fetch('rides')).json()}catch(e){rides=[]}for(const r of rides)if(!B.who.some(w=>w[0]===r[0]))B.who.push(r);side();panel()}
const riding=()=>who>=16777216;
"""
