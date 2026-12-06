const STORAGE='ludo_saved_seats_v1';
export function readSeats(storage){try{const saved=JSON.parse(storage.getItem(STORAGE)||'[]');return Array.isArray(saved)?saved.filter(x=>x&&/^[A-Z0-9]{6}$/.test(x.code)&&typeof x.key==='string'&&x.key.length>=32):[];}catch{return [];}}
export function rememberSeat(storage,seat){const next=[seat,...readSeats(storage).filter(x=>x.code!==seat.code)].slice(0,12);try{storage.setItem(STORAGE,JSON.stringify(next));}catch{}return next;}
export function forgetSeat(storage,code){const next=readSeats(storage).filter(x=>x.code!==code);try{storage.setItem(STORAGE,JSON.stringify(next));}catch{}return next;}
