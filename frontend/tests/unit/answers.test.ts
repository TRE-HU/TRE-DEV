import assert from 'node:assert/strict'
import { test } from 'node:test'
import { decodeCodes, findAnswers, guessLanguage, lookUp, parseDefinitions, readEnglish } from '../../src/api/answers.ts'

const csv = 'patient_id,participant_name,on_art,ltfu_flag,sex\n'
  + 'A,Priya,हाँ,नहीं,F\nB,Rahul,nahi,नहीं,M\nC,Neha,जी हाँ,हाँ,F\nD,Amit,पता नहीं,N/A,M\nE,Pooja,Yes,No,F\n'

test('finds non-English yes/no answers, never inside identifier columns', () => {
  const found = findAnswers(csv, ['on_art', 'ltfu_flag'], ['patient_id', 'participant_name'])
  assert.deepEqual(found.map(item => item.value).sort(), ['nahi', 'जी हाँ', 'नहीं', 'पता नहीं', 'हाँ'].sort())
  assert.deepEqual(found.find(item => item.value === 'नहीं')?.columns, { ltfu_flag: 2 })
  assert.ok(!found.some(item => ['Yes', 'No', 'N/A', 'F', 'M', 'Priya'].includes(item.value)))
})

test('suggests known words and leaves unknown words for a person', () => {
  const found = findAnswers(csv, ['on_art', 'ltfu_flag'], [])
  assert.equal(found.find(item => item.value === 'हाँ')?.suggestion, 'Yes')
  assert.equal(found.find(item => item.value === 'पता नहीं')?.suggestion, 'Unknown')
  const unknown = found.find(item => item.value === 'जी हाँ')
  assert.equal(unknown?.suggestion, undefined)
  assert.equal(unknown?.language, 'hi')
  assert.equal(found.every(item => item.answer === undefined), true)
})

test('detects yes/no columns that are not in the dictionary and guesses the language', () => {
  const found = findAnswers('patient_id,smoker\nA,Ndiyo\nB,La\nC,Hapana\n')
  assert.deepEqual(found.map(item => item.value).sort(), ['Hapana', 'La', 'Ndiyo'])
  assert.equal(guessLanguage(['Ndiyo', 'La', 'haan']), 'sw')
  assert.equal(lookUp(' NDIYO ')?.answer, 'Yes')
})

test('detects Amharic yes/no answers in the built-in dictionary', () => {
  const found = findAnswers('patient_id,on_art\nA,አዎ\nB,አይ\nC,አላውቅም\n')
  assert.equal(found.find(item => item.value === 'አዎ')?.suggestion, 'Yes')
  assert.equal(found.find(item => item.value === 'አይ')?.suggestion, 'No')
  assert.equal(found.find(item => item.value === 'አላውቅም')?.suggestion, 'Unknown')
  assert.equal(found[0]?.language, 'am')
})

test('reads the translator reply, including the real MyMemory reply for जी हाँ', () => {
  assert.equal(decodeCodes('Hell yeah.&#10;'), 'Hell yeah.')
  assert.equal(readEnglish('Hell yeah.'), 'Yes')
  assert.equal(readEnglish('No.'), 'No')
  assert.equal(readEnglish("I don't know"), 'Unknown')
  assert.equal(readEnglish('They use their reading and writing'), undefined)
})

test('accepts a term,definition file and rejects anything else', () => {
  assert.deepEqual(parseDefinitions('Term,Definition\nLDL,Lower than detectable limit\n\nCCC,\n'), {
    terms: [{ term: 'LDL', definition: 'Lower than detectable limit' }, { term: 'CCC', definition: '' }],
  })
  assert.ok('error' in parseDefinitions('word,meaning\nLDL,x\n'))
  assert.ok('error' in parseDefinitions('term,definition\n'))
})

test('reads quoted cells, escaped quotes, CRLF and blank lines', async () => {
  const { readCsv } = await import('../../src/api/answers.ts')
  assert.deepEqual(readCsv('﻿term,definition\r\n\r\nLDL,"Lower, not ""missing"""\r\nCCC,Clinic\n'),
    [['term', 'definition'], ['LDL', 'Lower, not "missing"'], ['CCC', 'Clinic']])
})
