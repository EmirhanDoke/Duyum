import test from 'node:test'
import assert from 'node:assert/strict'
import {mergeTranscript} from '../ui/src/transcript.js'

test('status changes keep the same rows and full resync replaces them', () => {
  const before = {rows: [{start: 1}], rev: 3}
  const status = mergeTranscript(before, {seconds: 10, rev: 3})
  assert.equal(status.rows, before.rows)
  assert.deepEqual(mergeTranscript(status, {rev: 4, rows: []}).rows, [])
})

test('late finals, interim replacements and equal starts match server order', () => {
  const first = {start: 1, src: 'Sen'}
  const second = {start: 2, src: 'Sistem'}
  const interim = {start: 1, draft: true, src: 'Kişi 1'}
  const before = {rows: [{...first, draft: true}], rev: 4}
  const next = mergeTranscript(before, {inserts: [[0, second], [0, first]], drafts: [interim], rev: 7})
  assert.deepEqual(next.rows, [first, interim, second])
  assert.equal(before.rows.length, 1)
  const done = mergeTranscript(next, {inserts: [], drafts: [], busy: false, rev: 8})
  assert.deepEqual(done.rows, [first, second])
  assert.equal(done.rows[0], first)
  assert.equal(done.busy, false)
})
