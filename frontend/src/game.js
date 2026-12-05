export const COLORS = ['red', 'green', 'yellow', 'blue'];
export const PALETTE = {red:'#f45d72',green:'#38cb99',yellow:'#f5bd54',blue:'#6597ef'};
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
export function canMove(progress, roll, direction='forward') {
  if(!Number.isInteger(roll)||roll<1||roll>6) return false;
  if(!Number.isInteger(progress)||progress < -1||progress > 57||progress === 57) return false;
  if(direction==='forward') return progress===-1 ? roll===6 : progress+roll<=57;
  if(direction==='backward') return progress>=0 && progress<52 && progress-roll>=0;
  return false;
}
export function movableTokens(pieces,roll,direction='forward'){
  return pieces.map((p,i)=>canMove(p,roll,direction)?i:null).filter(i=>i!==null);
}
export function initialPieces(){return Object.fromEntries(COLORS.map(c=>[c,[-1,-1,-1,-1]]));}
export function applyMove(state,color,index,roll,direction='forward'){
  const pieces=structuredClone(state);
  if(!COLORS.includes(color)||!Number.isInteger(index)||index<0||index>3||!canMove(pieces[color][index],roll,direction)) throw new Error('Invalid move');
  const previous=pieces[color][index];
  const next= previous===-1?0:previous+(direction==='forward'?roll:-roll);
  pieces[color][index]=next;
  let captured=false;
  if(next<52){
    const square=(START[color]+next)%52;
    if(!SAFE.has(square)) for(const opponent of COLORS){
      if(opponent===color) continue;
      for(let j=0;j<4;j++){
        const pos=pieces[opponent][j];
        if(pos>=0&&pos<52&&(START[opponent]+pos)%52===square){pieces[opponent][j]=-1;captured=true;}
      }
    }
  }
  return {pieces,captured,finished:pieces[color].every(p=>p===57)};
}
