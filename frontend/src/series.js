import {geometry} from './game.js';
export const freshSeries=()=>({round:1,results:[],stats:{},ready:[]});
export function recordStat(s,c,key,n=1){return {...s,stats:{...s.stats,[c]:{...s.stats[c],[key]:(s.stats[c]?.[key]||0)+n}}};}
export function finishSeries(s,winner,pieces,players){if(s.results.some(r=>r.round===s.round))return s;return {...s,results:[...s.results,{round:s.round,winner,rows:players.map(p=>({color:p.color,home:pieces[p.color].filter(x=>x===geometry(pieces).finish).length,...s.stats[p.color]}))}],ready:[]};}
export function nextSeries(s){return {...s,round:s.round+1,stats:{},ready:[]};}
