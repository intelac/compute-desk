import assert from 'node:assert/strict';
import test from 'node:test';
import { wireFields } from './stream.mjs';

test('wire-order pairs retain repeated tags, literal pipes, equals, spaces and empty values', () => {
  const raw = '8=FIX.4.4\x0135=8\x01448=B\x01448=A\x0158= <tag>|11=not-a-tag \x0144=\x0110=003\x01';
  const fields = wireFields(raw);
  assert.deepEqual(fields, [['8','FIX.4.4'], ['35','8'], ['448','B'], ['448','A'],
    ['58',' <tag>|11=not-a-tag '], ['44',''], ['10','003']]);
  assert.equal(fields.map(pair => pair.join('=') + '\x01').join(''), raw);
});

test('non-order fields are shown without manufacturing a ClOrdID or symbol', () => {
  assert.deepEqual(wireFields('35=j\x01372=D\x01380=2\x01'), [['35','j'], ['372','D'], ['380','2']]);
});
