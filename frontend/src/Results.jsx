import React,{useEffect,useState} from 'react';
import {Crown,RotateCcw,Trophy,Check,ArrowRight} from 'lucide-react';
import {PALETTE} from './game.js';
export default function Results({winner,players,series,demo,isHost,self,connected,onReady,onNext,onLeave,error}){
 const [celebrate,setCelebrate]=useState(true);
 useEffect(()=>{setCelebrate(true);const t=setTimeout(()=>setCelebrate(false),3500);return()=>clearTimeout(t);},[series.round,winner]);
 const name=c=>players.find(p=>p.color===c)?.name||c;
 const result=series.results.find(r=>r.round===series.round);
 const rows=[...(result?.rows||[])].sort((a,b)=>Number(b.color===winner)-Number(a.color===winner)||b.home-a.home);
 const wins=c=>series.results.filter(r=>r.winner===c).length;
 const ready=series.ready||[], allReady=players.every(p=>ready.includes(p.color));
 return <section className="result-panel panel" aria-label="Match results">
 {celebrate&&<div className="victory-confetti" aria-hidden="true">{Array.from({length:36},(_,i)=><i key={i} style={{'--x':(i*37)%100+'%','--delay':(i%9)*.11+'s','--spin':(i%2?1:-1)*(180+i*19)+'deg','--confetti':['#f9d66c','#b6fa83','#f45d72','#69a4ff'][i%4]}}/>)}</div>}
 <div className="victory-hero" style={{'--winner':PALETTE[winner]}}><span className="victory-crown"><Crown size={48}/></span><small>ROUND {series.round} COMPLETE</small><h2>{!demo&&winner===self?'You win!':name(winner)+' wins!'}</h2><p>All four tokens made it home. {wins(winner)} series {wins(winner)===1?'win':'wins'}!</p></div>
 <div className="result-section"><h3><Trophy size={17}/> Match scorecard</h3><div className="result-table-wrap"><table className="result-table"><thead><tr><th>Player</th><th>Home</th><th>Rolls</th><th>Moves</th><th>Hits</th><th>Powers</th><th>AFK</th></tr></thead><tbody>{rows.map(r=><tr key={r.color} className={r.color===winner?'winner-row':''}><td><i style={{background:PALETTE[r.color]}}/>{name(r.color)}{r.color===winner?' 👑':''}</td><td>{r.home}/4</td>{['rolls','moves','captures','powers','timeouts'].map(k=><td key={k}>{r[k]??0}</td>)}</tr>)}</tbody></table></div></div>
 <div className="result-section"><h3>Series leaderboard <small>{series.results.length} completed</small></h3>{[...players].sort((a,b)=>wins(b.color)-wins(a.color)).map(p=><div className="series-line" key={p.color}><i style={{background:PALETTE[p.color]}}/><b>{p.name}</b><span>{wins(p.color)} W</span>{!demo&&<small>{ready.includes(p.color)?'✓ Ready':'Waiting'}</small>}</div>)}</div>
 <div className="result-actions">{demo?<button className="primary-action" onClick={onNext}><RotateCcw size={18}/> New game <ArrowRight size={17}/></button>:<><button className="secondary-action" disabled={!connected||ready.includes(self)} onClick={onReady}><Check size={18}/>{ready.includes(self)?'Ready for rematch':'I’m ready for rematch'}</button><button className="primary-action" disabled={!connected||!isHost||!allReady} onClick={onNext}><RotateCcw size={18}/>{isHost?'Start next game':'Waiting for host'} <ArrowRight size={17}/></button><p>{ready.length}/{players.length} ready · Same room, series score preserved</p></>}<button className="back-link" onClick={onLeave}>Leave room</button>{error&&<p role="alert" className="error">{error}</p>}</div></section>;
}
