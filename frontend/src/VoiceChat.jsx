import React,{useEffect,useRef,useState} from 'react';

// Audio-only peer connections. Signaling stays inside the authenticated room.
export default function VoiceChat({players,self,connected,send,signalRef}){
 const [joined,setJoined]=useState(false),[muted,setMuted]=useState(false),[notice,setNotice]=useState(''),[states,setStates]=useState({});
 const stream=useRef(null),peers=useRef(new Map()),active=useRef(false),generation=useRef(0),offered=useRef(new Set()),sendRef=useRef(send),selfRef=useRef(self),playersRef=useRef(players);
 sendRef.current=send;selfRef.current=self;playersRef.current=players;
 function closePeer(color){const p=peers.current.get(color);if(p){p.pc.close();p.audio.srcObject=null;peers.current.delete(color);}offered.current.delete(color);setStates(old=>{const n={...old};delete n[color];return n;});}
 function stop(announce=true){generation.current++;if(announce&&active.current)sendRef.current('voice',{kind:'leave'});active.current=false;for(const color of [...peers.current.keys()])closePeer(color);stream.current?.getTracks().forEach(t=>t.stop());stream.current=null;setJoined(false);setMuted(false);}
 function peer(color){
   if(peers.current.has(color))return peers.current.get(color);
   const pc=new RTCPeerConnection({iceServers:[{urls:'stun:stun.l.google.com:19302'}]});
   const audio=new Audio();audio.autoplay=true;
   const p={pc,audio,queue:[]};peers.current.set(color,p);
   for(const t of stream.current.getAudioTracks())pc.addTrack(t,stream.current);
   pc.onicecandidate=e=>{if(e.candidate&&active.current)sendRef.current('voice',{kind:'ice',target:color,payload:e.candidate.toJSON()});};
   pc.ontrack=e=>{audio.srcObject=e.streams[0]||new MediaStream([e.track]);audio.play().catch(()=>setNotice('Tap Enable audio to hear your friends.'));};
   pc.onconnectionstatechange=()=>{setStates(old=>({...old,[color]:pc.connectionState}));if(pc.connectionState==='failed')setNotice('Voice could not connect on this network. Try rejoining voice.');};
   setStates(old=>({...old,[color]:'connecting'}));return p;
 }
 async function offer(color){
   if(!active.current||offered.current.has(color))return;offered.current.add(color);
   try{const p=peer(color);const desc=await p.pc.createOffer();await p.pc.setLocalDescription(desc);if(active.current)sendRef.current('voice',{kind:'offer',target:color,payload:{type:desc.type,sdp:desc.sdp}});}
   catch{closePeer(color);setNotice('Voice negotiation failed. Rejoin voice to retry.');}
 }
 async function signal(msg){
   if(!active.current||!msg.from||msg.from===selfRef.current||!playersRef.current.some(p=>p.color===msg.from))return;
   const color=msg.from;
   try{
    if(msg.kind==='leave'){closePeer(color);return;}
    if(msg.kind==='join'){sendRef.current('voice',{kind:'hello',target:color});if(selfRef.current<color)await offer(color);return;}
    if(msg.kind==='hello'){if(selfRef.current<color)await offer(color);return;}
    if(msg.kind==='offer'){const p=peer(color);await p.pc.setRemoteDescription(msg.payload);for(const x of p.queue.splice(0))await p.pc.addIceCandidate(x);const answer=await p.pc.createAnswer();await p.pc.setLocalDescription(answer);sendRef.current('voice',{kind:'answer',target:color,payload:{type:answer.type,sdp:answer.sdp}});return;}
    if(msg.kind==='answer'){const p=peers.current.get(color);if(!p)return;await p.pc.setRemoteDescription(msg.payload);for(const x of p.queue.splice(0))await p.pc.addIceCandidate(x);return;}
    if(msg.kind==='ice'){const p=peer(color);if(p.pc.remoteDescription)await p.pc.addIceCandidate(msg.payload);else if(p.queue.length<100)p.queue.push(msg.payload);}
   }catch{setNotice('Voice connection interrupted. Try leaving and joining voice again.');}
 }
 useEffect(()=>{signalRef.current=signal;return()=>{signalRef.current=null;stop(false);};},[]);
 useEffect(()=>{if(!connected){stop(false);setNotice('Voice paused while the room reconnects. Join again when connected.');}},[connected]);
 async function join(){
  if(!connected||active.current)return;setNotice('');const g=++generation.current;
  try{
   if(!navigator.mediaDevices?.getUserMedia||!window.RTCPeerConnection)throw new Error('Voice needs a supported browser and HTTPS.');
   const media=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true},video:false});
   if(g!==generation.current){media.getTracks().forEach(t=>t.stop());return;}
   stream.current=media;active.current=true;setJoined(true);setMuted(false);
   if(!sendRef.current('voice',{kind:'join'})){stop(false);setNotice('Room disconnected. Please try again.');}
  }catch(e){setNotice(e.name==='NotAllowedError'?'Allow microphone permission to join voice.':e.message||'Microphone unavailable.');}
 }
 function toggle(){const next=!muted;stream.current?.getAudioTracks().forEach(t=>{t.enabled=!next;});setMuted(next);}
 return <section className="panel voice-panel"><div className="section-title"><h3>🎙 Room voice</h3><span>{joined?'MIC ACTIVE':'OFF'}</span></div><p>Live audio with friends in this room. Microphone starts only when you join.</p>{joined?<div className="voice-actions"><button className="secondary-action" onClick={toggle}>{muted?'Unmute mic':'Mute mic'}</button><button className="secondary-action" onClick={()=>stop()}>Leave voice</button><button className="secondary-action" onClick={()=>{for(const p of peers.current.values())p.audio.play().catch(()=>{});}}>Enable audio</button></div>:<button className="primary-action" disabled={!connected} onClick={join}>Join voice chat</button>}{joined&&<div className="voice-peers">{players.filter(p=>p.color!==self).map(p=><span key={p.color}>{p.name}: {states[p.color]||'not joined'}</span>)}</div>}{notice&&<p role="status">{notice}</p>}<small>No recording by the app. Direct peer audio may fail on restrictive networks.</small></section>;
}
