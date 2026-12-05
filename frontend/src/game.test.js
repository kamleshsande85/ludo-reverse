import test from 'node:test';
import assert from 'node:assert/strict';
import {TRACK,SAFE,canMove,initialPieces,applyMove,tokenCell} from './game.js';
test('board has 52 unique outer-track squares',()=>{assert.equal(TRACK.length,52);assert.equal(new Set(TRACK.map(String)).size,52);});
test('six is required to leave yard',()=>{assert.equal(canMove(-1,5),false);assert.equal(canMove(-1,6),true);});
test('reverse cannot leave yard or enter home lane',()=>{assert.equal(canMove(-1,6,'backward'),false);assert.equal(canMove(0,1,'backward'),false);assert.equal(canMove(52,1,'backward'),false);assert.equal(canMove(9,4,'backward'),true);});
test('exact finish required',()=>{assert.equal(canMove(56,2),false);assert.equal(canMove(56,1),true);});
test('capture opposing token on unprotected square',()=>{const state=initialPieces();state.red[0]=10;state.green[0]=1;const result=applyMove(state,'red',0,4);assert.equal(result.pieces.green[0],-1);assert.equal(result.captured,true);});
test('yard and finish coordinates',()=>{assert.deepEqual(tokenCell('red',-1,0),[1,1]);assert.deepEqual(tokenCell('red',57,0),[7,7]);assert.equal(SAFE.has(13),true);});

import {localPlayers,nextLocalTurn} from './game.js';
test('local mode supports opposite seats and wraps to active players only',()=>{const p=localPlayers(['Alice','Bob'],2);assert.deepEqual(p.map(x=>x.color),['red','yellow']);assert.equal(nextLocalTurn(1,2),0);assert.equal(nextLocalTurn(2,3),0);});
test('local mode rejects empty and duplicate names',()=>{assert.throws(()=>localPlayers(['Alice',' alice '],2));assert.throws(()=>localPlayers(['Alice',''],2));assert.throws(()=>localPlayers(['A','B'],4));});

import {freshPowers,queueStar,beginStarRoll,endStarRoll,powerMove,powerLegal} from './powers.js';
test('star earned on landing is consumed on next roll, not immediately',()=>{const s=freshPowers(),p=initialPieces();p.red[0]=5;const landed=powerMove(s,p,'red',0,3,'forward');assert.equal(landed.pieces.red[0],8);queueStar(s,'red',2);assert.equal(beginStarRoll(s,'red'),2);const next=powerMove(s,landed.pieces,'red',0,4,'forward');assert.equal(next.pieces.red[0],14);endStarRoll(s,'red');assert.equal(beginStarRoll(s,'red'),0);});
test('star bonus keeps raw six yard release and exact finish rules',()=>{const s=freshPowers(),p=initialPieces();p.red[0]=50;queueStar(s,'red',3);beginStarRoll(s,'red');assert.deepEqual(powerLegal(s,p,'red',3,'forward'),[0]);assert.deepEqual(powerLegal(s,p,'red',5,'forward'),[]);assert.deepEqual(powerLegal(s,p,'red',6,'forward'),[1,2,3]);});
