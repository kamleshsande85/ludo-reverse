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
