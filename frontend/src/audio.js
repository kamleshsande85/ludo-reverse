// Original synthesized game sound effects; no asset downloads or audio license required.
let ctx;
let enabled = true;
export function setSound(value){enabled=value;}
export function unlockAudio(){
  if(!enabled)return;
  try{const Audio=window.AudioContext||window.webkitAudioContext;if(!Audio)return;
    ctx ||= new Audio();if(ctx.state==='suspended')ctx.resume().catch(()=>{});
  }catch{}
}
const sounds={
  click:[[440,.055,0]],roll:[[180,.06,0],[290,.06,.07],[210,.07,.14],[390,.09,.22]],
  move:[[520,.08,0],[660,.09,.08]],capture:[[330,.1,0],[240,.12,.1],[160,.17,.21]],
  six:[[523,.08,0],[659,.08,.09],[784,.14,.18]],turn:[[440,.08,0],[550,.1,.10]],
  win:[[523,.15,0],[659,.15,.15],[784,.15,.30],[1047,.24,.45],[784,.12,.71],[1047,.36,.86],[1319,.28,1.02]]
};
export function playSound(kind){
  if(!enabled||!ctx||ctx.state!=='running')return;
  const notes=sounds[kind]||sounds.click, start=ctx.currentTime;
  for(const [freq,duration,delay] of notes){
    const osc=ctx.createOscillator(),gain=ctx.createGain(),t=start+delay;
    osc.type=kind==='roll'?'triangle':'sine';osc.frequency.setValueAtTime(freq,t);
    gain.gain.setValueAtTime(.001,t);gain.gain.exponentialRampToValueAtTime(.13,t+.012);
    gain.gain.exponentialRampToValueAtTime(.001,t+duration);
    osc.connect(gain);gain.connect(ctx.destination);osc.start(t);osc.stop(t+duration+.025);
  }
}
