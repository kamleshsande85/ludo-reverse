export const COLORS = ["red","green","yellow","blue","purple","orange","cyan","pink","lime","indigo","teal","rose"];
export const PALETTE = {red:'#f45d72',green:'#38cb99',yellow:'#f5bd54',blue:'#6597ef',purple:'#a88af9',orange:'#ff963f',cyan:'#35cfe8',pink:'#ff89d5',lime:'#a1dc46',indigo:'#8785ff',teal:'#13a9a3',rose:'#dc477f'};
// The main track is clockwise. A color-specific entry onto a home lane occurs after
// visiting every outer-track square once. Reverse movement never enters a home lane.
export const START = {red:0,green:13,yellow:26,blue:39};
export const SAFE = new Set([0,8,13,21,26,34,39,47]);
export const TRACK = [
  [6,1],[6,2],[6,3],[6,4],[6,5],[5,6],[4,6],[3,6],[2,6],[1,6],[0,6],[0,7],[0,8],
  [1,8],[2,8],[3,8],[4,8],[5,8],[6,9],[6,10],[6,11],[6,12],[6,13],[6,14],[7,14],[8,14],
  [8,13],[8,12],[8,11],[8,10],[8,9],[9,8],[10,8],[11,8],[12,8],[13,8],[14,8],[14,7],[14,6],
  [13,6],[12,6],[11,6],[10,6],[9,6],[8,5],[8,4],[8,3],[8,2],[8,1],[8,0],[7,0],[6,0]
];
export const HOME_LANES = {
  red:[[7,1],[7,2],[7,3],[7,4],[7,5]],
  green:[[1,7],[2,7],[3,7],[4,7],[5,7]],
  yellow:[[7,13],[7,12],[7,11],[7,10],[7,9]],
  blue:[[13,7],[12,7],[11,7],[10,7],[9,7]]
};
export const YARDS = {
  red:[[1,1],[1,4],[4,1],[4,4]],
  green:[[1,10],[1,13],[4,10],[4,13]],
  yellow:[[10,10],[10,13],[13,10],[13,13]],
  blue:[[10,1],[10,4],[13,1],[13,4]]
};
export function tokenCell(color, progress, tokenIndex=0){
  if(progress === -1) return YARDS[color][tokenIndex];
  if(progress === 57) return [7,7];
  if(progress >= 52) return HOME_LANES[color][progress-52];
  return TRACK[(START[color]+progress)%52];
}
export function canMove(progress, roll, direction='forward',length=52) {
  if(!Number.isInteger(roll)||roll<1||roll>6) return false;
  if(!Number.isInteger(progress)||progress < -1||progress >= length+5) return false;
  if(direction==='forward') return progress===-1 ? roll===6 : progress+roll<=length+5;
  if(direction==='backward') return progress>=0 && progress<length && progress-roll>=0;
  return false;
}
export function movableTokens(pieces,roll,direction='forward'){
  return pieces.map((p,i)=>canMove(p,roll,direction)?i:null).filter(i=>i!==null);
}
export function initialPieces(colors=COLORS.slice(0,4)){return Object.fromEntries(colors.map(c=>[c,[-1,-1,-1,-1]]));}
export function geometry(pieces){const colors=Object.keys(pieces);if(colors.length<=4)return {length:52,starts:START,safe:SAFE,stars:STAR_POWER,finish:57};const length=colors.length*13,starts=Object.fromEntries(colors.map((c,i)=>[c,13*i])),stars=Object.fromEntries(colors.map((c,i)=>[13*i+8,2+i%2]));return {length,starts,stars,safe:new Set([...Object.values(starts),...Object.keys(stars).map(Number)]),finish:length+5};}
export function applyMove(state,color,index,roll,direction='forward'){
  const pieces=structuredClone(state);const {length,starts,safe,finish}=geometry(state);
  if(!COLORS.includes(color)||!Number.isInteger(index)||index<0||index>3||!canMove(pieces[color][index],roll,direction,length)) throw new Error('Invalid move');
  const previous=pieces[color][index];
  const next= previous===-1?0:previous+(direction==='forward'?roll:-roll);
  pieces[color][index]=next;
  let captured=false;
  if(next<length){
    const square=(starts[color]+next)%length;
    if(!safe.has(square)) for(const opponent of Object.keys(pieces)){
      if(opponent===color) continue;
      for(let j=0;j<4;j++){
        const pos=pieces[opponent][j];
        if(pos>=0&&pos<length&&(starts[opponent]+pos)%length===square){pieces[opponent][j]=-1;captured=true;}
      }
    }
  }
  return {pieces,captured,finished:pieces[color].every(p=>p===finish)};
}

// Pass-and-play uses only the selected seats. Two players sit opposite.
export function localPlayers(rawNames, count){
  if(!Number.isInteger(count)||count<2||count>COLORS.length)throw new Error('Choose 2–12 players');
  const names=rawNames.slice(0,count).map(n=>String(n).trim());
  if(names.length!==count||names.some(n=>!n||n.length>24))throw new Error('Enter a name (1–24 characters) for every player');
  if(new Set(names.map(n=>n.toLowerCase())).size!==count)throw new Error('Use a different name for each player');
  const colors=count===2?['red','yellow']:COLORS.slice(0,count);
  return names.map((name,i)=>({id:i,color:colors[i],name,ready:true}));
}
export function nextLocalTurn(turn, count){return (turn+1)%count;}

export const STAR_POWER={8:2,21:3,34:2,47:3};
export function starBonus(color,position,mode,pieces=initialPieces()){const {length,starts,stars}=geometry(pieces);return mode==='madness'&&position>=0&&position<length?(stars[(starts[color]+position)%length]||0):0;}
