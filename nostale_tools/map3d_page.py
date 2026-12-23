"""The page of the 3D map (WebGL 2, no libraries, nothing loaded from the internet).  Written for this project."""

from .fx_js import FX_JS
from .life_js import LIFE_JS
from .play_js import PLAY_JS
from .sets_js import SETS_JS
from .quest_js import QUEST_JS
from .work_js import WORK_JS

WORDS = {
    "title": "3D map", "loading": "Loading the map…", "nogl": "This browser cannot draw 3D (WebGL 2 is missing). "
    "Try Edge or Chrome.", "lost": "The program was closed.", "view": "View", "game": "Like in the game", "top": "From above",
    "fit": "Whole map", "layers": "Show", "tall": "Trees, poles and walls", "large": "Houses and rocks",
    "small": "Small things", "flat": "Ground, water and paths", "effects": "Effects", "moving": "Moving parts", "grid": "Walkable cells",
    "marks": "Portals, monsters, NPCs", "figures": "Pictures of monsters", "mini": "Small map", "picture": "Save as picture", "who": "Who walks", "shade": "Shadows on the ground", "light": "Light of the map", "slow": "Moving parts are off now: this computer draws them too slowly.", "fog": "Fog", "selected": "Selected",
    "none": "Click an object on the map.", "height": "height", "turn": "turn °", "size": "size", "apply": "Apply",
    "copy": "Copy", "delete": "Delete", "undo": "Undo", "save": "Save", "add": "Add objects",
    "model": "Model number", "place": "Put it on the map", "placehint": "Click where it should stand. Esc stops.",
    "thismap": "Models of this map", "favourites": "Favourites", "snap": "Snap to cells", "saved": "Saved.",
    "notsaved": "Not saved yet", "mood": "Mood", "objects": "objects", "pickground": "Ground can be selected too",
    "shape": "Shape the ground", "g_up": "Raise", "g_down": "Lower", "g_smooth": "Smooth", "g_level": "Make level",
    "shapehint": "Drag over the ground. Trees and houses move with it. Esc stops.",
    "light2": "Paint the shadows on the ground", "l_wipe": "Wipe a shadow", "l_dark": "Make darker", "l_auto": "New shadows from the objects",
    "lighthint": "For the shadow that stays when a house is gone. Esc stops.",
    "cells": "Paint where players can walk", "b_block": "Block", "b_walk": "Walkable", "b_safe": "Safe from monsters",
    "b_unsafe": "Not safe", "brush": "Brush", "brushhint": "Paint with the left button. Esc stops.",
    "markhint": "Drag to move it, click to pick it (server world)",
    "sets": "Sets (a house with all that belongs to it)", "setown": "My sets", "setmap": "Buildings of a map", "setname": "Name of the set", "setkeep": "Keep as a set", "setkept": "Kept. It can be put on every map now.",
    "sethint": "Select objects (a house: With what belongs to it) and keep them here as a set. It works on every map.", "setput": "Click where it should stand. Q / E turn it, Esc stops.",
    "row": "Row along a line", "rowone": "Select one piece of the fence, wall or road first.", "rowhint": "Click where the row begins, then click corner after corner. Esc stops.", "rownext": "Now click where it should go.",
    "silent": "says and sells nothing yet.", "close": "Close", "shop": "Shop", "server": "The server does this.", "weather": "Weather", "snow": "Snow", "rain": "Rain", "leaves": "Falling leaves",
    "before": "This is how the map is in the file. Nothing can be changed here.", "showbefore": "As it was before", "now": "Back to my map", "film": "Make a film", "filmstop": "Stop the film", "filmdone": "The film is in your downloads.", "nofilm": "This browser cannot make films.",
    "paint": "Paint the ground", "paintshow": "Show the grounds of this map", "paintfrom": "Grounds of map", "painthint": "Paint with the left button. It lies on the ground like the paths of the game. Esc stops.",
    "quest": "Try a quest out", "qshow": "Quests for this map", "qfind": "Number or words of any quest", "qnone": "No quest was found.", "qdone": "Quest done!", "qreward": "Reward",
    "qnext": "Next quest", "qdrop": "Put the quest away", "qskip": "skip", "qskiphint": "Take this part as done", "rides": "Specialist cards and mounts too",
    "near": "Maps next door", "nearport": "Where the portals lead", "nearoff": "Take them away", "nearnum": "Map number", "north": "above", "east": "on the right", "south": "below", "west": "on the left",
    "nearput": "Put it there", "nearhint": "Only to look at: click a portal to go there and change something.", "nearwait": "Fetching the maps next door…", "nearnone": "No portal of your server world leads from here to another map.",
    "season": "Season of the whole map", "winter": "Winter", "spring": "Spring", "autumn": "Autumn", "asgame": "As in the game",
    "seasonwait": "Painting grass and trees… this can take a minute.", "seasondone": "Done. Only this map changed.",
    "work": "Check and go back", "check": "Mistakes on this map", "checkrun": "Look for mistakes", "checking": "Looking…", "found": "places to look at", "fine": "Nothing wrong was found.",
    "steps": "What I did (go back to any step)", "nosteps": "Nothing was changed yet.", "change": "a change", "backto": "Take back everything up to here", "play": "Try it out", "playon": "Monsters come alive", "playoff": "Stop the fight", "attack": "Attack", "kills": "Beaten", "lostfight": "You lost. Up again in 3 seconds.",
    "nomobs": "There are no monsters on this map yet. Put some down below.", "playhint": "Click a monster to attack it, or use the skills. They hit back.",
    "rough": "A rough estimate without upgrades, dodging and critical hits. Nothing of it is saved.",
    "skills": "Skills", "skillhint": "Click or 1-9: the walker casts it on the nearest monster, or in front of him.", "nofx": "This skill has no effect picture.",
    "sound": "Sound", "sounds": "Sounds of skills", "volume": "Volume", "music": "Music", "nomusic": "No music",
    "walk": "Walk on the map", "walkhint": "Click where to go, or W A S D. Shift: faster. Portals work. Esc stops.",
    "beings": "Monsters and NPCs", "find": "Name or number", "count": "How many", "asnpc": "As NPC",
    "beinghint": "Click where it should stand. Esc stops.", "nobeing": "Nothing found.", "level": "level", "edit": "Edit…", "through": "Go through", "inworld": "Shop, dialog…", "editing": "It opens in the window of the program.",
    "many": "Several at once", "spread": "How far apart", "rturn": "Turned at random", "rsize": "Different sizes",
    "under": "Block the cells under it", "blocked": "Blocked cells", "portals": "Portals",
    "newportal": "New portal", "gate1": "Click where the portal should stand. Esc stops.", "gate2": "Now pick the map it leads to.",
    "gate3": "Click where the other end should stand. Esc stops.", "both": "And one back", "mapfind": "Map: name or number",
    "gatedone": "The portal is there. Walk through it to try it.", "gomap": "Go to another map", "help": "Help", "same": "Select all of this model", "family": "Whole tree", "around": "With what belongs to it", "plant": "Plant more of it", "planthint": "Click where they should stand, or hold the button and paint a line of them (Several at once: how many). Esc stops.", "focus": "Go there", "sky": "Fire and lights", "skyhint": "Click where it should stand. Esc stops.", "airhint": "Over the whole map, as thick as the game has it. Click again for more.", "airoff": "Clear the air", "signpic": "Sign with your picture…",
    "h1": "Left click: select. Ctrl + click: several. Ctrl + drag: select with a box.",
    "h2": "Drag an object: move it. Shift + drag: up and down.",
    "h3": "Drag the ground: move the view. Right drag: turn the view. Wheel: closer.",
    "h4": "W A S D: fly. Q E: turn the object. R F: up, down. + -: larger, smaller.",
    "h5": "Delete, Ctrl + D (copy), Ctrl + Z (undo), Ctrl + S (save), G (go there), Esc.",
}

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><title>3D</title><style>
:root{--bg:#121419;--p:#1b1e25;--f:#232731;--l:#2f3440;--t:#e8eaee;--d:#9aa1ad;--a:#d6aa4c}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:var(--bg);color:var(--t);font:13px "Segoe UI",system-ui,sans-serif;overflow:hidden}
#w{display:flex;height:100%}#v{flex:1;position:relative;min-width:0;overflow:hidden}canvas#c{width:100%;height:100%;display:block;outline:none}
#s{width:288px;background:var(--p);border-left:1px solid var(--l);overflow-y:auto;padding:14px}
h1{font-size:16px;margin:0 0 2px;color:var(--a)}h2{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--d);margin:18px 0 6px;font-weight:600}
button{background:var(--f);color:var(--t);border:0;padding:7px 10px;font:inherit;cursor:pointer;border-radius:3px}button:hover{background:var(--l)}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--a)}button.a{background:var(--a);color:#1a1406;font-weight:600}button:disabled{opacity:.45;cursor:default}
.r{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}label.c{display:flex;gap:8px;align-items:center;padding:3px 0;cursor:pointer}
.g{display:grid;grid-template-columns:auto 1fr auto 1fr;gap:6px;align-items:center;color:var(--d)}
input[type=number],input[type=text],select{width:100%;background:var(--f);border:1px solid var(--l);color:var(--t);padding:5px 6px;font:inherit;border-radius:3px}
input[type=checkbox]{accent-color:var(--a)}#info{color:var(--d)}#toast{position:absolute;left:50%;bottom:22px;transform:translateX(-50%);background:#000c;padding:8px 14px;border-radius:4px;opacity:0;transition:opacity .2s;pointer-events:none;max-width:70%}
#toast.on{opacity:1}#toast,#load,#box,#pos{z-index:200000}#load{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:var(--bg);font-size:16px;color:var(--d);padding:20px;text-align:center}
#pos{position:absolute;left:10px;bottom:8px;color:#fff;text-shadow:0 1px 2px #000;pointer-events:none}#box{position:absolute;border:1.5px dashed var(--a);display:none;pointer-events:none}
#marks span{position:absolute;transform:translate(-50%,-100%);font-size:11px;padding:1px 5px;border-radius:3px;white-space:nowrap;pointer-events:auto;cursor:grab;user-select:none;touch-action:none;display:flex;flex-direction:column;align-items:center}
#marks .gate::after{content:'';width:46px;height:20px;border-radius:50%;border:3px solid #7cc4ff;box-shadow:0 0 14px #7cc4ff,inset 0 0 10px #7cc4ff;margin-top:4px;opacity:.85}
#marks b{font-weight:400;background:#000a;padding:1px 5px;border-radius:3px;order:-1}#marks img{image-rendering:pixelated;pointer-events:none}
#mini{position:absolute;left:10px;top:10px;width:170px;height:170px;cursor:pointer;z-index:150000;border:1px solid #0008;border-radius:4px;opacity:.92;touch-action:none}
#me{position:absolute;transform:translate(-50%,-100%);pointer-events:none;image-rendering:pixelated;display:none}#pin{position:absolute;width:16px;height:16px;border-radius:50% 50% 50% 0;background:var(--a);transform:translate(-50%,-120%) rotate(-45deg);display:none;border:2px solid #1a1406;pointer-events:none}
#found,.found{display:grid;gap:3px;max-height:260px;overflow-y:auto;margin:6px 0}#found button,.found button{display:flex;gap:8px;align-items:center;text-align:left;padding:3px 8px}#found img{width:34px;height:34px;object-fit:contain}#found small,.found small{color:var(--d);margin-left:auto}#found button.a small,.found button.a small{color:inherit}
.pal{display:grid;grid-template-columns:repeat(6,1fr);gap:4px;margin:6px 0}.pal button{aspect-ratio:1;padding:0;background:#000 center/cover;border:2px solid transparent}.pal button.a{border-color:var(--a)}
#sky{position:absolute;inset:0;pointer-events:none;display:none;z-index:119999}#dlg{position:absolute;left:50%;bottom:26px;transform:translateX(-50%);width:min(520px,92%);max-height:70%;overflow-y:auto;background:#1d1a14f5;border:2px solid #8a6d2f;padding:12px 16px;display:none;z-index:160000}#dlg .h{display:flex;justify-content:space-between;align-items:center;color:var(--a);font-size:15px}#dlg p{white-space:pre-wrap;color:#efe6cf;line-height:1.5;margin:10px 0}#dlg .l{display:block;width:100%;text-align:left;background:#3a321f;color:#f3e6b8;margin-top:4px}#dlg .l:hover{background:#55492b}.shop{display:grid;grid-template-columns:1fr 1fr;gap:4px;margin-top:10px}.shop div{display:flex;gap:8px;align-items:center;background:#0004;padding:4px 8px}.shop img{width:28px;height:28px;object-fit:contain}.shop small{margin-left:auto;color:#d6aa4c}
#mehp{position:absolute;width:54px;height:6px;margin-left:-27px;background:#000a;border:1px solid #000;display:none;z-index:99999;pointer-events:none}#mehp i{display:block;height:100%;background:#5fd38a}#fl{position:absolute;inset:0;pointer-events:none;z-index:120000;overflow:hidden}#fl b{position:absolute;transform:translate(-50%,-50%);font:700 15px "Segoe UI",sans-serif;text-shadow:0 0 3px #000,0 1px 2px #000;white-space:nowrap}#marks .hurt::before{content:"";width:44px;height:5px;order:-2;margin-bottom:2px;border:1px solid #000;background:linear-gradient(90deg,#ff6b5a var(--hp),#0009 var(--hp))}
.sets{display:grid;grid-template-columns:repeat(2,1fr);gap:6px;margin:6px 0;max-height:420px;overflow-y:auto}.sets button{padding:2px;position:relative;overflow:hidden}.sets canvas{width:100%;display:block}.sets i{position:absolute;left:4px;bottom:3px;font:600 11px sans-serif;text-shadow:0 0 3px #000}
#bar{display:grid;grid-template-columns:repeat(6,1fr);gap:4px;margin:6px 0}#bar button{padding:2px;aspect-ratio:1;position:relative;overflow:hidden;font-size:10px}#bar img{width:100%;height:100%;object-fit:contain;image-rendering:pixelated}#bar i{position:absolute;right:2px;bottom:0;font:600 10px sans-serif;text-shadow:0 0 3px #000,0 0 2px #000}
#th{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}#th button{padding:0;aspect-ratio:1;position:relative;overflow:hidden}#th canvas{width:100%;height:100%;display:block}
#th i{position:absolute;left:3px;bottom:2px;font:10px sans-serif;color:var(--d);text-shadow:0 0 3px #000}#help p{margin:4px 0;color:var(--d)}
</style></head><body><div id="w"><div id="v"><canvas id="c" tabindex="0"></canvas><div id="marks"></div><img id="me" alt=""><div id="pin"></div><div id="mehp"><i></i></div><div id="fl"></div><canvas id="sky"></canvas><div id="dlg" role="dialog"></div><canvas id="mini" width="340" height="340"></canvas><div id="box"></div>
<div id="pos"></div><div id="toast" role="status"></div><div id="load"></div></div><div id="s"></div></div><script>
"use strict";
const B=/*BOOT*/null,W=B.words,$=i=>document.getElementById(i),cv=$('c');
document.title=W.title;$('load').textContent=W.loading;
const gl=cv.getContext('webgl2',{antialias:true,alpha:false,powerPreference:'high-performance'});
if(!gl){$('load').textContent=W.nogl;throw new Error('no webgl2')}
const el=(t,p,o)=>{const e=document.createElement(t);Object.assign(e,o||{});if(p)p.append(e);return e};
let toastT;function toast(t){const e=$('toast');e.textContent=t;e.classList.add('on');clearTimeout(toastT);toastT=setTimeout(()=>e.classList.remove('on'),2600)}
/* ---- maths ---- */
const V={add:(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub:(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul:(a,k)=>[a[0]*k,a[1]*k,a[2]*k],
dot:(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],
norm:a=>{const l=Math.hypot(...a)||1;return[a[0]/l,a[1]/l,a[2]/l]}};
function qmul(a,b){return[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]]}
function qrot(q,v){const u=[q[0],q[1],q[2]],t=V.mul(V.cross(u,v),2);return V.add(V.add(v,V.mul(t,q[3])),V.cross(u,t))}
const heading=q=>Math.atan2(2*(q[0]*q[2]+q[3]*q[1]),1-2*(q[1]*q[1]+q[0]*q[0]))*180/Math.PI;
function mmul(a,b){const o=new Float32Array(16);for(let i=0;i<4;i++)for(let j=0;j<4;j++){let s=0;for(let k=0;k<4;k++)s+=a[k*4+j]*b[i*4+k];o[i*4+j]=s}return o}
function minv(m){const i=new Float32Array(16),a=m;let b=[a[0]*a[5]-a[1]*a[4],a[0]*a[6]-a[2]*a[4],a[0]*a[7]-a[3]*a[4],a[1]*a[6]-a[2]*a[5],a[1]*a[7]-a[3]*a[5],a[2]*a[7]-a[3]*a[6],a[8]*a[13]-a[9]*a[12],a[8]*a[14]-a[10]*a[12],a[8]*a[15]-a[11]*a[12],a[9]*a[14]-a[10]*a[13],a[9]*a[15]-a[11]*a[13],a[10]*a[15]-a[11]*a[14]];
let d=b[0]*b[11]-b[1]*b[10]+b[2]*b[9]+b[3]*b[8]-b[4]*b[7]+b[5]*b[6];if(!d)return i;d=1/d;
i[0]=(a[5]*b[11]-a[6]*b[10]+a[7]*b[9])*d;i[1]=(a[2]*b[10]-a[1]*b[11]-a[3]*b[9])*d;i[2]=(a[13]*b[5]-a[14]*b[4]+a[15]*b[3])*d;i[3]=(a[10]*b[4]-a[9]*b[5]-a[11]*b[3])*d;
i[4]=(a[6]*b[8]-a[4]*b[11]-a[7]*b[7])*d;i[5]=(a[0]*b[11]-a[2]*b[8]+a[3]*b[7])*d;i[6]=(a[14]*b[2]-a[12]*b[5]-a[15]*b[1])*d;i[7]=(a[8]*b[5]-a[10]*b[2]+a[11]*b[1])*d;
i[8]=(a[4]*b[10]-a[5]*b[8]+a[7]*b[6])*d;i[9]=(a[1]*b[8]-a[0]*b[10]-a[3]*b[6])*d;i[10]=(a[12]*b[4]-a[13]*b[2]+a[15]*b[0])*d;i[11]=(a[9]*b[2]-a[8]*b[4]-a[11]*b[0])*d;
i[12]=(a[5]*b[7]-a[4]*b[9]-a[6]*b[6])*d;i[13]=(a[0]*b[9]-a[1]*b[7]+a[2]*b[6])*d;i[14]=(a[13]*b[1]-a[12]*b[3]-a[14]*b[0])*d;i[15]=(a[8]*b[3]-a[9]*b[1]+a[10]*b[0])*d;return i}
const xf=(m,p)=>{const w=m[3]*p[0]+m[7]*p[1]+m[11]*p[2]+m[15];return[(m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12])/w,(m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13])/w,(m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14])/w,w]};
/* ---- shaders ---- */
const VS=`#version 300 es
layout(location=0) in vec3 p;layout(location=1) in vec3 n;layout(location=2) in vec2 t;
layout(location=3) in vec4 ip;layout(location=4) in vec4 iq;layout(location=5) in vec4 ic;layout(location=6) in vec2 ii;
uniform mat4 M,A;uniform vec4 ut;uniform vec3 us;uniform vec2 uo;out vec3 N;out vec2 T;out vec4 C;out vec3 P;flat out vec2 I;
vec3 r(vec4 q,vec3 v){vec3 a=2.*cross(q.xyz,v);return v+q.w*a+cross(q.xyz,a);}
void main(){P=r(iq,(A*vec4(p,1.)).xyz*ip.w*(1.+us))+ip.xyz;N=r(iq,mat3(A)*n);T=t+uo;C=ic*(1.-ut);I=ii;gl_Position=M*vec4(P,1.);}`;
const FS=`#version 300 es
precision highp float;in vec3 N;in vec2 T;in vec4 C;in vec3 P;flat in vec2 I;uniform sampler2D X;uniform sampler2D G;
uniform vec3 amb,sun,fogC,eye;uniform vec2 fog;uniform vec4 opt;uniform vec2 gs;uniform float fx,fl;uniform sampler2D L;uniform vec4 lb;out vec4 o;
void main(){vec4 x=texture(X,T);if(fx<.5&&x.a<.4)discard;if(fx>.5&&x.a<.02)discard;vec3 c=x.rgb*C.rgb;
vec3 n=normalize(N);if(!gl_FrontFacing)n=-n;
if(fx<.5){if(opt.x>.5){float l=max(dot(n,normalize(vec3(-.35,.85,.45))),0.);c*=min(amb+sun*(.32+.62*l),vec3(1.35));}
else c*=.62+.42*max(dot(n,normalize(vec3(-.35,.85,.45))),0.);
if(opt.w>.5&&fl>.5&&n.y>.2){vec2 h=vec2((P.x-lb.x)/(lb.z-lb.x),(lb.w-P.z)/(lb.w-lb.y));if(h.x>0.&&h.y>0.&&h.x<1.&&h.y<1.)c*=texture(L,h).rgb;}
if(opt.z>.5&&fl>.5&&n.y>.35){vec2 g=P.xz*2.;if(g.x>=0.&&g.y>=0.&&g.x<gs.x&&g.y<gs.y){int v=int(texelFetch(G,ivec2(g),0).r*255.+.5);
vec2 e=abs(fract(g)-.5);float ln=step(.45,max(e.x,e.y))*.18;vec3 k=(v&1)==1?vec3(.95,.2,.16):(v&8)==8?vec3(.25,.85,.5):vec3(.95,.9,.7);
c=mix(c,k,((v&1)==1?.42:(v&8)==8?.25:.1)+ln);}}
if(opt.y>.5)c=mix(c,fogC,clamp((distance(P,eye)-fog.x)/max(fog.y-fog.x,.1),0.,1.));}
if(I.y>.5)c=mix(c,vec3(1.,.72,.2),.45);if(I.y>1.5)c=mix(c,vec3(.4,.9,1.),.4);o=vec4(c,fx>.5?x.a*C.a:1.);}`;
const PS=`#version 300 es
precision highp float;in vec2 T;flat in vec2 I;in vec4 C;in vec3 P;in vec3 N;uniform sampler2D X;layout(location=0) out vec4 a;layout(location=1) out vec4 b;
vec4 pk(float v){vec3 e=fract(v*vec3(1.,255.,65025.));e-=e.yzz*vec3(1./255.,1./255.,0.);return vec4(e,1.);}
void main(){if(texture(X,T).a<.4)discard;float i=I.x;a=vec4(mod(i,256.),mod(floor(i/256.),256.),floor(i/65536.),255.)/255.;b=pk(min(gl_FragCoord.z,.9999999));}`;
function prog(v,f){const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);
if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(h));gl.attachShader(p,h)}gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));
const u={};for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){const n=gl.getActiveUniform(p,i).name;u[n]=gl.getUniformLocation(p,n)}return{p,u}}
const main=prog(VS,FS),pick=prog(VS,PS);
/* ---- data ---- */
let S=null,O=new Map(),models=new Map(),rev=-1,sel=new Set(),cells=null,cellTex=null,ghost=null,placing=null,skying=null,signPic=null,need=true,busy=0;
const tex=new Map(),aniso=gl.getExtension('EXT_texture_filter_anisotropic');
const show={tall:1,large:1,small:1,flat:1,effects:1,moving:1,grid:0,marks:1,figures:1,mini:1,shade:1,light:0,fog:0};
function texture(id){let t=tex.get(id);if(t)return t.t;t={t:gl.createTexture(),ok:false};tex.set(id,t);const h=Math.imul(id,2654435761)>>>8;
gl.bindTexture(gl.TEXTURE_2D,t.t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([110+(h&63),120+(h>>8&63),100+(h>>16&63),255]));
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
if(id>=0){busy++;const i=new Image();i.onload=()=>{gl.bindTexture(gl.TEXTURE_2D,t.t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,i);gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
if(aniso)gl.texParameterf(gl.TEXTURE_2D,aniso.TEXTURE_MAX_ANISOTROPY_EXT,4);t.ok=true;busy--;need=true};i.onerror=()=>{busy--};i.src='tex/'+id+(freshOf[id]?'?'+freshOf[id]:'')}return t.t}
async function loadModels(keys){keys=keys.filter(k=>!models.has(k));if(!keys.length)return;for(let a=0;a<keys.length;a+=40){const part=keys.slice(a,a+40);
const r=await fetch('models/'+part.join(','));if(!r.ok)throw new Error(await r.text());const b=await r.arrayBuffer(),n=new DataView(b).getUint32(0,true),meta=JSON.parse(new TextDecoder().decode(new Uint8Array(b,4,n)));
const vb=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,vb);gl.bufferData(gl.ARRAY_BUFFER,new Uint8Array(b,4+n),gl.STATIC_DRAW);
for(const k of part){const m=meta[k];if(!m){models.set(k,null);continue}const vao=gl.createVertexArray(),ib=gl.createBuffer();gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,vb);
[[0,3,0],[1,3,12],[2,2,24]].forEach(([i,c,o])=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,c,gl.FLOAT,false,32,o)});gl.bindBuffer(gl.ARRAY_BUFFER,ib);
[[3,4,0],[4,4,16],[5,4,32],[6,2,48]].forEach(([i,c,o])=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,c,gl.FLOAT,false,56,o);gl.vertexAttribDivisor(i,1)});gl.bindVertexArray(null);
for(const p of m.parts)texture(p[0]);models.set(k,{...m,vao,ib,n:0,nfx:0,dirty:true})}$('load').textContent=W.loading+' '+Math.round(100*Math.min(1,(a+40)/keys.length))+'%'}}
const row=r=>({id:r[0],m:r[1],k:r[2],p:[r[3],r[4],r[5]],q:[r[6],r[7],r[8],r[9]],s:r[10],c:[r[11]/255,r[12]/255,r[13]/255,r[14]/255],add:r[15],an:r[16],bb:Array.isArray(r[17])?r[17]:null});
const layerOf=o=>o.k===3?'effects':(S.shapes[o.m]||'small'),visible=o=>!!show[layerOf(o)];
const dirtyModel=k=>{const m=models.get(k);if(m)m.dirty=true;need=true};
let near=[];const byModel=new Map();function regroup(){byModel.clear();for(const o of near.length&&!wasO?[...O.values(),...near.flatMap(n=>n.rows)]:O.values()){let l=byModel.get(o.m);if(!l)byModel.set(o.m,l=[]);l.push(o)}for(const m of models.values())if(m)m.dirty=true;need=true}
function fill(k,m){const l=(byModel.get(k)||[]).filter(visible);if(ghost&&ghost.m===k)l.push(ghost);if(ghosts.length&&!picking_)for(const o of ghosts)if(o.m===k)l.push(o);l.sort((a,b)=>(a.k===3)-(b.k===3)||(a.add||0)-(b.add||0)||String(a.an||"").localeCompare(String(b.an||"")));const f=new Float32Array(l.length*14);
l.forEach((o,i)=>f.set([...o.p,o.s,...(o.bb?qmul(camQ,o.bb):o.q),...o.c,o.id,o===ghost||o.id===0&&!o.near?2:sel.has(o.id)?1:0],i*14));m.nfx=l.filter(o=>o.k===3).length;m.n=l.length-m.nfx;m.nadd=l.filter(o=>o.k===3&&o.add).length;m.runs=[];l.forEach((o,i)=>{if(o.k!==3)return;const r=m.runs[m.runs.length-1],a=String(o.an||"");if(r&&r[2]===!!o.add&&r[3]===a)r[1]++;else m.runs.push([i,1,!!o.add,a,o.an])});m.lives=m.runs.some(r=>r[4]);m.bb=l.some(o=>o.bb);
m.gr=S.shapes[k]==='flat'||l.some(o=>o.k===1);m.data=f;gl.bindBuffer(gl.ARRAY_BUFFER,m.ib);gl.bufferData(gl.ARRAY_BUFFER,f,gl.DYNAMIC_DRAW);m.dirty=false}
function instOff(m,first){gl.bindBuffer(gl.ARRAY_BUFFER,m.ib);[[3,4,0],[4,4,16],[5,4,32],[6,2,48]].forEach(([i,c,o])=>gl.vertexAttribPointer(i,c,gl.FLOAT,false,56,first*56+o))}
/* ---- moving parts: every object of such a model has its own matrix, made anew for the time shown ---- */
const ID=new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);let clock=0;
function at4(k,t,q){let i=0;while(i<k.length-1&&k[i+1][0]<=t)i++;const a=k[i],b=k[Math.min(i+1,k.length-1)],w=b[0]>a[0]?Math.min(1,Math.max(0,(t-a[0])/(b[0]-a[0]))):0;
let s=1;if(q){let d=0;for(let j=1;j<5;j++)d+=a[j]*b[j];if(d<0)s=-1}const o=[];for(let j=1;j<a.length;j++)o.push(a[j]*(1-w)+b[j]*w*s);if(q){const l=Math.hypot(...o)||1;return o.map(v=>v/l)}return o}
function pose(m){const t=m.time&&show.moving?clock%m.time:0;m.pose=[];for(const[par,p0,q0,s0,mv]of m.tree){const p=mv.p?at4(mv.p,t):p0,q=mv.q?at4(mv.q,t,1):q0,s=mv.s?at4(mv.s,t):s0,o=new Float32Array(16);
[[1,0,0],[0,1,0],[0,0,1]].forEach((e,i)=>{const v=qrot(q,V.mul(e,s[i]));o.set(v,i*4)});o.set([...p,1],12);m.pose.push(par<0?o:mmul(m.pose[par],o))}}
const place4=(u,m,p)=>gl.uniformMatrix4fv(u.A,false,p.length>3?m.pose[p[3]]:ID);
/* ---- what the game moves on its maps: colours, sliding pictures, pictures one after the other ---- */
const step4=(k,t)=>{let i=0;while(i<k.length-1&&k[i+1][0]<=t)i++;return k[i][1]};
function live(u,an){let t=[0,0,0,0],s=[0,0,0],o=[0,0],p=0;if(an&&S.anims){const at=(k,n)=>S.anims[k][n],c=at('color',an[0]),m=at('move',an[1]),x=at('pictures',an[2]),ck=show.moving?clock:0;   /* switched off: the first picture, not the empty one of the model */
if(c&&c.k.length)t=at4(c.k,ck%c.T).map(v=>1-v/255);if(m&&m.k.length)o=at4(m.k,ck%m.T);if(m&&m.s)s=at4(m.s,ck%m.T).map(v=>v-1);if(x&&x.k.length)p=step4(x.k,ck%x.T)}
gl.uniform4fv(u.ut,t);gl.uniform3fv(u.us,s);gl.uniform2fv(u.uo,o);return p}
const allFrames=()=>{for(const a of Object.values(S.anims&&S.anims.pictures||{}))for(const k of a.k)texture(k[1])};
/* ---- camera ---- */
const cam={t:[40,0,40],d:60,y:0,x:.85};let camQ=[0,0,0,1],camKey="";function m2q(X,Y,Z){const t=X[0]+Y[1]+Z[2];if(t>0){const s=Math.sqrt(t+1)*2;return[(Y[2]-Z[1])/s,(Z[0]-X[2])/s,(X[1]-Y[0])/s,s/4]}
if(X[0]>Y[1]&&X[0]>Z[2]){const s=Math.sqrt(1+X[0]-Y[1]-Z[2])*2;return[s/4,(Y[0]+X[1])/s,(Z[0]+X[2])/s,(Y[2]-Z[1])/s]}
if(Y[1]>Z[2]){const s=Math.sqrt(1+Y[1]-X[0]-Z[2])*2;return[(Y[0]+X[1])/s,s/4,(Z[1]+Y[2])/s,(Z[0]-X[2])/s]}
const s=Math.sqrt(1+Z[2]-X[0]-Y[1])*2;return[(Z[0]+X[2])/s,(Z[1]+Y[2])/s,s/4,(X[1]-Y[0])/s]}
let eye=[0,0,0],MVP=new Float32Array(16),INV=new Float32Array(16);
function camera(w,h){const cp=Math.cos(cam.x),f=[cp*Math.sin(cam.y),Math.sin(cam.x),cp*Math.cos(cam.y)];eye=V.add(cam.t,V.mul(f,cam.d));
const r=V.norm(V.cross(cam.x>1.569?[0,0,-1]:[0,1,0],f)),R=cam.x>1.55?[Math.cos(cam.y),0,-Math.sin(cam.y)]:r,u=V.cross(f,R),n=Math.max(.05,cam.d*.02),fr=Math.max(400,cam.d*6),t=1/Math.tan(.39);
const vw=new Float32Array([R[0],u[0],f[0],0,R[1],u[1],f[1],0,R[2],u[2],f[2],0,-V.dot(R,eye),-V.dot(u,eye),-V.dot(f,eye),1]);
const pr=new Float32Array([t*h/w,0,0,0,0,t,0,0,0,0,(fr+n)/(n-fr),-1,0,0,2*fr*n/(n-fr),0]);MVP=mmul(pr,vw);INV=minv(MVP);cam.r=R;camQ=m2q(R,u,f);const ck=cam.x.toFixed(3)+","+cam.y.toFixed(3);if(ck!==camKey){camKey=ck;for(const m of models.values())if(m&&m.bb)m.dirty=true}}
function ray(mx,my){const x=mx/cv.clientWidth*2-1,y=1-my/cv.clientHeight*2,a=xf(INV,[x,y,-1]),b=xf(INV,[x,y,1]);return[a,V.norm(V.sub(b,a))]}
function onPlane(mx,my,h){const[a,d]=ray(mx,my);if(Math.abs(d[1])<1e-5)return null;const k=(h-a[1])/d[1];return k>0&&k<5000?V.add(a,V.mul(d,k)):null}
/* ---- drawing ---- */
let groundOnly=false,picking_=false;
function drawAll(P,picking){gl.useProgram(P.p);gl.uniformMatrix4fv(P.u.M,false,MVP);gl.uniform1i(P.u.X,0);gl.activeTexture(gl.TEXTURE0);
for(const[k,m]of models){if(!m)continue;if(m.dirty)fill(k,m);if(!m.n||groundOnly&&!m.gr)continue;gl.uniform1f(P.u.fl||null,m.gr?1:0);gl.bindVertexArray(m.vao);instOff(m,0);if(m.tree)pose(m);for(const p of m.parts){place4(P.u,m,p);gl.bindTexture(gl.TEXTURE_2D,texture(p[0]));gl.drawArraysInstanced(gl.TRIANGLES,p[1],p[2],m.n)}}}
function draw(){const dpr=Math.min(devicePixelRatio||1,2),w=Math.max(2,cv.clientWidth*dpr|0),h=Math.max(2,cv.clientHeight*dpr|0);if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h}
camera(w,h);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,w,h);const bg=show.fog?S.fogColor.map(v=>v/255):[.07,.08,.1];gl.clearColor(...bg,1);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.disable(gl.BLEND);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
gl.useProgram(main.p);const u=main.u;gl.uniform3fv(u.amb,S.ambient.map(v=>v/255));gl.uniform3fv(u.sun,S.sun.map(v=>v/255));gl.uniform3fv(u.fogC,S.fogColor.map(v=>v/255));gl.uniform2fv(u.fog,S.fog);gl.uniform3fv(u.eye,eye);
const lt=S.shade?texture(S.shade):null;gl.uniform4f(u.opt,show.light,show.fog,show.grid&&cellTex?1:0,show.shade&&lt&&tex.get(S.shade).ok?1:0);gl.uniform4f(u.lb,S.bounds[0],S.bounds[2],S.bounds[3],S.bounds[5]);gl.uniform1i(u.L,2);if(lt){gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,lt)}gl.uniform2fv(u.gs,S.cells||[0,0]);gl.uniform1i(u.G,1);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,cellTex||texture(-1));gl.uniform1f(u.fx,0);drawAll(main);
gl.uniform1f(u.fx,1);gl.enable(gl.BLEND);gl.depthMask(false);for(const m of models.values()){if(!m||!m.nfx)continue;if(m.tree)pose(m);gl.bindVertexArray(m.vao);
for(const[first,n,add,,an]of m.runs){instOff(m,first);gl.blendFunc(gl.SRC_ALPHA,add?gl.ONE:gl.ONE_MINUS_SRC_ALPHA);const px=live(u,an);for(const p of m.parts){const id=px||p[0],x=texture(id);if(!tex.get(id).ok)continue;place4(u,m,p);gl.bindTexture(gl.TEXTURE_2D,x);gl.drawArraysInstanced(gl.TRIANGLES,p[1],p[2],n)}}}live(u);
if(FX.live.length){const f=V.norm(V.sub(eye,cam.t));FX.draw(performance.now(),[cam.r,V.cross(f,cam.r),f])}gl.depthMask(true);gl.disable(gl.BLEND);gl.bindVertexArray(null);marks();drawPlay();drawMini()}
/* ---- what is under the mouse ---- */
let pf=null;function pickAt(mx,my){const w=cv.width,h=cv.height;if(!pf||pf.w!==w||pf.h!==h){if(pf){gl.deleteFramebuffer(pf.f);gl.deleteTexture(pf.a);gl.deleteTexture(pf.b);gl.deleteRenderbuffer(pf.d)}pf={w,h,f:gl.createFramebuffer(),a:gl.createTexture(),b:gl.createTexture(),d:gl.createRenderbuffer()};
gl.bindFramebuffer(gl.FRAMEBUFFER,pf.f);[pf.a,pf.b].forEach((t,i)=>{gl.bindTexture(gl.TEXTURE_2D,t);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,w,h);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0+i,gl.TEXTURE_2D,t,0)});
gl.bindRenderbuffer(gl.RENDERBUFFER,pf.d);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,pf.d);gl.drawBuffers([gl.COLOR_ATTACHMENT0,gl.COLOR_ATTACHMENT1])}
camera(w,h);const x=Math.min(w-1,mx/cv.clientWidth*w|0),y=Math.max(0,h-1-(my/cv.clientHeight*h|0));gl.bindFramebuffer(gl.FRAMEBUFFER,pf.f);gl.viewport(0,0,w,h);gl.enable(gl.SCISSOR_TEST);gl.scissor(x,y,1,1);gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST);
gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);const g=ghost,gs=ghosts;if(g){ghost=null;dirtyModel(g.m)}if(gs.length)for(const m of new Set(gs.map(o=>o.m)))dirtyModel(m);picking_=true;drawAll(pick,true);picking_=false;if(gs.length)for(const m of new Set(gs.map(o=>o.m)))dirtyModel(m);if(g){ghost=g;dirtyModel(g.m)}const a=new Uint8Array(4),b=new Uint8Array(4);
gl.readBuffer(gl.COLOR_ATTACHMENT0);gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,a);gl.readBuffer(gl.COLOR_ATTACHMENT1);gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,b);gl.disable(gl.SCISSOR_TEST);gl.bindFramebuffer(gl.FRAMEBUFFER,null);need=true;
const id=a[0]+a[1]*256+a[2]*65536;if(!id)return{id:0,at:onPlane(mx,my,0)};const z=b[0]/255+b[1]/65025+b[2]/16581375;const q=xf(INV,[(x+.5)/w*2-1,(y+.5)/h*2-1,z*2-1]);return{id,at:q.slice(0,3)}}
const groundAt=(mx,my)=>{groundOnly=true;const h=pickAt(mx,my);groundOnly=false;return h.id?h.at:onPlane(mx,my,cam.t[1])};
/* ---- painting the walk grid ---- */
let brush=null;function setBrush(mode){brush=mode&&(!brush||brush.mode!==mode)?{mode,r:/^[glp]_/.test(mode)?brush&&shaping()?brush.r:6:brush&&!shaping()?brush.r:1}:null;if(brush){if(!shaping())show.grid=1;stopPlace();being=gate=null;setWalk(false);if(!cells)brush=null}cv.style.cursor=brush?'crosshair':'';side();panel();need=true}
const freshOf={};function forget(f){for(const k in f)if(freshOf[k]!==f[k]){if(k in freshOf||f[k]){models.delete(+k);tex.delete(+k)}freshOf[k]=f[k]}}
const shaping=()=>brush&&/^[glp]_/.test(brush.mode);let shapeT=0;async function sendShape(g,more){if(!g.pts.length||g.sending){if(!more)g.last=true;return}const pts=g.pts;g.pts=[];g.sending=true;await op({op:'shape',ids:[],mode:g.mode.slice(2),r:g.r,pts,y:g.y0,more:more?1:0});g.sending=false;if(g.last&&g.pts.length){g.last=false;await sendShape(g,false)}else if(g.last&&more){g.last=false;await op({op:'shape',ids:[],mode:'smooth',r:1,pts:[pts[pts.length-1]],more:0})}}
function dab(mx,my){const p=groundAt(mx,my);if(!p||!cells)return;if(/^[lp]_/.test(drag.mode)){const q=drag.pts[drag.pts.length-1];if(!q||Math.hypot(q[0]-p[0],q[1]-p[2])>drag.r*.2){drag.pts.push([+p[0].toFixed(2),+p[2].toFixed(2)]);(drag.ys=drag.ys||[]).push(+p[1].toFixed(2))}return}if(drag.mode.startsWith('g_')){if(drag.y0===undefined)drag.y0=p[1];drag.pts.push([+p[0].toFixed(2),+p[2].toFixed(2)]);if(performance.now()-shapeT>220&&!drag.sending){shapeT=performance.now();sendShape(drag,true)}return}const w=S.cells[0],h=S.cells[1],cx=Math.floor(p[0]*2),cy=Math.floor(p[2]*2),r=brush.r,k=cx+','+cy;if(drag.seen.has(k))return;drag.seen.add(k);drag.pts.push([cx,cy]);
for(let y=cy-r;y<=cy+r;y++)for(let x=cx-r;x<=cx+r;x++)if(x>=0&&y>=0&&x<w&&y<h&&(x-cx)**2+(y-cy)**2<=r*r+r){const i=y*w+x,v=cells[i];cells[i]=brush.mode==='block'?v|1:brush.mode==='walk'?v&~1:brush.mode==='safe'?v|8:v&~8}
gl.bindTexture(gl.TEXTURE_2D,cellTex);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,w,h,0,gl.RED,gl.UNSIGNED_BYTE,cells);gl.pixelStorei(gl.UNPACK_ALIGNMENT,4);need=true}
/* ---- changes ---- */
let working=0;async function op(d){if(wasO){if(d.op!=='select')toast(W.before);return null}if(Object.keys(pend).length&&d.op!=='adjust'&&d.op!=='select'){clearTimeout(pendT);await flush()}working++;try{const r=await fetch('op',{method:'POST',body:JSON.stringify({map:S.map,ids:[...sel],...d})});if(!r.ok){toast(await r.text());await load();return null}
const j=await r.json();rev=j.rev;S.dirty=j.dirty;if(j.fresh)forget(j.fresh);if(j.reload){await load(true);return j}if(j.light)Object.assign(S,{ambient:j.light.ambient,sun:j.light.sun,fogColor:j.light.fogColor,fog:j.light.fog});
if(j.gone)for(const i of j.gone){O.delete(i);sel.delete(i)}if(j.changed){if(j.added&&!planting)sel=new Set(j.changed.map(r=>r[0]));for(const r of j.changed)O.set(r[0],row(r));await loadModels([...new Set(j.changed.map(r=>r[1]))]);regroup()}
need=true;panel();return j}catch(e){toast(W.lost);return null}finally{working--}}
async function load(keep){const r=await fetch('scene');if(!r.ok){$('load').textContent=await r.text();$('load').style.display='flex';return}const j=await r.json(),other=!S||S.map!==j.map;S=j;allFrames();rev=j.rev;if(other&&(j.ambient.some(v=>Math.abs(v-102)>12)||j.sun.some(v=>v<235))){show.light=1}forget(j.fresh||{});O=new Map(j.objects.map(r=>[r[0],row(r)]));
sel=new Set(keep&&!other?[...sel].filter(i=>O.has(i)):j.selected);if(!keep||other)$('load').style.display=other?'flex':$('load').style.display;await loadModels([...new Set(j.objects.map(r=>r[1]))]);
if(j.cells){const c=new Uint8Array(await(await fetch('cells')).arrayBuffer());cells=c;cellTex=cellTex||gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,cellTex);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,j.cells[0],j.cells[1],0,gl.RED,gl.UNSIGNED_BYTE,c);gl.pixelStorei(gl.UNPACK_ALIGNMENT,4);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST)}
if(other){near=[];checks=steps=null;mobs.clear();if(play)play.target=null;thumbs=null;walk=null;mpick=null;view('game')}regroup();$('load').style.display='none';side();panel()}
/* ---- views ---- */
function area(){const c=S.cells;return c?[0,0,c[0]/2,c[1]/2]:[S.bounds[0],S.bounds[2],S.bounds[3],S.bounds[5]]}
function view(w){const[a,b,c,d]=area(),ctr=[(a+c)/2,0,(b+d)/2];if(w==='fit'){cam.t=ctr;cam.d=Math.max(c-a,d-b)*1.15;cam.x=.95;cam.y=0}else if(w==='top'){cam.t=[cam.t[0],0,cam.t[2]];if(cam.d<30)cam.d=60;cam.x=1.5707;cam.y=0}
else{cam.t=[...ctr];cam.d=34;cam.x=.79;cam.y=0;const p=S.selected&&O.get(S.selected[0]);if(p)cam.t=[...p.p]}need=true}
function focus(){const l=[...sel].map(i=>O.get(i)).filter(Boolean);if(!l.length)return;cam.t=V.mul(l.reduce((s,o)=>V.add(s,o.p),[0,0,0]),1/l.length);cam.d=Math.min(cam.d,24);need=true}
const names={portals:'#7cc4ff',monsters:'#ff8f7a',npcs:'#5fd38a'};function marks(){const box=$('marks');me();if(!show.marks||!S.marks.length){if(box.firstChild)box.replaceChildren();return}const w=cv.clientWidth,h=cv.clientHeight,l=[];
for(const m of S.marks){const y=m[4]==null?(m[4]=ground(m[1],m[2])):m[4],q=xf(MVP,[m[1],y+1,m[2]]);if(q[3]>0&&Math.abs(q[0])<1&&Math.abs(q[1])<1)l.push([q[3],q,m])}l.sort((a,b)=>a[0]-b[0]);l.length=Math.min(l.length,120);
while(box.children.length<l.length)mark1(box);while(box.children.length>l.length)box.lastChild.remove();l.forEach(([d,q,m],i)=>{const e=box.children[i];e.style.left=(q[0]+1)/2*w+'px';e.style.top=(1-q[1])/2*h+'px';e.mark=m;e.title=walk?'':W.markhint;e.style.zIndex=Math.round(1e5/d);e.style.outline=mpick&&m[5]===mpick?'1px solid #ffd257':'';e.style.color=names[m[0]]||'#fff';e.classList.toggle('gate',m[0]==='portals');if(e.lastChild.textContent!==m[3])e.lastChild.textContent=m[3];
const i2=e.firstChild,a=play&&mobPic(m),v=show.figures&&m[6]&&!nopic.has(a?a.v:m[6])?a?a.v:m[6]:0;e.classList.toggle('hurt',!!a&&a.hurt);if(a)e.style.setProperty('--hp',100*a.hp+'%');e.style.opacity=a&&a.dead?0:'';i2.style.transform=a&&a.flip?'scaleX(-1)':'';if(i2.v!==v){i2.v=v;i2.style.display=v?'':'none';if(v)i2.src=(a?'mobpic/':'mon/')+v}if(v&&i2.naturalHeight){const k=Math.min(8,h/(2*Math.tan(.39)*q[3])/75);i2.style.width=i2.naturalWidth*k+'px'}})}
const nopic=new Set();function mark1(box){const e=el('span',box,{onpointerdown:e=>{const m=e.currentTarget.mark;if(e.button||!m[5]||brush||placing!==null||being||gate)return;if(walk){if(play&&m[0]==='monsters')play.target=m[5];else if(m[0]==='npcs')talkNpc(m);else walkTo(m[1],m[2]);cv.focus();return}e.preventDefault();held={m,was:m.slice()};cv.style.cursor='grabbing'}}),im=el('img',e,{alt:'',draggable:false});im.onerror=()=>{nopic.add(im.v);im.style.display='none';im.v=0};im.onload=()=>{need=true};el('b',e)}
function ground(x,z){let b=null,bd=1e9;for(const o of O.values())if(o.k!==3&&S.shapes[o.m]==='small'){const d=(o.p[0]-x)**2+(o.p[2]-z)**2;if(d<bd){bd=d;b=o.p[1]}}return b===null?0:b}
/* ---- portals, monsters and NPCs can be moved by their names ---- */
let held=null,heldT=0;addEventListener('pointermove',e=>{if(!held||heldT)return;const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top+14;heldT=requestAnimationFrame(()=>{heldT=0;if(!held)return;const p=groundAt(x,y);if(p){held.on=true;held.m[1]=Math.floor(p[0]*2)/2+.25;held.m[2]=Math.floor(p[2]*2)/2+.25;held.m[4]=p[1];need=true}})});
addEventListener('pointerup',()=>{const h=held;held=null;if(!h)return;cv.style.cursor=brush?'crosshair':'';if(!h.on){pickMark(h.m[5]);return}op({op:'mark',mark:h.m[5],x:Math.floor(h.m[1]*2),y:Math.floor(h.m[2]*2)}).then(j=>{if(!j)Object.assign(h.m,h.was);else toast(h.m[3]+': '+Math.floor(h.m[1]*2)+', '+Math.floor(h.m[2]*2));need=true})});
/* ---- a small wood with one click ---- */
const many={n:1,r:6,turn:1,size:20};let manyOpen=false;function manyBox(s){const d=el('details',s,{open:manyOpen});d.ontoggle=()=>manyOpen=d.open;el('summary',d,{textContent:W.many}).style.cursor='pointer';const g=el('div',d,{className:'g'});g.style.margin='6px 0';
const f=(k,t,a)=>{el('label',g,{textContent:t,htmlFor:'m_'+k});el('input',g,{id:'m_'+k,value:many[k],oninput:e=>many[k]=Math.max(a.min,Math.min(a.max,+e.target.value||a.min)),...a})};f('n',W.count,{type:'number',min:1,max:100});f('r',W.spread,{type:'range',min:1,max:30});f('size',W.rsize+' %',{type:'number',min:0,max:80});
const l=el('label',d,{className:'c'});el('input',l,{type:'checkbox',checked:!!many.turn,onchange:e=>many.turn=e.target.checked?1:0});el('span',l,{textContent:W.rturn})}
function scatter(p,size=1){const pts=[],R=many.r,on=cells&&!blocked(Math.floor(p[0]*2),Math.floor(p[2]*2));for(let i=0;i<many.n;i++){let best=null,bd=-1;for(let c=0;c<12;c++){const a=Math.random()*6.2832,q=Math.sqrt(Math.random())*R,t=[p[0]+Math.cos(a)*q,p[2]+Math.sin(a)*q],d=pts.length?Math.min(...pts.map(o=>Math.hypot(o[0]-t[0],o[2]-t[1]))):9;if(on&&blocked(Math.floor(t[0]*2),Math.floor(t[1]*2)))continue;if(d>bd){bd=d;best=t}}if(!best)continue;
camera(cv.width,cv.height);const s=xf(MVP,[best[0],p[1],best[1]]);let y=p[1],x=best[0],z=best[1];if(s[3]>0&&Math.abs(s[0])<1&&Math.abs(s[1])<1){const h=groundAt((s[0]+1)/2*cv.clientWidth,(1-s[1])/2*cv.clientHeight);if(h&&Math.hypot(h[0]-x,h[2]-z)<6)[x,y,z]=h}
pts.push([x,y,z,many.turn?Math.random()*360:0,size*(1+(Math.random()*2-1)*many.size/100)])}return pts}
const plantSpots=p=>(many.n>1?scatter(p):[[p[0],p[1],p[2],many.turn?Math.random()*360:0]]).map(q=>q.slice(0,4).map(v=>+v.toFixed(3)));const plantAt=p=>op({op:'plant',spots:plantSpots(p)});
function scatterModel(p){const pts=scatter(p,ghost.s);return op({op:'scatter',ids:[],model:placing,items:pts.map(q=>q.map(v=>+v.toFixed(3)))})}
/* ---- putting monsters and NPCs on the map ---- */
let being=null,mpick=null,findT=0,howMany=1,asNpc=0,findText='';
function pickMark(id){mpick=id;if(id&&sel.size)select([]);side();panel();need=true}
function setBeing(b){if(gate)setGate(null);being=being&&b&&being[0]===b[0]?null:b;if(being){stopPlace();if(brush)setBrush(null);setWalk(false);toast(W.beinghint)}cv.style.cursor=being?'copy':'';if(P.found)for(const e of P.found.children)e.className=being&&e.v===being[0]?'a':''}
async function find(){const box=P.found;let l=[];try{l=await(await fetch('find/'+encodeURIComponent(findText))).json()}catch(e){return}if(box!==P.found)return;box.replaceChildren();if(!l.length)el('div',box,{id:'info',textContent:W.nobeing});
for(const b of l){const e=el('button',box,{className:being&&being[0]===b[0]?'a':'',onclick:()=>setBeing(b)});e.v=b[0];const i=el('img',e,{alt:'',loading:'lazy',src:'mon/'+b[0]});i.onerror=()=>{i.style.visibility='hidden'};el('span',e,{textContent:b[1]});el('small',e,{textContent:'#'+b[0]+' · '+W.level+' '+b[2]})}}
function beings(s){el('h2',s,{textContent:W.beings});const m=mpick&&S.marks.find(m=>m[5]===mpick);
if(m){el('div',s,{textContent:m[3]+'  ·  '+Math.floor(m[1]*2)+', '+Math.floor(m[2]*2)});const r=el('div',s,{className:'r'});if(m[0]==='portals'){if(m[7]&&m[7].length)el('button',r,{textContent:W.through,onclick:()=>goMap(m[7][0]).then(j=>{if(j){cam.t=[m[7][1]/2,ground(m[7][1]/2,m[7][2]/2),m[7][2]/2];need=true}})})}else el('button',r,{textContent:W.edit,onclick:()=>op({op:'edit',ids:[],vnum:m[6]}).then(j=>j&&toast(W.editing))});if(m[0]==='npcs')el('button',r,{textContent:W.inworld,onclick:()=>op({op:'world',ids:[],mark:m[5]}).then(j=>j&&toast(W.editing))});if(m[0]!=='portals')el('button',r,{textContent:W.copy,onclick:()=>{asNpc=m[0]==='npcs'?1:0;being=null;side();panel();setBeing([m[6],m[3],''])}});el('button',r,{textContent:W.delete,onclick:goneMark})}
el('input',s,{type:'text',placeholder:W.find,ariaLabel:W.find,value:findText,oninput:e=>{findText=e.target.value;clearTimeout(findT);findT=setTimeout(find,250)}});
const r=el('div',s,{className:'r'});r.style.alignItems='center';el('label',r,{textContent:W.count,htmlFor:'f_n'});const n=el('input',r,{type:'number',id:'f_n',min:1,max:200,value:howMany,onchange:e=>{howMany=Math.max(1,Math.min(200,+e.target.value||1));e.target.value=howMany}});n.style.width='64px';
const l=el('label',r,{className:'c'});el('input',l,{type:'checkbox',checked:!!asNpc,onchange:e=>asNpc=e.target.checked?1:0});el('span',l,{textContent:W.asnpc});P.found=el('div',s,{id:'found'});if(findText)find()}
const goneMark=()=>{const m=mpick;mpick=null;return op({op:'mark_gone',mark:m}).then(()=>{side();panel()})};
/* ---- portals: one end, the map it leads to, the other end ---- */
let gate=null,bothWays=1,mapText='',mapsOpen=false;function setGate(g){gate=g;if(g){stopPlace();being=null;if(brush)setBrush(null);setWalk(false)}cv.style.cursor=g&&g.step!==2?'copy':'';side();panel();if(g)toast(W['gate'+g.step])}
const goMap=to=>op({op:'goto',ids:[],to});
async function findMaps(){const box=P.maps;let l=[];try{l=await(await fetch('maps/'+encodeURIComponent(mapText))).json()}catch(e){return}if(box!==P.maps)return;box.replaceChildren();if(!l.length)el('div',box,{id:'info',textContent:W.nobeing});
for(const[id,name]of l){const e=el('button',box,{className:id===S.map?'a':'',onclick:()=>{if(gate&&gate.step===2){const g={...gate,step:3};if(id===S.map)setGate(g);else goMap(id).then(j=>{if(j)setGate(g)})}else if(id!==S.map)goMap(id)}});el('span',e,{textContent:name});el('small',e,{textContent:'#'+id})}}
function gates(s){el('h2',s,{textContent:W.portals});let r=el('div',s,{className:'r'});el('button',r,{textContent:W.newportal,className:gate?'a':'',onclick:()=>setGate(gate?null:{step:1})});const l=el('label',r,{className:'c'});el('input',l,{type:'checkbox',checked:!!bothWays,onchange:e=>bothWays=e.target.checked?1:0});el('span',l,{textContent:W.both});
if(gate)el('div',s,{id:'info',textContent:W['gate'+gate.step]});const d=el('details',s,{open:mapsOpen||!!gate&&gate.step===2});el('summary',d,{textContent:W.gomap}).style.cursor='pointer';d.ontoggle=()=>{if(!gate)mapsOpen=d.open;if(d.open&&!P.maps.firstChild)findMaps()};
el('input',d,{type:'text',className:'mf',placeholder:W.mapfind,ariaLabel:W.mapfind,value:mapText,oninput:e=>{mapText=e.target.value;clearTimeout(findT);findT=setTimeout(findMaps,250)}});P.maps=el('div',d,{className:'found'});if(d.open)findMaps()}
function gateAt(p){const x=Math.floor(p[0]*2),y=Math.floor(p[2]*2);if(gate.step===1)setGate({step:2,map1:S.map,x1:x,y1:y});else if(gate.step===3)op({op:'portal_new',ids:[],...gate,x,y,both:bothWays}).then(j=>{if(j&&j.placed){setGate(null);toast(W.gatedone)}})}
/* ---- the small map: the grid stretched to a square, like in the game ---- */
const mini=$('mini'),miniI=new Image();let miniOf='';miniI.onload=()=>need=true;function drawMini(){const on=show.mini&&cells;mini.style.display=on?'':'none';if(!on)return;const mk=S.map+'?'+(freshOf[0x5551D000+S.map]||0);if(miniOf!==mk){miniOf=mk;miniI.src='mini/'+mk}const g=mini.getContext('2d'),n=340,kx=n*2/S.cells[0],ky=n*2/S.cells[1];
g.fillStyle='#121419';g.fillRect(0,0,n,n);if(miniI.naturalWidth)g.drawImage(miniI,0,0,n,n);if(show.marks)for(const m of S.marks){g.fillStyle=names[m[0]]||'#fff';const p=m[0]==='portals';g.beginPath();g.arc(m[1]*kx,m[2]*ky,p?6:4,0,7);g.fill();if(p){g.strokeStyle='#fff';g.lineWidth=1.5;g.stroke()}}
const w=cv.clientWidth,h=cv.clientHeight,c=[[0,0],[w,0],[w,h],[0,h]].map(([x,y])=>onPlane(x,y,cam.t[1]));if(c.every(Boolean)&&!walk){g.strokeStyle='#ffd257';g.lineWidth=2.5;g.beginPath();c.forEach((p,i)=>g[i?'lineTo':'moveTo'](p[0]*kx,p[2]*ky));g.closePath();g.stroke()}
const t=walk?[walk.x,walk.z]:[cam.t[0],cam.t[2]];g.fillStyle='#ffd257';g.strokeStyle='#1a1406';g.lineWidth=2;g.beginPath();g.arc(t[0]*kx,t[1]*ky,6,0,7);g.fill();g.stroke()}
function miniGo(e){const r=mini.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*S.cells[0]/2,z=(e.clientY-r.top)/r.height*S.cells[1]/2;if(walk){if(e.type==='pointerdown')walkTo(x,z)}else cam.t=[x,ground(x,z),z];need=true}
mini.onpointerdown=e=>{mini.setPointerCapture(e.pointerId);miniGo(e)};mini.onpointermove=e=>{if(e.buttons&1&&!walk)miniGo(e)};
function savePicture(){const s=new Set(sel);sel=new Set();for(const i of s)dirtyModel((O.get(i)||{}).m);draw();cv.toBlob(b=>{const a=el('a',null,{href:URL.createObjectURL(b),download:(S.name||'map').replace(/[^\p{L}\p{N} #_-]/gu,'').trim()+'.png'});a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)},'image/png');sel=s;for(const i of s)dirtyModel((O.get(i)||{}).m);need=true}
/* ---- walking over the map like in the game ---- */
let walk=null,who=0;const blocked=(x,y)=>x<0||y<0||x>=S.cells[0]||y>=S.cells[1]||cells[y*S.cells[0]+x]&1;
function nearFree(x,y){for(let r=0;r<60;r++)for(let a=-r;a<=r;a++)for(const[p,q]of[[x+a,y-r],[x+a,y+r],[x-r,y+a],[x+r,y+a]])if(!blocked(p,q))return[p,q];return null}
function setWalk(on,at){if(on&&wasO)return;if(!on){if(walk){$('dlg').style.display='none';talkTo=null;setPlay(false);walk=null;playMusic('');FX.live.length=0;keys.clear();side();panel();need=true}return}if(!cells){toast(W.nobeing);return}const p=nearFree(...(at||[Math.floor(cam.t[0]*2),Math.floor(cam.t[2]*2)]));if(!p)return;stopPlace();if(brush)setBrush(null);being=null;gate=null;if(sel.size)select([]);
walk={x:p[0]/2+.25,z:p[1]/2+.25,y:cam.t[1],path:[],dir:2,go:false,free:false,t:0};walk.y=ground(walk.x,walk.z);cam.d=20;cam.x=.79;cam.y=0;side();panel();if(!at)toast(W.walkhint);if(!bar.owners.length)loadBar();loadMusic();cv.focus();need=true}
function walkTo(x,z){/* the shortest way over free cells, eight directions, not around the corner of a blocked cell */const w=S.cells[0],h=S.cells[1],a=[Math.floor(walk.x*2),Math.floor(walk.z*2)],e=nearFree(Math.floor(x*2),Math.floor(z*2));if(!e)return;
const from=new Int32Array(w*h).fill(-1),s=a[1]*w+a[0],g=e[1]*w+e[0];let l=[s];from[s]=s;while(l.length&&from[g]<0){const n=[];for(const c of l){const cx=c%w,cy=c/w|0;for(const[i,j]of[[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]]){const p=cx+i,q=cy+j,k=q*w+p;
if(blocked(p,q)||from[k]>=0||i&&j&&(blocked(p,cy)||blocked(cx,q)))continue;from[k]=c;n.push(k)}}l=n}if(from[g]<0){toast('✕');return}walk.path=[];for(let c=g;c!==s;c=from[c])walk.path.unshift([(c%w)/2+.25,(c/w|0)/2+.25])}
function stepWalk(dt){const f=[-Math.sin(cam.y),-Math.cos(cam.y)],r=[Math.cos(cam.y),-Math.sin(cam.y)];let vx=0,vz=0;for(const[k,v,m]of[['w',f,1],['s',f,-1],['d',r,1],['a',r,-1]])if(keys.has(k)){vx+=v[0]*m;vz+=v[1]*m}let left=(keys.has('shift')?9:riding()?5:3)*dt;
if(vx||vz){walk.path=[];const l=Math.hypot(vx,vz);vx/=l;vz/=l;const c=(x,z)=>blocked(Math.floor(x*2),Math.floor(z*2));for(let k=Math.ceil(left/.2),d=left/k;k--;){if(!c(walk.x+vx*d,walk.z))walk.x+=vx*d;if(!c(walk.x,walk.z+vz*d))walk.z+=vz*d}}
else while(walk.path.length&&left>0){const[x,z]=walk.path[0],d=Math.hypot(x-walk.x,z-walk.z);if(d<=left){walk.x=x;walk.z=z;left-=d;walk.path.shift()}else{vx=(x-walk.x)/d;vz=(z-walk.z)/d;walk.x+=vx*left;walk.z+=vz*left;left=0}if(d>1e-6&&d<=left){vx=x-walk.x;vz=z-walk.z}}
const go=!!(vx||vz||walk.path.length);if(vx||vz){const a=Math.atan2(vx*r[0]+vz*r[1],vx*f[0]+vz*f[1]);walk.dir=[0,5,1,6,2,7,3,4][(Math.round(a/(Math.PI/4))+8)%8]}if(go||walk.go!==go)need=true;walk.go=go;
walk.t+=dt;if(walk.t>.12&&!busy){walk.t=0;const q=xf(MVP,[walk.x,walk.y,walk.z]);if(q[3]>0&&Math.abs(q[0])<1&&Math.abs(q[1])<1){groundOnly=true;const h=pickAt((q[0]+1)/2*cv.clientWidth,(1-q[1])/2*cv.clientHeight);groundOnly=false;if(h.id&&Math.abs(h.at[1]-walk.y)<6)walk.y+=(h.at[1]-walk.y)*(go?.5:1);if(!go&&(!h.id||Math.abs(h.at[1]-walk.y)<.01))need=false}}
const k=Math.min(1,dt*8),t=[walk.x,walk.y+1.2,walk.z];if(Math.hypot(...V.sub(t,cam.t))>.01){cam.t=V.add(cam.t,V.mul(V.sub(t,cam.t),k));need=true}
let near=false;for(const m of S.marks)if(m[0]==='portals'&&m[7]&&m[7].length&&Math.hypot(m[1]-walk.x,m[2]-walk.z)<1.8){near=true;if(walk.free&&!working){walk.free=false;walk.path=[];keys.clear();const[to,x,y]=m[7];op({op:'goto',ids:[],to}).then(j=>{if(j&&S.map===to){setWalk(true,[x,y]);cam.t=[walk.x,walk.y,walk.z];toast(S.name)}})}}if(!near)walk.free=true}
function me(){const e=$('me'),p=$('pin');if(!walk){e.style.display=p.style.display='none';return}const q=xf(MVP,[walk.x,walk.y,walk.z]),h=cv.clientHeight,x=(q[0]+1)/2*cv.clientWidth+'px',y=(1-q[1])/2*h+'px',flip={3:1,4:5,7:6}[walk.dir],d=flip===undefined?walk.dir:flip,v=who+(walk.go?2048:0)+d,no=nopic.has('me'+v);
if(e.v!==v){e.v=v;e.onerror=()=>{nopic.add('me'+v);need=true};e.onload=()=>{need=true};if(!no)e.src='me/'+v}p.style.display=no?'block':'none';e.style.display=no?'none':'block';e.style.left=p.style.left=x;e.style.top=p.style.top=y;e.style.zIndex=p.style.zIndex=Math.round(1e5/q[3]);
e.style.transform='translate(-50%,-100%)'+(flip===undefined?'':' scaleX(-1)');if(e.naturalWidth)e.style.width=e.naturalWidth*h/(2*Math.tan(.39)*q[3])/75+'px'}
/*FX*//*SETS*//*PLAY*//*LIFE*//*WORK*//*QUEST*//* ---- side panel ---- */
function brushBox(s,hint,min,max){const l=el('label',s,{className:'c'});el('span',l,{textContent:W.brush});el('input',l,{type:'range',min,max,value:brush.r,oninput:e=>brush.r=+e.target.value});el('div',s,{id:'info',textContent:hint})}
let P={},thumbs=null;function side(){const s=$('s'),was=s.scrollTop;requestAnimationFrame(()=>s.scrollTop=was);s.replaceChildren();P={};el('h1',s,{textContent:W.title});P.name=el('div',s,{id:'info',textContent:S.name});
let r=el('div',s,{className:'r'});P.save=el('button',r,{className:'a',textContent:W.save,onclick:save});el('button',r,{textContent:W.undo,onclick:()=>op({op:'undo'})});
el('h2',s,{textContent:W.view});r=el('div',s,{className:'r'});for(const v of['game','top','fit'])el('button',r,{textContent:W[v],onclick:()=>{setWalk(false);view(v)}});if(cells)el('button',r,{textContent:W.walk,className:walk?'a':'',onclick:()=>setWalk(!walk)});el('button',r,{textContent:W.picture,onclick:savePicture});lifeBox(s);if(walk){el('div',s,{id:'info',textContent:W.walkhint});const m=el('select',s,{ariaLabel:W.who,title:W.who,onchange:e=>{who=+e.target.value;loadBar();loadHero();cv.focus();need=true}});m.style.marginTop='6px';if(!rides)el('button',s,{textContent:W.rides,onclick:loadRides});for(const[k,v]of B.who)el('option',m,{value:k,textContent:v,selected:k===who});if(bar.owners.length)skillBar(s)}if(cells)questBox(s);
el('h2',s,{textContent:W.selected});P.none=el('div',s,{textContent:W.none});P.box=el('div',s);P.what=el('div',P.box);const g=el('div',P.box,{className:'g'});P.in={};
for(const[k,t]of[['x','x'],['z','z'],['y',W.height],['deg',W.turn],['scale',W.size]]){const i='f_'+k;el('label',g,{textContent:t,htmlFor:i});P.in[k]=el('input',g,{type:'number',step:k==='deg'?5:.1,id:i,onkeydown:e=>{if(e.key==='Enter')applyForm()}})}
r=el('div',P.box,{className:'r'});P.apply=el('button',r,{textContent:W.apply,onclick:applyForm});el('button',r,{textContent:'⟲ 15°',onclick:()=>op({op:'turn',deg:15})});el('button',r,{textContent:'⟳ 15°',onclick:()=>op({op:'turn',deg:-15})});
r=el('div',P.box,{className:'r'});el('button',r,{textContent:W.copy,onclick:copy});el('button',r,{textContent:W.delete,onclick:()=>op({op:'delete'})});el('button',r,{textContent:W.focus,onclick:focus});r=el('div',P.box,{className:'r'});el('button',r,{textContent:W.same,onclick:same});el('button',r,{textContent:W.family,onclick:family});el('button',r,{textContent:W.around,onclick:around});el('button',r,{textContent:W.row,className:rowing?'a':'',onclick:()=>setRow(!rowing)});el('button',r,{textContent:W.plant,className:planting?'a':'',onclick:()=>{planting=!planting;if(planting)toast(W.planthint);cv.style.cursor=planting?'copy':'';side();panel()}});if(cells)el('button',r,{textContent:W.under,onclick:()=>op({op:'block_under'}).then(j=>j&&toast(W.blocked+': '+(j.blocked||0)))});
el('h2',s,{textContent:W.add});r=el('div',s,{className:'r'});r.style.flexWrap='nowrap';P.num=el('input',r,{type:'number',placeholder:W.model,ariaLabel:W.model});el('button',r,{textContent:W.place,onclick:()=>P.num.value&&place(+P.num.value)}).style.whiteSpace='nowrap';
if(S.palette.length){r=el('div',s,{className:'r'});for(const[n,m]of S.palette)el('button',r,{textContent:'★ '+n,onclick:()=>place(m)})}manyBox(s);setBox(s);if(B.sky&&cells){const d=el('details',s,{open:!!skying});el('summary',d,{textContent:W.sky}).style.cursor='pointer';const r=el('div',d,{className:'r'});for(const[k,t]of B.sky)el('button',r,{textContent:t,className:skying===k?'a':'',onclick:()=>{skying=skying===k?null:k;if(skying){stopPlace();toast(W.skyhint)}cv.style.cursor=skying?'copy':'';side()}});const r2=el('div',d,{className:'r'});for(const[k,t]of B.air)el('button',r2,{textContent:'+ '+t,title:W.airhint,onclick:()=>op({op:'air',ids:[],kind:k})});el('button',r2,{textContent:W.airoff,onclick:()=>op({op:'air',ids:[],kind:''})});const r3=el('div',d,{className:'r'});el('button',r3,{textContent:W.signpic,className:skying==='__sign'?'a':'',onclick:()=>{const f=el('input',document.body,{type:'file',accept:'.png,.gif,.bmp'});f.style.display='none';f.onchange=()=>{const q=f.files[0];f.remove();if(!q)return;const rd=new FileReader();rd.onload=()=>{signPic={name:q.name,data:String(rd.result).split(',')[1]};skying='__sign';stopPlace();toast(W.skyhint);cv.style.cursor='copy';side()};rd.readAsDataURL(q)};f.click()}})}const d=el('details',s);el('summary',d,{textContent:W.thismap}).style.cursor='pointer';P.th=el('div',d,{id:'th'});d.ontoggle=()=>d.open&&drawThumbs();
if(cells){gates(s);beings(s)}if(S.ground){el('h2',s,{textContent:W.shape});r=el('div',s,{className:'r'});for(const k of['g_up','g_down','g_smooth','g_level'])el('button',r,{textContent:W[k],className:brush&&brush.mode===k?'a':'',onclick:()=>setBrush(k)});if(shaping()&&brush.mode[0]==='g')brushBox(s,W.shapehint,2,24)}if(S.ground&&cells)paintBox(s);if(S.shade&&cells){el('h2',s,{textContent:W.light2});r=el('div',s,{className:'r'});for(const k of['l_wipe','l_dark'])el('button',r,{textContent:W[k],className:brush&&brush.mode===k?'a':'',onclick:()=>setBrush(k)});el('button',r,{textContent:W.l_auto,onclick:()=>op({op:'shade',ids:[],mode:'auto',pts:[[0,0]]})});if(shaping()&&brush.mode[0]==='l')brushBox(s,W.lighthint,2,24)}if(cells){el('h2',s,{textContent:W.cells});r=el('div',s,{className:'r'});for(const k of['block','walk','safe','unsafe'])el('button',r,{textContent:W['b_'+k],className:brush&&brush.mode===k?'a':'',onclick:()=>setBrush(k)});
if(brush&&!shaping())brushBox(s,W.brushhint,0,12)}
workBox(s);el('h2',s,{textContent:W.layers});const chk=(k,obj,f)=>{const l=el('label',s,{className:'c'});el('input',l,{type:'checkbox',checked:!!obj[k],onchange:e=>{obj[k]=e.target.checked?1:0;(f||regroup)()}});el('span',l,{textContent:W[k]})};
for(const k of Object.keys(show))chk(k,show);chk('snap',opt,()=>{});chk('pickground',opt,()=>{});
el('h2',s,{textContent:W.mood});const m=el('select',s,{ariaLabel:W.mood,onchange:e=>{if(e.target.value){show.light=show.fog=1;op({op:'light',mood:e.target.value}).then(side).then(panel)}}});el('option',m,{value:'',textContent:'—'});for(const[k,v]of Object.entries(B.moods))el('option',m,{value:k,textContent:v});
el('h2',s,{textContent:W.help});const h=el('div',s,{id:'help'});for(const k of['h1','h2','h3','h4','h5'])el('p',h,{textContent:W[k]})}
const opt={snap:0,pickground:0},f3=v=>+v.toFixed(3);
function panel(){if(!P.box)return;const l=[...sel].map(i=>O.get(i)).filter(Boolean);P.none.style.display=l.length?'none':'';P.box.style.display=l.length?'':'none';P.save.textContent=W.save+(S.dirty?' ●':'');P.save.title=S.dirty?W.notsaved:'';
if(!l.length)return;const o=l[0],one=l.length===1;P.what.textContent=one?`${W.model}: ${o.m}`:`${l.length} ${W.objects}`;for(const[k,v]of[['x',o.p[0]],['y',o.p[1]],['z',o.p[2]],['deg',heading(o.q)],['scale',o.s]]){P.in[k].value=one?f3(v):'';P.in[k].disabled=!one||(k==='scale'&&o.k===1)}P.apply.disabled=!one}
function applyForm(){const d={op:'set'};for(const k in P.in)if(!P.in[k].disabled&&P.in[k].value!=='')d[k]=+P.in[k].value;op(d)}
let planting=false;const family=()=>op({op:'family'}).then(j=>{if(j&&j.family)select(j.family);return j}),around=()=>op({op:'around'}).then(j=>{if(j&&j.family)select(j.family);return j});
function same(){const o=O.get([...sel][0]);if(o)select([...O.values()].filter(x=>x.m===o.m).map(x=>x.id))}
function select(ids){if(planting){planting=false;cv.style.cursor=''}for(const i of sel)dirtyModel((O.get(i)||{}).m);sel=new Set(ids);for(const i of sel)dirtyModel((O.get(i)||{}).m);panel();need=true;op({op:'select'})}
const copy=()=>sel.size&&op({op:'copy',dx:1,dz:1});async function save(){const j=await op({op:'save'});if(j&&j.saved)toast(W.saved)}
async function place(m){setWalk(false);being=gate=null;await loadModels([m]);if(!models.get(m)){toast(W.model+' '+m+' ?');return}stopPlace();placing=m;const b=models.get(m).box,l=byModel.get(m)||[],sz=l.length?l[0].s:Math.min(1,8/Math.max(b[3]-b[0],b[4]-b[1],b[5]-b[2],.01));ghost={id:0,m,k:2,p:[...cam.t],q:[0,0,0,1],s:sz,c:[1,1,1,1]};dirtyModel(m);toast(W.placehint);cv.focus()}
function stopPlace(){if(ghost){const m=ghost.m;ghost=null;dirtyModel(m)}placing=null}
function drawThumbs(){if(thumbs===S.map)return;thumbs=S.map;P.th.replaceChildren();const n=192,f=gl.createFramebuffer(),t=gl.createTexture(),d=gl.createRenderbuffer();gl.bindTexture(gl.TEXTURE_2D,t);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,n,n);gl.bindRenderbuffer(gl.RENDERBUFFER,d);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,n,n);
gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,d);
const keep={...cam,t:[...cam.t]},px=new Uint8Array(n*n*4),keys=[...byModel.keys()].filter(k=>models.get(k)).sort((a,b)=>byModel.get(b).length-byModel.get(a).length);
for(const k of keys){const m=models.get(k),b=m.box,c=[(b[0]+b[3])/2,(b[1]+b[4])/2,(b[2]+b[5])/2],R=Math.hypot(b[3]-b[0],b[4]-b[1],b[5]-b[2])/2||1;Object.assign(cam,{t:c,d:R*2.6,y:.6,x:.5});camera(1,1);gl.viewport(0,0,n,n);gl.clearColor(.137,.153,.192,1);gl.enable(gl.DEPTH_TEST);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
gl.useProgram(main.p);gl.uniformMatrix4fv(main.u.M,false,MVP);gl.uniform4f(main.u.opt,0,0,0,0);gl.uniform1f(main.u.fx,0);gl.uniform1i(main.u.X,0);gl.activeTexture(gl.TEXTURE0);gl.bindVertexArray(m.vao);gl.bindBuffer(gl.ARRAY_BUFFER,m.ib);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,0,0,1,0,0,0,1,1,1,1,1,0,0]),gl.DYNAMIC_DRAW);instOff(m,0);
if(m.tree)pose(m);for(const p of m.parts){place4(main.u,m,p);gl.bindTexture(gl.TEXTURE_2D,texture(p[0]));gl.drawArraysInstanced(gl.TRIANGLES,p[1],p[2],1)}m.dirty=true;gl.readPixels(0,0,n,n,gl.RGBA,gl.UNSIGNED_BYTE,px);const btn=el('button',P.th,{title:`${W.model} ${k}`,onclick:()=>place(k)}),c2=el('canvas',btn,{width:n,height:n}),g=c2.getContext('2d'),im=g.createImageData(n,n);
for(let y=0;y<n;y++)im.data.set(px.subarray((n-1-y)*n*4,(n-y)*n*4),y*n*4);g.putImageData(im,0,0);el('i',btn,{textContent:k})}Object.assign(cam,keep);gl.bindVertexArray(null);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(f);gl.deleteTexture(t);gl.deleteRenderbuffer(d);need=true}
/* ---- mouse and keys ---- */
let drag=null;const at=e=>{const r=cv.getBoundingClientRect();return[e.clientX-r.left,e.clientY-r.top]};
cv.addEventListener('dblclick',()=>{if(!walk&&!brush&&!being&&!gate&&!planting&&placing===null&&sel.size)family()});
cv.addEventListener('contextmenu',e=>e.preventDefault());
cv.addEventListener('pointerdown',e=>{if(!S)return;cv.focus();cv.setPointerCapture(e.pointerId);const[x,y]=at(e);
if(e.button===2){drag={t:'turn',x,y};return}if(e.button===1){e.preventDefault();if(!walk)drag={t:'pan',x,y,h:cam.t[1]};return}
if(walk){if(play)play.target=null;const p=groundAt(x,y);if(p)walkTo(p[0],p[2]);return}
if(putting){const p=groundAt(x,y);if(p)putAt(p);return}if(rowing){const p=groundAt(x,y);if(p)rowAt(p);return}
if(planting&&sel.size){const p=groundAt(x,y);if(p){const sp=plantSpots(p);drag={t:'plant',x,y,last:p,spots:sp};$('pos').textContent='× '+sp.length}return}
if(gate&&gate.step!==2){const p=groundAt(x,y);if(p)gateAt(p);return}
if(being){const p=groundAt(x,y);if(p)op({op:'mark_new',ids:[],vnum:being[0],npc:asNpc,count:asNpc?1:howMany,x:Math.floor(p[0]*2),y:Math.floor(p[2]*2)}).then(j=>j&&j.placed&&toast(being?being[1]+' × '+j.placed:''));return}
if(mpick)pickMark(null);
if(skying){const p=pickAt(x,y).at;if(p)op(skying==='__sign'?{op:'sign',ids:[],name:signPic.name,data:signPic.data,x:p[0],z:p[2]}:{op:'sky',ids:[],kind:skying,x:p[0],z:p[2]});return}
if(placing!==null){const h=pickAt(x,y),p=h.at;if(p&&many.n>1)scatterModel(p);else if(p){const q=opt.snap?[Math.round(p[0]*2)/2,p[1],Math.round(p[2]*2)/2]:p;op({op:'add',ids:[],model:placing,x:q[0],y:q[1],z:q[2],scale:ghost.s})}return}
if(brush){drag={t:'paint',mode:brush.mode,r:brush.r,seen:new Set(),pts:[]};dab(x,y);return}
const h=pickAt(x,y),o=O.get(h.id),thing=o&&(S.shapes[o.m]!=='flat'||opt.pickground);
if(e.ctrlKey||e.metaKey){drag={t:'box',x,y,hit:thing?o.id:0};return}
if(thing){if(!sel.has(o.id))select([o.id]);drag={t:'move',x,y,h:h.at[1],from:h.at,start:[...sel].map(i=>[i,[...O.get(i).p]]),up:e.shiftKey,d:[0,0,0]}}else drag={t:'pan',x,y,h:h.at?h.at[1]:0,click:true}});
cv.addEventListener('pointermove',e=>{if(!S)return;const[x,y]=at(e);if(drag&&drag.t==='plant'){const p=groundAt(x,y),g=drag,step=many.n>1?many.r*1.3:Math.max(1.2,many.r*.35);if(p&&Math.hypot(p[0]-g.last[0],p[2]-g.last[2])>=step&&g.spots.length<200){g.last=p;g.spots.push(...plantSpots(p).slice(0,200-g.spots.length));$('pos').textContent='× '+g.spots.length}return}if(drag&&drag.t==='paint'){if(!moveT)moveT=requestAnimationFrame(()=>{moveT=0;if(drag&&drag.t==='paint')dab(x,y)});return}
if(!drag){if(putting&&!moveT)moveT=requestAnimationFrame(()=>{moveT=0;if(putting)setGhost(groundAt(x,y))});if(placing!==null&&!moveT){moveT=requestAnimationFrame(()=>{moveT=0;if(placing===null)return;const h=pickAt(x,y);if(h.at&&ghost){ghost.p=opt.snap?[Math.round(h.at[0]*2)/2,h.at[1],Math.round(h.at[2]*2)/2]:h.at;dirtyModel(ghost.m)}})}
camera(cv.width,cv.height);const p=onPlane(x,y,cam.t[1]);$('pos').textContent=p?`${Math.floor(p[0]*2)}, ${Math.floor(p[2]*2)}`:'';return}
const dx=x-drag.x,dy=y-drag.y;if(drag.t==='turn'){cam.y-=dx*.006;cam.x=Math.min(1.5707,Math.max(.05,cam.x+dy*.006));drag.x=x;drag.y=y}
else if(drag.t==='pan'){camera(cv.width,cv.height);const a=onPlane(drag.x,drag.y,drag.h),b=onPlane(x,y,drag.h);if(Math.abs(dx)+Math.abs(dy)>3)drag.click=false;if(a&&b&&Math.hypot(a[0]-b[0],a[2]-b[2])<cam.d*3)cam.t=V.add(cam.t,[a[0]-b[0],0,a[2]-b[2]]);drag.x=x;drag.y=y}
else if(drag.t==='move'){if(!drag.on&&Math.abs(dx)+Math.abs(dy)<4)return;drag.on=true;camera(cv.width,cv.height);let d;if(drag.up)d=[0,-dy*cam.d*.0017,0];else{const b=onPlane(x,y,drag.h);if(!b)return;d=[b[0]-drag.from[0],0,b[2]-drag.from[2]]}
if(opt.snap){const p=drag.start[0][1];d=drag.up?[0,Math.round(d[1]*4)/4,0]:[Math.round((p[0]+d[0])*2)/2-p[0],0,Math.round((p[2]+d[2])*2)/2-p[2]]}drag.d=d;for(const[i,p]of drag.start){const o=O.get(i);if(o){o.p=V.add(p,d);dirtyModel(o.m)}}panel()}
else if(drag.t==='box'){const b=$('box').style;b.display='block';b.left=Math.min(x,drag.x)+'px';b.top=Math.min(y,drag.y)+'px';b.width=Math.abs(dx)+'px';b.height=Math.abs(dy)+'px'}need=true});let moveT=0;
cv.addEventListener('pointerup',e=>{const g=drag;drag=null;$('box').style.display='none';if(!g)return;const[x,y]=at(e);
if(g.t==='plant'){op({op:'plant',spots:g.spots});return}if(g.t==='paint'&&g.mode.startsWith('g_')){sendShape(g,false);return}
if(g.t==='paint'&&g.mode==='p_paint'){sendPaint(g);return}
if(g.t==='paint'&&g.mode.startsWith('l_')){if(g.pts.length)op({op:'shade',ids:[],mode:g.mode.slice(2),r:g.r,pts:g.pts});return}
if(g.t==='paint'){if(g.pts.length)op({op:'cells',mode:g.mode,r:g.r,pts:g.pts});return}
if(g.t==='move'&&g.on)op({op:'move',dx:g.d[0],dy:g.d[1],dz:g.d[2]});else if(g.t==='pan'&&g.click&&sel.size)select([]);
else if(g.t==='box'){if(Math.abs(x-g.x)+Math.abs(y-g.y)<5){if(g.hit){const s=new Set(sel);s.has(g.hit)?s.delete(g.hit):s.add(g.hit);select([...s])}}else{const w=cv.clientWidth,h=cv.clientHeight,a=Math.min(x,g.x),b=Math.max(x,g.x),c=Math.min(y,g.y),d=Math.max(y,g.y),l=[];
for(const o of O.values()){if(!visible(o)||(S.shapes[o.m]==='flat'&&!opt.pickground))continue;const q=xf(MVP,o.p),px=(q[0]+1)/2*w,py=(1-q[1])/2*h;if(q[3]>0&&px>=a&&px<=b&&py>=c&&py<=d)l.push(o.id)}select(l);toast(l.length+' '+W.objects)}}});
cv.addEventListener('wheel',e=>{e.preventDefault();if(!S)return;const[x,y]=at(e);camera(cv.width,cv.height);const a=onPlane(x,y,cam.t[1]),k=Math.exp(Math.sign(e.deltaY)*Math.min(Math.abs(e.deltaY),120)*.0014);cam.d=Math.min(600,Math.max(1.5,cam.d*k));camera(cv.width,cv.height);const b=onPlane(x,y,cam.t[1]);if(a&&b&&Math.hypot(a[0]-b[0],a[2]-b[2])<cam.d)cam.t=V.add(cam.t,[a[0]-b[0],0,a[2]-b[2]]);need=true},{passive:false});
const keys=new Set();let pend={},pendT=0;function later(k,v){/* several quick presses become one step to undo */if(k==='k')pend.k=(pend.k||1)*v;else pend[k]=(pend[k]||0)+v;const l=[...sel].map(i=>O.get(i)).filter(Boolean),c=V.mul(l.reduce((s,o)=>V.add(s,o.p),[0,0,0]),1/l.length);
for(const o of l){if(k==='dy')o.p[1]+=v;else if(k==='k'){if(o.k>1)o.s*=v}else{const r=v*Math.PI/360,q=[0,Math.sin(r),0,Math.cos(r)];o.q=qmul(q,o.q);o.p=V.add(c,qrot(q,V.sub(o.p,c)))}dirtyModel(o.m)}panel();clearTimeout(pendT);pendT=setTimeout(flush,350)}
async function flush(){const p=pend;pend={};if(p.deg||p.dy||p.k)await op({op:'adjust',...p})}
addEventListener('keydown',e=>{if(!S||/INPUT|SELECT/.test(e.target.tagName))return;const k=e.key.toLowerCase(),c=e.ctrlKey||e.metaKey;if(c){if(k==='z'){e.preventDefault();op({op:'undo'})}else if(k==='s'){e.preventDefault();save()}else if(k==='d'){e.preventDefault();copy()}return}
if('wasd'.includes(k)||k.startsWith('arrow')){keys.add({arrowup:'w',arrowdown:'s',arrowleft:'a',arrowright:'d'}[k]||k);need=true;e.preventDefault()}else if(k==='shift')keys.add(k);else if(putting&&(k==='q'||k==='e')){putting.deg=(putting.deg+(k==='q'?15:345))%360;if(ghosts.length)setGhost(putting.at)}else if(k==='escape'){if(putting)setPut(null);else if(rowing)setRow(false);else if(planting){planting=false;cv.style.cursor='';side();panel()}else if(walk)setWalk(false);else if(gate)setGate(null);else if(being)setBeing(null);else if(skying){skying=null;cv.style.cursor="";side()}else if(mpick)pickMark(null);else if(brush)setBrush(null);else if(placing!==null)stopPlace();else select([])}else if(walk&&k>='1'&&k<='9')cast(+k-1);else if(k==='g')focus();else if(mpick&&(k==='delete'||k==='backspace'))goneMark();
else if(ghost&&(k==='+'||k==='='||k==='-')){ghost.s*=k==='-'?1/1.1:1.1;dirtyModel(ghost.m)}else if(sel.size){if(k==='delete'||k==='backspace')op({op:'delete'});else if(k==='q')later('deg',5);else if(k==='e')later('deg',-5);else if(k==='r')later('dy',.1);else if(k==='f')later('dy',-.1);else if(k==='+'||k==='=')later('k',1.05);else if(k==='-')later('k',1/1.05)}});
addEventListener('keyup',e=>{const k=e.key.toLowerCase();keys.delete({arrowup:'w',arrowdown:'s',arrowleft:'a',arrowright:'d'}[k]||k)});addEventListener('blur',()=>keys.clear());addEventListener('resize',()=>need=true);
let last=0,slow=0;function loop(t){const dt=Math.min(.1,(t-last)/1000);last=t;if(S&&walk&&cells){stepWalk(dt);stepTalk();stepPlay(dt);questGo()}else if(S&&keys.size){const v=cam.d*.9*dt,f=[-Math.sin(cam.y),0,-Math.cos(cam.y)],r=[Math.cos(cam.y),0,-Math.sin(cam.y)];let m=[0,0,0];if(keys.has('w'))m=V.add(m,f);if(keys.has('s'))m=V.sub(m,f);if(keys.has('d'))m=V.add(m,r);if(keys.has('a'))m=V.sub(m,r);cam.t=V.add(cam.t,V.mul(m,v));need=true}
if(S&&show.moving&&!drag&&!busy){for(const m of models.values())if(m&&(m.tree&&(m.n||m.nfx)||m.lives)){if(t-clock*1000>30){clock=t/1000;need=true}
slow=dt>.09?slow+1:0;if(slow>25){show.moving=0;toast(W.slow);side();panel()}break}}
if(S){stepFilm(dt);stepSky(dt)}if(S&&need){need=false;draw()}requestAnimationFrame(loop)}requestAnimationFrame(loop);
let fails=0;setInterval(async()=>{if(!S||drag||working||wasO||Object.keys(pend).length)return;try{const j=await(await fetch('rev')).json();fails=0;if(drag||working||Object.keys(pend).length)return;if(j.map!==S.map||j.rev!==rev)await load(j.map===S.map);else if(j.dirty!==S.dirty){S.dirty=j.dirty;panel()}}catch(e){if(++fails===3)toast(W.lost)}},1000);
window.T3={get tex(){return tex},get models(){return models},get clock(){return clock},addNear,get near(){return near},takeQuest,loadQuests,questStep,get quest(){return quest},get questList(){return questList},loadRides,get rides(){return rides},set who(v){who=v;need=true},runCheck,get checks(){return checks},loadGrounds,get grounds(){return grounds},loadSteps,get steps(){return steps},talkNpc,openTalk,setSky,showBefore,setFilm,get film(){return film},setPlay,get play(){return play},get mobs(){return mobs},loadSets,get sets(){return sets},setPut,putAt,setGhost,setRow,rowAt,setBox,groundAt,FX,cast,get bar(){return bar},loadBar,playMusic,get musics(){return musics},get S(){return S},moving:k=>!!(models.get(k)||{}).tree,get O(){return O},get sel(){return sel},get busy(){return busy},cam,show,op,select,place,many,view,stepWalk,setWalk,walkTo,get walk(){return walk},setBeing,setGate,goMap,get gate(){return gate},pickAt,draw:()=>{need=false;draw()},redraw:()=>{need=true},xy:p=>{camera(cv.width,cv.height);const q=xf(MVP,p);return[(q[0]+1)/2*cv.clientWidth,(1-q[1])/2*cv.clientHeight]}};
load().catch(e=>{$('load').textContent=String(e)});
</script></body></html>"""
PAGE = PAGE.replace("/*FX*/", FX_JS).replace("/*SETS*/", SETS_JS).replace("/*PLAY*/", PLAY_JS).replace("/*LIFE*/", LIFE_JS).replace("/*WORK*/", WORK_JS).replace("/*QUEST*/", QUEST_JS)
