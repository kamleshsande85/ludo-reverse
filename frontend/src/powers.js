import {COLORS,START,SAFE,canMove} from './game.js';
export const POWERS={shield:['🛡️','Shield','Blocks one capture'],super:['⚡','Super Move','Double next move of selected token'],freeze:['❄️','Freeze','Skip opponent’s next turn'],swap:['🔄','Swap','Exchange two unsafe outer-track positions'],reroll:['🎲','Reroll','Discard current roll and roll again'],bomb:['💣','Bomb','Capture an unsafe opponent within six squares'],mystery:['🎁','Mystery Box','Convert into a random power'],ghost:['👻','Ghost','Blocks two captures']};
export const freshPowers=()=>({inventory:Object.fromEntries(COLORS.map(c=>[c,[]])),guards:{},freeze:[],super:{},used:false,star_pending:{},star_active:{}});
const pick=xs=>xs[Math.floor(Math.random()*xs.length)];
export function award(state,c){if(state.inventory[c].length>=5)return null;const p=pick(Object.keys(POWERS));state.inventory[c].push(p);return p;}
const square=(c,p)=>(START[c]+p)%52;
const protectedBy=(s,c,i)=>(s.guards[c+':'+i]||0)>0;
function hit(s,p,c,i){const k=c+':'+i;if(protectedBy(s,c,i)){if(--s.guards[k]===0)delete s.guards[k];return false;}p[c][i]=-1;return true;}
export function queueStar(s,c,n){(s.star_pending??={})[c]=n;}
export function beginStarRoll(s,c){const n=s.star_pending?.[c]||0;if(s.star_pending)delete s.star_pending[c];(s.star_active??={})[c]=n;return n;}
export function endStarRoll(s,c){if(s.star_active)delete s.star_active[c];}
export function stepsFor(s,c,i,d){return d*(s.super[c]===i?2:1)+(s.star_active?.[c]||0);}
export function powerLegal(s,p,c,d,dir){if(!Number.isInteger(d)||d<1||d>6)return [];return p[c].map((x,i)=>{const n=stepsFor(s,c,i,d);return (x===-1?dir==='forward'&&d===6&&s.super[c]!==i:x>=0&&x<57&&(dir==='forward'?x+n<=57:dir==='backward'&&x<52&&x-n>=0))?i:null;}).filter(i=>i!==null);}
export function powerMove(s,p,c,i,d,dir){if(!powerLegal(s,p,c,d,dir).includes(i))throw Error('Illegal move');const pieces=structuredClone(p);const n=stepsFor(s,c,i,d),prev=p[c][i],next=prev===-1?0:prev+(dir==='forward'?n:-n);pieces[c][i]=next;let captured=false;if(next<52&&!SAFE.has(square(c,next)))for(const o of COLORS)if(o!==c)pieces[o].forEach((x,j)=>{if(x>=0&&x<52&&square(o,x)===square(c,next))captured=hit(s,pieces,o,j)||captured;});if(s.super[c]===i)delete s.super[c];return {pieces,captured,finished:pieces[c].every(x=>x===57)};}
export function activate(s,p,c,power,i,target,j,d,active){
if(s.used)throw Error('One power per roll cycle');if(!s.inventory[c].includes(power))throw Error('Power not owned');if(!Number.isInteger(i)||i<0||i>3||p[c][i]===57)throw Error('Choose an unfinished token');const x=p[c][i];
if(power==='shield'||power==='ghost'){if(protectedBy(s,c,i))throw Error('Token already protected');s.guards[c+':'+i]=power==='shield'?1:2;}
else if(power==='super'){if(d!==null||x<0||x>=57||c in s.super)throw Error('Use Super Move on a running token before rolling');s.super[c]=i;}
else if(power==='reroll'){if(d===null)throw Error('Roll first');const n=s.star_active?.[c]||0;if(n)queueStar(s,c,n);endStarRoll(s,c);d=null;}
else if(power==='freeze'){if(!active.includes(target)||target===c||s.freeze.includes(target))throw Error('Select an unfrozen opponent');s.freeze.push(target);}
else if(power==='swap'||power==='bomb'){if(!active.includes(target)||target===c||!Number.isInteger(j)||j<0||j>3)throw Error('Choose opponent token');const y=p[target][j];if(x<0||x>=52||y<0||y>=52)throw Error('Both tokens must be on outer track');const u=square(c,x),v=square(target,y);if(SAFE.has(v)||protectedBy(s,target,j))throw Error('Opponent is protected');if(power==='swap'){if(SAFE.has(u))throw Error('Cannot swap from safe square');p[c][i]=(v-START[c]+52)%52;p[target][j]=(u-START[target]+52)%52;}else{if(Math.min((u-v+52)%52,(v-u+52)%52)>6)throw Error('Bomb range is six squares');hit(s,p,target,j);}}
else if(power==='mystery')s.inventory[c].push(pick(Object.keys(POWERS).filter(x=>x!=='mystery')));else throw Error('Unknown power');s.inventory[c].splice(s.inventory[c].indexOf(power),1);s.used=true;return d;}
export function advance(s,players,t){s.used=false;endStarRoll(s,players[t]);delete s.super[players[t]];for(let n=0;n<players.length;n++){t=(t+1)%players.length;const i=s.freeze.indexOf(players[t]);if(i<0)return t;s.freeze.splice(i,1);}return t;}
