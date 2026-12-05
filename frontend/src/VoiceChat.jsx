import React,{useEffect,useRef,useState} from 'react';
const VIDEO={width:{ideal:480},height:{ideal:360},frameRate:{ideal:15,max:20}};
const AUDIO={echoCancellation:true,noiseSuppression:true,autoGainControl:true};
function VideoTile({stream,label}){const ref=useRef(null);const [blocked,setBlocked]=useState(false);function play(){const el=ref.current;if(!el)return;el.muted=true;el.play().then(()=>setBlocked(false)).catch(()=>setBlocked(true));}useEffect(()=>{const el=ref.current;if(!el)return;el.srcObject=stream;play();return()=>{el.srcObject=null;};},[stream]);return <div className="call-tile"><video ref={ref} autoPlay playsInline muted onLoadedMetadata={play}/><small>{label}</small>{blocked&&<button className="video-play" onClick={play}>Tap to play</button>}</div>;}
export default function VoiceChat({players,self,connected,send,signalRef}){
 const [camera,setCamera]=useState(null),[remoteVideos,setRemoteVideos]=useState({}),[joined,setJoined]=useState(false),[muted,setMuted]=useState(false),[notice,setNotice]=useState(''),[states,setStates]=useState({}),[joining,setJoining]=useState(false);
 const stream=useRef(null),cameraRef=useRef(null),peers=useRef(new Map()),active=useRef(false),generation=useRef(0),cameraBusy=useRef(false),joiningRef=useRef(false),sendRef=useRef(send),selfRef=useRef(self),playersRef=useRef(players),signalHandler=useRef(null);
 sendRef.current=send;selfRef.current=self;playersRef.current=players;
 function closePeer(color){const p=peers.current.get(color);if(p){peers.current.delete(color);p.pc.ontrack=null;p.pc.onconnectionstatechange=null;p.pc.onicecandidate=null;p.pc.close();p.audio.srcObject=null;}setRemoteVideos(old=>{const n={...old};delete n[color];return n;});setStates(old=>{const n={...old};delete n[color];return n;});}
 function stop(announce=true){generation.current++;joiningRef.current=false;setJoining(false);if(announce&&active.current)sendRef.current('voice',{kind:'leave'});active.current=false;cameraRef.current=null;setCamera(null);for(const color of [...peers.current.keys()])closePeer(color);stream.current?.getTracks().forEach(t=>t.stop());stream.current=null;setJoined(false);setMuted(false);}
 function peer(color){
   if(peers.current.has(color))return peers.current.get(color);
   const iceServers=[{urls:['stun:stun.l.google.com:19302','stun:stun1.l.google.com:19302']}];
   try{const extra=JSON.parse(import.meta.env.VITE_RTC_ICE_SERVERS||'[]');if(Array.isArray(extra))iceServers.push(...extra);}catch{}
   const pc=new RTCPeerConnection({iceServers});const audio=new Audio();audio.autoplay=true;
   const p={pc,audio,queue:[],offering:false,chain:Promise.resolve(),videoSender:null};peers.current.set(color,p);
   // Only the deterministic offerer creates transceivers. The answerer binds
   // its own tracks to the transceivers negotiated by the remote offer.
   pc.onicecandidate=e=>{if(e.candidate&&active.current&&peers.current.get(color)===p)sendRef.current('voice',{kind:'ice',target:color,payload:e.candidate.toJSON()});};
   pc.ontrack=e=>{if(e.track.kind==='video'){const s=new MediaStream([e.track]);const show=()=>{if(peers.current.get(color)===p)setRemoteVideos(old=>({...old,[color]:s}));};show();e.track.onunmute=show;e.track.onended=()=>{if(peers.current.get(color)===p)setRemoteVideos(old=>{const n={...old};delete n[color];return n;});};return;}audio.srcObject=new MediaStream([e.track]);audio.play().catch(()=>setNotice('Tap Enable audio to hear your friends.'));};
   pc.onconnectionstatechange=()=>{if(peers.current.get(color)!==p)return;setStates(old=>({...old,[color]:pc.connectionState}));if(pc.connectionState==='failed')setNotice('Connection failed. Try rejoining the call; some mobile networks require a TURN relay.');};
   setStates(old=>({...old,[color]:'connecting'}));return p;
 }
 async function bindTracks(p,create=false){
   for(const kind of ['audio','video']){
     const track=stream.current?.getTracks().find(t=>t.kind===kind&&t.readyState==='live')||null;
     let tx=p.pc.getTransceivers().find(t=>t.receiver.track.kind===kind);
     if(!tx&&create)tx=p.pc.addTransceiver(track||kind,{direction:'sendrecv'});
     if(!tx)continue;
     tx.direction='sendrecv';
     if(tx.sender.track!==track)await tx.sender.replaceTrack(track);
     if(kind==='video')p.videoSender=tx.sender;
   }
 }
 async function offer(color){if(!active.current||selfRef.current>=color)return;const p=peer(color);if(p.offering||p.pc.signalingState!=='stable'||p.pc.localDescription)return;p.offering=true;try{await bindTracks(p,true);await p.pc.setLocalDescription(await p.pc.createOffer());if(active.current&&peers.current.get(color)===p)sendRef.current('voice',{kind:'offer',target:color,payload:{type:p.pc.localDescription.type,sdp:p.pc.localDescription.sdp}});}finally{p.offering=false;}}
 async function handle(msg){if(!active.current||!msg.from||msg.from===selfRef.current||!playersRef.current.some(p=>p.color===msg.from))return;const color=msg.from;
   if(msg.kind==='leave'){closePeer(color);return;}
   if(msg.kind==='join'){closePeer(color);sendRef.current('voice',{kind:'hello',target:color});}
   const p=peer(color);
   p.chain=p.chain.then(async()=>{if(!active.current||peers.current.get(color)!==p)return;
     if(msg.kind==='join'||msg.kind==='hello'){if(selfRef.current<color)await offer(color);return;}
     if(msg.kind==='offer'){if(selfRef.current<color)return;await p.pc.setRemoteDescription(msg.payload);await bindTracks(p);for(const x of p.queue.splice(0))await p.pc.addIceCandidate(x);await p.pc.setLocalDescription(await p.pc.createAnswer());sendRef.current('voice',{kind:'answer',target:color,payload:{type:p.pc.localDescription.type,sdp:p.pc.localDescription.sdp}});return;}
     if(msg.kind==='answer'){if(p.pc.signalingState!=='have-local-offer')return;await p.pc.setRemoteDescription(msg.payload);for(const x of p.queue.splice(0))await p.pc.addIceCandidate(x);return;}
     if(msg.kind==='ice'){if(p.pc.remoteDescription)await p.pc.addIceCandidate(msg.payload);else if(p.queue.length<150)p.queue.push(msg.payload);}
   }).catch(()=>setNotice('Call negotiation interrupted. Leave and rejoin the call.'));
 }
 signalHandler.current=handle;
 useEffect(()=>{signalRef.current=msg=>signalHandler.current?.(msg);return()=>{signalRef.current=null;stop(false);};},[]);
 useEffect(()=>{if(!connected){stop(false);setNotice('Call paused while the room reconnects. Join again when connected.');}},[connected]);
 async function join(withVideo=false){if(!connected||active.current||joiningRef.current)return;joiningRef.current=true;setJoining(true);setNotice('');const g=++generation.current;
   try{if(!navigator.mediaDevices?.getUserMedia||!window.RTCPeerConnection)throw Error('Calls require a supported browser and HTTPS.');
     const media=await navigator.mediaDevices.getUserMedia({audio:AUDIO,video:withVideo?VIDEO:false});
     if(g!==generation.current){media.getTracks().forEach(t=>t.stop());return;}
     stream.current=media;active.current=true;setJoined(true);setMuted(false);
     if(withVideo){cameraRef.current=new MediaStream(media.getVideoTracks());setCamera(cameraRef.current);}
     if(!sendRef.current('voice',{kind:'join'})){stop(false);setNotice('Room disconnected. Please try again.');return;}
     if(withVideo)sendRef.current('media_activity',{action:'camera_on'});
   }catch(e){setNotice(e.name==='NotAllowedError'?'Allow camera/microphone permissions. You can also join voice only.':e.message||'Media unavailable.');}finally{joiningRef.current=false;setJoining(false);}
 }
 async function toggleCamera(){if(cameraBusy.current||!active.current)return;cameraBusy.current=true;setNotice('');try{
   if(cameraRef.current){const tracks=cameraRef.current.getTracks();cameraRef.current=null;setCamera(null);for(const t of tracks){stream.current?.removeTrack(t);t.stop();}await Promise.allSettled([...peers.current.values()].filter(p=>p.videoSender).map(p=>p.videoSender.replaceTrack(null)));sendRef.current('media_activity',{action:'camera_off'});return;}
   const g=generation.current;const s=await navigator.mediaDevices.getUserMedia({video:VIDEO,audio:false});if(!active.current||g!==generation.current){s.getTracks().forEach(t=>t.stop());return;}
   const track=s.getVideoTracks()[0];stream.current.addTrack(track);cameraRef.current=s;setCamera(s);
   const results=await Promise.allSettled([...peers.current.values()].filter(p=>p.videoSender).map(p=>p.videoSender.replaceTrack(track)));
   if(results.some(r=>r.status==='rejected'))setNotice('A peer could not receive video. Rejoin using Join video call.');
   sendRef.current('media_activity',{action:'camera_on'});
 }catch(e){setNotice(e.name==='NotAllowedError'?'Camera permission denied. Voice remains available.':'Camera could not start.');}finally{cameraBusy.current=false;}}
 function toggle(){const next=!muted;stream.current?.getAudioTracks().forEach(t=>{t.enabled=!next;});setMuted(next);sendRef.current('media_activity',{action:next?'mic_off':'mic_on'});}
 return <section className={'panel voice-panel'+(joined?' call-active':'')}><div className="section-title"><h3>Voice & video</h3><span>{joined?(camera?'CAMERA ON':muted?'MIC MUTED':'MIC ACTIVE'):'OFF'}</span></div><p className="call-description">Camera and microphone start only with permission.</p>{joined?<><div className="call-videos">{camera&&<VideoTile stream={camera} label="You"/>}{players.filter(p=>p.color!==self&&states[p.color]).map(p=>remoteVideos[p.color]?<VideoTile key={p.color} stream={remoteVideos[p.color]} label={p.name}/>:<div key={p.color} className="call-placeholder"><b>{p.name}</b><small>{states[p.color]==='connected'?'Waiting for video':states[p.color]}</small></div>)}</div><div className="voice-actions"><button className="secondary-action" onClick={toggle}>{muted?'Unmute mic':'Mute mic'}</button><button className="secondary-action" onClick={toggleCamera}>{camera?'Camera off':'Camera on'}</button><button className="secondary-action" onClick={()=>stop()}>Leave call</button><button className="secondary-action" onClick={()=>{for(const p of peers.current.values())p.audio.play().catch(()=>{});}}>Enable audio</button></div><div className="voice-peers">{players.filter(p=>p.color!==self).map(p=><span key={p.color}>{p.name}: {states[p.color]||'not joined'}</span>)}</div></>:<div className="call-join"><button className="secondary-action" disabled={!connected||joining} onClick={()=>join(false)}>Join voice call</button><button className="primary-action" disabled={!connected||joining} onClick={()=>join(true)}>Join video call</button></div>}{notice&&<p role="status">{notice}</p>}<small className="call-disclaimer">No recording by the app. Direct connections may fail on restrictive networks.</small></section>;
}
