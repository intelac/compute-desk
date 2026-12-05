import assert from 'node:assert/strict';
import test from 'node:test';
import { displayValue, wireFields } from './stream.mjs';

function decoded(raw) {
  const {fields, warning, remainder} = wireFields(raw);
  assert.equal(warning, null);
  assert.equal(remainder, '');
  assert.equal(fields.map(pair => pair.join('=') + '\x01').join(''), raw);
  return fields;
}

test('wire-order pairs retain repeated tags, literal pipes, equals, spaces and empty values', () => {
  const raw = '8=FIX.4.4\x0135=8\x01448=B\x01448=A\x0158= <tag>|11=not-a-tag \x0144=\x0110=003\x01';
  assert.deepEqual(decoded(raw), [['8','FIX.4.4'], ['35','8'], ['448','B'], ['448','A'],
    ['58',' <tag>|11=not-a-tag '], ['44',''], ['10','003']]);
});

test('non-order fields are shown without manufacturing a ClOrdID or symbol', () => {
  assert.deepEqual(decoded('35=j\x01372=D\x01380=2\x01'), [['35','j'], ['372','D'], ['380','2']]);
});

test('declared byte length consumes embedded SOH, even when followed by a plausible tag', () => {
  const value = 'a\x0135=D|<b>=\\x01\x00';
  const length = String(Buffer.byteLength(value));
  const raw = `354=${length}\x01355=${value}\x0193=1\x0189=\x01\x01354=0\x01355=\x0110=001\x01`;
  assert.deepEqual(decoded(raw), [['354',length], ['355',value], ['93','1'], ['89','\x01'],
    ['354','0'], ['355',''], ['10','001']]);
  assert.equal(displayValue(value), String.raw`a\x0135=D\|<b>=\\x01\x00`);
});

test('untrusted boundary: show the remaining capture without guessing further fields', () => {
  for (const [bad, reason] of [
    ['354=-1\x01355=x\x01', /Invalid byte length/], ['354=1\x0196=x\x01', /Expected DATA tag 355/],
    ['354=2\x01355=x\x01', /declared byte length/], ['355=x\x01', /no preceding byte length/],
    ['354=3\x01355=日\x01', /encoding unavailable/], ['354=1\x01355=é\x01', /encoding unavailable/],
    ['broken\x01', /Malformed tag/], ['58=truncated', /Missing field terminator/],
  ]) {
    const raw = '35=8\x01' + bad + (bad.endsWith('\x01') ? '11=not-trusted\x01' : '');
    const {fields, warning, remainder} = wireFields(raw);
    assert.match(warning, reason);
    assert.deepEqual(fields.filter(([tag]) => tag !== '354'), [['35','8']]);
    assert.equal(fields.map(pair => pair.join('=') + '\x01').join('') + remainder, raw);
  }
});
