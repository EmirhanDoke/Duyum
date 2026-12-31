// Python sends insertion positions relative to finalized rows. Drafts are a
// small snapshot, at most one per source, and disappear on an empty final.
export function mergeTranscript(previous, {inserts, drafts, ...state}) {
  if (!inserts) return {...previous, ...state} // status only or a full resync
  const rows = previous.rows.filter(row => !row.draft)
  for (const [index, row] of inserts) rows.splice(index, 0, row)
  for (const draft of drafts) {
    let i = rows.length
    while (i && rows[i - 1].start > draft.start) i--
    rows.splice(i, 0, draft)
  }
  return {...previous, ...state, rows}
}
