import Papa from 'papaparse'
import { ApiError, type Field, type Row } from './types'
import type { StructuralReport, UploadInput } from './workflows'

const kisumuRequired = ['patient_id', 'age', 'visit_date']
const identifiers = ['patient_id', 'ccc_number', 'participant_name', 'phone_number', 'village', 'date_of_birth']
const numeric = ['age', 'cd4_count', 'viral_load_copies_ml', 'missed_doses_7d', ...Array.from({ length: 9 }, (_, i) => 'phq9_q' + (i + 1))]
const flags = ['on_art', 'pmtct_enrolled', 'ltfu_flag']
const dates = ['visit_date', 'art_start_date']
const months = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
const limits = 5 * 1024 * 1024

function dateValue(value: string) {
  const iso = /^(\d{4})[-/](\d{2})[-/](\d{2})$/.exec(value)
  const local = /^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$/.exec(value)
  const named = /^(\d{1,2})-([a-z]{3})-(\d{2}|\d{4})$/i.exec(value)
  const month = named ? months.indexOf(named[2].toLowerCase()) + 1 : 0
  const parts = iso ? [iso[1], iso[2], iso[3]] : local ? [local[3], local[2], local[1]]
    : named && month ? [named[3].length === 2 ? '20' + named[3] : named[3], String(month), named[1]] : []
  if (!parts.length) return null
  const normalized = parts.map(part => part.padStart(2, '0')).join('-')
  const date = new Date(normalized + 'T00:00:00Z')
  return Number.isFinite(date.valueOf()) && date.toISOString().startsWith(normalized + 'T') ? normalized : null
}

function missing(value: string, column: string) {
  return !value || value === 'N/A' || (column === 'cd4_count' && value === '99999')
}

function kisumuValue(column: string, value: string) {
  if (missing(value, column) || (column === 'viral_load_copies_ml' && value === 'LDL')) return null
  if (numeric.includes(column)) return /^[-+]?\d+$/.test(value) && Number.isSafeInteger(Number(value)) ? Number(value) : null
  if (dates.includes(column)) return dateValue(value)
  if (flags.includes(column)) {
    const normalized = value.toLowerCase()
    if (['yes', 'ndiyo', 'true'].includes(normalized)) return true
    if (['no', 'la', 'false'].includes(normalized)) return false
    return null
  }
  if (column === 'sex') {
    if (['f', 'mwanamke'].includes(value.toLowerCase())) return 'F'
    if (['m', 'mwanaume'].includes(value.toLowerCase())) return 'M'
    return null
  }
  return null
}

export async function inspectSyntheticCsv(input: UploadInput) {
  if (!input.synthetic) throw new ApiError(422, 'Confirm that the selected CSV contains synthetic data only.')
  if (!/\.csv$/i.test(input.file.name) || input.file.size > limits) {
    throw new ApiError(422, 'Select a synthetic CSV no larger than 5 MB.')
  }
  const parsed = Papa.parse<string[]>((await input.file.text()).replace(/^\uFEFF/, ''), {
    delimiter: ',', skipEmptyLines: true,
  })
  const [heading = [], ...records] = parsed.data
  const headers = heading.map(value => value.trim())
  const kisumu = input.schema === 'kisumu'
  const required = kisumu ? kisumuRequired : []
  const absent = required.filter(name => !headers.includes(name))
  const wrongWidth = new Set(records.flatMap((record, index) => record.length === headers.length ? [] : [index + 1]))
  for (const issue of parsed.errors) if (typeof issue.row === 'number') wrongWidth.add(issue.row)
  const errors: string[] = []
  if (!headers.length || headers.some(header => !header)) errors.push('Each column needs a named header.')
  if (new Set(headers).size !== headers.length) errors.push('Column headers must be unique.')
  if (!records.length) errors.push('Include at least one data row.')
  if (parsed.errors.length || wrongWidth.size) errors.push('Fix the malformed rows or invalid CSV quoting and upload a corrected file.')
  errors.push(...absent.map(name => 'Missing required column: ' + name + '.'))

  const missingCounts = new Map<string, number>()
  const typeCounts = new Map<string, number>()
  const typedColumns = [...numeric, ...dates, ...flags, 'sex']
  const safeColumns = kisumu ? headers.filter(name => typedColumns.includes(name)) : []
  let needsLdlDefinition = false
  const rows: Row[] = records.map((record, index) => {
    const row: Row = { demo_row: index + 1, populated_fields: 0 }
    headers.forEach((header, position) => {
      if (!header) return
      const value = record[position]?.trim() ?? ''
      const empty = kisumu ? missing(value, header) : !value
      const ldl = kisumu && header === 'viral_load_copies_ml' && value === 'LDL'
      if (ldl) needsLdlDefinition = true
      if (empty) missingCounts.set(header, (missingCounts.get(header) ?? 0) + 1)
      else row.populated_fields = Number(row.populated_fields) + 1
      if (safeColumns.includes(header)) {
        row[header] = kisumuValue(header, value)
        if (!empty && !ldl && row[header] === null) typeCounts.set(header, (typeCounts.get(header) ?? 0) + 1)
      }
    })
    return row
  })
  const warnings = [...missingCounts].map(([name, count]) => name + ': ' + count + ' missing value(s).')
  for (const [name, count] of typeCounts) {
    const message = name + ': ' + count + ' value(s) do not match the schema type.'
    if (required.includes(name)) errors.push(message)
    else warnings.push(message)
  }
  const fields: Field[] = headers.map(fieldId => ({
    fieldId, label: fieldId, isIdentifier: !kisumu ? undefined
      : identifiers.includes(fieldId) ? true : typedColumns.includes(fieldId) ? false : undefined,
    dataType: !kisumu ? 'text' : numeric.includes(fieldId) ? 'number' : dates.includes(fieldId) ? 'date'
      : flags.includes(fieldId) ? 'boolean' : fieldId === 'sex' ? 'category' : 'text',
    allowedValues: !kisumu ? undefined : fieldId === 'sex' ? ['F', 'M'] : flags.includes(fieldId) ? ['true', 'false'] : undefined,
    missingValueHandling: kisumu && fieldId === 'cd4_count' ? 'Blank, N/A and 99999 represent missing values'
      : kisumu ? 'Blank or N/A represent missing values' : 'Blank cells are counted as missing',
    localTerminology: needsLdlDefinition && fieldId === 'viral_load_copies_ml' ? 'LDL' : undefined,
  }))
  const preparedFields: Field[] = [
    { fieldId: 'demo_row', label: 'Synthetic row number', dataType: 'number' },
    { fieldId: 'populated_fields', label: 'Populated field count', dataType: 'number' },
    ...fields.filter(field => safeColumns.includes(field.fieldId)),
  ]
  const report: StructuralReport = { headers, rowCount: records.length, columnCount: headers.length, required,
    missing: absent, malformedCount: wrongWidth.size, missingValues: Object.fromEntries(missingCounts), warnings, errors }
  return { report, fields, preparedFields, rows, needsLdlDefinition }
}
