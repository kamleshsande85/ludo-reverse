import ExpandedBoard from './ExpandedBoard.jsx';
import React,{useRef,useEffect} from 'react';
import {POWERS} from './powers.js';
import {COLORS,HOME_LANES,PALETTE,SAFE,START,TRACK,YARDS,tokenCell,STAR_POWER} from './game';
const offset=(j,n)=>n===1?{left:'50%',top:'50%'}:{left:n===3&&j===2?'50%':j%2?'88%':'12%',top:n===2?'50%':j<2?'12%':'88%'};
const key=(r,c)=>`${r}-${c}`;
const trackSquares=new Map(TRACK.map(([r,c],i)=>[key(r,c),i]));
const laneSquares=new Map(Object.entries(HOME_LANES).flatMap(([color,cells])=>cells.map(([r,c])=>[key(r,c),color])));
const yardSquares=new Map(Object.entries(YARDS).flatMap(([color,cells])=>cells.map(([r,c])=>[key(r,c),color])));
const quadrant=(r,c)=>r<6&&c<6?'red':r<6&&c>8?'green':r>8&&c>8?'yellow':r>8&&c<6?'blue':null;
function ClassicBoard({pieces,players=[],activeColor='red',legal=[],onToken=()=>{},rolls={},rollVersions={},rollingColor=null,bubbles={},powers={},onPower=()=>{},canPower=false,mode='reverse',onRoll=()=>{},canRoll=false}){
  const hold=useRef(null),held=useRef(false),origin=useRef(null);
  function cancelHold(){clearTimeout(hold.current);hold.current=null;}
  useEffect(()=>()=>clearTimeout(hold.current),[]);
  const occupied=new Map();
  for(const color of COLORS.filter(c=>!players.length||players.some(p=>p.color===c))) for(let i=0;i<4;i++){
    const pos=pieces[color][i];if(pos===57)continue;
    const [r,c]=tokenCell(color,pos,i);
    const k=key(r,c);if(!occupied.has(k))occupied.set(k,[]);
    occupied.get(k).push({color,index:i,legal:color===activeColor&&legal.includes(i)});
  }
  return <div className="board" role="grid" aria-label="Ludo game board">
    {Array.from({length:225},(_,n)=>{
      const r=Math.floor(n/15),c=n%15,k=key(r,c),q=quadrant(r,c),trackIndex=trackSquares.get(k),lane=laneSquares.get(k),yard=yardSquares.get(k);
      const start=trackIndex!==undefined&&Object.values(START).includes(trackIndex);
      const squareColor=start?Object.keys(START).find(color=>START[color]===trackIndex):lane;
      const tokens=occupied.get(k)||[];const eligible=tokens.filter(t=>t.legal);const seated=q&&players.find(p=>p.color===q);const yardCenter=q&&((r===2||r===11)&&(c===2||c===11));const yardDice=q&&((r===3||r===12)&&(c===2||c===11));const goalColor=({'7-6':'red','6-7':'green','7-8':'yellow','8-7':'blue'})[k];const finished=goalColor?pieces[goalColor].map((p,i)=>p===57?i+1:null).filter(Boolean):[];
      return <div key={k} role="gridcell" onClick={()=>{if(eligible.length===1)onToken(eligible[0].color,eligible[0].index);}} className={['cell',eligible.length===1?'tap-cell':'',q?'yard-'+q:'' ,q&&players.length&&!seated?'empty-yard':'',q&&q===activeColor?'active-yard':'',trackIndex!==undefined?'track':'',lane?'lane-'+lane:'',start?'start-'+squareColor:'',r>=6&&r<=8&&c>=6&&c<=8?'center':''].join(' ')}>
        {yardDice&&seated&&<button key={`dice-${q}-${rollVersions[q]||0}`} className={`yard-dice ${rollVersions[q]?'home-dice-settle':''} ${rollingColor===q?'home-dice-rolling':''}`} disabled={q!==activeColor||!canRoll} onClick={ev=>{ev.stopPropagation();onRoll();}} aria-label={`${seated.name} last roll ${rolls[q]||'none'}`}><span key={rollVersions[q]||0} className="home-dice-face">{rolls[q]??'–'}</span>{(powers.star_pending?.[q]||powers.star_active?.[q])>0&&<small className="star-dice-badge">+{powers.star_pending?.[q]||powers.star_active?.[q]}★</small>}</button>}{goalColor&&finished.length>0&&<span className="goal-tokens" aria-label={`${goalColor} finished ${finished.length}`} data-count={finished.length}>{finished.map((i,j)=><span className="uniform-piece finished-piece" key={i} style={{'--token':PALETTE[goalColor],...offset(j,finished.length)}}>{i}</span>)}</span>}{yardCenter&&seated&&<span className="yard-name">{seated.name}</span>}{yardDice&&seated&&mode==='madness'&&<span className="yard-powers" title="Power inventory">{(powers.inventory?.[q]||[]).map((p,i)=><span key={i} title={POWERS[p]?.[1]}>{POWERS[p]?.[0]}</span>)}</span>}{yardCenter&&seated&&bubbles[q]&&<span key={bubbles[q].id} className="home-bubble" role="status" title={bubbles[q].text}>{bubbles[q].text}</span>}{yard&&<span className="yard-slot" style={{'--token':PALETTE[yard]}}/>}
        {start&&<span className="start-arrow">➜</span>}{!start&&trackIndex!==undefined&&SAFE.has(trackIndex)&&<span className={`safe-star ${mode==='madness'&&STAR_POWER[trackIndex]?'power-star':''}`}>★{mode==='madness'&&STAR_POWER[trackIndex]?STAR_POWER[trackIndex]:''}</span>}
        {r===7&&c===7&&<span className="center-logo">↶</span>}
        {!!tokens.length&&<span className="uniform-stack" data-count={tokens.length}>{tokens.map(({color,index,legal},j)=><button key={`${color}-${index}`} className={`uniform-piece ${legal?'piece-legal':''}`} style={{'--token':PALETTE[color],...offset(j,tokens.length)}} aria-disabled={!legal} onPointerDown={e=>{held.current=false;if(!canPower||mode!=='madness'||color!==activeColor)return;origin.current=[e.clientX,e.clientY];cancelHold();hold.current=setTimeout(()=>{held.current=true;onPower(color,index);},480);}} onPointerMove={e=>{if(origin.current&&Math.hypot(e.clientX-origin.current[0],e.clientY-origin.current[1])>12)cancelHold();}} onPointerUp={cancelHold} onPointerCancel={cancelHold} onPointerLeave={cancelHold} onContextMenu={e=>{if(mode==='madness'&&canPower&&color===activeColor){e.preventDefault();e.stopPropagation();cancelHold();held.current=true;onPower(color,index);}}} onClick={e=>{e.stopPropagation();if(held.current){held.current=false;return;}if(legal)onToken(color,index);}} aria-label={`${color} token ${index+1}`} title={legal?`Move ${color} token ${index+1}`:`${color} token ${index+1}`}>{index+1}{powers.guards?.[color+':'+index]>0&&<small className="guard-mark">{powers.guards[color+':'+index]===2?'👻':'🛡️'}</small>}</button>)}</span>}
      </div>
    })}
  </div>;
}

export default function Board(props){return props.players?.length>4?<ExpandedBoard {...props}/>:<ClassicBoard {...props}/>;}
